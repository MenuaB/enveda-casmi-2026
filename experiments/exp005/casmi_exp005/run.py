"""Resumable, cache-only S0/S1 runner for EXP005.

Fresh stages deliberately are not implemented until the protocol's S1 gate
opens them.  This prevents accidental inference or hydration of sealed data.
"""
from __future__ import annotations

import argparse
import csv
import json
import subprocess
import sys
import time
from collections import Counter, defaultdict
from pathlib import Path
from typing import Any

import joblib
import numpy as np
import pyarrow.parquet as pq
import yaml

from .core import Exp005Error, atomic_json, bootstrap_delta, score_record, sha256


def repo() -> Path:
    return Path(__file__).resolve().parents[3]


def load_config(path: Path) -> dict[str, Any]:
    config = yaml.safe_load(path.read_text())
    if config.get("experiment_id") != "casmi-exp005" or config.get("protocol_version") != "1.0":
        raise Exp005Error("not the frozen EXP005 v1.0 config")
    arms = config.get("arms", {})
    if arms.get("direct_feature_column_zero_based") != 0 or arms.get("direct_threshold") != 0.0:
        raise Exp005Error("routing contract is not frozen to raw direct column zero and threshold zero")
    if arms.get("route_uses_labels_or_regime") is not False or arms.get("selectable") != ["G_any", "G_top"]:
        raise Exp005Error("routing scope changed")
    return config


def root_path(config: dict[str, Any], key: str) -> Path:
    return repo() / config["paths"][key]


def data_root(config: dict[str, Any]) -> Path:
    return Path(config["paths"]["data_root"])


