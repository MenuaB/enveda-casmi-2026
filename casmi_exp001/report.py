'''Evidence-grounded report generation for CASMI Experiment 001.'''

from __future__ import annotations

import csv
import json
import math
import re
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Iterable, Mapping

from .util import atomic_text, git_head, read_json, sha256_file, utc_now


REPORT_VERSION = "exp001-report-v2"
NOT_RUN = "not run"
NOT_REPORTED = "not reported"

TABLE_PATHS = {
    "data_inventory": "tables/data_inventory.csv",
    "overlap": "tables/overlap.csv",
    "ion_audit": "tables/ion_audit.csv",
    "peak_audit": "tables/peak_audit.csv",
    "split_counts": "tables/split_counts.csv",
    "exclusion_audit": "tables/exclusion_audit.csv",
    "baselines": "tables/baselines.csv",
    "paired_comparisons": "tables/paired_comparisons.csv",
    "candidate_failures": "tables/candidate_failure_accounting.csv",
    "multiview": "tables/multiview.csv",
    "model_support": "tables/model_support.csv",
}
MANIFEST_PATHS = {
    "data": "manifests/data_manifest.json",
    "audit": "manifests/audit_manifest.json",
    "audit_validation": "manifests/audit_validation_manifest.json",
    "splits": "manifests/splits_manifest.json",
    "assets": "manifests/asset_manifest.json",
    "preflight": "manifests/preflight.json",
}


@dataclass(frozen=True)
class Table:
    name: str
    path: Path
    headers: tuple[str, ...]
    rows: tuple[dict[str, str], ...]
    status: str

    @property
    def present(self) -> bool:
        return self.status == "read"


@dataclass(frozen=True)
class Metric:
    state: str
    value: float | None = None
    raw: str | None = None
    column: str | None = None

    @property
    def measured(self) -> bool:
        return self.state == "measured" and self.value is not None


@dataclass(frozen=True)
class AuditValidationGate:
    status: str
    passed: bool
    summary: str


class Findings:
    def __init__(self) -> None:
        self._items: list[str] = []
        self._seen: set[str] = set()

    def add(self, text: str) -> None:
        if text not in self._seen:
            self._seen.add(text)
            self._items.append(text)

    @property
    def items(self) -> tuple[str, ...]:
        return tuple(self._items)


def _key(value: str) -> str:
    return re.sub(r"[^a-z0-9]+", "", value.lower())


def _cell(value: Any) -> str:
    if value is None:
        return ""
    return str(value).replace("|", r"\|").replace("\n", " ").strip()


def _short(value: Any, limit: int = 160) -> str:
    text = _cell(value)
    return text if len(text) <= limit else f"{text[:limit - 1]}…"


def _artifact_path(path: Path | str) -> str:
    """Render artifact paths relative to a stable project directory when possible."""
    path = Path(path)
    for anchor in ("tables", "manifests", "docs", "reports"):
        if anchor in path.parts:
            return Path(*path.parts[path.parts.index(anchor):]).as_posix()
    return path.name


def _md(headers: Iterable[str], rows: Iterable[Iterable[Any]]) -> str:
    header = [_cell(value) for value in headers]
    result = ["| " + " | ".join(header) + " |", "| " + " | ".join("---" for _ in header) + " |"]
    for row in rows:
        values = [_cell(value) for value in row]
        values.extend("" for _ in range(max(0, len(header) - len(values))))
        result.append("| " + " | ".join(values[:len(header)]) + " |")
    return "\n".join(result)


def _read_table(name: str, path: Path, findings: Findings) -> Table:
    if not path.is_file():
        return Table(name, path, (), (), "missing")
    try:
        with path.open("r", encoding="utf-8-sig", newline="") as stream:
            reader = csv.DictReader(stream)
            if not reader.fieldnames:
                findings.add(f"`{_artifact_path(path)}` is present but has no CSV header; it was not used.")
                return Table(name, path, (), (), "invalid")
            headers = tuple(str(item).strip() for item in reader.fieldnames if item is not None)
            rows = tuple(
                {str(key).strip(): "" if value is None else str(value).strip() for key, value in row.items() if key is not None}
                for row in reader
            )
    except (OSError, UnicodeDecodeError, csv.Error) as exc:
        findings.add(f"Could not parse `{_artifact_path(path)}` as CSV ({type(exc).__name__}: {exc}).")
        return Table(name, path, (), (), "invalid")
    if len({_key(header) for header in headers}) != len(headers):
        findings.add(f"`{_artifact_path(path)}` has duplicate headers after punctuation/case normalization.")
    return Table(name, path, headers, rows, "read")


def _read_json(path: Path, findings: Findings) -> Any | None:
    if not path.is_file():
        return None
    try:
        return read_json(path)
    except (OSError, UnicodeDecodeError, json.JSONDecodeError) as exc:
        findings.add(f"Could not parse `{_artifact_path(path)}` as JSON ({type(exc).__name__}: {exc}).")
        return None


def _read_ledger(root: Path, findings: Findings) -> list[dict[str, Any]]:
    path = root / "manifests" / "experiment_ledger.jsonl"
    if not path.is_file():
        return []
    try:
        lines = path.read_text(encoding="utf-8").splitlines()
    except (OSError, UnicodeDecodeError) as exc:
        findings.add(f"Could not read `{_artifact_path(path)}` ({type(exc).__name__}: {exc}).")
        return []
    result: list[dict[str, Any]] = []
    for number, line in enumerate(lines, start=1):
        if not line.strip():
            continue
        try:
            record = json.loads(line)
        except json.JSONDecodeError as exc:
            findings.add(f"`{_artifact_path(path)}` line {number} is invalid JSON and was ignored ({exc.msg}).")
            continue
        if isinstance(record, dict):
            result.append(record)
        else:
            findings.add(f"`{_artifact_path(path)}` line {number} is not a JSON object and was ignored.")
    return result


def _field(row: Mapping[str, str], *aliases: str) -> tuple[str | None, str | None]:
    columns: dict[str, str] = {}
    for column in row:
        columns.setdefault(_key(column), column)
    for alias in aliases:
        column = columns.get(_key(alias))
        if column is not None:
            return column, row.get(column)
    return None, None


def _text(row: Mapping[str, str], *aliases: str, default: str = NOT_REPORTED) -> str:
    _, value = _field(row, *aliases)
    return value.strip() if value and value.strip() else default


def _optional_text(row: Mapping[str, str], *aliases: str) -> str | None:
    _, value = _field(row, *aliases)
    return value.strip() if value and value.strip() else None


_NON_MEASURED = {
    "notrun": NOT_RUN,
    "notreported": NOT_REPORTED,
    "blocked": "blocked",
    "failed": "failed",
    "missing": "missing",
    "na": "not applicable",
    "notapplicable": "not applicable",
}


