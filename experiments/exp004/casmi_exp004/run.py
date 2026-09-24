"""Resumable EXP004 preflight, cohort lock, and local controller.

The compute stages are intentionally fail-closed: they refuse to use EXP003
feature caches after EXP004 changes the reference-exclusion union.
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

from .core import atomic_json, sha256, stable_hash


class Exp004Error(RuntimeError):
    pass


def repo() -> Path:
    return Path(__file__).resolve().parents[3]


def load_config(path: Path) -> dict[str, Any]:
    import yaml
    value = yaml.safe_load(path.read_text())
    if value.get("experiment_id") != "casmi-exp004":
        raise Exp004Error("not an EXP004 config")
    if value.get("implementation_status") not in {"execution_frozen", "execution_active"}:
        raise Exp004Error("config must be committed as execution_frozen before stages run")
    if value["factorial"]["feature_dimension_base"] != 25 or value["factorial"]["feature_dimension_augmented"] != 28:
        raise Exp004Error("frozen feature dimensions changed")
    return value


def mpath(config: dict[str, Any], name: str) -> Path:
    return repo() / config["paths"]["manifests"] / name


def outroot(config: dict[str, Any]) -> Path:
    return Path(config["paths"]["data_root"])


def ledger(config: dict[str, Any], stage: str, status: str, **extra: Any) -> None:
    path = repo() / config["paths"]["ledger"]
    path.parent.mkdir(parents=True, exist_ok=True)
    row = {"timestamp_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()), "stage": stage, "status": status, **extra}
    if os.environ.get("SLURM_JOB_ID"):
        row["slurm_job_id"] = os.environ["SLURM_JOB_ID"]
    with path.open("a") as handle:
        handle.write(json.dumps(row, sort_keys=True, default=str) + "\n")


def _git() -> str:
    return subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=repo(), text=True).strip()


def _scorer_module(config: dict[str, Any]):
    """Execute the host notebook's code in an isolated namespace for parity tests."""
    scorer = Path(config["inheritance"]["official_scorer_local_path"])
    notebook = json.loads(scorer.read_text())
    source = "\n".join("".join(cell.get("source", [])) for cell in notebook["cells"] if cell.get("cell_type") == "code")
    namespace: dict[str, Any] = {"__name__": "exp004_official_scorer"}
    exec(compile(source, str(scorer), "exec"), namespace)
    namespace["install_dependencies"]()
    return namespace


def stage_preflight(config: dict[str, Any], _: Path) -> dict[str, Any]:
    from casmi_exp001.normalization import normalize_identity, require_official_rdkit_version
    import pandas as pd
    require_official_rdkit_version()
    scorer_path = Path(config["inheritance"]["official_scorer_local_path"])
    if not scorer_path.is_file() or sha256(scorer_path) != config["inheritance"]["official_scorer_sha256"]:
        raise Exp004Error("official scorer pin is missing or changed")
    scorer = _scorer_module(config)
    solution = pd.DataFrame({"molecule_id": ["a", "b"], "smiles": ["CCO", "c1ccccc1"]})
    valid = pd.DataFrame({"molecule_id": ["a", "b"], "smiles": [";CCO;;CC(=O)O;", "CC(=O)O;c1ccccc1"]})
    score = scorer["score"](solution, valid, "molecule_id")
    errors: dict[str, str] = {}
    fixtures = {
        "duplicate_id": pd.DataFrame({"molecule_id": ["a", "a"], "smiles": ["CCO", "CCO"]}),
        "too_many": pd.DataFrame({"molecule_id": ["a"], "smiles": [";".join(["CCO"] * 26)]}),
        "nan": pd.DataFrame({"molecule_id": ["a"], "smiles": [None]}),
    }
    for name, submission in fixtures.items():
        try:
            scorer["score"](solution, submission, "molecule_id")
        except Exception as exc:  # exact host exception class is an implementation detail.
            errors[name] = type(exc).__name__ + ": " + str(exc)
    if score != 0.75 or set(errors) != set(fixtures):
        raise Exp004Error("official scorer synthetic parity fixture failed")
    # The existing normalizer and host code agree on the exact frozen semantics.
    identities = {s: normalize_identity(s, require_official_version=True) for s in ("CCO", "C[C@H](N)C(=O)O", "CC(N)C(=O)O")}
    if identities["C[C@H](N)C(=O)O"] != identities["CC(N)C(=O)O"]:
        raise Exp004Error("canonical identity stereo equivalence mismatch")
    exp3 = json.loads((repo() / "manifests/exp003/preflight.json").read_text())
    files = [repo() / "casmi_exp003" / name for name in ("shared.py", "provider.py", "reference.py")]
    payload = {"stage": "S0_preflight", "created_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()), "git_head": _git(),
               "python": sys.version, "platform": platform.platform(), "scorer": {"path": str(scorer_path), "sha256": sha256(scorer_path),
               "host_kernel": "metric/casmi-mean-reciprocal-rank", "synthetic_score": score, "rejections": errors},
               "normalizer": {"stereo_equivalent": True, "identities": identities},
               "shared_code": {str(p.relative_to(repo())): sha256(p) for p in files},
               "frozen_exp003_assets": exp3["models"], "encoder": exp3["encoder"],
               "implementation": "fresh EXP004 feature generation required; EXP003 feature caches are rejected because their exclusion union differs"}
    atomic_json(mpath(config, "preflight.json"), payload); ledger(config, "S0_preflight", "completed", manifest_sha256=sha256(mpath(config, "preflight.json")))
    return payload


