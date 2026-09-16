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


REPORT_VERSION = "exp001-report-v4"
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
    "multiview_selection": "manifests/multiview_selection.json",
    "result_supersessions": "manifests/result_supersessions.json",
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
        # Wide append-only aggregate tables commonly retain an empty legacy
        # column beside a populated method-specific one (for example,
        # `n_molecules` and `n_common_eligible`). Prefer the first populated
        # declared alias rather than mistaking the row for unreported.
        for alias in aliases:
            candidate_column, candidate_raw = _field(row, alias)
            if candidate_column is not None and candidate_raw is not None and candidate_raw.strip():
                column, raw = candidate_column, candidate_raw
                break
        else:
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


def _truthy(value: Any) -> bool:
    return str(value).strip().lower() in {"1", "true", "yes", "y"}


def _supersession_key(
    kind: str, run_id: str, identifier: str, cohort: str, regime: str, cap: str
) -> tuple[str, str, str, str, str, str]:
    return (
        kind,
        run_id.strip(),
        identifier.strip(),
        cohort.strip().lower(),
        regime.strip().upper(),
        cap.strip(),
    )


def _supersession_index(value: Any | None, findings: Findings) -> dict[tuple[str, str, str, str, str, str], dict[str, str]]:
    """Read an append-only registry; absent provenance is not silently treated as a replacement."""

    if value is None:
        return {}
    if not isinstance(value, dict):
        findings.add("`manifests/result_supersessions.json` is not a JSON object and was ignored.")
        return {}
    entries = value.get("entries")
    if not isinstance(entries, list):
        findings.add("`manifests/result_supersessions.json` has no list-valued `entries` field and was ignored.")
        return {}
    result: dict[tuple[str, str, str, str, str, str], dict[str, str]] = {}
    for number, entry in enumerate(entries, start=1):
        if not isinstance(entry, dict):
            findings.add(f"`manifests/result_supersessions.json` entry {number} is not an object and was ignored.")
            continue
        fields = {
            name: _cell(entry.get(name))
            for name in ("kind", "producing_run_id", "identifier", "cohort", "regime", "candidate_cap", "reason", "replacement_run_id")
        }
        if any(not fields[name] for name in ("kind", "producing_run_id", "identifier", "cohort", "regime", "candidate_cap", "reason")):
            findings.add(f"`manifests/result_supersessions.json` entry {number} lacks a required supersession field and was ignored.")
            continue
        key = _supersession_key(
            fields["kind"],
            fields["producing_run_id"],
            fields["identifier"],
            fields["cohort"],
            fields["regime"],
            fields["candidate_cap"],
        )
        if key in result:
            findings.add(f"`manifests/result_supersessions.json` has duplicate key at entry {number}; first entry remains authoritative.")
            continue
        result[key] = {
            "reason": fields["reason"],
            "replacement_run_id": fields["replacement_run_id"],
        }
    return result


def _supersession(
    index: Mapping[tuple[str, str, str, str, str, str], Mapping[str, str]],
    *,
    kind: str,
    run_id: str,
    identifier: str,
    cohort: str,
    regime: str,
    cap: str,
) -> Mapping[str, str] | None:
    return index.get(_supersession_key(kind, run_id, identifier, cohort, regime, cap))


