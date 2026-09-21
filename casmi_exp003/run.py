"""Fail-closed stage runner for CASMI Experiment 003."""
from __future__ import annotations

import argparse
from collections import Counter
import hashlib
import json
import os
import platform
from pathlib import Path
import shutil
import subprocess
import sys
from typing import Any

import numpy as np

from casmi_exp001 import audit as old_audit
from casmi_exp001 import data as old_data
from casmi_exp001.adducts import REQUIRED_ADDUCTS
from casmi_exp001.normalization import require_official_rdkit_version
from casmi_exp001.util import atomic_json, config_hash, sha256_file, utc_now
from .shared import FEATURE_NAMES, usable_views


class Exp003Error(RuntimeError):
    pass


def load_config(path: Path) -> dict[str, Any]:
    import yaml
    config = yaml.safe_load(path.read_text())
    if not isinstance(config, dict) or config.get("experiment_id") != "casmi-exp003":
        raise Exp003Error("Not an EXP003 configuration")
    if config.get("implementation_status") != "frozen-before-prediction":
        raise Exp003Error("EXP003 protocol is not frozen")
    if config["features"]["dimension"] != 25 or len(FEATURE_NAMES) != 25:
        raise Exp003Error("Shared feature contract must contain exactly 25 columns")
    if not config["models"]["fit_u3_only"] or not config["runtime"]["no_approximate_index_or_candidate_cap"]:
        raise Exp003Error("EXP003 scope guard failed")
    return config


def root(config: dict[str, Any]) -> Path:
    return Path(config["paths"]["repo_root"]).resolve()


def outroot(config: dict[str, Any]) -> Path:
    return Path(config["paths"]["output_data_root"]).resolve()


def manifest(config: dict[str, Any], name: str) -> Path:
    return root(config) / config["paths"]["manifests"] / name


def record(config: dict[str, Any], stage: str, status: str, **values: Any) -> None:
    path = root(config) / config["paths"]["ledger"]
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("a", encoding="utf-8") as handle:
        handle.write(json.dumps({"timestamp_utc": utc_now(), "stage": stage, "status": status, **values}, sort_keys=True, default=str) + "\n")


def _git_head(config: dict[str, Any]) -> str:
    return subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=root(config), text=True).strip()


def _exp002_model_paths(config: dict[str, Any]) -> dict[str, Path]:
    base = Path(config["paths"]["exp002_data_root"]) / "models"
    return {"A": base / "author_derived.joblib", "H2": base / "full_hard_negative.joblib", "U2": base / "full_uniform.joblib"}


def stage_preflight(config: dict[str, Any], config_path: Path) -> dict[str, Any]:
    require_official_rdkit_version()
    repo = root(config)
    output = outroot(config)
    output.mkdir(parents=True, exist_ok=True)
    expected = {"A": config["models"]["frozen_author_sha256"], "H2": config["models"]["frozen_h2_sha256"], "U2": config["models"]["frozen_u2_sha256"]}
    checked: dict[str, dict[str, Any]] = {}
    for name, path in _exp002_model_paths(config).items():
        actual = sha256_file(path)
        if actual != expected[name]:
            raise Exp003Error(f"Frozen {name} hash mismatch")
        checked[name] = {"path": str(path), "sha256": actual, "bytes": path.stat().st_size}
    encoder = repo / config["features"]["encoder_checkpoint"]
    encoder_hash = sha256_file(encoder)
    if encoder_hash != config["features"]["encoder_sha256"]:
        raise Exp003Error("Frozen encoder hash mismatch")
    data_manifest = json.loads((repo / "manifests/data_manifest.json").read_text())
    immutable = []
    for item in data_manifest["records"]:
        path = Path(item["path"])
        if path.is_file() and item.get("sha256"):
            actual = sha256_file(path)
            if actual != item["sha256"]:
                raise Exp003Error(f"Immutable release hash mismatch: {path}")
            immutable.append({"role": item.get("role"), "path": str(path), "sha256": actual, "bytes": path.stat().st_size})
    free_gib = shutil.disk_usage(output).free / 1024**3
    if free_gib < config["resources"]["min_free_disk_gib"]:
        raise Exp003Error("Insufficient free artifact storage")
    payload = {
        "stage": "preflight", "created_utc": utc_now(), "config_sha256": config_hash(config_path),
        "git_head": _git_head(config), "python": sys.version, "platform": platform.platform(),
        "models": checked, "encoder": {"path": str(encoder), "sha256": encoder_hash},
        "immutable_release": immutable, "free_gib": free_gib,
        "remote_configured": bool(subprocess.check_output(["git", "remote"], cwd=repo, text=True).strip()),
    }
    atomic_json(manifest(config, "preflight.json"), payload)
    record(config, "preflight", "completed", manifest_sha256=sha256_file(manifest(config, "preflight.json")))
    return payload