def ledger(config: dict[str, Any], stage: str, state: str, **extra: Any) -> None:
    path = root_path(config, "ledger")
    path.parent.mkdir(parents=True, exist_ok=True)
    row = {"utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()), "stage": stage, "state": state, **extra}
    with path.open("a") as handle:
        handle.write(json.dumps(row, sort_keys=True) + "\n")


def _git() -> str:
    return subprocess.run(["git", "rev-parse", "HEAD"], cwd=repo(), text=True, check=True, capture_output=True).stdout.strip()


def _expected_cache_paths() -> dict[str, list[Path]]:
    exp4 = Path("/mnt/weka/mbedrosian/data/enveda-casmi-2026/CASMI_Experiment_004")
    return {
        "broad_all": [exp4 / "features" / "development_all.npz"],
        "broad_three": [exp4 / "features" / f"development_draw{draw}.npz" for draw in range(5)],
        "np_all": [exp4 / "wrapup" / "features" / "all.npz"],
        "np_three": [exp4 / "wrapup" / "features" / f"draw{draw}.npz" for draw in range(5)],
    }


def _preflight(config: dict[str, Any]) -> dict[str, Any]:
    exp4_repo = repo() / "experiments/exp004"
    exp4_data = Path("/mnt/weka/mbedrosian/data/enveda-casmi-2026/CASMI_Experiment_004")
    preflight = json.loads((exp4_repo / "manifests/preflight.json").read_text())
    config3 = yaml.safe_load((repo() / config["inheritance"]["model_and_asset_config"]).read_text())
    pins: dict[str, Any] = {}
    for arm, key in (("A", "frozen_author_sha256"), ("H2", "frozen_h2_sha256")):
        record = preflight["frozen_exp003_assets"][arm]
        path = Path(record["path"])
        actual = sha256(path)
        if actual != record["sha256"] or actual != config3["models"][key]:
            raise Exp005Error(f"{arm} frozen model hash mismatch")
        pins[arm] = {"path": str(path), "sha256": actual, "bytes": path.stat().st_size}
    scorer = Path(config["inheritance"]["official_scorer_path"])
    if sha256(scorer) != config["inheritance"]["official_scorer_sha256"]:
        raise Exp005Error("official scorer pin mismatch")
    paths = _expected_cache_paths()
    cache: dict[str, list[dict[str, Any]]] = {}
    recorded_draws = {draw: json.loads((exp4_repo / "manifests" / f"draw_{draw}.json").read_text())["feature_sha256"] for draw in range(5)}
    np_result = json.loads((exp4_repo / "manifests/wrapup/np_results.json").read_text())
    for label, members in paths.items():
        cache[label] = []
        for member in members:
            if not member.is_file():
                raise Exp005Error(f"required historical cache is missing: {member}")
            actual = sha256(member)
            expected = None
            if label == "broad_three": expected = recorded_draws[int(member.stem.removeprefix("development_draw"))]
            elif label.startswith("np_"): expected = np_result["feature_files"].get(member.name)
            if expected is not None and actual != expected:
                raise Exp005Error(f"historical cache hash mismatch: {member}")
            cache[label].append({"path": str(member), "sha256": actual, "expected_sha256": expected, "records": int(len(np.load(member, allow_pickle=True)["records"]))})
    cohorts = json.loads((exp4_repo / "manifests/cohorts.json").read_text())
    assignment_rows = pq.read_table(cohorts["assignments_path"]).to_pylist()
    confirmation = {str(row["identity"]) for row in assignment_rows if row["cohort"] == "confirmation"}
    development = {str(row["identity"]) for row in assignment_rows if row["cohort"] == "development"}
    np_assignments = pq.read_table(exp4_data / "wrapup/np_assignments.parquet").to_pylist()
    np_ids = {str(row["identity"]) for row in np_assignments if row["cohort"] == "development"}
    if len(development) != 256 or len(confirmation) != 512 or len(np_ids) != 250:
        raise Exp005Error("historical cohort denominator mismatch")
    if development & confirmation or np_ids & confirmation:
        raise Exp005Error("sealed EXP004 confirmation overlaps a retrospective cohort")
    if np_result.get("fresh_confirmation_hydrated") or np_result.get("fit_overlap") != 0:
        raise Exp005Error("NP cache provenance does not preserve sealed/non-fit contract")
    return {"stage": "S0_preflight", "created_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()), "execution_commit": _git(),
            "models": pins, "official_scorer": {"path": str(scorer), "sha256": sha256(scorer)}, "cache": cache,
            "exclusions": {"exp004_development_identities": len(development), "exp004_sealed_confirmation_identities": len(confirmation), "np_nonfit_identities": len(np_ids), "development_confirmation_overlap": 0, "np_confirmation_overlap": 0, "sealed_confirmation_hydrated": False},
            "schema": {"feature_columns": 25, "direct_library_column_zero": True, "route_label_or_regime_free": True}}


def stage_preflight(config: dict[str, Any]) -> dict[str, Any]:
    result = _preflight(config)
    path = root_path(config, "manifests") / "preflight.json"
    atomic_json(path, result); ledger(config, "S0_preflight", "completed", manifest_sha256=sha256(path))
    return result


def _models(manifest: dict[str, Any]) -> dict[str, Any]:
    return {arm: joblib.load(Path(manifest["models"][arm]["path"])) for arm in ("A", "H2")}


def _load_and_score(paths: list[Path], models: dict[str, Any]) -> list[list[dict[str, Any]]]:
    result = []
    for path in paths:
        records = np.load(path, allow_pickle=True)["records"]
        result.append([score_record(record, models) for record in records])
    return result


def _aggregate(chunks: list[list[dict[str, Any]]], *, expected_n: int, availability: dict[str, str], source_by_identity: dict[str, str]) -> tuple[dict[str, Any], dict[tuple[str, str], dict[str, float]], dict[str, Any]]:
    per_id: dict[tuple[str, str], dict[str, list[float]]] = defaultdict(lambda: defaultdict(list))
    route: dict[tuple[str, str], dict[str, list[str]]] = defaultdict(lambda: defaultdict(list))
    support: dict[tuple[str, str], list[dict[str, Any]]] = defaultdict(list)
    taxonomy: Counter[tuple[str, str, str]] = Counter()
    for chunk in chunks:
        for row in chunk:
            key = (row["identity"], row["regime"])
            for arm, value in row["mrr"].items(): per_id[key][arm].append(float(value))
            for policy, expert in row["route"].items(): route[key][policy].append(expert)
            support[key].append(row)
            detail = row["detail"]
            for arm in ("A", "H2", "G_any", "G_top"):
                rank_value = row["rank"][arm]
                if detail.get("status") in {"unsupported_views", "unsupported_encoder", "no_usable_views"}: bucket = "no_usable_view_or_encoder"
                elif not detail.get("full_catalog_answer_present", False): bucket = "answer_absent_full_pool"
                elif availability.get(row["identity"]) == "answer_excluded_candidate_source": bucket = "answer_excluded_candidate_source"
                elif not detail.get("mass_filter_answer_present", False): bucket = "answer_absent_mass_window"
                elif rank_value is None or rank_value > 25: bucket = "admitted_rank_over_25"
                elif rank_value == 1: bucket = "rank_1"
                else: bucket = "rank_2_to_25"
                taxonomy[(row["regime"], arm, bucket)] += 1
    values: dict[tuple[str, str], dict[str, float]] = {}
    metrics: dict[str, Any] = {}
    diagnostics: dict[str, Any] = {"routes": {}, "taxonomy": [], "answer_admitted_conditional": {}, "strata": []}
    for regime in ("R1", "R2"):
        keys = sorted(key for key in per_id if key[1] == regime)
        if len(keys) != expected_n or any(len(per_id[key]["A"]) != len(chunks) for key in keys):
            raise Exp005Error(f"incomplete {regime} identity/draw coverage")
        vectors = {arm: np.asarray([np.mean(per_id[key][arm]) for key in keys]) for arm in ("A", "H2", "G_any", "G_top")}
        # Explicit labelled diagnostic ceiling: it is never routed, gated, or
        # written as a candidate for selection.
        vectors["oracle_A_H2_labelled"] = np.maximum(vectors["A"], vectors["H2"])
        metrics[regime] = {arm: {"n": len(vector), "mrr_at_25": float(vector.mean())} for arm, vector in vectors.items()}
        for key, index in zip(keys, range(len(keys))): values[key] = {arm: float(vector[index]) for arm, vector in vectors.items()}
        for policy in ("G_any", "G_top"):
            choices = [route[key][policy] for key in keys]
            # Direct evidence is recomputed from each view set by contract, so a
            # stress-draw route may legitimately differ for an identity.  Expert
            # rankings themselves remain immutable; summarize route *decisions*
            # across all evaluated view instances without collapsing them first.
            selected = [expert for choices_for_id in choices for expert in choices_for_id]
            summaries = [row for key in keys for row in support[key]]
            diagnostics["routes"][f"{regime}|{policy}"] = {
                "identities": len(keys), "route_decisions": len(selected), "A_count": selected.count("A"), "H2_count": selected.count("H2"),
                "A_fraction": float(selected.count("A") / len(selected)),
                "false_positive_direct_support_identities": int(sum(bool(row["positive_direct_candidates"]) and not row["answer_has_positive_direct"] for row in summaries)),
                "expert_disagreement_identities": int(sum(values[key]["A"] != values[key]["H2"] for key in keys)),
                "router_vs_A_wins": int(sum(values[key][policy] > values[key]["A"] for key in keys)),
                "router_vs_A_losses": int(sum(values[key][policy] < values[key]["A"] for key in keys)),
                "router_vs_H2_wins": int(sum(values[key][policy] > values[key]["H2"] for key in keys)),
                "router_vs_H2_losses": int(sum(values[key][policy] < values[key]["H2"] for key in keys)),
            }
        admitted_keys = [key for key in keys if all(bool(row["detail"].get("mass_filter_answer_present", False)) for row in support[key])]
        diagnostics["answer_admitted_conditional"][regime] = {
            "identities": len(admitted_keys),
            **{arm: float(np.mean([values[key][arm] for key in admitted_keys])) if admitted_keys else 0.0 for arm in vectors},
        }
        for dimension in ("source", "ion", "answer_admitted"):
            groups: dict[str, list[tuple[str, str]]] = defaultdict(list)
            for key in keys:
                rows = support[key]
                if dimension == "source": value = source_by_identity.get(key[0], "missing")
                elif dimension == "ion":
                    labels = {f"{row['detail'].get('anchor_adduct', 'missing')}|{row['detail'].get('anchor_polarity', 'missing')}" for row in rows}
                    value = next(iter(labels)) if len(labels) == 1 else "mixed"
                else:
                    value = "admitted" if key in admitted_keys else "not_admitted"
                groups[value].append(key)
            for value, group_keys in sorted(groups.items()):
                if len(group_keys) < 30: continue
                diagnostics["strata"].append({"regime": regime, "dimension": dimension, "stratum": value, "identities": len(group_keys),
                                                **{arm: float(np.mean([values[key][arm] for key in group_keys])) for arm in vectors}})
    for (regime, arm, bucket), count in sorted(taxonomy.items()):
        diagnostics["taxonomy"].append({"regime": regime, "arm": arm, "bucket": bucket, "identities": int(count)})
    return metrics, values, diagnostics


def _source_and_availability_by_identity(cohort: str) -> tuple[dict[str, str], dict[str, str]]:
    """Separate source eligibility from true mass-window absence before ranking."""
    from casmi_exp003.run import _candidate_pool
    from casmi_exp003.shared import source_eligible
    exp4_data = Path("/mnt/weka/mbedrosian/data/enveda-casmi-2026/CASMI_Experiment_004")
    if cohort == "broad":
        cohorts = json.loads((repo() / "experiments/exp004/manifests/cohorts.json").read_text())
        rows = pq.read_table(cohorts["assignments_path"]).to_pylist()
    else:
        rows = pq.read_table(exp4_data / "wrapup/np_assignments.parquet").to_pylist()
    source = {str(row["identity"]): str(row["query_source"]) for row in rows if row["cohort"] == "development"}
    pool = _candidate_pool(yaml.safe_load((repo() / "configs/exp003.yaml").read_text()))
    result = {}
    for identity, query_source in source.items():
        index = pool["identity_to_index"].get(identity)
        if index is not None and not source_eligible(pool["sources"][index], query_source):
            result[identity] = "answer_excluded_candidate_source"
    return source, result


def _control_target(cohort: str, policy: str) -> dict[str, dict[str, float]]:
    exp4 = repo() / "experiments/exp004"
    if cohort == "broad":
        rows = list(csv.DictReader((exp4 / "tables/development_matrix.csv").open()))
        source_policy = "all_available_views" if policy == "all_view" else "up_to_3_mean_of_5_draws"
    else:
        rows = list(csv.DictReader((exp4 / "tables/wrapup/np_metrics.csv").open()))
        source_policy = "all_view" if policy == "all_view" else "three_view_mean_5"
    result: dict[str, dict[str, float]] = defaultdict(dict)
    for row in rows:
        if row["policy"] == source_policy and row["arm"] in {"A", "H2"}:
            result[row["regime"]][row["arm"]] = float(row["mrr_at_25"])
    return result


def _reproduce(metrics: dict[str, Any], cohort: str, policy: str) -> dict[str, Any]:
    targets = _control_target(cohort, policy); tolerance = 1e-10; result = {}
    for regime in ("R1", "R2"):
        for arm in ("A", "H2"):
            observed = metrics[regime][arm]["mrr_at_25"]; expected = targets[regime][arm]; delta = observed - expected
            if abs(delta) > tolerance: raise Exp005Error(f"{cohort}/{policy}/{regime}/{arm} control reproduction failed: {delta}")
            result[f"{regime}|{arm}"] = {"observed": observed, "expected": expected, "absolute_delta": abs(delta)}
    return result


def stage_retrospective(config: dict[str, Any]) -> dict[str, Any]:
    manifest_path = root_path(config, "manifests") / "preflight.json"
    if not manifest_path.is_file(): raise Exp005Error("S1 requires a completed EXP005 S0 preflight")
    preflight = json.loads(manifest_path.read_text()); models = _models(preflight)
    cache = _expected_cache_paths(); results: dict[str, Any] = {"stage": "S1_retrospective", "created_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()), "execution_commit": _git(), "cohorts": {}, "control_reproduction": {}, "gates": {}}
    all_values: dict[tuple[str, str, str], dict[tuple[str, str], dict[str, float]]] = {}
    for cohort, expected_n in (("broad", 256), ("np", 250)):
        source_by_identity, availability = _source_and_availability_by_identity(cohort)
        all_chunks = _load_and_score(cache[f"{cohort}_all"], models)
        three_chunks = _load_and_score(cache[f"{cohort}_three"], models)
        for policy, chunks in (("all_view", all_chunks), ("three_view_mean_5", three_chunks)):
            metrics, vectors, diagnostics = _aggregate(chunks, expected_n=expected_n, availability=availability, source_by_identity=source_by_identity)
            reproduction = _reproduce(metrics, cohort, policy)
            results["cohorts"].setdefault(cohort, {})[policy] = {"metrics": metrics, "route_diagnostics": diagnostics}
            results["control_reproduction"][f"{cohort}|{policy}"] = reproduction
            all_values[(cohort, policy, "vectors")] = vectors
    for policy in ("G_any", "G_top"):
        np_checks = []
        for view in ("all_view", "three_view_mean_5"):
            for regime in ("R1", "R2"):
                metric = results["cohorts"]["np"][view]["metrics"][regime]
                delta = metric[policy]["mrr_at_25"] - metric["A"]["mrr_at_25"]
                np_checks.append({"setting": f"NP {view} {regime}", "delta_vs_A": delta, "pass": delta >= -.010})
        broad_all = results["cohorts"]["broad"]["all_view"]["metrics"]
        gain_r2 = broad_all["R2"][policy]["mrr_at_25"] - broad_all["R2"]["A"]["mrr_at_25"]
        loss_r1 = broad_all["R1"][policy]["mrr_at_25"] - broad_all["R1"]["A"]["mrr_at_25"]
        broad_checks = [{"setting": "broad all-view R2 gain vs A", "delta_vs_A": gain_r2, "pass": gain_r2 >= .005}, {"setting": "broad all-view R1 loss vs A", "delta_vs_A": loss_r1, "pass": loss_r1 >= -.010}]
        results["gates"][policy] = {"np": np_checks, "broad": broad_checks, "pass": all(item["pass"] for item in [*np_checks, *broad_checks])}
    results["survivors"] = [policy for policy in ("G_any", "G_top") if results["gates"][policy]["pass"]]
    results["fresh_stages_authorized"] = bool(results["survivors"])
    if not results["survivors"]: results["stop_reason"] = "No frozen router passed the exact retrospective NP and broad all-view gates; fresh development, confirmation, deployment, and submissions remain closed."
    table_dir = root_path(config, "tables"); table_dir.mkdir(parents=True, exist_ok=True)
    metric_rows = []
    route_rows = []
    taxonomy_rows = []
    conditional_rows = []
    stratum_rows = []
    for cohort, policies in results["cohorts"].items():
        for view, value in policies.items():
            for regime, arms in value["metrics"].items():
                for arm, metric in arms.items(): metric_rows.append({"cohort": cohort, "view_policy": view, "regime": regime, "arm": arm, **metric})
            for label, diagnostic in value["route_diagnostics"]["routes"].items():
                regime, policy = label.split("|", 1); route_rows.append({"cohort": cohort, "view_policy": view, "regime": regime, "router": policy, **diagnostic})
            taxonomy_rows.extend({"cohort": cohort, "view_policy": view, **row} for row in value["route_diagnostics"]["taxonomy"])
            conditional_rows.extend({"cohort": cohort, "view_policy": view, "regime": regime, **row} for regime, row in value["route_diagnostics"]["answer_admitted_conditional"].items())
            stratum_rows.extend({"cohort": cohort, "view_policy": view, **row} for row in value["route_diagnostics"]["strata"])
    for name, rows in (("retrospective_metrics.csv", metric_rows), ("route_diagnostics.csv", route_rows), ("cache_failure_taxonomy.csv", taxonomy_rows),
                       ("answer_admitted_conditional.csv", conditional_rows), ("retrospective_strata.csv", stratum_rows)):
        with (table_dir / name).open("w", newline="") as handle:
            writer = csv.DictWriter(handle, fieldnames=list(rows[0]), lineterminator="\n"); writer.writeheader(); writer.writerows(rows)
    # A compact diagnostic-only interval table; it cannot alter fixed selection gates.
    interval_rows = []
    for cohort in ("broad", "np"):
        for view in ("all_view", "three_view_mean_5"):
            vectors = all_values[(cohort, view, "vectors")]
            for regime in ("R1", "R2"):
                ordered = sorted(key for key in vectors if key[1] == regime)
                for policy in ("G_any", "G_top"):
                    interval_rows.append({"cohort": cohort, "view_policy": view, "regime": regime, "router": policy, "vs": "A", **bootstrap_delta(np.asarray([vectors[key]["A"] for key in ordered]), np.asarray([vectors[key][policy] for key in ordered]), seed=20260925, resamples=5000)})
    table = table_dir / "retrospective_intervals.csv"
    with table.open("w", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(interval_rows[0]), lineterminator="\n"); writer.writeheader(); writer.writerows(interval_rows)
    results["diagnostic_interval_table"] = str(table.relative_to(repo()))
    out = root_path(config, "manifests") / "retrospective.json"; atomic_json(out, results); ledger(config, "S1_retrospective", "completed", manifest_sha256=sha256(out), survivors=results["survivors"])
    return results


def stage_status(config: dict[str, Any]) -> dict[str, Any]:
    result = {"utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()), "execution_commit": _git(), "manifests": {path.name: sha256(path) for path in sorted(root_path(config, "manifests").glob("*.json"))}}
    atomic_json(data_root(config) / "watch" / "status.json", result)
    return result


STAGES = {"preflight": stage_preflight, "retrospective": stage_retrospective, "status": stage_status}


def main() -> None:
    parser = argparse.ArgumentParser(); parser.add_argument("--stage", required=True, choices=sorted(STAGES)); parser.add_argument("--config", required=True, type=Path)
    args = parser.parse_args(); config = load_config(args.config.resolve())
    try:
        result = STAGES[args.stage](config); print(json.dumps({"stage": args.stage, "status": "completed", "keys": sorted(result)}, sort_keys=True))
    except Exception as exc:
        ledger(config, args.stage, "failed", error=repr(exc)); raise


if __name__ == "__main__":
    main()
