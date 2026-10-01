"""Resumable EXP010 controller.

Feature extraction is deliberately separate from fitting: it must write the
schema-validated private cache produced by the actual EXP008/009 path.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import platform
import subprocess
import sys
import time
from collections import Counter, defaultdict
from pathlib import Path
from typing import Any

import numpy as np

ROOT = Path(__file__).resolve().parents[3]
BASE_EXP = ROOT / "experiments/exp010"
# A correction must never reuse the original run's receipts or cache paths.
EXP = Path(os.environ.get("EXP010_STATE_ROOT", str(BASE_EXP)))
PRIVATE = Path(os.environ.get("EXP010_PRIVATE_ROOT", "/mnt/weka/mbedrosian/data/enveda-casmi-2026/CASMI_Experiment_010"))


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1 << 20), b""):
            digest.update(chunk)
    return digest.hexdigest()


def atomic_json(path: Path, value: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    temp = path.with_suffix(path.suffix + ".tmp")
    temp.write_text(json.dumps(value, indent=2, sort_keys=True, default=str) + "\n")
    temp.replace(path)


def now() -> str:
    return time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())


def git_head() -> str:
    return subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=ROOT, text=True).strip()


def config() -> dict[str, Any]:
    value = json.loads((BASE_EXP / "config.json").read_text())
    if value["experiment"] != "exp010" or value["state"] != "execution_active":
        raise RuntimeError("EXP010 config is not the committed active execution specification")
    return value


def ledger(stage: str, status: str, **extra: Any) -> None:
    path = EXP / "manifests/events.jsonl"
    path.parent.mkdir(parents=True, exist_ok=True)
    record = {"timestamp_utc": now(), "stage": stage, "status": status, "git_head": git_head(), **extra}
    if os.getenv("SLURM_JOB_ID"):
        record["slurm_job_id"] = os.environ["SLURM_JOB_ID"]
    with path.open("a") as stream:
        stream.write(json.dumps(record, sort_keys=True, default=str) + "\n")


def _parent_check(spec: dict[str, Any]) -> dict[str, Any]:
    b = json.loads((ROOT / spec["baseline"]["b_manifest"]).read_text())
    g = json.loads((ROOT / spec["baseline"]["g_manifest"]).read_text())
    checks = {
        "b_notebook": Path(b["notebook_path"]),
        "g_notebook": Path(g["notebook_path"]),
    }
    actual = {name: sha256(path) for name, path in checks.items()}
    if actual["b_notebook"] != spec["baseline"]["g_notebook_sha256"].replace(spec["baseline"]["g_notebook_sha256"], b["notebook_sha256"]):
        raise RuntimeError("EXP008 notebook hash does not match its frozen champion manifest")
    if actual["g_notebook"] != spec["baseline"]["g_notebook_sha256"]:
        raise RuntimeError("EXP009 G notebook hash does not match config")
    if g["public_score"] != spec["baseline"]["g_score"] or g["submission_id"] != spec["baseline"]["g_submission_id"]:
        raise RuntimeError("G champion score or submission changed")
    return {"b": b, "g": g, "notebook_hashes": actual}


def preflight(_: argparse.Namespace) -> dict[str, Any]:
    spec = config()
    import xgboost
    from casmi_exp001.normalization import require_official_rdkit_version
    require_official_rdkit_version()
    # xgboost's pairwise objective and staged prediction are both used below.
    from xgboost import XGBRanker
    fixture = np.array([[0.0], [1.0], [0.1], [0.9]], dtype=np.float32)
    model = XGBRanker(objective="rank:pairwise", n_estimators=2, tree_method="hist", device="cpu", n_jobs=1,
                      lambdarank_pair_method="mean", lambdarank_num_pair_per_sample=1, random_state=1)
    model.fit(fixture, np.array([0, 1, 0, 1]), group=[2, 2])
    prefixes = [model.predict(fixture, iteration_range=(0, trees)) for trees in (1, 2)]
    if len(prefixes) != 2 or not np.isfinite(prefixes[-1]).all():
        raise RuntimeError("XGBoost rank:pairwise staged-prediction fixture failed")
    parent = _parent_check(spec)
    result = {"stage": "preflight", "created_utc": now(), "git_head": git_head(), "python": sys.version,
              "platform": platform.platform(), "xgboost": xgboost.__version__, "parent": parent,
              "fixture": {"groups": [2, 2], "staged_prefixes": len(prefixes)},
              "limits": spec["limits"], "private_root": str(PRIVATE)}
    atomic_json(EXP / "manifests/preflight.json", result)
    return result


def _exposures() -> tuple[set[str], dict[str, int]]:
    import pyarrow.parquet as pq
    result: set[str] = set()
    counts: dict[str, int] = {}
    # Existing helper includes documented EXP001/002/003 and manual exposure.
    from experiments.exp004.casmi_exp004.run import _prior_exposures
    old, old_counts = _prior_exposures()
    result |= old; counts.update({f"exp004_prior_{k}": int(v) for k, v in old_counts.items()})
    for name, path in {
        "exp004_assignments": "/mnt/weka/mbedrosian/data/enveda-casmi-2026/CASMI_Experiment_004/splits/assignments.parquet",
        "exp004_np": "/mnt/weka/mbedrosian/data/enveda-casmi-2026/CASMI_Experiment_004/wrapup/np_assignments.parquet",
        "exp009_adaptation": "/mnt/weka/mbedrosian/data/enveda-casmi-2026/CASMI_Experiment_009/adaptation/split_rows.parquet",
    }.items():
        values = {str(item) for item in pq.read_table(path, columns=["identity"]).column("identity").to_pylist()}
        counts[name] = len(values); result |= values
    if EXP != BASE_EXP:
        # The original EXP010 development and confirmation panels were opened
        # by the result review.  Correction selection must reserve fresh panels
        # without treating the original training set as automatically exposed.
        original = Path("/mnt/weka/mbedrosian/data/enveda-casmi-2026/CASMI_Experiment_010/execution/assignments.parquet")
        values = {str(item) for item in pq.read_table(original, columns=["identity", "cohort"]).to_pandas().query("cohort in ['development', 'confirmation']").identity}
        counts["exp010_opened_development_confirmation"] = len(values)
        result |= values
    counts["union"] = len(result)
    return result, counts


def _source_balanced(records: list[dict[str, Any]], amount: int, label: str, seed: int) -> list[dict[str, Any]]:
    grouped: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for row in records:
        grouped[str(row["query_source"])].append(row)
    for source, values in grouped.items():
        values.sort(key=lambda row: (hashlib.sha256(f"exp010|{seed}|{label}|{source}|{row['identity']}".encode()).hexdigest(), str(row["identity"])))
    cursors = {source: 0 for source in grouped}; out: list[dict[str, Any]] = []
    while len(out) < amount:
        progressed = False
        for source in sorted(grouped):
            if len(out) == amount:
                break
            if cursors[source] < len(grouped[source]):
                out.append(grouped[source][cursors[source]]); cursors[source] += 1; progressed = True
        if not progressed:
            break
    return out


def split(_: argparse.Namespace) -> dict[str, Any]:
    if not (EXP / "manifests/preflight.json").exists():
        raise RuntimeError("preflight must complete before split")
    import pyarrow as pa
    import pyarrow.parquet as pq
    from casmi_exp001 import audit
    spec = config(); frozen = audit.require_validated_audit(ROOT)
    identities = audit._read_identity_rows(ROOT / frozen["paths"]["identity_index"])
    metadata_path = ROOT / frozen["paths"]["row_metadata"]
    sources = audit._select_source_records(identities, audit._metadata_pair_summary(metadata_path), spec["cohorts"]["seed"])
    exposed, exposure_counts = _exposures()
    eligible = [row for row in sources if str(row["identity"]) not in exposed]
    selected: dict[str, list[dict[str, Any]]] = {}
    used: set[str] = set()
    for name, target in (("training", spec["cohorts"]["targets"]["training"]), ("development", spec["cohorts"]["targets"]["development"]), ("confirmation", spec["cohorts"]["targets"]["confirmation"])):
        rows = _source_balanced([row for row in eligible if str(row["identity"]) not in used], int(target), name, spec["cohorts"]["seed"])
        selected[name] = rows; used |= {str(row["identity"]) for row in rows}
        if name in {"development", "confirmation"} and len(rows) < spec["cohorts"][f"min_{name}"]:
            raise RuntimeError(f"only {len(rows)} fresh {name} identities; below frozen minimum")
    pairs = {(str(row["identity"]), str(row["query_source"])) for values in selected.values() for row in values}
    candidate_rows = audit._read_selected_metadata(metadata_path, pairs)
    query_rows: list[dict[str, Any]] = []
    for cohort, rows in selected.items():
        for row in rows:
            group, retained, details = audit._choose_query_group(candidate_rows[(str(row["identity"]), str(row["query_source"]))], spec["cohorts"]["max_local_views"])
            for rank, view in enumerate(retained):
                query_rows.append({"cohort": cohort, "identity": row["identity"], "query_source": row["query_source"], "row_index": view["row_index"], "content_hash": view["content_hash"], "view_rank": rank, "group_key": group, **details})
    output = PRIVATE / "splits"; output.mkdir(parents=True, exist_ok=True)
    assignments = [dict(row, cohort=cohort) for cohort, rows in selected.items() for row in rows]
    assignment_path, query_path = output / "assignments.parquet", output / "query_spectra.parquet"
    pq.write_table(pa.Table.from_pylist(assignments), assignment_path, compression="zstd")
    pq.write_table(pa.Table.from_pylist(query_rows), query_path, compression="zstd")
    result = {"stage": "split", "created_utc": now(), "git_head": git_head(), "audit_key": frozen["audit_key"],
              "exposure_counts": exposure_counts, "unknown_frozen_model_exposure": "EXP008 public fitted-asset memberships unavailable; not reconstructed",
              "counts": {key: len(value) for key, value in selected.items()},
              "source_counts": {key: dict(Counter(str(row["query_source"]) for row in value)) for key, value in selected.items()},
              "assignments": {"path": str(assignment_path), "sha256": sha256(assignment_path)},
              "query_spectra": {"path": str(query_path), "sha256": sha256(query_path)},
              "selection": "metadata-only deterministic source round-robin; no candidates or score fields read"}
    atomic_json(EXP / "manifests/split.json", result)
    return result


def profile(_: argparse.Namespace) -> dict[str, Any]:
    if not (EXP / "manifests/split.json").exists():
        raise RuntimeError("split must complete before profile")
    completed = EXP / "manifests/profile_completion.json"
    if completed.exists():
        return json.loads(completed.read_text())
    split_receipt = json.loads((EXP / "manifests/split.json").read_text())
    # No outcome is read: launch the frozen-parent harness before deciding whether
    # any B/G feature cache fits the configured resource ceiling.
    result = {"stage": "profile", "created_utc": now(), "git_head": git_head(), "status": "parent_profile_required",
              "profile_queries": config()["cohorts"]["profile_queries"], "stress_queries": config()["cohorts"]["stress_queries"],
              "frozen_split_sha256": sha256(EXP / "manifests/split.json"), "counts": split_receipt["counts"],
              "decision": "do not start feature extraction until profile_parent records standard and stress B/G runtime/RAM"}
    atomic_json(EXP / "manifests/profile.json", result)
    return result


def _load_features() -> tuple[dict[str, Any], list[dict[str, Any]]]:
    receipt_path = PRIVATE / "features/receipt.json"; rows_path = PRIVATE / "features/rows.jsonl"
    if not receipt_path.is_file() or not rows_path.is_file():
        raise RuntimeError("actual B/G feature extraction cache missing; run scripts/extract_features.py under a GPU allocation")
    receipt = json.loads(receipt_path.read_text())
    if receipt.get("schema_version") != config()["features"]["schema_version"] or receipt.get("rows_sha256") != sha256(rows_path):
        raise RuntimeError("feature receipt/schema/hash mismatch")
    rows = [json.loads(line) for line in rows_path.read_text().splitlines() if line]
    return receipt, rows


def _load_queries(receipt: dict[str, Any]) -> list[dict[str, Any]]:
    path = PRIVATE / "features/queries.jsonl"
    if not path.is_file() or receipt.get("queries_sha256") != sha256(path):
        raise RuntimeError("query manifest missing or hash mismatch")
    return [json.loads(line) for line in path.read_text().splitlines() if line]


def features(_: argparse.Namespace) -> dict[str, Any]:
    receipt, rows = _load_features(); expected = config()["features"]["ordered_names"]
    queries = _load_queries(receipt)
    for row in rows:
        if list(row.get("feature", {})) != expected:
            raise RuntimeError("feature order/schema mismatch")
        if any(name in row["feature"] for name in config()["features"]["prohibited"]):
            raise RuntimeError("label or identity metadata leaked into feature cache row")
    result = {"stage": "features", "created_utc": now(), "git_head": git_head(), "feature_receipt": receipt,
              "rows": len(rows), "queries": len(queries), "schema": expected, "cache_sha256": sha256(PRIVATE / "features/rows.jsonl")}
    atomic_json(EXP / "manifests/features.json", result); return result


def fit(_: argparse.Namespace) -> dict[str, Any]:
    if not (EXP / "manifests/features.json").exists():
        raise RuntimeError("features must validate before fit")
    import xgboost as xgb
    from casmi_exp010.scoring import c_order, choose_prefix, group_weights, reciprocal_rank
    receipt, rows = _load_features(); queries = _load_queries(receipt); names = config()["features"]["ordered_names"]
    train = [r for r in rows if r["cohort"] == "training" and r["supported"] and r["answer_in_supported"] and r["candidate_count"] > 1]
    train_ids = {r["identity"] for r in train}
    if len(train_ids) < config()["cohorts"]["min_informative_training_identities"]:
        raise RuntimeError(f"only {len(train_ids)} informative training identities; frozen stop")
    train.sort(key=lambda r: (r["identity"], r["regime"], r["g_position"]))
    groups = []
    for key, values in __import__("itertools").groupby(train, key=lambda r: (r["identity"], r["regime"])):
        groups.append(list(values))
    matrix = np.asarray([[float(row["feature"][name]) for name in names] for row in train], np.float32)
    labels = np.asarray([int(row["answer"]) for row in train], np.int32)
    weights = group_weights([{k: v for k, v in group[0].items() if k in {"query_source", "identity", "regime"}} for group in groups for _ in [0]])
    group_sizes = [len(group) for group in groups]
    spec = config()["model"]
    model = xgb.XGBRanker(objective=spec["objective"], tree_method=spec["tree_method"], device=spec["device"], max_depth=spec["max_depth"],
                           learning_rate=spec["learning_rate"], n_estimators=spec["n_estimators"], reg_lambda=spec["reg_lambda"], min_child_weight=spec["min_child_weight"],
                           subsample=spec["subsample"], colsample_bytree=spec["colsample_bytree"], n_jobs=spec["n_jobs"], random_state=spec["random_state"],
                           lambdarank_pair_method=spec["lambdarank_pair_method"], lambdarank_num_pair_per_sample=spec["lambdarank_num_pair_per_sample"])
    # XGBoost ranking weights are one weight per query group, not per candidate row.
    model.fit(matrix, labels, group=group_sizes, sample_weight=weights)
    development = [r for r in rows if r["cohort"] == "development"]
    by_query: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for row in development: by_query[str(row["query_id"])].append(row)
    development_matrix = np.asarray([[float(row["feature"][name]) for name in names] for row in development], np.float32)
    all_predictions: dict[int, dict[str, dict[str, float]]] = {}
    for trees in config()["selection"]["tree_prefixes"]:
        values = model.predict(development_matrix, iteration_range=(0, trees)); pointer = 0; current: dict[str, dict[str, float]] = {}
        for query, group in by_query.items():
            current[query] = {str(row["candidate"]): float(values[pointer + i]) for i, row in enumerate(group)}; pointer += len(group)
        all_predictions[trees] = current
    evaluation = []
    for query in queries:
        if query["cohort"] != "development":
            continue
        group = by_query.get(str(query["query_id"]), [])
        evaluation.append({"query_id": query["query_id"], "query_source": query["query_source"],
                           "g_order": query["g_order"], "b_order": query["b_order"],
                           "supported": [r["candidate"] for r in group if r["supported"]],
                           "answer_identity": query["answer_identity"]})
    chosen, prefix_scores = choose_prefix(evaluation, all_predictions, config()["selection"]["tree_prefixes"])
    output = PRIVATE / "model"; output.mkdir(parents=True, exist_ok=True); model_path = output / "ranker.json"; model.save_model(model_path)
    prediction_path = output / "development_predictions.json"; atomic_json(prediction_path, all_predictions[chosen])
    result = {"stage": "fit", "created_utc": now(), "git_head": git_head(), "xgboost": xgb.__version__, "informative_training_identities": len(train_ids), "fit_groups": len(groups),
              "selected_trees": chosen, "development_source_macro_mrr": prefix_scores, "model": {"path": str(model_path), "sha256": sha256(model_path)}, "predictions": {"path": str(prediction_path), "sha256": sha256(prediction_path)}, "feature_receipt": receipt}
    atomic_json(EXP / "manifests/fit.json", result); return result


STAGES = {"preflight": preflight, "split": split, "profile": profile, "features": features, "fit": fit}

def main() -> None:
    parser = argparse.ArgumentParser(); parser.add_argument("--stage", choices=sorted(STAGES), required=True); args = parser.parse_args()
    try:
        result = STAGES[args.stage](args); ledger(args.stage, "completed", manifest_sha256=sha256(EXP / "manifests" / f"{args.stage}.json")); print(json.dumps(result, indent=2, default=str))
    except Exception as exc:
        ledger(args.stage, "failed", error=repr(exc)); raise

if __name__ == "__main__": main()