def _metric(
    row: Mapping[str, str],
    *aliases: str,
    context: str,
    findings: Findings,
    bounds: tuple[float, float] | None = None,
    count: bool = False,
) -> Metric:
    column, raw = _field(row, *aliases)
    if column is None or raw is None or not raw.strip():
        return Metric("missing", raw=raw, column=column)
    state = _NON_MEASURED.get(_key(raw))
    if state is not None:
        return Metric(state, raw=raw, column=column)
    try:
        value = float(raw.replace(",", ""))
    except ValueError:
        findings.add(f"{context}: `{column}` has non-numeric value `{raw}` and was not used as a metric.")
        return Metric("invalid", raw=raw, column=column)
    if not math.isfinite(value):
        findings.add(f"{context}: `{column}` is not finite (`{raw}`) and was not used as a metric.")
        return Metric("invalid", raw=raw, column=column)
    if bounds is not None and not bounds[0] <= value <= bounds[1]:
        findings.add(f"{context}: `{column}` = {raw} is outside expected range [{bounds[0]}, {bounds[1]}].")
        return Metric("invalid", raw=raw, column=column)
    if count and (value < 0 or not value.is_integer()):
        findings.add(f"{context}: `{column}` = {raw} is not a non-negative integer count.")
        return Metric("invalid", raw=raw, column=column)
    return Metric("measured", value=value, raw=raw, column=column)


def _show(metric: Metric, *, count: bool = False) -> str:
    if metric.measured:
        assert metric.value is not None
        if count:
            return str(int(metric.value))
        return f"{metric.value:.4f}"
    if metric.state == "missing":
        return NOT_REPORTED
    if metric.state == "invalid":
        return f"invalid (`{_cell(metric.raw)}`)"
    return metric.state


def _baselines(table: Table, findings: Findings) -> list[dict[str, Any]]:
    if not table.present:
        return []
    records: list[dict[str, Any]] = []
    for row_number, row in enumerate(table.rows, start=2):
        context = f"`{_artifact_path(table.path)}` row {row_number}"
        status = _NON_MEASURED.get(_key(_text(row, "status", "run_status", "execution_status", default="measured")), _text(row, "status", "run_status", "execution_status", default="measured"))
        record = {
            "row": row_number,
            "method": _text(row, "method", "baseline", "name"),
            "cohort": _text(row, "cohort", "cohort_name"),
            "regime": _text(row, "regime", "evaluation_regime"),
            "pool": _text(row, "pool", "candidate_pool", "candidate_source"),
            "status": status,
            "n": _metric(row, "n", "n_molecules", "n_identities", "n_identities_scored", "n_queries", context=context, findings=findings, count=True),
            "full": _metric(row, "full_pool_coverage", "full_coverage", "coverage_full_pool", "coverage_full", context=context, findings=findings, bounds=(0, 1)),
            "mass": _metric(row, "mass_filter_coverage", "mass_coverage", "post_mass_coverage", "coverage_post_mass", context=context, findings=findings, bounds=(0, 1)),
            "shortlist": _metric(row, "shortlist_coverage", "post_shortlist_coverage", "coverage_post_shortlist", "shortlist_recall", "shortlist_recall_200", context=context, findings=findings, bounds=(0, 1)),
            "mrr": _metric(row, "mrr_at_25", "mrr_25", "mrr", context=context, findings=findings, bounds=(0, 1)),
            "conditional_mrr": _metric(row, "conditional_mrr_at_25", "conditional_mrr_25", "conditional_mrr", context=context, findings=findings, bounds=(0, 1)),
            "conditional_hit1": _metric(row, "conditional_hit_at_1", "conditional_hit1", "survivor_hit_at_1", "survivor_hit1", context=context, findings=findings, bounds=(0, 1)),
            "hit1": _metric(row, "hit_at_1", "hit1", context=context, findings=findings, bounds=(0, 1)),
            "hit5": _metric(row, "hit_at_5", "hit5", context=context, findings=findings, bounds=(0, 1)),
            "hit10": _metric(row, "hit_at_10", "hit10", context=context, findings=findings, bounds=(0, 1)),
            "hit25": _metric(row, "hit_at_25", "hit25", context=context, findings=findings, bounds=(0, 1)),
            "seconds": _metric(row, "seconds_per_molecule", "runtime_seconds_per_molecule", "runtime_per_molecule", "seconds_per_identity", context=context, findings=findings, bounds=(0, float("inf"))),
            "failures": _metric(row, "failures", "n_failures", "failure_count", "n_failed", context=context, findings=findings, count=True),
        }
        _check_baseline(record, findings)
        records.append(record)
    return records


def _check_baseline(row: Mapping[str, Any], findings: Findings) -> None:
    context = f"`tables/baselines.csv` row {row['row']}"
    coverage = (row["full"], row["mass"], row["shortlist"])
    if all(metric.measured for metric in coverage):
        values = [metric.value for metric in coverage]
        if not values[0] >= values[1] >= values[2]:
            findings.add(f"{context}: full/mass/shortlist coverage is not non-increasing; check denominator compatibility.")
    hits = (row["hit1"], row["hit5"], row["hit10"], row["hit25"])
    if all(metric.measured for metric in hits):
        values = [metric.value for metric in hits]
        if not values[0] <= values[1] <= values[2] <= values[3]:
            findings.add(f"{context}: Hit@1/5/10/25 is not non-decreasing.")
    if row["mrr"].measured and row["hit1"].measured and row["mrr"].value < row["hit1"].value:
        findings.add(f"{context}: MRR@25 is below Hit@1, inconsistent with reciprocal rank.")
    if row["mrr"].measured and row["hit25"].measured and row["mrr"].value > row["hit25"].value:
        findings.add(f"{context}: MRR@25 exceeds Hit@25, inconsistent with reciprocal rank.")
    if row["mrr"].measured and row["shortlist"].measured and row["conditional_mrr"].measured:
        expected = row["shortlist"].value * row["conditional_mrr"].value
        if not math.isclose(row["mrr"].value, expected, abs_tol=0.0025):
            findings.add(f"{context}: MRR@25 differs from shortlist coverage × conditional MRR ({row['mrr'].value:.4f} vs {expected:.4f}); verify shared denominator.")


_MULTIVIEW_METHOD_IDS = frozenset({"V0", "V1", "V2", "V3", "V4", "V5", "O1"})


def _split_comparison_label(label: str) -> tuple[str, str] | None:
    """Return treatment, control for the compact `treatment-control` table form."""
    match = re.fullmatch(r"\s*([A-Za-z][A-Za-z0-9_]*)\s*-\s*([A-Za-z][A-Za-z0-9_]*)\s*", label)
    return (match.group(1), match.group(2)) if match else None