def stage_shared_semantics_audit(config: dict[str, Any], config_path: Path) -> dict[str, Any]:
    if not manifest(config, "preflight.json").is_file():
        raise Exp003Error("Preflight must complete first")
    repo = root(config)
    exp2_audit = Path(config["paths"]["exp002_data_root"]) / "wrapup/adduct-parity-271944/adduct_parity.json"
    previous = json.loads(exp2_audit.read_text())
    roundtrips = []
    for spec in REQUIRED_ADDUCTS:
        neutral = 500.123456
        recovered = spec.neutral_mass(spec.precursor_mz(neutral))
        roundtrips.append({"adduct": spec.label, "absolute_error_da": abs(recovered - neutral)})
    if max(row["absolute_error_da"] for row in roundtrips) > 1e-9:
        raise Exp003Error("Official adduct round-trip audit failed")
    import pyarrow.parquet as pq
    test_path = next(Path(item["path"]) for item in json.loads((repo / "manifests/data_manifest.json").read_text())["records"]
                     if item.get("role") in {"official_dummy_test", "dummy_test_interface_only"})
    test = pq.read_table(test_path, columns=["adduct", "instrument_type", "ionization_mode"])
    payload = {
        "stage": "shared_semantics_audit", "created_utc": utc_now(),
        "historical_exp002_audit_path": str(exp2_audit), "historical_exp002_audit_sha256": sha256_file(exp2_audit),
        "historical_measured_mismatch": previous.get("aggregates", previous),
        "repair": "filter each invalid view with its metadata; anchor on first valid view and retain exact anchor adduct/polarity",
        "roundtrips": roundtrips,
        "dummy_interface": {
            "rows": test.num_rows,
            "adduct_counts": dict(sorted(Counter(map(str, test.column("adduct").to_pylist())).items())),
            "instrument_counts": dict(sorted(Counter(map(str, test.column("instrument_type").to_pylist())).items())),
            "polarity_counts": dict(sorted(Counter(map(str, test.column("ionization_mode").to_pylist())).items())),
        },
        "intentional_controls": ["same 25 features", "same P1 assets", "same 10/30 ppm windows", "same four evidence channels"],
        "unknowns": ["public encoder training identities", "author model exposure", "hidden evaluation novelty mixture"],
    }
    atomic_json(manifest(config, "shared_semantics_audit.json"), payload)
    record(config, "shared_semantics_audit", "completed", manifest_sha256=sha256_file(manifest(config, "shared_semantics_audit.json")))
    return payload


def stage_freeze_shared_pipeline(config: dict[str, Any], config_path: Path) -> dict[str, Any]:
    repo = root(config)
    files = [repo / "casmi_exp003/shared.py", repo / "configs/exp003.yaml", repo / "docs/EXP003_PROTOCOL.md"]
    if not manifest(config, "shared_semantics_audit.json").is_file():
        raise Exp003Error("Shared semantics audit must complete before freeze")
    payload = {"stage": "freeze_shared_pipeline", "created_utc": utc_now(), "git_head": _git_head(config),
               "files": {str(path.relative_to(repo)): sha256_file(path) for path in files},
               "feature_names": list(FEATURE_NAMES), "predictive_outcomes_opened": False}
    joined = json.dumps(payload["files"], sort_keys=True, separators=(",", ":"))
    payload["shared_pipeline_sha256"] = hashlib.sha256(joined.encode()).hexdigest()
    atomic_json(manifest(config, "shared_pipeline.json"), payload)
    record(config, "freeze_shared_pipeline", "completed", manifest_sha256=sha256_file(manifest(config, "shared_pipeline.json")))
    return payload


