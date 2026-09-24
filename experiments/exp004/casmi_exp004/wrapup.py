"""Read-only EXP004 diagnostic closure over frozen feature/model artifacts."""
from __future__ import annotations

import argparse
import csv
import json
import subprocess
import time
from collections import Counter, defaultdict
from pathlib import Path
from typing import Any

import joblib
import numpy as np
import pyarrow.parquet as pq
import yaml

from .compute import _rank
from .core import agreement_features, atomic_json, sha256
from .run import _prior_exposures, load_config, mpath, outroot, repo


def load_wrapup(path: Path) -> dict[str, Any]:
    value = yaml.safe_load(path.read_text())
    if value.get("experiment_id") != "casmi-exp004-wrapup":
        raise ValueError("not an EXP004 wrap-up config")
    return value


def _paths(wrap: dict[str, Any]) -> tuple[Path, Path, Path]:
    root = repo()
    return root / wrap["paths"]["manifests"], root / wrap["paths"]["tables"], Path(wrap["paths"]["private_wrapup"])


def _write_csv(path: Path, rows: list[dict[str, Any]]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    fields = sorted({key for row in rows for key in row})
    with path.open("w", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=fields); writer.writeheader(); writer.writerows(rows)


def _models(config: dict[str, Any]) -> dict[str, Any]:
    preflight = json.loads(mpath(config, "preflight.json").read_text())
    result = {"A": joblib.load(preflight["frozen_exp003_assets"]["A"]["path"]),
              "H2": joblib.load(preflight["frozen_exp003_assets"]["H2"]["path"]), "F": None}
    for arm in ("B00", "B10", "B01", "B11"):
        result[arm] = joblib.load(Path(outroot(config)) / "models" / f"{arm}.joblib")
    return result


def _score_record(record: Any, models: dict[str, Any]) -> dict[str, Any]:
    identity, regime, ids, features, _, detail = record
    result = {"identity": str(identity), "regime": str(regime), **dict(detail)}
    for arm, model in models.items():
        if not len(ids): score = np.empty(0)
        elif arm == "F": score = np.asarray(features)[:, 15]
        elif arm in {"B01", "B11"}: score = model.predict_proba(agreement_features(features))[:, 1]
        else: score = model.predict_proba(features)[:, 1]
        result[f"{arm}_mrr"], result[f"{arm}_rank"] = _rank(ids, score, str(identity)) if len(ids) else (0.0, None)
    return result


def _mass_reason(*, pool: dict[str, Any], identity: str, target: float, query_source: str) -> str:
    from casmi_exp003.shared import source_eligible
    index = pool["identity_to_index"][identity]
    if not source_eligible(pool["sources"][index], query_source):
        return "answer_excluded_candidate_source"
    answer_mass = float(pool["mass"][index])
    answer_ppm = abs(answer_mass - target) / max(abs(target), 1e-12) * 1e6
    mass = np.asarray(pool["mass"], float); sources = pool["sources"]
    def eligible_count(ppm: float) -> int:
        tol = target * ppm / 1e6; lo = int(np.searchsorted(mass, target - tol, side="left")); hi = int(np.searchsorted(mass, target + tol, side="right"))
        return sum(source_eligible(sources[item], query_source) for item in range(lo, hi))
    tight = eligible_count(10.0)
    if answer_ppm > 30.0:
        return "mass_beyond_fallback_30ppm"
    if tight:
        return "mass_within_fallback_tight_decoys_prevent_fallback"
    if eligible_count(30.0):
        return "mass_unresolved_candidate_absence"
    return "empty_candidate_window"


def _failure_bucket(record: Any, scored: dict[str, Any], arm: str, pool: dict[str, Any], query_source: str) -> tuple[str, str | None]:
    identity, _, _, _, _, detail = record
    status = str(detail.get("status", ""))
    if status in {"unsupported_views", "unsupported_encoder", "no_usable_views"}:
        return "no_usable_view_or_encoder", status
    if not detail.get("full_catalog_answer_present", False):
        return "answer_absent_full_pool", None
    reason = _mass_reason(pool=pool, identity=str(identity), target=float(detail.get("neutral_mass", np.nan)), query_source=query_source)
    if reason == "answer_excluded_candidate_source":
        return reason, None
    if not detail.get("mass_filter_answer_present", False):
        return "answer_absent_mass_window", reason
    rank = scored.get(f"{arm}_rank")
    if rank is None or int(rank) > 25:
        return "admitted_rank_over_25", None
    return ("rank_1" if int(rank) == 1 else "rank_2_to_25"), None


def _bootstrap(values: dict[str, np.ndarray], seed: int, resamples: int) -> dict[str, dict[str, float]]:
    n = len(next(iter(values.values())))
    generator = np.random.default_rng(seed); indices = generator.integers(0, n, size=(resamples, n))
    result = {}
    for name, vector in values.items():
        draws = vector[indices].mean(axis=1); result[name] = {"delta": float(vector.mean()), "low": float(np.quantile(draws, .025)), "high": float(np.quantile(draws, .975)),
                                                               "wins": int((vector > 0).sum()), "ties": int((vector == 0).sum()), "losses": int((vector < 0).sum())}
    return result


def stage_cpu(config: dict[str, Any], wrap: dict[str, Any]) -> dict[str, Any]:
    """Validate frozen draw caches; generate W1/W2-overlap/W3 compact outputs."""
    manifest_dir, table_dir, private_dir = _paths(wrap); manifest_dir.mkdir(parents=True, exist_ok=True); private_dir.mkdir(parents=True, exist_ok=True)
    cohort = json.loads(mpath(config, "cohorts.json").read_text()); assignment_rows = pq.read_table(cohort["assignments_path"]).to_pylist()
    source_by_id = {str(row["identity"]): str(row["query_source"]) for row in assignment_rows if row["cohort"] == "development"}
    models = _models(config)
    from casmi_exp003.run import _candidate_pool
    runtime = yaml.safe_load((repo() / "configs/exp003.yaml").read_text()); pool = _candidate_pool(runtime)
    feature_dir = outroot(config) / "features"
    draw_records: dict[int, np.ndarray] = {}; cache_rows = []
    for draw in range(5):
        path = feature_dir / f"development_draw{draw}.npz"; actual = sha256(path); recorded = json.loads(mpath(config, f"draw_{draw}.json").read_text())["feature_sha256"]
        if actual != recorded: raise RuntimeError(f"draw {draw} hash mismatch")
        records = np.load(path, allow_pickle=True)["records"]
        if len(records) != 512 or {str(x[1]) for x in records} != {"R1", "R2"}: raise RuntimeError(f"draw {draw} coverage invalid")
        draw_records[draw] = records; cache_rows.append({"artifact": path.name, "sha256": actual, "validated": True, "records": len(records)})
    all_path = feature_dir / "development_all.npz"; all_records = np.load(all_path, allow_pickle=True)["records"]
    cache_rows.append({"artifact": all_path.name, "sha256": sha256(all_path), "validated": "no historical feature hash recorded", "records": len(all_records)})
    if len(all_records) != 512: raise RuntimeError("all-view coverage invalid")
    # W1: corrected all-view taxonomy; models/ranks are evaluated from frozen bytes only.
    failures: list[dict[str, Any]] = []; transitions: Counter[tuple[str, str]] = Counter(); failure_strata: Counter[tuple[str, str, str, str]] = Counter()
    for record in all_records:
        if str(record[1]) != "R2": continue
        scored = _score_record(record, {"A": models["A"], "H2": models["H2"]})
        old = "no_usable_view_or_encoder" if record[5].get("status") != "supported" else ("answer_absent_full_pool" if not record[5].get("full_catalog_answer_present", False) else ("answer_absent_mass_window" if not record[5].get("mass_filter_answer_present", False) else ("admitted_rank_over_25" if scored["A_rank"] is None or scored["A_rank"] > 25 else ("rank_1" if scored["A_rank"] == 1 else "rank_2_to_25"))))
        for arm in ("A", "H2"):
            bucket, subreason = _failure_bucket(record, scored, arm, pool, source_by_id[str(record[0])]); detail = record[5]
            failures.append({"cohort": "fresh_development", "arm": arm, "bucket": bucket, "subreason": subreason or "", "count": 1})
            failure_strata[(arm, bucket, str(detail.get("anchor_adduct", "missing")), str(detail.get("anchor_polarity", "missing")))] += 1
            if arm == "A": transitions[(old, bucket)] += 1
    aggregate = Counter((row["cohort"], row["arm"], row["bucket"], row["subreason"]) for row in failures)
    failure_rows = [{"cohort": key[0], "arm": key[1], "bucket": key[2], "subreason": key[3], "identities": value} for key, value in sorted(aggregate.items())]
    _write_csv(table_dir / "failure_taxonomy.csv", failure_rows)
    _write_csv(table_dir / "failure_bucket_transitions.csv", [{"old_bucket": old, "corrected_bucket": new, "identities": count} for (old, new), count in sorted(transitions.items())])
    _write_csv(table_dir / "failure_source_adduct_strata.csv", [{"arm": arm, "bucket": bucket, "adduct": adduct, "polarity": polarity, "identities": count} for (arm, bucket, adduct, polarity), count in sorted(failure_strata.items())])
    # W3: evaluate every saved draw, average within identity, then paired bootstrap.
    by_policy: dict[str, dict[tuple[str, str], dict[str, list[float]]]] = defaultdict(lambda: defaultdict(lambda: defaultdict(list)))
    for policy, chunks in [("three_view_mean_5", draw_records.values()), ("all_view", [all_records])]:
        for records in chunks:
            for record in records:
                row = _score_record(record, models); key = (row["identity"], row["regime"])
                for arm in ("B00", "B10", "B01", "B11", "A", "H2"): by_policy[policy][key][arm].append(float(row[f"{arm}_mrr"]))
    factorial_rows: list[dict[str, Any]] = []; coverage = []
    for policy, values_by_key in by_policy.items():
        for regime in ("R1", "R2"):
            ordered = [value for (identity, item_regime), value in sorted(values_by_key.items()) if item_regime == regime]
            if len(ordered) != 256 or any(len(row["B00"]) != (5 if policy.startswith("three") else 1) for row in ordered): raise RuntimeError("draw coverage invalid")
            arm = {name: np.asarray([np.mean(row[name]) for row in ordered]) for name in ("B00", "B10", "B01", "B11", "A", "H2")}
            effects = {"mining_B10_minus_B00": arm["B10"]-arm["B00"], "mining_B11_minus_B01": arm["B11"]-arm["B01"],
                       "agreement_B01_minus_B00": arm["B01"]-arm["B00"], "agreement_B11_minus_B10": arm["B11"]-arm["B10"]}
            effects["average_mining"] = (effects["mining_B10_minus_B00"] + effects["mining_B11_minus_B01"])/2
            effects["average_agreement"] = (effects["agreement_B01_minus_B00"] + effects["agreement_B11_minus_B10"])/2
            effects["interaction"] = arm["B11"] - arm["B10"] - arm["B01"] + arm["B00"]
            for name, stats in _bootstrap(effects, int(wrap["seed"]) + (0 if regime == "R1" else 1), int(wrap["bootstrap_resamples"])).items(): factorial_rows.append({"policy": policy, "regime": regime, "contrast": name, **stats, "identities": len(ordered)})
            coverage.append({"policy": policy, "regime": regime, "identities": len(ordered), "draws_per_identity": 5 if policy.startswith("three") else 1, **{f"mean_{name}": float(value.mean()) for name, value in arm.items()}})
    _write_csv(table_dir / "factorial_effects.csv", factorial_rows); _write_csv(table_dir / "draw_coverage.csv", coverage)
    # W2 membership: source membership is read directly; prior exposure remains a descriptive flag.
    audit = json.loads((repo() / "manifests/audit_manifest.json").read_text())["paths"]
    rows = pq.read_table(audit["row_metadata"], columns=["row_index", "identity", "source", "usable", "content_hash"]).to_pylist()
    np_rows = [row for row in rows if row["source"] == "enveda-np-examples"]; np_ids = {str(row["identity"]) for row in np_rows}; usable = {str(row["identity"]) for row in np_rows if row["usable"]}
    exp2 = json.loads((repo() / "manifests/exp002/splits.json").read_text()); project_train = {str(row["identity"]) for row in pq.read_table(exp2["assignments_path"]).to_pylist() if row["cohort"] == "training"}
    prior, prior_counts = _prior_exposures(); eligible = usable - project_train
    overlap_rows = [{"category": "canonical_np_identities", "identities": len(np_ids)}, {"category": "usable_np_identities", "identities": len(usable)}, {"category": "prior_inspection_or_eval_exposed", "identities": len(np_ids & prior)}, {"category": "project_training_assignment_overlap", "identities": len(np_ids & project_train)}, {"category": "eligible_nonfit_common", "identities": len(eligible)}, {"category": "unknown_public_A_or_encoder_exposure", "identities": "unknown"}]
    _write_csv(table_dir / "np_overlap.csv", overlap_rows)
    private_np = private_dir / "np_rows.json"; atomic_json(private_np, {"identities": sorted(eligible), "rows": [row for row in np_rows if str(row["identity"]) in eligible]})
    snapshot = {"created_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()), "starting_revision": wrap["source_execution_commit"], "core_results_sha256": sha256(mpath(config, "core_results.json")), "cohorts_sha256": sha256(mpath(config, "cohorts.json")), "draw_cache": cache_rows, "models": {arm: sha256(Path(outroot(config)) / "models" / f"{arm}.joblib") for arm in ("B00", "B10", "B01", "B11")}, "selection": json.loads(mpath(config, "core_results.json").read_text())["selection"], "confirmation_hydrated": False}
    atomic_json(manifest_dir / "input_snapshot.json", snapshot)
    result = {"stage": "wrapup_cpu", "created_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()), "failure_taxonomy": failure_rows, "factorial_rows": factorial_rows, "draw_coverage": coverage, "np": {"rows": len(np_rows), "identities": len(np_ids), "usable": len(usable), "prior_counts": prior_counts, "project_fit_overlap": len(np_ids & project_train), "eligible_nonfit": len(eligible), "private_rows": str(private_np), "private_rows_sha256": sha256(private_np)}}
    atomic_json(manifest_dir / "cpu_analysis.json", result)
    return result


def stage_np(config: dict[str, Any], wrap: dict[str, Any]) -> dict[str, Any]:
    """Evaluate the frozen models on the precommitted exposed, non-fit NP set."""
    from . import compute
    manifest_dir, table_dir, private_dir = _paths(wrap); private_dir.mkdir(parents=True, exist_ok=True)
    plan = json.loads((private_dir / "np_rows.json").read_text()); identities = set(plan["identities"])
    if not identities:
        raise RuntimeError("NP plan has no eligible identities")
    cohort = json.loads(mpath(config, "cohorts.json").read_text()); original = pq.read_table(cohort["assignments_path"]).to_pylist()
    # Include the sealed fresh identities in the R2 reference exclusion only; never hydrate their spectra.
    assignments = [{**row, "cohort": "training" if row["cohort"] == "training" else "confirmation"} for row in original]
    audit = json.loads((repo() / "manifests/audit_manifest.json").read_text())["paths"]
    index = {str(row["identity"]): row for row in pq.read_table(audit["identity_index"], columns=["identity", "neutral_mass"]).to_pylist()}
    np_rows = [row for row in plan["rows"] if str(row["identity"]) in identities]
    for identity in sorted(identities):
        assignments.append({"identity": identity, "cohort": "development", "query_source": "enveda-np-examples", "neutral_mass": float(index[identity]["neutral_mass"]), "is_np": True})
    query_rows = []
    for identity in sorted(identities):
        values = sorted((row for row in np_rows if str(row["identity"]) == identity), key=lambda row: int(row["row_index"]))
        query_rows.extend({"identity": identity, "cohort": "development", "query_source": "enveda-np-examples", "row_index": int(row["row_index"]), "view_rank": rank, "content_hash": str(row["content_hash"])} for rank, row in enumerate(values))
    assignments_path, queries_path = private_dir / "np_assignments.parquet", private_dir / "np_queries.parquet"
    import pyarrow as pa
    pq.write_table(pa.Table.from_pylist(assignments), assignments_path, compression="zstd")
    pq.write_table(pa.Table.from_pylist(query_rows), queries_path, compression="zstd")
    compute.EXP4 = config; runtime = compute._runtime_config(); store = private_dir / "features"; store.mkdir(parents=True, exist_ok=True)
    def records(label: str, draw: int | None) -> np.ndarray:
        path = store / f"{label}.npz"
        if path.is_file(): return np.load(path, allow_pickle=True)["records"]
        value = compute._produce_records(runtime, assignments=assignments_path, source_queries=queries_path, cohort="development", draw=draw)
        np.savez_compressed(path, records=value); return value
    all_records = records("all", None); draws = {draw: records(f"draw{draw}", draw) for draw in range(5)}
    models = _models(config); rows = {"all": [_score_record(row, models) for row in all_records], **{str(draw): [_score_record(row, models) for row in values] for draw, values in draws.items()}}
    aggregate = {}
    for policy, chunks in (("all_view", [rows["all"]]), ("three_view_mean_5", [rows[str(draw)] for draw in range(5)])):
        for regime in ("R1", "R2"):
            per_id: dict[str, dict[str, list[float]]] = defaultdict(lambda: defaultdict(list))
            for chunk in chunks:
                for row in chunk:
                    if row["regime"] == regime:
                        for arm in models: per_id[row["identity"]][arm].append(float(row[f"{arm}_mrr"]))
            if set(per_id) != identities or any(len(value["A"]) != len(chunks) for value in per_id.values()): raise RuntimeError("NP draw coverage invalid")
            aggregate[f"{policy}|{regime}"] = {arm: float(np.mean([np.mean(value[arm]) for value in per_id.values()])) for arm in models}
    output = {"stage": "wrapup_np", "created_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()), "identities": len(identities), "source": "enveda-np-examples", "fit_overlap": 0, "prior_exposure": "all identities previously inspected/exposed; descriptive only", "metrics": aggregate, "feature_files": {path.name: sha256(path) for path in store.glob("*.npz")}, "fresh_confirmation_hydrated": False}
    atomic_json(manifest_dir / "np_results.json", output); atomic_json(private_dir / "np_predictions.json", rows)
    _write_csv(table_dir / "np_metrics.csv", [{"policy": key.split("|")[0], "regime": key.split("|")[1], "arm": arm, "mrr_at_25": value, "identities": len(identities)} for key, metrics in aggregate.items() for arm, value in metrics.items()])
    return output


def main() -> None:
    parser = argparse.ArgumentParser(); parser.add_argument("--stage", choices=("cpu", "np"), required=True); parser.add_argument("--config", type=Path, required=True); parser.add_argument("--wrapup-config", type=Path, required=True)
    args = parser.parse_args(); config, wrap = load_config(args.config.resolve()), load_wrapup(args.wrapup_config.resolve())
    result = stage_cpu(config, wrap) if args.stage == "cpu" else stage_np(config, wrap); print(json.dumps({"stage": result["stage"]}))


if __name__ == "__main__":
    main()