def _pair_names(row: Mapping[str, str]) -> tuple[str, str, str]:
    baseline = _optional_text(row, "baseline_method", "method_baseline", "baseline", "control")
    comparison = _optional_text(row, "comparison_method", "method_comparison", "treatment")
    label = _optional_text(row, "comparison", "comparison_label", "pair", "label")
    parsed = _split_comparison_label(label) if label is not None else None
    if comparison is None and parsed is not None:
        comparison = parsed[0]
    if baseline is None and parsed is not None:
        baseline = parsed[1]
    if comparison is None and label is not None:
        comparison = label
    baseline = baseline or NOT_REPORTED
    comparison = comparison or NOT_REPORTED
    return baseline, comparison, label or f"{comparison}-{baseline}"


def _pairs(table: Table, findings: Findings) -> list[dict[str, Any]]:
    if not table.present:
        return []
    records: list[dict[str, Any]] = []
    for row_number, row in enumerate(table.rows, start=2):
        context = f"`{_artifact_path(table.path)}` row {row_number}"
        baseline, comparison, pair_label = _pair_names(row)
        record = {
            "row": row_number,
            "baseline": baseline,
            "comparison": comparison,
            "pair_label": pair_label,
            "cohort": _text(row, "cohort", "cohort_name"),
            "regime": _text(row, "regime", "evaluation_regime"),
            "n": _metric(row, "n", "n_molecules", "n_identities", "n_pairs", "n_common_eligible", context=context, findings=findings, count=True),
            "delta": _metric(row, "delta_mrr_at_25", "delta_mrr", "mrr_delta", "delta", context=context, findings=findings, bounds=(-1, 1)),
            "low": _metric(row, "ci_low", "ci95_low", "confidence_interval_low", "lower", context=context, findings=findings, bounds=(-1, 1)),
            "high": _metric(row, "ci_high", "ci95_high", "confidence_interval_high", "upper", context=context, findings=findings, bounds=(-1, 1)),
            "improved": _metric(row, "n_improved", "improved", "corrected", "n_corrected", context=context, findings=findings, count=True),
            "worsened": _metric(row, "n_worsened", "worsened", "incorrect", "n_incorrect", context=context, findings=findings, count=True),
            "status": _text(row, "status", "run_status", "execution_status", default="measured"),
        }
        if record["low"].measured and record["delta"].measured and record["high"].measured and not record["low"].value <= record["delta"].value <= record["high"].value:
            findings.add(f"{context}: paired delta is not inside its reported confidence interval.")
        records.append(record)
    return records


def _is_multiview(pair: Mapping[str, Any]) -> bool:
    identifiers = {
        str(pair.get(name, "")).strip().upper()
        for name in ("baseline", "comparison")
    }
    if identifiers.intersection(_MULTIVIEW_METHOD_IDS):
        return True
    text = " ".join(str(pair.get(name, "")) for name in ("baseline", "comparison", "pair_label")).lower()
    return any(word in text for word in ("view", "fusion", "mean", "max", "union", "energy", "merged", "singleton", "oracle"))


def _multiview_rows(table: Table, findings: Findings) -> list[dict[str, Any]]:
    if not table.present:
        return []
    records: list[dict[str, Any]] = []
    for row_number, row in enumerate(table.rows, start=2):
        context = f"`{_artifact_path(table.path)}` row {row_number}"
        records.append(
            {
                "row": row_number,
                "method": _text(row, "baseline_id", "method_id", "method", "name"),
                "cohort": _text(row, "cohort", "cohort_name"),
                "regime": _text(row, "regime", "evaluation_regime"),
                "cap": _text(row, "candidate_cap", "cap"),
                "view_budget": _text(row, "view_budget", "views", "budget"),
                "n": _metric(row, "n", "n_molecules", "n_identities", context=context, findings=findings, count=True),
                "eligible": _metric(row, "n_common_eligible", "common_eligible", context=context, findings=findings, count=True),
                "fallback": _metric(row, "n_fallback_to_V0", "fallback_to_v0", context=context, findings=findings, count=True),
                "mrr": _metric(row, "mrr_at_25", "mrr_25", "mrr", context=context, findings=findings, bounds=(0, 1)),
                "hit1": _metric(row, "hit_at_1", "hit1", context=context, findings=findings, bounds=(0, 1)),
                "fixed_universe": _text(row, "candidate_universe_fixed", "fixed_candidate_universe"),
                "calibration": _text(row, "calibration_evaluation_status", "score_calibration"),
                "notes": _text(row, "notes", "note"),
            }
        )
    return records


def _failure_stage_columns(table: Table) -> list[tuple[str, str]]:
    columns: list[tuple[str, str]] = []
    for column in table.headers:
        match = re.match(r"^(.*?)(?:[_\s-]*)failure(?:[_\s-]*)stage$", column, flags=re.IGNORECASE)
        if match is not None:
            method = match.group(1).strip(" _-") or "unspecified"
            columns.append((column, method))
    return columns


def _candidate_failure_summary(table: Table, findings: Findings) -> list[dict[str, Any]]:
    if not table.present:
        return []
    stage_columns = _failure_stage_columns(table)
    if not stage_columns:
        findings.add(f"`{_artifact_path(table.path)}` has no `*_failure_stage` columns; failure attribution was not rendered.")
        return []
    totals: dict[tuple[str, str, str, str, str], int] = {}
    counts: dict[tuple[str, str, str, str, str, str], int] = {}
    for row in table.rows:
        run_id = _text(row, "producing_run_id", "run_id", default=NOT_REPORTED)
        cohort = _text(row, "cohort", "cohort_name")
        regime = _text(row, "regime", "evaluation_regime")
        cap = _text(row, "candidate_cap", "cap")
        for column, method in stage_columns:
            group = (run_id, cohort, regime, cap, method)
            totals[group] = totals.get(group, 0) + 1
            stage = row.get(column, "").strip() or NOT_REPORTED
            key = (*group, stage)
            counts[key] = counts.get(key, 0) + 1
    return [
        {
            "run_id": key[0],
            "cohort": key[1],
            "regime": key[2],
            "cap": key[3],
            "method": key[4],
            "stage": key[5],
            "n": count,
            "denominator": totals[key[:5]],
        }
        for key, count in counts.items()
    ]