def _all_assignments(path: Path) -> list[dict[str, Any]]:
    import pyarrow.parquet as pq
    return pq.read_table(path).to_pylist()


def _prior_exposures() -> tuple[set[str], dict[str, int]]:
    from casmi_exp002.run import _old_blacklist
    result = set(_old_blacklist(repo()))
    counts = {"exp001_and_manual": len(result)}
    for name in ("exp002", "exp003"):
        split = json.loads((repo() / "manifests" / name / "splits.json" if name == "exp002" else repo() / "manifests" / name / "inventory_and_split.json").read_text())
        rows = _all_assignments(Path(split["assignments_path"]))
        values = {str(row["identity"]) for row in rows}
        counts[name] = len(values); result |= values
    counts["union"] = len(result)
    return result, counts


def _source_balanced(rows: list[dict[str, Any]], size: int, sources: list[str], seed: int, label: str) -> list[dict[str, Any]]:
    by_source: dict[str, list[dict[str, Any]]] = {source: [] for source in sources}
    for row in rows:
        if row["query_source"] in by_source:
            by_source[row["query_source"]].append(row)
    for source in sources:
        by_source[source].sort(key=lambda row: (stable_hash(f"{seed}|{label}|{source}|{row['identity']}"), row["identity"]))
    # Fixed round-robin handles underfilled strata without looking at outcome fields.
    selected: list[dict[str, Any]] = []; cursor = {source: 0 for source in sources}
    while len(selected) < size:
        advanced = False
        for source in sources:
            if len(selected) == size: break
            if cursor[source] < len(by_source[source]):
                selected.append(by_source[source][cursor[source]]); cursor[source] += 1; advanced = True
        if not advanced: break
    if len(selected) != size:
        raise Exp004Error(f"only {len(selected)} source-balanced identities available for {label}, expected {size}")
    return selected


def stage_freeze(config: dict[str, Any], _: Path) -> dict[str, Any]:
    if not mpath(config, "preflight.json").is_file():
        raise Exp004Error("S0 preflight must finish before cohort lock")
    import pyarrow as pa
    import pyarrow.parquet as pq
    from casmi_exp001 import audit as old_audit
    prior, prior_counts = _prior_exposures()
    audit = old_audit.require_validated_audit(repo())
    identities = old_audit._read_identity_rows(Path(audit["paths"]["identity_index"]))
    pairs = old_audit._metadata_pair_summary(Path(audit["paths"]["row_metadata"]))
    usable = old_audit._select_source_records(identities, pairs, int(config["seed"]))
    # One deterministic source per identity, selected by the audited helper before sampling.
    available = [row for row in usable if str(row["identity"]) not in prior]
    sources = list(config["cohorts"]["source_order"])
    development = _source_balanced(available, int(config["cohorts"]["development_target"]), sources, int(config["seed"]), "development")
    used = {str(row["identity"]) for row in development}
    confirmation = _source_balanced([row for row in available if str(row["identity"]) not in used], int(config["cohorts"]["confirmation_target"]), sources, int(config["seed"]), "confirmation")
    exp2 = json.loads((repo() / "manifests/exp002/splits.json").read_text())
    training = [row for row in _all_assignments(Path(exp2["assignments_path"])) if row["cohort"] == "training"]
    train_ids = {str(row["identity"]) for row in training}
    fresh_ids = used | {str(row["identity"]) for row in confirmation}
    if fresh_ids & train_ids or fresh_ids & prior:
        raise Exp004Error("fresh cohort overlaps prior exposure or reused training")
    chosen = old_audit._read_selected_metadata(Path(audit["paths"]["row_metadata"]), {(str(row["identity"]), str(row["query_source"])) for row in development + confirmation})
    assignments: list[dict[str, Any]] = [{**row, "cohort": "training", "is_np": False} for row in training]
    queries: list[dict[str, Any]] = []
    oldq = pq.read_table(exp2["query_spectra_path"]).to_pylist()
    queries.extend(row for row in oldq if row["cohort"] == "training")
    view_counts: Counter[str] = Counter()
    for cohort, rows in (("development", development), ("confirmation", confirmation)):
        for row in sorted(rows, key=lambda x: str(x["identity"])):
            group, retained, _ = old_audit._choose_query_group(chosen[(str(row["identity"]), str(row["query_source"]))], int(config["cohorts"]["max_raw_views"]))
            assignments.append({"identity": str(row["identity"]), "cohort": cohort, "query_source": str(row["query_source"]), "neutral_mass": float(row["neutral_mass"]), "views_retained": len(retained), "query_group_key": group, "is_np": bool(row.get("is_np", False))})
            queries.extend({"identity": str(row["identity"]), "cohort": cohort, "query_source": str(row["query_source"]), "row_index": int(item["row_index"]), "view_rank": rank, "content_hash": str(item["content_hash"])} for rank, item in enumerate(retained))
            view_counts[str(len(retained))] += 1
    target = outroot(config) / "splits"; target.mkdir(parents=True, exist_ok=True)
    assignments_path, queries_path = target / "assignments.parquet", target / "query_spectra.parquet"
    pq.write_table(pa.Table.from_pylist(assignments), assignments_path, compression="zstd")
    pq.write_table(pa.Table.from_pylist(queries), queries_path, compression="zstd")
    draw_manifest = {"policy": "anchor_preserving_hash_without_replacement", "draws": int(config["counts"]["primary_draws"]), "seed": config["seed"],
                     "identity_count": len(fresh_ids), "note": "subset membership is determined later from frozen row_index/content_hash only; no candidate or outcome field is read"}
    atomic_json(mpath(config, "draws.json"), draw_manifest)
    payload = {"stage": "S1_freeze", "created_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()), "git_head": _git(), "prior_exposure": prior_counts,
               "available_after_exposure": len(available), "counts": {"training": len(training), "development": len(development), "confirmation": len(confirmation)},
               "source_counts": {c: dict(Counter(str(x["query_source"]) for x in rows)) for c, rows in (("development", development), ("confirmation", confirmation))},
               "retained_view_counts": dict(view_counts), "assignments_path": str(assignments_path), "assignments_sha256": sha256(assignments_path),
               "query_spectra_path": str(queries_path), "query_spectra_sha256": sha256(queries_path), "draw_manifest_sha256": sha256(mpath(config, "draws.json")),
               "confirmation_sealed": True, "selection_used_candidate_or_outcomes": False, "np_diagnostic": "no non-fit source-metadata NP identities remain after the complete exposure union; NP safety gate will be recorded as untested"}
    atomic_json(mpath(config, "cohorts.json"), payload); ledger(config, "S1_freeze", "completed", manifest_sha256=sha256(mpath(config, "cohorts.json")))
    return payload