def _baselines(
    table: Table,
    findings: Findings,
    supersessions: Mapping[tuple[str, str, str, str, str, str], Mapping[str, str]] | None = None,
) -> list[dict[str, Any]]:
    if not table.present:
        return []
    records: list[dict[str, Any]] = []
    registry = supersessions or {}
    for row_number, row in enumerate(table.rows, start=2):
        context = f"`{_artifact_path(table.path)}` row {row_number}"
        execution_status = _NON_MEASURED.get(
            _key(_text(row, "status", "run_status", "execution_status", default="measured")),
            _text(row, "status", "run_status", "execution_status", default="measured"),
        )
        run_id = _text(row, "producing_run_id", "run_id")
        cohort = _text(row, "cohort", "cohort_name")
        regime = _text(row, "regime", "evaluation_regime")
        cap = _text(row, "candidate_cap", "cap")
        baseline_id = _text(row, "baseline_id", "method_id", "method", "baseline", "name")
        supersession = _supersession(
            registry,
            kind="baseline",
            run_id=run_id,
            identifier=baseline_id,
            cohort=cohort,
            regime=regime,
            cap=cap,
        )
        record = {
            "row": row_number,
            "run_id": run_id,
            "cap": cap,
            "baseline_id": baseline_id,
            "method": _text(row, "method", "baseline", "name"),
            "cohort": cohort,
            "regime": regime,
            "pool": _text(row, "pool", "candidate_pool", "candidate_source"),
            "status": "superseded" if supersession is not None else execution_status,
            "execution_status": execution_status,
            "superseded": supersession is not None,
            "supersession_reason": supersession.get("reason") if supersession is not None else None,
            "replacement_run_id": supersession.get("replacement_run_id") if supersession is not None else None,
            "n": _metric(row, "n", "n_molecules", "n_identities", "n_identities_scored", "n_queries", context=context, findings=findings, count=True),
            "full": _metric(row, "full_pool_coverage", "full_coverage", "coverage_full_pool", "coverage_full", context=context, findings=findings, bounds=(0, 1)),
            "mass": _metric(row, "mass_eligible_coverage", "mass_filter_coverage", "mass_coverage", "post_mass_coverage", "coverage_post_mass", context=context, findings=findings, bounds=(0, 1)),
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


def _pairs(
    table: Table,
    findings: Findings,
    supersessions: Mapping[tuple[str, str, str, str, str, str], Mapping[str, str]] | None = None,
) -> list[dict[str, Any]]:
    if not table.present:
        return []
    records: list[dict[str, Any]] = []
    registry = supersessions or {}
    for row_number, row in enumerate(table.rows, start=2):
        context = f"`{_artifact_path(table.path)}` row {row_number}"
        baseline, comparison, pair_label = _pair_names(row)
        run_id = _text(row, "producing_run_id", "run_id")
        cohort = _text(row, "cohort", "cohort_name")
        regime = _text(row, "regime", "evaluation_regime")
        cap = _text(row, "candidate_cap", "cap")
        supersession = _supersession(
            registry,
            kind="pair",
            run_id=run_id,
            identifier=pair_label,
            cohort=cohort,
            regime=regime,
            cap=cap,
        )
        record = {
            "row": row_number,
            "run_id": run_id,
            "cap": cap,
            "view_budget": _text(row, "view_budget", "views", "budget"),
            "baseline": baseline,
            "comparison": comparison,
            "pair_label": pair_label,
            "cohort": cohort,
            "regime": regime,
            "n": _metric(row, "n", "n_molecules", "n_identities", "n_pairs", "n_common_eligible", context=context, findings=findings, count=True),
            "delta": _metric(row, "delta_mrr_at_25", "delta_mrr", "mrr_delta", "delta", context=context, findings=findings, bounds=(-1, 1)),
            "low": _metric(row, "ci_low", "ci95_low", "confidence_interval_low", "lower", context=context, findings=findings, bounds=(-1, 1)),
            "high": _metric(row, "ci_high", "ci95_high", "confidence_interval_high", "upper", context=context, findings=findings, bounds=(-1, 1)),
            "improved": _metric(row, "n_improved", "improved", "corrected", "n_corrected", context=context, findings=findings, count=True),
            "worsened": _metric(row, "n_worsened", "worsened", "incorrect", "n_incorrect", context=context, findings=findings, count=True),
            "status": "superseded" if supersession is not None else _text(row, "status", "run_status", "execution_status", default="measured"),
            "superseded": supersession is not None,
            "supersession_reason": supersession.get("reason") if supersession is not None else None,
            "replacement_run_id": supersession.get("replacement_run_id") if supersession is not None else None,
            "fixed_universe": _text(row, "candidate_universe_fixed", "fixed_candidate_universe"),
            "calibration": _text(row, "calibration_evaluation_status", "score_calibration"),
            "view_filter_version": _text(row, "view_filter_version"),
            "frozen_selection_manifest": _text(row, "frozen_selection_manifest"),
            "frozen_selection_manifest_sha256": _text(row, "frozen_selection_manifest_sha256"),
            "frozen_selection_comparison": _text(row, "frozen_selection_comparison"),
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
                "run_id": _text(row, "producing_run_id", "run_id"),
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
                "frozen_selection_manifest": _text(row, "frozen_selection_manifest"),
                "frozen_selection_manifest_sha256": _text(row, "frozen_selection_manifest_sha256"),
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


def _candidate_failure_summary(
    table: Table, findings: Findings, evaluation_cohorts: Mapping[str, str] | None = None
) -> list[dict[str, Any]]:
    if not table.present:
        return []
    stage_columns = _failure_stage_columns(table)
    if not stage_columns:
        findings.add(f"`{_artifact_path(table.path)}` has no `*_failure_stage` columns; failure attribution was not rendered.")
        return []
    totals: dict[tuple[str, str, str, str, str], int] = {}
    counts: dict[tuple[str, str, str, str, str, str], int] = {}
    parents: dict[tuple[str, str, str, str, str], str] = {}
    for row in table.rows:
        run_id = _text(row, "producing_run_id", "run_id", default=NOT_REPORTED)
        parent_cohort = _text(row, "cohort", "cohort_name")
        cohort = (evaluation_cohorts or {}).get(run_id, parent_cohort)
        regime = _text(row, "regime", "evaluation_regime")
        cap = _text(row, "candidate_cap", "cap")
        for column, method in stage_columns:
            group = (run_id, cohort, regime, cap, method)
            totals[group] = totals.get(group, 0) + 1
            parents[group] = parent_cohort
            stage = row.get(column, "").strip() or NOT_REPORTED
            key = (*group, stage)
            counts[key] = counts.get(key, 0) + 1
    return [
        {
            "run_id": key[0],
            "cohort": key[1],
            "parent_cohort": parents[key[:5]],
            "regime": key[2],
            "cap": key[3],
            "method": key[4],
            "stage": key[5],
            "n": count,
            "denominator": totals[key[:5]],
        }
        for key, count in counts.items()
    ]


def _checkpoint(
    root: Path,
    stage: str,
    findings: Findings,
    *,
    allowed_advanced_prefixes: tuple[str, ...] = (),
) -> str | None:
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
    advanced = [
        item
        for item in changed
        if any(item.startswith(prefix) for prefix in allowed_advanced_prefixes)
    ]
    substantive = [item for item in changed if item not in advanced]
    if substantive:
        findings.add(f"`{_artifact_path(path)}` is completed but recorded artifact hashes changed: " + ", ".join(f"`{item}`" for item in substantive[:5]) + ".")
        return "completed checkpoint; artifacts changed"
    if advanced:
        return "completed (verified checkpoint; expected derived/append-only artifacts advanced)"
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
        allowed_advanced_prefixes = (
            ("tables/",)
            if stage == "audit"
            else ("tables/paired_comparisons.csv",)
            if stage in {"baseline", "multiview"}
            else ()
        )
        checkpoint = _checkpoint(
            root, stage, findings, allowed_advanced_prefixes=allowed_advanced_prefixes
        )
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
    usable = [
        row
        for row in rows
        if not row["superseded"] and row["status"] not in {NOT_RUN, "blocked", "failed"}
    ]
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


def _selected_confirmation_multiview_pair(
    pairs: list[dict[str, Any]],
    selection: Any | None,
    selection_sha256: str | None,
) -> dict[str, Any] | None:
    """Return only the manifest-selected, fully pinned confirmation comparison."""

    if not isinstance(selection, dict) or not selection_sha256:
        return None
    selected = selection.get("selected")
    if not isinstance(selected, dict):
        return None
    if selection.get("status") != "frozen_development_selection_not_confirmation_evidence":
        return None
    required = {
        "baseline": str(selected.get("baseline", "")),
        "comparison": str(selected.get("method", "")),
        "pair_label": str(selected.get("comparison", "")),
        "regime": str(selected.get("regime", "")).upper(),
        "cap": str(selected.get("candidate_cap", "")),
        "view_budget": str(selected.get("view_budget", "")),
        "view_filter_version": str(selection.get("view_filter_version", "")),
    }
    if any(not value or value == NOT_REPORTED for value in required.values()):
        return None
    expected_path = MANIFEST_PATHS["multiview_selection"]
    for pair in pairs:
        if pair.get("superseded") or not _is_multiview(pair):
            continue
        if pair["cohort"].lower() != "confirmation":
            continue
        if _key(pair["status"]) != "pairedbootstrapcomplete":
            continue
        if not _truthy(pair["fixed_universe"]):
            continue
        if pair["calibration"] != "confirmation_frozen_development_calibration":
            continue
        if pair["frozen_selection_manifest"] != expected_path:
            continue
        if pair.get("frozen_selection_manifest_sha256") != selection_sha256:
            continue
        if pair.get("frozen_selection_comparison") != required["pair_label"]:
            continue
        if any(
            str(pair[field]).upper() != value.upper()
            for field, value in required.items()
        ):
            continue
        return pair
    return None


def _frozen_selection_summary(selection: Any | None, selection_sha256: str | None) -> str:
    if selection is None:
        return "`manifests/multiview_selection.json`: **not run**; no confirmation multiview result is eligible for a decision."
    if not isinstance(selection, dict) or not isinstance(selection.get("selected"), dict):
        return "`manifests/multiview_selection.json` is invalid; no confirmation multiview result is eligible for a decision."
    selected = selection["selected"]
    return (
        "[Locally measured] Development-only selection froze "
        f"`{_cell(selected.get('comparison') or NOT_REPORTED)}` at "
        f"{_cell(selected.get('regime') or NOT_REPORTED)}/cap "
        f"{_cell(selected.get('candidate_cap') or NOT_REPORTED)}/"
        f"{_cell(selected.get('view_budget') or NOT_REPORTED)} views; "
        f"selection status `{_cell(selection.get('status') or NOT_REPORTED)}`; "
        f"manifest SHA-256 `{(selection_sha256 or NOT_REPORTED)[:12]}…`. "
        "Only a paired confirmation row that repeats this exact manifest, selected pair, regime, cap, view budget, compatibility-filter version, fixed candidate universe, and frozen-development calibration can inform H2."
    )


def _execution_inventory(
    baselines: list[dict[str, Any]], multiview_rows: list[dict[str, Any]]
) -> str:
    """Show observed cohort-specific runs so a generic checkpoint cannot imply confirmation."""

    rows: list[tuple[str, str, str]] = []
    for stage, values in (("baseline", baselines), ("multiview", multiview_rows)):
        observed: dict[str, list[str]] = {}
        for value in values:
            cohort = str(value.get("cohort", NOT_REPORTED)).lower()
            descriptor = "/".join(
                part
                for part in (
                    str(value.get("run_id", NOT_REPORTED)),
                    str(value.get("regime", NOT_REPORTED)),
                    str(value.get("cap", NOT_REPORTED)),
                )
                if part
            )
            observed.setdefault(cohort, []).append(descriptor)
        for cohort in ("smoke", "development", "confirmation"):
            descriptors = sorted(set(observed.pop(cohort, [])))
            rows.append((stage, cohort, "; ".join(descriptors) if descriptors else NOT_RUN))
        for cohort, descriptors in sorted(observed.items()):
            rows.append((stage, cohort, "; ".join(sorted(set(descriptors)))))
    return _md(("Stage", "Evaluation cohort", "Observed producing run / regime / cap"), rows)


def _coverage_control(rows: list[dict[str, Any]]) -> dict[str, Any] | None:
    """Prefer the source-blind B0 control when interpreting candidate survival."""

    usable = [row for row in rows if not row["superseded"]]
    for cohort in ("confirmation", "development", "smoke"):
        for row in usable:
            if (
                row["cohort"].lower() == cohort
                and row["regime"].upper() == "R2"
                and row["baseline_id"].upper() == "B0"
            ):
                return row
    return None


def _decision(
    rows: list[dict[str, Any]],
    pairs: list[dict[str, Any]],
    statuses: Mapping[str, str],
    config: Mapping[str, Any],
    audit_gate: AuditValidationGate,
    selection: Any | None,
    selection_sha256: str | None,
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
    selected_pair = _selected_confirmation_multiview_pair(pairs, selection, selection_sha256)
    multiview = (
        selected_pair
        if selected_pair is not None
        and selected_pair["n"].measured
        and selected_pair["n"].value >= min_n
        and selected_pair["delta"].measured
        and selected_pair["delta"].value >= min_delta
        and selected_pair["low"].measured
        and selected_pair["low"].value > 0
        else None
    )
    coverage = float(_config(config, "decision_screening", "candidate_survival_fraction_for_ranker", default=0.70))
    hit1 = float(_config(config, "decision_screening", "conditional_hit1_below_for_ranker", default=0.50))
    ranker = next((row for row in rows if not row["superseded"] and row["regime"].upper() == "R2" and row["shortlist"].measured and row["shortlist"].value >= coverage and row["conditional_hit1"].measured and row["conditional_hit1"].value < hit1), None)
    coverage_control = _coverage_control(rows)
    coverage_limited = (
        coverage_control is not None
        and coverage_control["n"].measured
        and coverage_control["n"].value >= min_n
        and coverage_control["shortlist"].measured
        and coverage_control["shortlist"].value < coverage
    )
    states = [
        ("H1 ranking", "screening condition met; hard-candidate attribution still required" if ranker else "inconclusive"),
        ("H2 multiview", "supported by manifest-selected paired confirmation screen" if multiview else "inconclusive"),
        ("H3 coverage", "direct P0 shortlist-survival shortfall; expansion benefit remains untested" if coverage_limited else "inconclusive; no validated expansion/common-answer comparison found"),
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
            f"Simple multiview fusion met the manifest-selected confirmation screen ({multiview['comparison']} minus {multiview['baseline']}: ΔMRR@25 {_show(multiview['delta'])}, 95% interval {_show(multiview['low'])} to {_show(multiview['high'])}, N={_show(multiview['n'], count=True)}). Preserve simple fusion as the control; a learned aggregator is the next narrowly justified intervention.",
            "[Locally measured] The exact manifest-selected paired confirmation result clears the preregistered multiview screen. [Inference] This supports testing learned view weighting, not a hidden-score or set-model claim.",
            "Hypothesis: a small learned view-quality/aggregation model improves ranking beyond quality-single, mean, and max fusion on the same frozen eligible confirmation cohort. Control: fixed candidate universe and winning simple fusion. Endpoint: paired MRR@25 with 2,000 molecule-level bootstrap resamples. Stop if the paired interval does not clear zero or eligibility falls below the configured denominator.",
            "No paired gain over the fixed simple-fusion control, or a gain confined to an unfrozen/development subset, rejects the learned-aggregation premise.", states)
    if ranker:
        return (
            f"The R2 ranking screen is present in `{ranker['method']}` (shortlist coverage {_show(ranker['shortlist'])}, conditional Hit@1 {_show(ranker['conditional_hit1'])}), but this is not a full H1 conclusion because hard-candidate attribution is not established in the aggregate evidence.",
            "[Locally measured] Answers survive the R2 shortlist while conditional top-rank accuracy is below the screening threshold. [Inference] A fixed-pool hard-negative ranker comparison is worth testing only after failure-stage accounting confirms alternatives.",
            "Hypothesis: spectrum-conditioned hard-negative ranking improves MRR@25 on a fixed R2 candidate pool. Use disjoint identity development fitting and frozen confirmation identities; control the exact same candidates and keep coverage fixed. Endpoint: paired MRR@25 plus below-25 versus candidate-absent failure counts. Stop if coverage changes or the paired interval does not favor the ranker.",
            "If hard-candidate attribution is rare or the fixed-pool ranker cannot improve paired MRR, candidate coverage or data quality becomes the likely target.", states)
    if coverage_limited:
        assert coverage_control is not None
        gain = float(_config(config, "decision_screening", "candidate_coverage_gain_absolute", default=0.05))
        return (
            f"Candidate coverage is the most defensible immediate premise: the R2 B0 control retains {_show(coverage_control['shortlist'])} of the frozen `{coverage_control['cohort']}` cohort after the P0 shortlist (N={_show(coverage_control['n'], count=True)}). This is below the configured {_show(Metric('measured', coverage))} survival screen; the saved multiview/ranking evidence does not establish a deployable alternative.",
            f"[Locally measured] P0 shortlist survival is {_show(coverage_control['shortlist'])} for the source-blind R2 B0 control. [Inference] Expanding or repairing the candidate universe is the first intervention most likely to expose headroom. This does not establish that any particular P1 source or generator will improve accuracy.",
            f"Hypothesis: a pinned, permitted P1 structure source increases answer survival by at least {_show(Metric('measured', gain))} on the same frozen R2 confirmation identities without changing the primary scoring/ranking path. Compare P0 versus P0+P1 with source membership, full/mass/shortlist accounting, and a common-answer paired MRR@25 analysis. Stop if the added source is unavailable, changes the frozen identity/scorer contract, or fails to improve shortlist survival by the prespecified absolute margin.",
            "A valid P1/common-answer comparison with negligible coverage gain, or a fixed-pool ranker/fusion gain on a correctly available candidate universe, would reject candidate coverage as the leading next target.", states)
    return (
        "Baseline aggregate rows exist, but the recorded tables do not satisfy a complete preregistered screen for ranking, multiview, or generation. The most defensible premise remains inconclusive; extend the fixed evidence matrix rather than choose a new model family.",
        "[Locally measured] The report has baseline values, but comparison/denominator fields needed for a protocol decision are missing or below their screen. [Inference] Complete candidate-pruning and paired-comparison accounting before an architecture claim.",
        "Hypothesis: baseline failures can be reproducibly assigned to full-pool absence, mass-filter loss, shortlist loss, or rank-below-25. Use the next frozen protocol cohort with B0/B1 in R1 and R2. Endpoint: stage-level coverage, conditional MRR, paired deltas, and denominators. Stop modeling selection until one preregistered gate is fully evaluable.",
        "A valid candidate-expansion, hard-ranker, or manifest-selected confirmation multiview comparison clearing its stated gate supersedes this inconclusive premise.", states)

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


def _recorded_stage_command(
    root: Path,
    ledger: Iterable[Mapping[str, Any]],
    *,
    stage: str,
    cohort: str | None = None,
    regime: str | None = None,
) -> str | None:
    candidates = [
        row
        for row in ledger
        if row.get("event") == "completed"
        and row.get("stage") == stage
        and (cohort is None or row.get("cohort") == cohort)
        and (regime is None or row.get("regime") == regime)
        and isinstance(row.get("run_id"), str)
    ]
    for row in sorted(candidates, key=lambda item: str(item.get("timestamp_utc", "")), reverse=True):
        terminal = root / "runs" / str(row["run_id"]) / "run_terminal.json"
        data = _read_json(terminal, Findings())
        if isinstance(data, dict) and isinstance(data.get("command"), str):
            return data["command"]
    return None


def _commands(root: Path, statuses: Mapping[str, str], ledger: Iterable[Mapping[str, Any]]) -> str:
    """Render actual recorded commands, falling back only when a terminal file is absent."""

    specifications = (
        ("acquire (current full release revalidation)", "acquire", None, None, "--stage acquire --config configs/exp001.yaml --workers 1 --force"),
        ("audit", "audit", None, None, "--stage audit --config configs/exp001.yaml --workers 8"),
        ("audit validation", "audit_validate", None, None, "--stage audit_validate --config configs/exp001.yaml --cohort all --regime not-applicable --workers 8"),
        ("split", "split", None, None, "--stage split --config configs/exp001.yaml --workers 8"),
        ("repaired smoke baseline", "baseline", "smoke", None, "--stage baseline --cohort smoke --config configs/exp001.yaml --workers 8"),
        ("development baseline", "baseline", "development", None, "--stage baseline --cohort development --config configs/exp001.yaml --workers 8"),
        ("confirmation baseline", "baseline", "confirmation", None, "--stage baseline --cohort confirmation --config configs/exp001.yaml --workers 8"),
        ("development multiview", "multiview", "development", "R2", "--stage multiview --cohort development --regime R2 --config configs/exp001.yaml --workers 8"),
        ("confirmation multiview", "multiview", "confirmation", "R2", "--stage multiview --cohort confirmation --regime R2 --config configs/exp001.yaml --workers 8"),
        ("compatibility", "compatibility", None, None, "--stage compatibility --config configs/exp001.yaml --workers 1"),
        ("report", "report", None, None, "--stage report --config configs/exp001.yaml --workers 8"),
    )
    executable = ".venv/bin/python -m casmi_exp001.run"
    entries = []
    for label, stage, cohort, regime, fallback in specifications:
        command = _recorded_stage_command(
            root, ledger, stage=stage, cohort=cohort, regime=regime
        )
        if command is None:
            command = f"{executable} {fallback}"
        entries.append(f"# {label}: {statuses.get(stage, NOT_RUN)}\n{command}")
    return (
        "Run from the repository root. The executable and arguments below are copied from saved terminal records when available; CPU-heavy scored stages were launched with `OMP_NUM_THREADS=8 OPENBLAS_NUM_THREADS=8 MKL_NUM_THREADS=8` in the parent shell. `--resume` is optional only when the recorded code/config/input hashes still match.\n\n```bash\n"
        + "\n\n".join(entries)
        + "\n```"
    )


def write_reports(*, root: Path, config: dict[str, Any], config_path: Path, run: Any, cohort: str, regime: str) -> dict[str, Any]:
    '''Write the decision memo and full report from saved local artifacts.'''
    del config_path, cohort, regime
    findings = Findings()
    tables = {name: _read_table(name, root / relative, findings) for name, relative in TABLE_PATHS.items()}
    manifests = {name: _read_json(root / relative, findings) for name, relative in MANIFEST_PATHS.items()}
    ledger = _read_ledger(root, findings)
    supersessions = _supersession_index(manifests["result_supersessions"], findings)
    baselines = _baselines(tables["baselines"], findings, supersessions)
    pairs = _pairs(tables["paired_comparisons"], findings, supersessions)
    multiview_rows = _multiview_rows(tables["multiview"], findings)
    evaluation_cohorts: dict[str, str] = {}
    for baseline in baselines:
        known = evaluation_cohorts.get(baseline["run_id"])
        if known is None:
            evaluation_cohorts[baseline["run_id"]] = baseline["cohort"]
        elif known != baseline["cohort"]:
            findings.add(f"`tables/baselines.csv` assigns producing run `{baseline['run_id']}` to multiple evaluation cohorts; failure rows retain their saved cohort.")
    failure_summary = _candidate_failure_summary(
        tables["candidate_failures"], findings, evaluation_cohorts
    )
    audit_gate = _audit_validation_gate(root, manifests["audit_validation"], findings)
    statuses = _stages(root, tables, manifests, ledger, findings)
    selection_sha256 = None
    selection_path = root / MANIFEST_PATHS["multiview_selection"]
    if manifests["multiview_selection"] is not None and selection_path.is_file():
        try:
            selection_sha256 = sha256_file(selection_path)
        except OSError:
            findings.add("`manifests/multiview_selection.json` could not be hashed; confirmation multiview evidence is ineligible for a decision.")
    verdict, premise, next_experiment, falsifier, hypotheses = _decision(
        baselines, pairs, statuses, config, audit_gate, manifests["multiview_selection"], selection_sha256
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
    selected_multiview = _selected_confirmation_multiview_pair(
        pairs, manifests["multiview_selection"], selection_sha256
    )
    multi_value = f"Δ {_show(selected_multiview['delta'])}; 95% interval {_show(selected_multiview['low'])} to {_show(selected_multiview['high'])}; N={_show(selected_multiview['n'], count=True)}" if selected_multiview else NOT_RUN
    multi_source = f"`tables/paired_comparisons.csv` row {selected_multiview['row']} (manifest-selected confirmation pair)." if selected_multiview else "No manifest-selected, fully pinned confirmation multiview paired aggregate row."
    numbers = _md(("Quantity", "Value", "Source / limitation"), (
        ("Candidate coverage (full / shortlist)", coverage, baseline_source),
        ("R2 MRR@25", mrr, baseline_source if primary and primary["regime"].upper() == "R2" else "No R2 baseline row selected."),
        ("Conditional Hit@1 after shortlist survival", conditional, baseline_source),
        ("Paired multiview Δ MRR@25", multi_value, multi_source),
        ("Generator incremental exact hits", generator_hits, "`tables/model_support.csv` when an executed result is recorded."),
    ))
    validation = "\n".join(f"- {item}" for item in findings.items) if findings.items else "- All rendered numeric values were read directly from aggregate CSV fields; no validation inconsistency was detected."
    def provenance(row: Mapping[str, Any]) -> str:
        if row.get("superseded"):
            return f"superseded; replacement `{row.get('replacement_run_id') or NOT_REPORTED}`; {_short(row.get('supersession_reason') or NOT_REPORTED, 110)}"
        return str(row.get("status", NOT_REPORTED))

    baseline_matrix = _md(("Method", "Cohort", "Regime", "Pool", "Run", "Cap", "N molecules", "Full / mass / shortlist coverage", "MRR@25", "Hit@1 / Hit@25", "Seconds/molecule", "Failures", "Evidence status"), ((row["method"], row["cohort"], row["regime"], row["pool"], _short(row["run_id"], 40), row["cap"], _show(row["n"], count=True), f"{_show(row['full'])} / {_show(row['mass'])} / {_show(row['shortlist'])}", _show(row["mrr"]), f"{_show(row['hit1'])} / {_show(row['hit25'])}", _show(row["seconds"]), _show(row["failures"], count=True), provenance(row)) for row in baselines)) if baselines else "No baseline aggregate rows were found: **not run**."
    pair_matrix = _md(("Baseline", "Comparison", "Cohort", "Regime", "Run", "Cap", "View budget", "N", "Δ MRR@25", "95% interval", "Improved / worsened", "Evidence status"), ((row["baseline"], row["comparison"], row["cohort"], row["regime"], _short(row["run_id"], 40), row["cap"], row["view_budget"], _show(row["n"], count=True), _show(row["delta"]), f"{_show(row['low'])} to {_show(row['high'])}", f"{_show(row['improved'], count=True)} / {_show(row['worsened'], count=True)}", provenance(row)) for row in pairs)) if pairs else "No paired aggregate rows were found: **not run**."
    multiview_pair_matrix = _md(("Baseline", "Comparison", "Pair label", "Cohort", "Regime", "N common eligible", "Δ MRR@25", "95% interval", "Run", "Cap", "View budget", "Fixed universe", "Calibration status", "Selection manifest", "Evidence status"), ((row["baseline"], row["comparison"], row["pair_label"], row["cohort"], row["regime"], _show(row["n"], count=True), _show(row["delta"]), f"{_show(row['low'])} to {_show(row['high'])}", _short(row["run_id"], 40), row["cap"], row["view_budget"], row["fixed_universe"], row["calibration"], row["frozen_selection_manifest"], provenance(row)) for row in pairs if _is_multiview(row))) if any(_is_multiview(row) for row in pairs) else "No eligible paired multiview aggregate rows were found: **not run**."
    multiview_aggregate_matrix = _md(("Method", "Cohort", "Regime", "Cap", "View budget", "N", "Common eligible", "V0 fallbacks", "MRR@25", "Hit@1", "Fixed universe", "Calibration status", "Run", "Selection manifest", "Notes"), ((row["method"], row["cohort"], row["regime"], row["cap"], row["view_budget"], _show(row["n"], count=True), _show(row["eligible"], count=True), _show(row["fallback"], count=True), _show(row["mrr"]), _show(row["hit1"]), row["fixed_universe"], row["calibration"], _short(row["run_id"], 40), row["frozen_selection_manifest"], _short(row["notes"], 120)) for row in multiview_rows)) if multiview_rows else "`tables/multiview.csv`: **not run**."
    failure_matrix = _md(("Run", "Evaluation / parent cohort", "Regime", "Cap", "Method", "Failure stage", "N / denominator"), ((_short(row["run_id"], 40), row["cohort"] if row["cohort"] == row["parent_cohort"] else f"{row['cohort']} / {row['parent_cohort']}", row["regime"], row["cap"], row["method"], row["stage"], f"{row['n']} / {row['denominator']}") for row in failure_summary)) if failure_summary else ("`tables/candidate_failure_accounting.csv`: **not run**." if not tables["candidate_failures"].present else "`tables/candidate_failure_accounting.csv` is present but has no renderable failure-stage rows.")
    coverage_matrix = _md(("Method", "Cohort", "Regime", "Run", "Cap", "Full coverage", "Mass coverage", "Shortlist coverage", "Conditional MRR@25", "MRR@25", "Evidence status"), ((row["method"], row["cohort"], row["regime"], _short(row["run_id"], 40), row["cap"], _show(row["full"]), _show(row["mass"]), _show(row["shortlist"]), _show(row["conditional_mrr"]), _show(row["mrr"]), provenance(row)) for row in baselines)) if baselines else "No candidate-coverage aggregate rows: **not run**."
    execution_inventory = _execution_inventory(baselines, multiview_rows)
    selection_summary = _frozen_selection_summary(manifests["multiview_selection"], selection_sha256)
    r3_rows = [row for row in baselines if row["regime"].upper() == "R3"]
    r3_statement = (
        "R3 aggregate rows are present; interpret them only with the paired generator-recovery artifact."
        if r3_rows
        else "**Not run.** R3 deliberately removes candidates to test generator recovery. No compatible pretrained generator/input/checkpoint path was runnable within this experiment’s cap, so a retrieval-only forced-zero R3 run would not add generation evidence and was not substituted."
    )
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

### Cohort-specific execution inventory

{execution_inventory}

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
- Conditional R3 generator recovery: {r3_statement}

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

{_commands(root, {**statuses, "report": "running at render time"}, ledger)}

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

### Cohort-specific execution inventory

{execution_inventory}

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

All values below are **documented-rule local evaluations** rendered directly from `tables/baselines.csv`; none is copied from a narrative or derived from a target threshold. Audit-artifact validation does not establish executable official scorer fidelity.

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

### Frozen development selection contract

{selection_summary}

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

### Conditional R3 candidate-absence recovery

{r3_statement}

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

{_commands(root, {**statuses, "report": "running at render time"}, ledger)}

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