def _checkpoint(root: Path, stage: str, findings: Findings) -> str | None:
    path = root / "manifests" / "stage_checkpoints" / f"{stage}.json"
    data = _read_json(path, findings)
    if data is None:
        return None
    if not isinstance(data, dict):
        findings.add(f"`{_artifact_path(path)}` is not a JSON object.")
        return "invalid checkpoint"
    if data.get("status") != "completed":
        return str(data.get("status", "unknown"))
    hashes = data.get("artifact_hashes", {})
    if not isinstance(hashes, dict):
        findings.add(f"`{_artifact_path(path)}` has a non-object artifact_hashes field.")
        return "completed checkpoint with invalid artifact inventory"
    changed = []
    for relative, digest in hashes.items():
        artifact = root / str(relative)
        try:
            if not artifact.is_file() or sha256_file(artifact) != digest:
                changed.append(str(relative))
        except OSError:
            changed.append(str(relative))
    if changed:
        findings.add(f"`{_artifact_path(path)}` is completed but recorded artifact hashes changed: " + ", ".join(f"`{item}`" for item in changed[:5]) + ".")
        return "completed checkpoint; artifacts changed"
    return "completed (verified checkpoint)"


def _stages(root: Path, tables: Mapping[str, Table], manifests: Mapping[str, Any | None], ledger: list[dict[str, Any]], findings: Findings) -> dict[str, str]:
    outputs = {
        "acquire": manifests["data"] is not None,
        "audit": manifests["audit"] is not None or tables["data_inventory"].present,
        "audit_validate": manifests["audit_validation"] is not None,
        "split": manifests["splits"] is not None or tables["split_counts"].present,
        "baseline": tables["baselines"].present and bool(tables["baselines"].rows),
        "multiview": (
            tables["multiview"].present and bool(tables["multiview"].rows)
        ) or (
            tables["paired_comparisons"].present and bool(tables["paired_comparisons"].rows)
        ),
        "compatibility": manifests["assets"] is not None or tables["model_support"].present,
    }
    latest: dict[str, dict[str, Any]] = {}
    for record in ledger:
        if record.get("event") not in {"completed", "failed", "blocked", "cancelled"}:
            continue
        stage = record.get("stage")
        if isinstance(stage, str) and (stage not in latest or str(record.get("timestamp_utc", "")) >= str(latest[stage].get("timestamp_utc", ""))):
            latest[stage] = record
    result: dict[str, str] = {}
    for stage, present in outputs.items():
        checkpoint = _checkpoint(root, stage, findings)
        if checkpoint is not None:
            result[stage] = checkpoint
        elif stage in latest and latest[stage].get("event") in {"blocked", "failed", "cancelled"}:
            result[stage] = f"{latest[stage]['event']} ({_short(latest[stage].get('error_summary') or 'no error summary', 120)})"
        elif present:
            result[stage] = "outputs present; no checkpoint"
        elif stage in latest and latest[stage].get("event") == "completed":
            result[stage] = "completed ledger event; expected outputs missing"
        else:
            result[stage] = NOT_RUN
    return result


def _resources(ledger: list[dict[str, Any]]) -> tuple[str, list[str]]:
    terminal = {"completed", "failed", "blocked", "cancelled"}
    last: dict[str, dict[str, Any]] = {}
    for row in ledger:
        run_id = row.get("run_id")
        if row.get("event") in terminal and isinstance(run_id, str):
            if run_id not in last or str(row.get("timestamp_utc", "")) >= str(last[run_id].get("timestamp_utc", "")):
                last[run_id] = row
    elapsed: list[float] = []
    gpu: list[float] = []
    rss: list[float] = []
    blockers: list[str] = []
    for row in last.values():
        for target, key in ((elapsed, "elapsed_seconds"), (gpu, "gpu_hours_allocated"), (rss, "peak_rss_gib")):
            value = row.get(key)
            if isinstance(value, (float, int)) and math.isfinite(float(value)):
                target.append(float(value))
        if row.get("event") in {"failed", "blocked", "cancelled"}:
            blockers.append(_short(row.get("error_summary") or row.get("event"), 180))
    total = f"{sum(elapsed):.1f} s across {len(elapsed)} terminal run record(s)" if elapsed else NOT_REPORTED
    gpu_total = f"{sum(gpu):.4f} GPU-hours" if gpu else NOT_REPORTED
    peak = f"{max(rss):.3f} GiB" if rss else NOT_REPORTED
    return (f"Ledger terminal records: {len(last)}. Summed wall elapsed: {total}; reported allocated GPU time: {gpu_total}; maximum per-process peak RSS: {peak}. These are ledger fields, not inferred scheduler allocation; the current report run is not terminal at render time and is excluded.", blockers)


def _preview(table: Table, columns: Iterable[tuple[str, tuple[str, ...]]], limit: int = 25) -> str:
    if not table.present:
        return f"`{_artifact_path(table.path)}`: **{NOT_RUN}**."
    if not table.rows:
        return f"`{_artifact_path(table.path)}` is present but contains no aggregate rows."
    selected = list(columns)
    rows = []
    for row in table.rows[:limit]:
        values = []
        for _, aliases in selected:
            _, value = _field(row, *aliases)
            values.append(_short(value or NOT_REPORTED, 120))
        rows.append(values)
    text = _md((title for title, _ in selected), rows)
    return text + (f"\n\nShowing {limit} of {len(table.rows)} rows." if len(table.rows) > limit else "")


def _primary(rows: list[dict[str, Any]]) -> dict[str, Any] | None:
    usable = [row for row in rows if row["status"] not in {NOT_RUN, "blocked", "failed"}]
    for cohort in ("confirmation", "development", "smoke"):
        for row in usable:
            if row["regime"].upper() == "R2" and row["cohort"].lower() == cohort:
                return row
    return next((row for row in usable if row["regime"].upper() == "R2"), None) or (usable[0] if usable else None)


def _config(config: Mapping[str, Any], *keys: str, default: Any) -> Any:
    value: Any = config
    for key in keys:
        if not isinstance(value, Mapping) or key not in value:
            return default
        value = value[key]
    return value