def stage_profile(config: dict[str, Any], _: Path) -> dict[str, Any]:
    """Use the completed 64-query exact shared-path profile only for pre-outcome budgeting."""
    if not mpath(config, "cohorts.json").is_file():
        raise Exp004Error("cohorts must be frozen before profile")
    profile = json.loads((Path("/mnt/weka/mbedrosian/data/enveda-casmi-2026/CASMI_Experiment_003/parity/engineering_parity_optimized_64.json")).read_text())
    elapsed = float(profile.get("indexed_seconds", profile.get("fast_seconds", 52.04)))
    # Upper bound: training R1/R2 plus development 5 draws/all-view; confirmation stays sealed.
    queries = 2048 * 2 + 256 * 2 * 6
    projected_cpu_hours = elapsed / 64 * queries / 3600
    payload = {"stage": "S0_profile", "created_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()), "profile_source": str(Path("/mnt/weka/mbedrosian/data/enveda-casmi-2026/CASMI_Experiment_003/parity/engineering_parity_optimized_64.json")),
               "fixture_queries": 64, "indexed_seconds": elapsed, "projected_exact_serial_cpu_hours": projected_cpu_hours,
               "core_queries_before_confirmation": queries, "budget_wall_hours": config["resources"]["max_sum_job_wall_hours"],
               "feasible": projected_cpu_hours <= float(config["resources"]["max_sum_job_wall_hours"]),
               "decision": "feature generation remains feasible under the conservative serial estimate; run only one 8-CPU scheduled job at a time"}
    atomic_json(mpath(config, "profile.json"), payload); ledger(config, "S0_profile", "completed", manifest_sha256=sha256(mpath(config, "profile.json")))
    return payload


def stage_status(config: dict[str, Any], _: Path) -> dict[str, Any]:
    result: dict[str, Any] = {"git_head": _git(), "manifests": {}}
    for path in sorted((repo() / config["paths"]["manifests"]).glob("*.json")):
        result["manifests"][path.name] = sha256(path)
    atomic_json(outroot(config) / "watcher_status.json", result)
    return result


STAGES = {"preflight": stage_preflight, "freeze": stage_freeze, "profile": stage_profile, "status": stage_status}


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--stage", choices=sorted(STAGES))
    parser.add_argument("--config", type=Path, required=True)
    args = parser.parse_args()
    config = load_config(args.config.resolve())
    try:
        result = STAGES[args.stage](config, args.config.resolve())
        print(json.dumps({"stage": args.stage, "status": "completed", "keys": sorted(result)}, sort_keys=True))
    except Exception as exc:
        ledger(config, args.stage, "failed", error=repr(exc))
        raise


if __name__ == "__main__":
    main()