def _prior_blacklist(config: dict[str, Any]) -> tuple[set[str], dict[str, int]]:
    repo = root(config)
    from casmi_exp002.run import _old_blacklist
    exp1 = _old_blacklist(repo)
    import pyarrow.parquet as pq
    exp2_split = json.loads((repo / "manifests/exp002/splits.json").read_text())
    exp2 = set(map(str, pq.read_table(exp2_split["assignments_path"], columns=["identity"]).column(0).to_pylist()))
    return exp1 | exp2, {"exp001_and_inspected": len(exp1), "exp002_assignments": len(exp2), "union": len(exp1 | exp2)}


def stage_inventory_and_split(config: dict[str, Any], config_path: Path) -> dict[str, Any]:
    if not manifest(config, "shared_pipeline.json").is_file():
        raise Exp003Error("Shared pipeline must be frozen before cohort selection")
    import pyarrow as pa
    import pyarrow.parquet as pq
    repo = root(config)
    audit = old_audit.require_validated_audit(repo)
    identities = old_audit._read_identity_rows(Path(audit["paths"]["identity_index"]))
    pairs = old_audit._metadata_pair_summary(Path(audit["paths"]["row_metadata"]))
    usable = old_audit._select_source_records(identities, pairs, int(config["seed"]))
    blacklist, blacklist_counts = _prior_blacklist(config)
    remaining = [row for row in usable if row["identity"] not in blacklist]
    test_like = [row for row in remaining if bool(row.get("is_np"))]
    broad = [row for row in remaining if not bool(row.get("is_np"))]
    # Freeze all available source-metadata-defined NP identities (250 at preflight)
    # across development/confirmation, then fill the primary cohorts broadly.
    test_dev_n = min(len(test_like), round(len(test_like) * config["cohorts"]["development_target"] /
                                           (config["cohorts"]["development_target"] + config["cohorts"]["confirmation_target"])))
    dev_np = old_data._stratified_take(test_like, test_dev_n, int(config["seed"]), "exp003-testlike-development")
    used = {row["identity"] for row in dev_np}
    conf_np = [row for row in test_like if row["identity"] not in used]
    dev_fill = old_data._stratified_take(broad, config["cohorts"]["development_target"] - len(dev_np), int(config["seed"]), "exp003-broad-development")
    used |= {row["identity"] for row in dev_fill}
    conf_fill = old_data._stratified_take([row for row in broad if row["identity"] not in used], config["cohorts"]["confirmation_target"] - len(conf_np), int(config["seed"]), "exp003-broad-confirmation")
    development, confirmation = dev_np + dev_fill, conf_np + conf_fill
    if len(development) != config["cohorts"]["development_target"] or len(confirmation) != config["cohorts"]["confirmation_target"]:
        raise Exp003Error("Could not freeze requested fresh cohort sizes")
    if {row["identity"] for row in development} & {row["identity"] for row in confirmation}:
        raise Exp003Error("Fresh development/confirmation overlap")
    exp2_split = json.loads((repo / "manifests/exp002/splits.json").read_text())
    old_assignments = pq.read_table(exp2_split["assignments_path"]).to_pylist()
    old_queries = pq.read_table(exp2_split["query_spectra_path"]).to_pylist()
    training = [row for row in old_assignments if row["cohort"] == "training"]
    training_ids = {str(row["identity"]) for row in training}
    if training_ids & ({row["identity"] for row in development} | {row["identity"] for row in confirmation}):
        raise Exp003Error("Reused training collides with fresh evaluation")
    selected = [{**row, "cohort": "development", "test_like": bool(row.get("is_np"))} for row in development]
    selected += [{**row, "cohort": "confirmation", "test_like": bool(row.get("is_np"))} for row in confirmation]
    chosen = old_audit._read_selected_metadata(Path(audit["paths"]["row_metadata"]), {(row["identity"], row["query_source"]) for row in selected})
    new_assignments: list[dict[str, Any]] = []
    new_queries: list[dict[str, Any]] = []
    view_audit: list[dict[str, Any]] = []
    for row in selected:
        group, retained, _ = old_audit._choose_query_group(chosen[(row["identity"], row["query_source"])], int(config["cohorts"]["max_query_views"]))
        new_assignments.append({"identity": row["identity"], "cohort": row["cohort"], "query_source": row["query_source"],
                                "neutral_mass": row["neutral_mass"], "views_retained": len(retained), "query_group_key": group,
                                "test_like": row["test_like"]})
        new_queries.extend({"identity": row["identity"], "cohort": row["cohort"], "query_source": row["query_source"],
                            "row_index": int(item["row_index"]), "view_rank": rank, "content_hash": item["content_hash"]}
                           for rank, item in enumerate(retained))
        view_audit.append({"identity": row["identity"], "cohort": row["cohort"], "test_like": row["test_like"], "views": len(retained)})
    assignments = [{**row, "test_like": False} for row in training] + new_assignments
    queries = [row for row in old_queries if row["cohort"] == "training"] + new_queries
    destination = outroot(config) / "splits"
    destination.mkdir(parents=True, exist_ok=True)
    pa.parquet.write_table(pa.Table.from_pylist(assignments), destination / "assignments.parquet", compression="zstd")
    pa.parquet.write_table(pa.Table.from_pylist(queries), destination / "query_spectra.parquet", compression="zstd")
    payload = {
        "stage": "inventory_and_split", "created_utc": utc_now(), "seed": config["seed"],
        "blacklist": blacklist_counts, "remaining_eligible": len(remaining), "available_test_like_np": len(test_like),
        "counts": {"training_reused": len(training), "development": len(development), "confirmation": len(confirmation),
                   "development_test_like": sum(row["test_like"] for row in new_assignments if row["cohort"] == "development"),
                   "confirmation_test_like": sum(row["test_like"] for row in new_assignments if row["cohort"] == "confirmation")},
        "source_counts": dict(sorted(Counter(row["query_source"] for row in selected).items())),
        "polarity_counts": dict(sorted(Counter(str(row.get("polarity")) for row in selected).items())),
        "view_bin_counts": dict(sorted(Counter(str(row.get("view_bin")) for row in selected).items())),
        "assignments_path": str(destination / "assignments.parquet"), "assignments_sha256": sha256_file(destination / "assignments.parquet"),
        "query_spectra_path": str(destination / "query_spectra.parquet"), "query_spectra_sha256": sha256_file(destination / "query_spectra.parquet"),
        "confirmation_sealed": True, "selection_used_answer_survival": False,
        "limitation": "Only source-metadata-defined natural-product eligibility was available before hydration; the primary cohorts are broader and the test-like subset is reported separately.",
    }
    atomic_json(manifest(config, "inventory_and_split.json"), payload)
    record(config, "inventory_and_split", "completed", manifest_sha256=sha256_file(manifest(config, "inventory_and_split.json")))
    return payload


STAGES = {
    "preflight": stage_preflight,
    "shared_semantics_audit": stage_shared_semantics_audit,
    "freeze_shared_pipeline": stage_freeze_shared_pipeline,
    "inventory_and_split": stage_inventory_and_split,
}


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--stage", choices=sorted(STAGES), required=True)
    parser.add_argument("--config", type=Path, default=Path("configs/exp003.yaml"))
    args = parser.parse_args()
    config = load_config(args.config)
    try:
        value = STAGES[args.stage](config, args.config)
        print(json.dumps({"stage": args.stage, "status": "completed", "summary": value}, default=str))
    except Exception as exc:
        record(config, args.stage, "failed", error=f"{type(exc).__name__}: {exc}")
        raise


if __name__ == "__main__":
    main()