def _decision(
    rows: list[dict[str, Any]],
    pairs: list[dict[str, Any]],
    statuses: Mapping[str, str],
    config: Mapping[str, Any],
    audit_gate: AuditValidationGate,
) -> tuple[str, str, str, str, list[tuple[str, str]]]:
    primary = _primary(rows)
    integrity = (
        any(
            any(token in statuses[stage] for token in ("blocked", "failed", "artifacts changed"))
            for stage in ("acquire", "audit", "audit_validate", "split")
        )
        or not audit_gate.passed
    )
    min_n = int(_config(config, "decision_screening", "min_multiview_confirmation_identities", default=100))
    min_delta = float(_config(config, "decision_screening", "multiview_mrr_gain_absolute", default=0.02))
    multiview = next((pair for pair in pairs if _is_multiview(pair) and pair["cohort"].lower() == "confirmation" and pair["n"].measured and pair["n"].value >= min_n and pair["delta"].measured and pair["delta"].value >= min_delta and pair["low"].measured and pair["low"].value > 0), None)
    coverage = float(_config(config, "decision_screening", "candidate_survival_fraction_for_ranker", default=0.70))
    hit1 = float(_config(config, "decision_screening", "conditional_hit1_below_for_ranker", default=0.50))
    ranker = next((row for row in rows if row["regime"].upper() == "R2" and row["shortlist"].measured and row["shortlist"].value >= coverage and row["conditional_hit1"].measured and row["conditional_hit1"].value < hit1), None)
    states = [
        ("H1 ranking", "screening condition met; hard-candidate attribution still required" if ranker else "inconclusive"),
        ("H2 multiview", "supported by preregistered paired confirmation screen" if multiview else "inconclusive"),
        ("H3 coverage", "inconclusive; no validated expansion/common-answer comparison found"),
        ("H4 pipeline", "operationally prioritized: acquisition, audit, audit-artifact validation, or split is blocked, failed, stale, or not passed" if integrity else "inconclusive"),
    ]
    if integrity or primary is None:
        return (
            "The locally measured record is not yet sufficient to choose among candidate coverage, hard-candidate ranking, or multiview modeling. Complete or repair the data/evaluation path, including the audit-artifact validation gate, and run the fixed 64-molecule smoke baseline; no generator or ranker result is implied.",
            "No data-derived bottleneck premise is supported. Missing or invalid acquisition, audit, audit-artifact validation, split, or baseline evidence is an operational finding, not evidence that H4 explains hidden-test performance.",
            "Hypothesis: a manifest-pinned labeled 64-identity development cohort can pass identity, grouping, exact-match, and R2 exclusion checks. Controls: mass-only and spectral-entropy retrieval plus the documented analogue fallback. Endpoint: full/mass/shortlist coverage, molecule-level MRR@25, and failure-stage counts. Stop before broadening until integrity checks pass and runtime is recorded.",
            "A complete validated smoke table with clear coverage/ranking or multiview evidence would replace this pipeline-first premise.", states)
    if multiview:
        return (
            f"Simple multiview fusion met the recorded confirmation screen ({multiview['comparison']} minus {multiview['baseline']}: ΔMRR@25 {_show(multiview['delta'])}, 95% interval {_show(multiview['low'])} to {_show(multiview['high'])}, N={_show(multiview['n'], count=True)}). Preserve simple fusion as the control; a learned aggregator is the next narrowly justified intervention.",
            "[Locally measured] The saved paired confirmation result clears the preregistered multiview screen. [Inference] This supports testing learned view weighting, not a hidden-score or set-model claim.",
            "Hypothesis: a small learned view-quality/aggregation model improves ranking beyond quality-single, mean, and max fusion on the same frozen eligible confirmation cohort. Control: fixed candidate universe and winning simple fusion. Endpoint: paired MRR@25 with 2,000 molecule-level bootstrap resamples. Stop if the paired interval does not clear zero or eligibility falls below the configured denominator.",
            "No paired gain over the fixed simple-fusion control, or a gain confined to an unfrozen/development subset, rejects the learned-aggregation premise.", states)
    if ranker:
        return (
            f"The R2 ranking screen is present in `{ranker['method']}` (shortlist coverage {_show(ranker['shortlist'])}, conditional Hit@1 {_show(ranker['conditional_hit1'])}), but this is not a full H1 conclusion because hard-candidate attribution is not established in the aggregate evidence.",
            "[Locally measured] Answers survive the R2 shortlist while conditional top-rank accuracy is below the screening threshold. [Inference] A fixed-pool hard-negative ranker comparison is worth testing only after failure-stage accounting confirms alternatives.",
            "Hypothesis: spectrum-conditioned hard-negative ranking improves MRR@25 on a fixed R2 candidate pool. Use disjoint identity development fitting and frozen confirmation identities; control the exact same candidates and keep coverage fixed. Endpoint: paired MRR@25 plus below-25 versus candidate-absent failure counts. Stop if coverage changes or the paired interval does not favor the ranker.",
            "If hard-candidate attribution is rare or the fixed-pool ranker cannot improve paired MRR, candidate coverage or data quality becomes the likely target.", states)
    return (
        "Baseline aggregate rows exist, but the recorded tables do not satisfy a complete preregistered screen for ranking, multiview, or generation. The most defensible premise remains inconclusive; extend the fixed evidence matrix rather than choose a new model family.",
        "[Locally measured] The report has baseline values, but comparison/denominator fields needed for a protocol decision are missing or below their screen. [Inference] Complete candidate-pruning and paired-comparison accounting before an architecture claim.",
        "Hypothesis: baseline failures can be reproducibly assigned to full-pool absence, mass-filter loss, shortlist loss, or rank-below-25. Use the next frozen protocol cohort with B0/B1 in R1 and R2. Endpoint: stage-level coverage, conditional MRR, paired deltas, and denominators. Stop modeling selection until one preregistered gate is fully evaluable.",
        "A valid candidate-expansion, hard-ranker, or confirmation multiview comparison clearing its stated gate supersedes this inconclusive premise.", states)


def _source_statement(root: Path) -> str:
    try:
        text = (root / "docs" / "SOURCE_LOG.md").read_text(encoding="utf-8")
    except (OSError, UnicodeDecodeError):
        text = ""
    if "Score is molecule-level MRR@25" in text:
        return "`docs/SOURCE_LOG.md` records an **official specification** retrieved on the run date: molecule-level MRR@25 using tautomer canonicalization and connectivity InChIKey14 matching. No executable official scorer is recorded as downloaded. The audit-artifact validation gate is separate and does not establish official scorer fidelity."
    return "No current official scoring statement was found in `docs/SOURCE_LOG.md`; official-scoring fidelity is **untested by this report stage**. The audit-artifact validation gate is separate and does not establish scorer fidelity."


def _manifest_count(value: Any) -> str:
    if isinstance(value, int) and not isinstance(value, bool) and value >= 0:
        return f"{value:,}"
    return NOT_REPORTED


def _audit_validation_gate(
    root: Path, manifest: Any | None, findings: Findings
) -> AuditValidationGate:
    path = root / MANIFEST_PATHS["audit_validation"]
    if manifest is None:
        status = "invalid" if path.is_file() else NOT_RUN
        if status == "invalid":
            findings.add(f"`{_artifact_path(path)}` is present but could not be read as a validation manifest.")
        return AuditValidationGate(
            status=status,
            passed=False,
            summary=(
                f"**Audit-artifact validation gate: {status}.** Audit-derived evidence is not eligible for an interpretive claim until a readable manifest records `validation_status: passed`. This is an artifact-integrity gate, not official scorer fidelity."
            ),
        )
    if not isinstance(manifest, dict):
        findings.add(f"`{_artifact_path(path)}` is not a JSON object and cannot satisfy the audit-artifact validation gate.")
        return AuditValidationGate(
            status="invalid",
            passed=False,
            summary="**Audit-artifact validation gate: invalid.** The saved record is not a JSON object. This gate is distinct from official scorer fidelity.",
        )
    raw_status = manifest.get("validation_status")
    status = str(raw_status).strip() if raw_status is not None else NOT_REPORTED
    passed = _key(status) == "passed"
    if not passed and status == NOT_REPORTED:
        findings.add(f"`{_artifact_path(path)}` has no `validation_status`; it cannot satisfy the audit-artifact validation gate.")
    audit_key = _cell(manifest.get("audit_key") or NOT_REPORTED)
    validation_key = _cell(manifest.get("validation_key") or NOT_REPORTED)
    alignment = manifest.get("identity_alignment_compatibility")
    alignment_text = NOT_REPORTED
    if isinstance(alignment, dict):
        alignment_status = _cell(alignment.get("status") or NOT_REPORTED)
        matches = _manifest_count(alignment.get("official_identity_matches"))
        mismatches = _manifest_count(alignment.get("official_identity_mismatches"))
        alignment_text = f"{alignment_status} ({matches} auxiliary-field matches; {mismatches} auxiliary-field mismatches)"
    metadata = manifest.get("row_metadata_integrity")
    usable = _manifest_count(metadata.get("usable_labeled_rows")) if isinstance(metadata, dict) else NOT_REPORTED
    detail = (
        f"Recorded audit key `{audit_key}`, validation key `{validation_key}`, usable labeled rows {usable}, and auxiliary release-identity alignment `{alignment_text}`. "
        "The auxiliary field is audit-only and does not replace the documented scorer identity. "
        "This gate verifies locally saved audit-artifact/release consistency; it does **not** compare with an executable official scorer, validate submission behavior, or establish official scorer fidelity."
    )
    if passed:
        return AuditValidationGate(
            status=status,
            passed=True,
            summary=f"**Audit-artifact validation gate: passed.** {detail}",
        )
    return AuditValidationGate(
        status=status,
        passed=False,
        summary=f"**Audit-artifact validation gate: {_cell(status)}.** Audit-derived evidence is not eligible for an interpretive claim until `validation_status: passed` is recorded. {detail}",
    )


def _manifests(root: Path, values: Mapping[str, Any | None]) -> str:
    rows = []
    for name, relative in MANIFEST_PATHS.items():
        if values[name] is None:
            rows.append((name, relative, NOT_RUN))
        else:
            try:
                digest = sha256_file(root / relative)[:12]
            except OSError:
                digest = "unreadable"
            rows.append((name, relative, f"{'JSON object' if isinstance(values[name], dict) else type(values[name]).__name__}; SHA-256 `{digest}…`"))
    return _md(("Manifest", "Path", "Locally observed status"), rows)


def _model_hits(table: Table, findings: Findings) -> tuple[str, str]:
    if not table.present or not table.rows:
        return NOT_RUN, "- No model execution/support record: **not run**."
    hits: list[str] = []
    statuses: list[str] = []
    for row_number, row in enumerate(table.rows, start=2):
        model = _text(row, "model", "method", "name")
        statuses.append(f"- {model}: {_text(row, 'compatibility_status', 'status', 'local_status')}")
        _, raw = _field(row, "incremental_exact_hits", "exact_hits_added", "n_incremental_exact_hits")
        if raw:
            metric = _metric(row, "incremental_exact_hits", "exact_hits_added", "n_incremental_exact_hits", context=f"`{_artifact_path(table.path)}` row {row_number}", findings=findings, count=True)
            hits.append(f"{model}: {_show(metric, count=True)}")
    return "; ".join(hits) if hits else NOT_RUN, "\n".join(statuses)


def _commands(root: Path, statuses: Mapping[str, str]) -> str:
    entries = []
    for stage in ("acquire", "audit", "audit_validate", "split", "baseline", "multiview", "compatibility", "report"):
        cohort = " --cohort smoke --regime R1" if stage == "baseline" else " --cohort development --regime R2" if stage == "multiview" else ""
        resume = " --resume" if "completed (verified" in statuses.get(stage, "") else ""
        entries.append(f"# {stage}: {statuses.get(stage, NOT_RUN)}\npython -m casmi_exp001.run --stage {stage} --config configs/exp001.yaml{cohort}{resume}")
    return f"Run from the repository root using the recorded environment. These are resume/reproduction commands, not a claim every stage executed:\n\n```bash\n" + "\n\n".join(entries) + "\n```"


def write_reports(*, root: Path, config: dict[str, Any], config_path: Path, run: Any, cohort: str, regime: str) -> dict[str, Any]:
    '''Write the decision memo and full report from saved local artifacts.'''
    del config_path, cohort, regime
    findings = Findings()
    tables = {name: _read_table(name, root / relative, findings) for name, relative in TABLE_PATHS.items()}
    manifests = {name: _read_json(root / relative, findings) for name, relative in MANIFEST_PATHS.items()}
    ledger = _read_ledger(root, findings)
    baselines = _baselines(tables["baselines"], findings)
    pairs = _pairs(tables["paired_comparisons"], findings)
    multiview_rows = _multiview_rows(tables["multiview"], findings)
    failure_summary = _candidate_failure_summary(tables["candidate_failures"], findings)
    audit_gate = _audit_validation_gate(root, manifests["audit_validation"], findings)
    statuses = _stages(root, tables, manifests, ledger, findings)
    verdict, premise, next_experiment, falsifier, hypotheses = _decision(
        baselines, pairs, statuses, config, audit_gate
    )
    primary = _primary(baselines)
    generator_hits, model_status = _model_hits(tables["model_support"], findings)
    resources, blockers = _resources(ledger)
    now = utc_now()
    revision = git_head(root) or "unavailable"
    run_id = getattr(run, "run_id", None) or "report-run-id-unavailable"
    stages = _md(("Stage", "Locally observed status"), statuses.items())
    h_table = _md(("Hypothesis", "Evidence status"), hypotheses)
    if primary is None:
        coverage = mrr = conditional = NOT_RUN
        baseline_source = "No eligible baseline aggregate row."
    else:
        coverage = f"{_show(primary['full'])} / {_show(primary['shortlist'])}"
        mrr = _show(primary["mrr"])
        conditional = _show(primary["conditional_hit1"])
        baseline_source = f"`tables/baselines.csv` row {primary['row']} ({primary['method']}, {primary['cohort']}, {primary['regime']})."
    multiview = next((pair for pair in pairs if _is_multiview(pair)), None)
    multi_value = f"Δ {_show(multiview['delta'])}; 95% interval {_show(multiview['low'])} to {_show(multiview['high'])}; N={_show(multiview['n'], count=True)}" if multiview else NOT_RUN
    multi_source = f"`tables/paired_comparisons.csv` row {multiview['row']}." if multiview else "No multiview paired aggregate row."
    numbers = _md(("Quantity", "Value", "Source / limitation"), (
        ("Candidate coverage (full / shortlist)", coverage, baseline_source),
        ("R2 MRR@25", mrr, baseline_source if primary and primary["regime"].upper() == "R2" else "No R2 baseline row selected."),
        ("Conditional Hit@1 after shortlist survival", conditional, baseline_source),
        ("Paired multiview Δ MRR@25", multi_value, multi_source),
        ("Generator incremental exact hits", generator_hits, "`tables/model_support.csv` when an executed result is recorded."),
    ))
    validation = "\n".join(f"- {item}" for item in findings.items) if findings.items else "- All rendered numeric values were read directly from aggregate CSV fields; no validation inconsistency was detected."
    baseline_matrix = _md(("Method", "Cohort", "Regime", "Pool", "N molecules", "Full / mass / shortlist coverage", "MRR@25", "Hit@1 / Hit@25", "Seconds/molecule", "Failures", "Status"), ((row["method"], row["cohort"], row["regime"], row["pool"], _show(row["n"], count=True), f"{_show(row['full'])} / {_show(row['mass'])} / {_show(row['shortlist'])}", _show(row["mrr"]), f"{_show(row['hit1'])} / {_show(row['hit25'])}", _show(row["seconds"]), _show(row["failures"], count=True), row["status"]) for row in baselines)) if baselines else "No baseline aggregate rows were found: **not run**."
    pair_matrix = _md(("Baseline", "Comparison", "Cohort", "Regime", "N", "Δ MRR@25", "95% interval", "Improved / worsened"), ((row["baseline"], row["comparison"], row["cohort"], row["regime"], _show(row["n"], count=True), _show(row["delta"]), f"{_show(row['low'])} to {_show(row['high'])}", f"{_show(row['improved'], count=True)} / {_show(row['worsened'], count=True)}") for row in pairs)) if pairs else "No paired aggregate rows were found: **not run**."
    multiview_pair_matrix = _md(("Baseline", "Comparison", "Pair label", "Cohort", "Regime", "N common eligible", "Δ MRR@25", "95% interval"), ((row["baseline"], row["comparison"], row["pair_label"], row["cohort"], row["regime"], _show(row["n"], count=True), _show(row["delta"]), f"{_show(row['low'])} to {_show(row['high'])}") for row in pairs if _is_multiview(row))) if any(_is_multiview(row) for row in pairs) else "No eligible paired multiview aggregate rows were found: **not run**."
    multiview_aggregate_matrix = _md(("Method", "Cohort", "Regime", "Cap", "View budget", "N", "Common eligible", "V0 fallbacks", "MRR@25", "Hit@1", "Fixed universe", "Calibration status", "Notes"), ((row["method"], row["cohort"], row["regime"], row["cap"], row["view_budget"], _show(row["n"], count=True), _show(row["eligible"], count=True), _show(row["fallback"], count=True), _show(row["mrr"]), _show(row["hit1"]), row["fixed_universe"], row["calibration"], _short(row["notes"], 120)) for row in multiview_rows)) if multiview_rows else "`tables/multiview.csv`: **not run**."
    failure_matrix = _md(("Run", "Cohort", "Regime", "Cap", "Method", "Failure stage", "N / denominator"), ((_short(row["run_id"], 40), row["cohort"], row["regime"], row["cap"], row["method"], row["stage"], f"{row['n']} / {row['denominator']}") for row in failure_summary)) if failure_summary else ("`tables/candidate_failure_accounting.csv`: **not run**." if not tables["candidate_failures"].present else "`tables/candidate_failure_accounting.csv` is present but has no renderable failure-stage rows.")
    coverage_matrix = _md(("Method", "Cohort", "Regime", "Full coverage", "Mass coverage", "Shortlist coverage", "Conditional MRR@25", "MRR@25"), ((row["method"], row["cohort"], row["regime"], _show(row["full"]), _show(row["mass"]), _show(row["shortlist"]), _show(row["conditional_mrr"]), _show(row["mrr"])) for row in baselines)) if baselines else "No candidate-coverage aggregate rows: **not run**."
    decision = f'''# CASMI Experiment 001 — Decision Memo

Generated UTC: {now}
Renderer: `{REPORT_VERSION}`
Report run ID: `{run_id}`
Repository revision at render: `{revision}`

This memo renders saved local evidence. It does not create scientific measurements, infer missing values, or treat a context-document claim as a local result.

## Verdict

{verdict}

Confidence and scope: limited to manifest/table evidence available at render time. A missing value is shown as **not run** or **not reported**, never as zero.

## Actual evidence

{stages}

Data version, query identities, reference-index size, candidate sources, official-scorer fidelity, and baseline fidelity are asserted only where their producing artifact exists.

## Audit-artifact validation gate

{audit_gate.summary}

## Five protocol decision numbers

{numbers}

## Supported initial premise

Evidence category: **locally measured evidence plus explicitly marked inference**.

{premise}

{h_table}

## What does not follow

- No claim about hidden-test composition, leaderboard outcome, or scientific novelty follows from these local aggregates.
- No diffusion-versus-flow conclusion follows: compatibility metadata is not model inference.
- An author-reported notebook or context claim remains author-reported until reproduced locally.
- A missing stage is not a measured zero, and an integrity fixture is not a labeled-validation result.

## Next experiment

{next_experiment}

## If this premise is wrong

{falsifier}

## Execution handoff

- Code revision: `{revision}`.
- Data manifest: `manifests/data_manifest.json` ({"present" if manifests["data"] is not None else NOT_RUN}).
- Split manifest: `manifests/splits_manifest.json` ({"present" if manifests["splits"] is not None else NOT_RUN}).
- Resource record: {resources}
- Blockers from terminal ledger events: {"; ".join(blockers) if blockers else NOT_REPORTED}.

{_commands(root, {**statuses, "report": "running at render time"})}

Detailed evidence and numeric validation: [EXP001_FULL_REPORT.md](EXP001_FULL_REPORT.md).
'''
    full = f'''# CASMI Experiment 001 — Full Report

Generated UTC: {now}
Renderer: `{REPORT_VERSION}`
Report run ID: `{run_id}`
Repository revision at render: `{revision}`

## Evidence categories and reporting rule

- **Locally measured:** a saved aggregate table, manifest, checkpoint, or terminal ledger event.
- **Official specification / host-staff clarification:** a source statement already recorded in `docs/SOURCE_LOG.md`; this renderer does not re-fetch it.
- **Author-reported:** literature/notebook/model statements labeled as such in saved support artifacts.
- **Inferred:** a constrained interpretation of locally measured evidence, marked as inference.
- **Untested:** no local execution or verification artifact exists.

Measured zero is preserved as `0.0000`. An absent experiment is **not run**; a missing field in a present artifact is **not reported**.

## Scope and provenance

### Locally measured manifest inventory

{_manifests(root, manifests)}

### Stage and checkpoint state

{stages}

### Official scoring record, not locally recomputed by this report stage

{_source_statement(root)}

### Audit-artifact validation gate

{audit_gate.summary}

### Resource and run ledger

{resources}

Terminal-run blockers: {"; ".join(blockers) if blockers else NOT_REPORTED}.

## Data and chemistry audit

### Locally measured data inventory

{_preview(tables["data_inventory"], (("Source", ("source", "dataset", "file", "name")), ("Rows", ("rows", "n_rows")), ("Valid labels", ("valid_labels", "n_valid_labels")), ("Unique identities", ("unique_identities", "n_unique_identities", "identities")), ("Views", ("views", "n_views", "spectra"))))}

### Locally measured source overlap

{_preview(tables["overlap"], (("Source A", ("source_a", "left_source", "source1")), ("Source B", ("source_b", "right_source", "source2")), ("Intersection identities", ("intersection_identities", "intersection", "n_intersection")), ("Denominator A", ("denominator_a", "n_a", "left_n")), ("Denominator B", ("denominator_b", "n_b", "right_n"))))}

### Locally measured ion and peak checks

{_preview(tables["ion_audit"], (("Source", ("source", "dataset")), ("Adduct", ("adduct", "ion")), ("N", ("n", "rows", "n_rows")), ("Residual summary", ("residual_statistics", "residual", "median_residual_ppm")), ("Tolerance coverage", ("tolerance_coverage", "coverage"))))}

{_preview(tables["peak_audit"], (("Source", ("source", "dataset")), ("Rows", ("rows", "n", "n_rows")), ("Valid peaks", ("valid_peaks", "peak_validity", "valid")), ("Missing / invalid", ("missing", "invalid", "failures")), ("Notes", ("notes", "status", "reason"))))}

No schema, correction-status, row-count, or chemistry conclusion is inferred from a missing artifact.

## Evaluation contract

The planned unit is molecule identity and the planned endpoint is MRR@25, but only a recorded table/checkpoint establishes execution fidelity for a cohort. A passed audit-artifact validation gate is required before interpreting audit-derived candidates or splits; it verifies local artifact/release consistency, not official scorer fidelity.

### Locally measured frozen cohort counts

{_preview(tables["split_counts"], (("Cohort", ("cohort", "split")), ("Regime", ("regime",)), ("Identities", ("n_identities", "identities", "n")), ("Views", ("n_views", "views", "spectra")), ("Disjointness", ("disjointness", "status", "overlap_check"))))}

### Locally measured R1/R2/R3 exclusion audit

{_preview(tables["exclusion_audit"], (("Cohort", ("cohort", "split")), ("Regime", ("regime",)), ("Asset / pool", ("asset", "pool", "candidate_pool")), ("Query identities", ("n_query_identities", "n_identities", "n")), ("Overlaps", ("overlaps", "n_overlaps", "identity_overlap")), ("Status", ("status", "passed", "result"))))}

The report does not assert R2/R3 exclusion passed without a saved audit/checkpoint. Integrity tests are not scored validation performance.

## Baseline matrix

All values below are rendered directly from `tables/baselines.csv`; none is copied from a narrative or derived from a target threshold.

{baseline_matrix}

### Paired intervals and supported-subset comparisons

{pair_matrix}

## Candidate expansion and error attribution

### Coverage and pruning accounting

{coverage_matrix}

### Failure-stage evidence

This is a direct aggregation of saved per-query `*_failure_stage` fields in `tables/candidate_failure_accounting.csv`, separated by producing run, cohort, regime, cap, and method. Repeated runs are not silently pooled.

{failure_matrix}

Absent aggregate failure attribution means **not run**, not zero failures.

## Multiview evidence

### Per-method aggregate results

{multiview_aggregate_matrix}

### Paired V0 comparisons

{multiview_pair_matrix}

`O1` is an answer-aware oracle diagnostic, not a deployable method. Eligibility denominators, fixed candidate universe, calibration choice, and oracle headroom are rendered only from saved `tables/multiview.csv` and `tables/paired_comparisons.csv` fields; they are not inferred from an empty paired table.

## Generative compatibility and results

### Locally observed support matrix

{_preview(tables["model_support"], (("Model", ("model", "method", "name")), ("Compatibility status", ("compatibility_status", "status")), ("Local checkpoint", ("local_checkpoint_status", "checkpoint_status")), ("Raw spectrum path", ("clean_raw_spectrum_path", "raw_spectrum_path")), ("Deployable formula path", ("deployable_formula_path", "formula_path")), ("Allocated GPU", ("allocated_gpu",)), ("Blockers", ("blockers", "reason"))))}

### Evidence status

{model_status}

Author-reported interface/checkpoint claims remain author-reported. Compatibility-only is not pretrained inference; missing incremental hits are **not run**, not zero.

## Conclusions and limitations

{verdict}

### Hypothesis assessment

{h_table}

### Supported initial premise

{premise}

### Next experiment

{next_experiment}

### What would change the conclusion

{falsifier}

The main uncertainty is the first missing or unvalidated item in the stage table. No hidden-set extrapolation or diffusion-versus-flow claim is licensed by the available evidence.

## Reproduction and resources

- Repository revision at render: `{revision}`.
- Reporting code: `casmi_exp001/report.py` (`{REPORT_VERSION}`).
- Aggregate paths: {", ".join(f"`{_artifact_path(path)}`" for path in TABLE_PATHS.values())}.
- Manifest paths: {", ".join(f"`{_artifact_path(path)}`" for path in MANIFEST_PATHS.values())}, plus `manifests/experiment_ledger.jsonl`.
- Total resource record: {resources}

{_commands(root, {**statuses, "report": "running at render time"})}

## Report validation audit

{validation}

Validation scope: baseline and paired fields used in this report were parsed as finite values and checked against basic metric invariants where definitions share a denominator. The report renders aggregate values directly; it does not recreate scores from row-level predictions.
'''
    report_dir = root / "reports"
    decision_path = report_dir / "EXP001_DECISION.md"
    full_path = report_dir / "EXP001_FULL_REPORT.md"
    atomic_text(decision_path, decision)
    atomic_text(full_path, full)
    return {
        "artifacts": [str(decision_path), str(full_path)],
        "summary": {
            "renderer": REPORT_VERSION,
            "baseline_rows": len(baselines),
            "paired_rows": len(pairs),
            "multiview_rows": len(multiview_rows),
            "candidate_failure_summary_rows": len(failure_summary),
            "audit_validation_status": audit_gate.status,
            "validation_findings": len(findings.items),
            "verdict": verdict,
        },
    }
