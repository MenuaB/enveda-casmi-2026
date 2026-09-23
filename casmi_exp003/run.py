"""Fail-closed stage runner for CASMI Experiment 003."""
from __future__ import annotations

import argparse
from collections import Counter
import hashlib
import json
import os
import platform
import pickle
from pathlib import Path
import shutil
import subprocess
import sys
import time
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
    row = {"timestamp_utc": utc_now(), "stage": stage, "status": status, **values}
    if os.environ.get("SLURM_JOB_ID"):
        row["slurm_job_id"] = os.environ["SLURM_JOB_ID"]
    with path.open("a", encoding="utf-8") as handle:
        handle.write(json.dumps(row, sort_keys=True, default=str) + "\n")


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
    files = [repo / "casmi_exp003/shared.py", repo / "casmi_exp003/provider.py", repo / "casmi_exp003/reference.py",
             repo / "configs/exp003.yaml", repo / "docs/EXP003_PROTOCOL.md"]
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


def _candidate_pool(config: dict[str, Any]) -> dict[str, Any]:
    repo = root(config)
    base = repo / "data/external/public_analogue/2026-09-17/coconut_candidates"
    packed = np.load(base / "coco_fp.npy", mmap_mode="r")
    masses = np.load(base / "coco_mass.npy", mmap_mode="r")
    with (base / "coco_meta.pkl").open("rb") as handle:
        meta = pickle.load(handle)
    p0root = Path(config["paths"]["exp001_data_root"]) / "processed/analogue-p0-fp-13cc8a9da01b10a4da1ebc83"
    import pyarrow.parquet as pq
    p0meta = pq.read_table(p0root / "metadata.parquet").to_pylist()
    p0packed = np.load(p0root / "packed.npy", mmap_mode="r")
    snapshot = Path(config["paths"]["exp001_data_root"]) / "processed/audit-9423f90ec08b941a-e3ea00987d0c19b9/p0_source_snapshot.parquet"
    p0smiles = {str(row["identity"]): str(row["canonical_tautomer_smiles"])
                for row in pq.read_table(snapshot, columns=["identity", "canonical_tautomer_smiles"]).to_pylist()
                if row["canonical_tautomer_smiles"]}
    coconut_ids = np.asarray(meta["keys"], dtype=object)
    seen = set(coconut_ids.tolist())
    keep = [index for index, row in enumerate(p0meta) if row["identity"] not in seen and not seen.add(row["identity"])]
    fingerprints = np.concatenate([np.asarray(packed), np.asarray(p0packed[keep])])
    all_masses = np.concatenate([np.asarray(masses), np.asarray([p0meta[index]["neutral_mass"] for index in keep])])
    identities = np.concatenate([coconut_ids, np.asarray([p0meta[index]["identity"] for index in keep], object)])
    smiles = np.concatenate([np.asarray(meta["smiles"], dtype=object),
                             np.asarray([p0smiles.get(str(p0meta[index]["identity"]), "") for index in keep], dtype=object)])
    sources = np.empty(len(identities), dtype=object)
    sources[:len(coconut_ids)] = None
    for offset, index in enumerate(keep, start=len(coconut_ids)):
        sources[offset] = json.loads(p0meta[index]["sources_json"])
    if not np.all(smiles != "") or len(set(identities.tolist())) != len(identities):
        raise Exp003Error("Shared candidate representatives are incomplete or duplicated")
    order = np.argsort(all_masses, kind="mergesort")
    sorted_ids = identities[order]
    return {
        "packed": fingerprints[order], "mass": all_masses[order], "identity": sorted_ids,
        "smiles": smiles[order], "sources": sources[order], "nbits": int(meta["nbits"]),
        "identity_to_index": {str(identity): index for index, identity in enumerate(sorted_ids)},
        "hashes": {"coco_fp": sha256_file(base / "coco_fp.npy"), "coco_mass": sha256_file(base / "coco_mass.npy"),
                   "coco_meta": sha256_file(base / "coco_meta.pkl"), "p0_packed": sha256_file(p0root / "packed.npy")},
    }


def stage_assets(config: dict[str, Any], config_path: Path) -> dict[str, Any]:
    pool = _candidate_pool(config)
    payload = {"stage": "assets", "created_utc": utc_now(), "entries": len(pool["identity"]),
               "unique_identities": len(pool["identity_to_index"]), "nbits": pool["nbits"], "hashes": pool["hashes"],
               "representative_rule": config["semantics"]["candidate_representative"]}
    atomic_json(manifest(config, "assets.json"), payload)
    record(config, "assets", "completed", manifest_sha256=sha256_file(manifest(config, "assets.json")))
    return payload


def _query_rows(config: dict[str, Any], cohorts: set[str], *, identities: set[str] | None = None) -> list[dict[str, Any]]:
    import pyarrow.parquet as pq
    split = json.loads(manifest(config, "inventory_and_split.json").read_text())
    assignments = pq.read_table(split["assignments_path"]).to_pylist()
    selected = {str(row["identity"]) for row in assignments if row["cohort"] in cohorts}
    if identities is not None:
        selected &= identities
    requests = [row for row in pq.read_table(split["query_spectra_path"]).to_pylist()
                if str(row["identity"]) in selected and row["cohort"] in cohorts]
    by_index = {int(row["row_index"]): row for row in requests}
    data_manifest = json.loads((root(config) / "manifests/data_manifest.json").read_text())
    train_path = next(Path(row["path"]) for row in data_manifest["records"] if row.get("role") == "official_labeled_training")
    parquet = pq.ParquetFile(train_path)
    columns = ["precursor_mz", "adduct", "ms2_mzs", "ms2_normalized_intensities", "ingest_lib",
               "instrument_type", "collision_energy_ev", "ionization_mode"]
    result: list[dict[str, Any]] = []
    start = 0
    for group_index in range(parquet.num_row_groups):
        count = parquet.metadata.row_group(group_index).num_rows
        local = [index - start for index in by_index if start <= index < start + count]
        if local:
            values = parquet.read_row_group(group_index, columns=columns).take(np.asarray(local, dtype=np.int64)).to_pylist()
            for offset, value in zip(local, values, strict=True):
                result.append({**by_index[start + offset], **value})
        start += count
    if len(result) != len(requests):
        raise Exp003Error("Could not hydrate every frozen query view")
    return sorted(result, key=lambda row: (row["cohort"], row["identity"], row["view_rank"]))


def _collision_energy(values: list[object]) -> float:
    parsed: list[float] = []
    for value in values:
        try:
            array = np.asarray(value, dtype=float)
            parsed.extend(array[np.isfinite(array)].tolist())
        except (TypeError, ValueError):
            continue
    return float(np.median(parsed)) if parsed else 25.0


def stage_encoder_logits(config: dict[str, Any], config_path: Path, *, confirmation: bool = False) -> dict[str, Any]:
    if confirmation:
        selection = json.loads(manifest(config, "selection.json").read_text()) if manifest(config, "selection.json").is_file() else {}
        if selection.get("selected_arm") not in {"H2", "U3"}:
            raise Exp003Error("Confirmation remains sealed without an eligible frozen selection")
        cohorts = {"confirmation"}; filename = "confirmation_logits.npz"; name = "encoder_confirmation.json"
    else:
        cohorts = {"training", "development"}; filename = "training_development_logits.npz"; name = "encoder_training_development.json"
    rows = _query_rows(config, cohorts)
    grouped: dict[str, list[dict[str, Any]]] = {}
    for row in rows:
        grouped.setdefault(str(row["identity"]), []).append(row)
    from casmi_exp001.analogue import _logits, _model, _prep
    pool = _candidate_pool(config)
    model, device, model_info = _model(root(config), pool["nbits"])
    if "cuda" not in str(device):
        raise Exp003Error("GPU encoder stage received a non-CUDA device")
    per_view_rows: list[dict[str, Any]] = []
    merged_rows: list[dict[str, Any]] = []
    keys: dict[str, list[str]] = {}
    view_audits: dict[str, dict[str, Any]] = {}
    for identity, group in sorted(grouped.items()):
        usable, audit = usable_views(group)
        usable = [row for row in usable if len(_prep(row["ms2_mzs"], row["ms2_normalized_intensities"], float(row["precursor_mz"]))[0])]
        audit["encoder_preprocessing_retained_views"] = len(usable)
        view_audits[identity] = audit
        if not usable:
            continue
        identity_keys = []
        for index, row in enumerate(usable):
            key = f"{identity}:view:{index}"; identity_keys.append(key); per_view_rows.append({**row, "identity": key})
        keys[identity] = identity_keys
        anchor = usable[0]
        all_mz = np.concatenate([np.asarray(row["ms2_mzs"], float) for row in usable])
        all_intensity = np.concatenate([np.asarray(row["ms2_normalized_intensities"], float) /
                                        max(float(np.asarray(row["ms2_normalized_intensities"], float).max()), 1e-9) for row in usable])
        order = np.argsort(all_mz, kind="mergesort"); all_mz, all_intensity = all_mz[order], all_intensity[order]
        keep = np.ones(len(all_mz), bool)
        for index in range(1, len(all_mz)):
            if all_mz[index] - all_mz[index - 1] < 0.005:
                keep[index - 1 if all_intensity[index] >= all_intensity[index - 1] else index] = False
        merged_rows.append({**anchor, "identity": f"{identity}:merged", "ms2_mzs": all_mz[keep],
                            "ms2_normalized_intensities": all_intensity[keep],
                            "precursor_mz": float(np.median([row["precursor_mz"] for row in usable])),
                            "collision_energy_ev": _collision_energy([row.get("collision_energy_ev") for row in usable])})
    started = time.monotonic()
    per_view = _logits(model, device, per_view_rows)
    merged = _logits(model, device, merged_rows)
    values = {identity: (np.mean(np.stack([per_view[key] for key in identity_keys]), axis=0) + merged[f"{identity}:merged"]) / 2.0
              for identity, identity_keys in keys.items()}
    destination = outroot(config) / "encoder"; destination.mkdir(parents=True, exist_ok=True)
    path = destination / filename
    identity_array = np.asarray(sorted(values), dtype="U14")
    np.savez_compressed(path, identities=identity_array, logits=np.stack([values[identity] for identity in identity_array]).astype(np.float32))
    payload = {"stage": "encoder_logits", "created_utc": utc_now(), "cohorts": sorted(cohorts), "device": str(device),
               "model": model_info, "queries": len(grouped), "supported": len(values), "seconds": time.monotonic() - started,
               "path": str(path), "sha256": sha256_file(path), "view_audit_summary": {
                   "input_views": sum(audit["input_views"] for audit in view_audits.values()),
                   "retained_views": sum(audit.get("encoder_preprocessing_retained_views", 0) for audit in view_audits.values()),
                   "unsupported_groups": len(grouped) - len(values)}, "confirmation_included": confirmation}
    atomic_json(manifest(config, name), payload); record(config, name.removesuffix(".json"), "completed", manifest_sha256=sha256_file(manifest(config, name)))
    return payload


def stage_encoder_training_development(config: dict[str, Any], config_path: Path) -> dict[str, Any]:
    return stage_encoder_logits(config, config_path, confirmation=False)


def stage_encoder_confirmation(config: dict[str, Any], config_path: Path) -> dict[str, Any]:
    return stage_encoder_logits(config, config_path, confirmation=True)


def _fold(identity: str, seed: int, folds: int = 5) -> int:
    return int(hashlib.sha256(f"{seed}|{identity}".encode()).hexdigest()[:16], 16) % folds


def _feature_records(config: dict[str, Any], *, cohort: str, identities: set[str], encoder_manifest: str) -> list[tuple[Any, ...]]:
    from .provider import features_for_query
    from .reference import IndexedReferenceLibrary
    import pyarrow.parquet as pq
    encoded = json.loads(manifest(config, encoder_manifest).read_text())
    z = np.load(encoded["path"]); logits = {str(identity): value for identity, value in zip(z["identities"], z["logits"], strict=True)}
    split = json.loads(manifest(config, "inventory_and_split.json").read_text())
    assignments = pq.read_table(split["assignments_path"]).to_pylist()
    training = {str(row["identity"]) for row in assignments if row["cohort"] == "training"}
    evaluation = {str(row["identity"]) for row in assignments if row["cohort"] in {"development", "confirmation"}}
    rows = _query_rows(config, {cohort}, identities=identities)
    grouped = {identity: [] for identity in identities}
    for row in rows:
        grouped[str(row["identity"])].append(row)
    data_manifest = json.loads((root(config) / "manifests/data_manifest.json").read_text())
    train_path = next(Path(row["path"]) for row in data_manifest["records"] if row.get("role") == "official_labeled_training")
    audit = json.loads((root(config) / "manifests/audit_manifest.json").read_text())
    library = IndexedReferenceLibrary.load(train_path=train_path, row_metadata_path=Path(audit["paths"]["row_metadata"]))
    pool = _candidate_pool(config); records: list[tuple[Any, ...]] = []
    for identity in sorted(identities):
        query = grouped[identity]
        if identity not in logits:
            records.extend((identity, regime, np.empty(0, object), np.empty((0, 25), np.float32), np.empty(0, np.int32),
                            {"status": "unsupported_encoder", "regime": regime}) for regime in ("R1", "R2"))
            continue
        content = {str(row["content_hash"]) for row in query if row.get("content_hash")}
        for regime in ("R1", "R2"):
            excluded = set(evaluation)
            if cohort == "training" and regime == "R2":
                excluded |= {value for value in training if _fold(value, config["models"]["training_seed"]) == _fold(identity, config["models"]["training_seed"]) }
            elif cohort != "training" and regime == "R1":
                excluded = set()
            started = time.monotonic()
            candidate_ids, features, detail = features_for_query(pool=pool, library=library, query_source=str(query[0]["query_source"]),
                query_rows=query, logits=logits[identity], reference_excluded_identities=excluded, query_content_hashes=content)
            positions = np.flatnonzero(candidate_ids == identity).astype(np.int32)
            detail = {**detail, "regime": regime, "feature_seconds": time.monotonic() - started,
                      "full_catalog_answer_present": identity in pool["identity_to_index"], "mass_filter_answer_present": bool(len(positions))}
            records.append((identity, regime, candidate_ids, features, positions, detail))
    return records


def _cohort_identities(config: dict[str, Any], cohort: str) -> list[str]:
    import pyarrow.parquet as pq
    split = json.loads(manifest(config, "inventory_and_split.json").read_text())
    return sorted(str(row["identity"]) for row in pq.read_table(split["assignments_path"]).to_pylist() if row["cohort"] == cohort)


def stage_training_features_shard(config: dict[str, Any], config_path: Path) -> dict[str, Any]:
    index, count = int(os.environ.get("EXP003_SHARD_INDEX", os.environ["SLURM_ARRAY_TASK_ID"])), int(os.environ["EXP003_SHARD_COUNT"])
    identities = np.array_split(np.asarray(_cohort_identities(config, "training"), object), count)[index].tolist()
    records = _feature_records(config, cohort="training", identities=set(map(str, identities)), encoder_manifest="encoder_training_development.json")
    suffix = f"{index:02d}-of-{count:02d}"; destination = outroot(config) / "features"; destination.mkdir(parents=True, exist_ok=True)
    path = destination / f"training.{suffix}.npz"; np.savez_compressed(path, records=np.asarray(records, object))
    payload = {"stage": "training_features_shard", "created_utc": utc_now(), "suffix": suffix, "identities": len(identities),
               "records": len(records), "supported": sum(row[5].get("status") == "supported" for row in records),
               "path": str(path), "sha256": sha256_file(path)}
    atomic_json(manifest(config, f"training_features_{suffix}.json"), payload); record(config, "training_features_shard", "completed", manifest_sha256=sha256_file(manifest(config, f"training_features_{suffix}.json")))
    return payload


def stage_merge_training_features(config: dict[str, Any], config_path: Path) -> dict[str, Any]:
    count = int(os.environ["EXP003_SHARD_COUNT"]); expected = set(_cohort_identities(config, "training")); seen: set[str] = set(); records = []; inputs = []
    for index in range(count):
        suffix = f"{index:02d}-of-{count:02d}"; item = json.loads(manifest(config, f"training_features_{suffix}.json").read_text()); path = Path(item["path"])
        if sha256_file(path) != item["sha256"]: raise Exp003Error(f"Training shard hash mismatch: {suffix}")
        chunk = np.load(path, allow_pickle=True)["records"]; ids = {str(row[0]) for row in chunk}
        if seen & ids or len(chunk) != 2 * len(ids): raise Exp003Error(f"Training shard overlap/schema failure: {suffix}")
        seen |= ids; records.extend(chunk.tolist()); inputs.append({"suffix": suffix, "sha256": item["sha256"]})
    if seen != expected or len(records) != 2 * len(expected): raise Exp003Error("Merged training features do not cover frozen assignment")
    records.sort(key=lambda row: (str(row[0]), str(row[1]))); destination = outroot(config) / "features"; path = destination / "training.npz"
    np.savez_compressed(path, records=np.asarray(records, object))
    payload = {"stage": "merge_training_features", "created_utc": utc_now(), "identities": len(expected), "records": len(records),
               "supported": sum(row[5].get("status") == "supported" for row in records), "path": str(path), "sha256": sha256_file(path), "inputs": inputs}
    atomic_json(manifest(config, "training_features.json"), payload); record(config, "merge_training_features", "completed", manifest_sha256=sha256_file(manifest(config, "training_features.json")))
    return payload


def stage_development_features(config: dict[str, Any], config_path: Path) -> dict[str, Any]:
    identities = set(_cohort_identities(config, "development")); records = _feature_records(config, cohort="development", identities=identities, encoder_manifest="encoder_training_development.json")
    destination = outroot(config) / "features"; destination.mkdir(parents=True, exist_ok=True); path = destination / "development.npz"
    np.savez_compressed(path, records=np.asarray(records, object))
    payload = {"stage": "development_features", "created_utc": utc_now(), "identities": len(identities), "records": len(records),
               "supported": sum(row[5].get("status") == "supported" for row in records), "path": str(path), "sha256": sha256_file(path), "confirmation_included": False}
    atomic_json(manifest(config, "development_features.json"), payload); record(config, "development_features", "completed", manifest_sha256=sha256_file(manifest(config, "development_features.json")))
    return payload


def _evaluation_features_shard(config: dict[str, Any], cohort: str) -> dict[str, Any]:
    if cohort not in {"development", "confirmation"}:
        raise Exp003Error("Evaluation feature shards support development/confirmation only")
    index, count = int(os.environ.get("EXP003_SHARD_INDEX", os.environ["SLURM_ARRAY_TASK_ID"])), int(os.environ["EXP003_SHARD_COUNT"])
    identities = np.array_split(np.asarray(_cohort_identities(config, cohort), object), count)[index].tolist()
    encoder = "encoder_confirmation.json" if cohort == "confirmation" else "encoder_training_development.json"
    records = _feature_records(config, cohort=cohort, identities=set(map(str, identities)), encoder_manifest=encoder)
    suffix = f"{index:02d}-of-{count:02d}"; destination = outroot(config) / "features"; destination.mkdir(parents=True, exist_ok=True)
    path = destination / f"{cohort}.{suffix}.npz"; np.savez_compressed(path, records=np.asarray(records, object))
    payload = {"stage": f"{cohort}_features_shard", "created_utc": utc_now(), "suffix": suffix,
               "identities": len(identities), "records": len(records),
               "supported": sum(row[5].get("status") == "supported" for row in records),
               "path": str(path), "sha256": sha256_file(path), "confirmation_included": cohort == "confirmation"}
    atomic_json(manifest(config, f"{cohort}_features_{suffix}.json"), payload); record(config, payload["stage"], "completed", manifest_sha256=sha256_file(manifest(config, f"{cohort}_features_{suffix}.json")))
    return payload


def stage_development_features_shard(config: dict[str, Any], config_path: Path) -> dict[str, Any]:
    return _evaluation_features_shard(config, "development")


def stage_confirmation_features_shard(config: dict[str, Any], config_path: Path) -> dict[str, Any]:
    return _evaluation_features_shard(config, "confirmation")


def _merge_evaluation_features(config: dict[str, Any], cohort: str) -> dict[str, Any]:
    count = int(os.environ["EXP003_SHARD_COUNT"]); expected = set(_cohort_identities(config, cohort)); seen: set[str] = set(); records = []; inputs = []
    for index in range(count):
        suffix = f"{index:02d}-of-{count:02d}"; item = json.loads(manifest(config, f"{cohort}_features_{suffix}.json").read_text()); path = Path(item["path"])
        if sha256_file(path) != item["sha256"]: raise Exp003Error(f"{cohort} shard hash mismatch: {suffix}")
        chunk = np.load(path, allow_pickle=True)["records"]; ids = {str(row[0]) for row in chunk}
        if seen & ids or len(chunk) != 2 * len(ids): raise Exp003Error(f"{cohort} shard overlap/schema failure: {suffix}")
        seen |= ids; records.extend(chunk.tolist()); inputs.append({"suffix": suffix, "sha256": item["sha256"]})
    if seen != expected or len(records) != 2 * len(expected): raise Exp003Error(f"Merged {cohort} features do not cover frozen assignment")
    records.sort(key=lambda row: (str(row[0]), str(row[1]))); path = outroot(config) / "features" / f"{cohort}.npz"
    np.savez_compressed(path, records=np.asarray(records, object))
    payload = {"stage": f"merge_{cohort}_features", "created_utc": utc_now(), "identities": len(expected), "records": len(records),
               "supported": sum(row[5].get("status") == "supported" for row in records), "path": str(path), "sha256": sha256_file(path),
               "inputs": inputs, "confirmation_included": cohort == "confirmation"}
    atomic_json(manifest(config, f"{cohort}_features.json"), payload); record(config, payload["stage"], "completed", manifest_sha256=sha256_file(manifest(config, f"{cohort}_features.json")))
    return payload


def stage_merge_development_features(config: dict[str, Any], config_path: Path) -> dict[str, Any]:
    return _merge_evaluation_features(config, "development")


def stage_merge_confirmation_features(config: dict[str, Any], config_path: Path) -> dict[str, Any]:
    return _merge_evaluation_features(config, "confirmation")


def stage_fit_u3(config: dict[str, Any], config_path: Path) -> dict[str, Any]:
    from sklearn.ensemble import HistGradientBoostingClassifier
    import joblib
    schema = json.loads(manifest(config, "training_features.json").read_text())
    records = np.load(schema["path"], allow_pickle=True)["records"]
    prepared = []; skip = Counter(); sampling = []
    from .shared import deterministic_uniform_negatives
    for identity, regime, candidate_ids, features, positions, detail in records:
        if len(positions) != 1:
            skip["answer_not_unique_or_absent"] += 1; continue
        negatives = deterministic_uniform_negatives(str(identity), str(regime), candidate_ids,
                                                    maximum=config["models"]["max_uniform_negatives"], seed=config["models"]["training_seed"])
        if not len(negatives):
            skip["no_negative"] += 1; continue
        take = np.r_[int(positions[0]), negatives]
        prepared.append((str(identity), str(regime), np.asarray(features)[take], np.r_[1, np.zeros(len(negatives), np.int8)]))
        sampling.append(hashlib.sha256((str(identity) + "|" + str(regime) + "|" + ",".join(map(str, negatives.tolist()))).encode()).hexdigest())
    if not prepared:
        raise Exp003Error("No naturally supported U3 training pairs")
    per_identity = Counter(identity for identity, _, _, _ in prepared)
    x_values = []; y_values = []; weights = []
    for identity, _, features, labels in prepared:
        scale = 1.0 / per_identity[identity]
        negatives = len(labels) - 1
        x_values.append(features); y_values.append(labels)
        weights.append(np.r_[0.5 * scale, np.full(negatives, 0.5 * scale / negatives)])
    X, y, sample_weight = np.concatenate(x_values), np.concatenate(y_values), np.concatenate(weights)
    hp = config["models"]["hyperparameters"]
    model = HistGradientBoostingClassifier(loss=hp["loss"], learning_rate=hp["learning_rate"], max_iter=hp["max_iter"],
        max_leaf_nodes=hp["max_leaf_nodes"], max_depth=hp["max_depth"], min_samples_leaf=hp["min_samples_leaf"],
        l2_regularization=hp["l2_regularization"], early_stopping=False, random_state=config["models"]["training_seed"])
    model.fit(X, y, sample_weight=sample_weight)
    destination = outroot(config) / "models"; destination.mkdir(parents=True, exist_ok=True); path = destination / "u3_uniform.joblib"; joblib.dump(model, path)
    payload = {"stage": "fit_U3", "created_utc": utc_now(), "path": str(path), "sha256": sha256_file(path),
               "feature_schema_sha256": schema["sha256"], "trainable_identities": len(per_identity), "trainable_query_regimes": len(prepared),
               "rows": len(y), "positives": int(y.sum()), "negatives": int((1-y).sum()), "skip_reasons": dict(skip),
               "sampling_sha256": hashlib.sha256("".join(sorted(sampling)).encode()).hexdigest(), "hyperparameters": hp,
               "identity_total_weight_min": min(sum(weights[index].sum() for index, item in enumerate(prepared) if item[0] == identity) for identity in per_identity),
               "identity_total_weight_max": max(sum(weights[index].sum() for index, item in enumerate(prepared) if item[0] == identity) for identity in per_identity)}
    atomic_json(manifest(config, "fit_u3.json"), payload); record(config, "fit_U3", "completed", manifest_sha256=sha256_file(manifest(config, "fit_u3.json")))
    return payload


def _summary(values: list[float], ranks: list[int | None]) -> dict[str, Any]:
    score = np.asarray(values, float); survived = np.asarray([rank is not None for rank in ranks], bool)
    return {"n": len(values), "mrr_at_25": float(score.mean()) if len(score) else 0.0,
            "candidate_answer_survival": int(survived.sum()), "survival_fraction": float(survived.mean()) if len(survived) else 0.0,
            "conditional_mrr_at_25": float(score[survived].mean()) if survived.any() else 0.0,
            **{f"hit_at_{k}": float(np.mean([rank is not None and rank <= k for rank in ranks])) for k in (1, 5, 10, 25)}}


def _evaluate_records(config: dict[str, Any], records: np.ndarray, arms: dict[str, Any]) -> tuple[dict[str, Any], list[dict[str, Any]]]:
    from .shared import paired_bootstrap, reciprocal_rank, stable_ranked_identities
    result = {}; details = []
    for regime in ("R1", "R2"):
        rows = sorted((row for row in records if row[1] == regime), key=lambda row: str(row[0]))
        values = {arm: [] for arm in arms}; ranks = {arm: [] for arm in arms}; elapsed = {arm: 0.0 for arm in arms}
        for identity, _, candidate_ids, features, positions, diagnostic in rows:
            scores: dict[str, np.ndarray] = {"F": features[:, 15] if len(features) else np.empty(0)}
            for arm, model in arms.items():
                if arm == "F": continue
                started = time.monotonic(); scores[arm] = model.predict_proba(features)[:, 1] if len(features) else np.empty(0); elapsed[arm] += time.monotonic() - started
            entry = {"identity": str(identity), "regime": regime, **diagnostic, "candidate_count": len(candidate_ids),
                     "scorer_input_answer_present": bool(len(positions))}
            for arm, score in scores.items():
                ranked = stable_ranked_identities(candidate_ids, score) if len(score) else []
                reciprocal, rank = reciprocal_rank(str(identity), ranked)
                values[arm].append(reciprocal); ranks[arm].append(rank); entry[f"{arm}_rank"] = rank; entry[f"{arm}_mrr"] = reciprocal
            details.append(entry)
        metrics = {arm: _summary(values[arm], ranks[arm]) for arm in arms}
        comparisons = {f"{right}_minus_{left}": paired_bootstrap(values[left], values[right], seed=config["evaluation"]["bootstrap_seed"],
                                                                   resamples=config["evaluation"]["bootstrap_resamples"])
                       for left, right in (("F", "A"), ("F", "H2"), ("A", "H2"), ("F", "U3"), ("A", "U3"), ("U2", "U3")) if left in values and right in values}
        result[regime] = {"metrics": metrics, "comparisons": comparisons, "score_seconds": elapsed}
    return result, details


def stage_development(config: dict[str, Any], config_path: Path) -> dict[str, Any]:
    import joblib
    schema = json.loads(manifest(config, "development_features.json").read_text()); records = np.load(schema["path"], allow_pickle=True)["records"]
    models = {name: joblib.load(path) for name, path in _exp002_model_paths(config).items()}
    u3 = json.loads(manifest(config, "fit_u3.json").read_text()); models["U3"] = joblib.load(u3["path"]); models = {"F": None, **models}
    regimes, details = _evaluate_records(config, records, models)
    destination = outroot(config) / "evaluations"; destination.mkdir(parents=True, exist_ok=True); path = destination / "development.json"; atomic_json(path, {"details": details})
    payload = {"stage": "development", "created_utc": utc_now(), "identities": len(_cohort_identities(config, "development")),
               "arms": list(models), "regimes": regimes, "detail_path": str(path), "detail_sha256": sha256_file(path), "confirmation_opened": False}
    atomic_json(manifest(config, "development.json"), payload); record(config, "development", "completed", manifest_sha256=sha256_file(manifest(config, "development.json")))
    return payload


def stage_freeze_selection(config: dict[str, Any], config_path: Path) -> dict[str, Any]:
    development = json.loads(manifest(config, "development.json").read_text()); gates = config["evaluation"]["development_gates"]; eligible = []
    for arm in ("H2", "U3"):
        r1, r2 = development["regimes"]["R1"], development["regimes"]["R2"]
        checks = {"r2_vs_f": r2["metrics"][arm]["mrr_at_25"] - r2["metrics"]["F"]["mrr_at_25"] >= gates["min_r2_delta_vs_f"],
                  "r2_vs_a": r2["metrics"][arm]["mrr_at_25"] - r2["metrics"]["A"]["mrr_at_25"] >= gates["min_r2_delta_vs_a"],
                  "r1_vs_a": r1["metrics"][arm]["mrr_at_25"] - r1["metrics"]["A"]["mrr_at_25"] >= -gates["max_r1_loss_vs_a"],
                  "runtime": True}
        eligible.append({"arm": arm, "checks": checks, "passes": all(checks.values()), "r2_mrr": r2["metrics"][arm]["mrr_at_25"]})
    passing = [item for item in eligible if item["passes"]]; chosen = None
    if passing:
        best = max(item["r2_mrr"] for item in passing); near = [item for item in passing if best - item["r2_mrr"] <= gates["tie_margin"]]
        chosen = "H2" if any(item["arm"] == "H2" for item in near) else max(near, key=lambda item: item["r2_mrr"])["arm"]
    model = None
    if chosen == "H2": model = {"path": str(_exp002_model_paths(config)["H2"]), "sha256": config["models"]["frozen_h2_sha256"]}
    if chosen == "U3": model = {key: json.loads(manifest(config, "fit_u3.json").read_text())[key] for key in ("path", "sha256")}
    payload = {"stage": "freeze_selection", "created_utc": utc_now(), "development_sha256": sha256_file(manifest(config, "development.json")),
               "eligible": eligible, "selected_arm": chosen, "selected_model": model, "confirmation_sealed": chosen is None}
    atomic_json(manifest(config, "selection.json"), payload); record(config, "freeze_selection", "completed", manifest_sha256=sha256_file(manifest(config, "selection.json")))
    return payload


def stage_confirmation(config: dict[str, Any], config_path: Path) -> dict[str, Any]:
    import joblib
    selection_path = manifest(config, "selection.json")
    if not selection_path.is_file(): raise Exp003Error("Confirmation requires frozen selection")
    selection = json.loads(selection_path.read_text()); chosen = selection.get("selected_arm")
    if chosen not in {"H2", "U3"}: raise Exp003Error("Confirmation remains sealed after negative development selection")
    schema = json.loads(manifest(config, "confirmation_features.json").read_text()); records = np.load(schema["path"], allow_pickle=True)["records"]
    frozen = _exp002_model_paths(config); models = {"F": None, "A": joblib.load(frozen["A"]), "U2": joblib.load(frozen["U2"])}
    models["T"] = joblib.load(frozen["H2"] if chosen == "H2" else json.loads(manifest(config, "fit_u3.json").read_text())["path"])
    if chosen == "H2": models["U3"] = joblib.load(json.loads(manifest(config, "fit_u3.json").read_text())["path"])
    regimes, details = _evaluate_records(config, records, models)
    # Rename generic comparisons needed by the confirmation gate because T is
    # deliberately evaluated only after the immutable selection.
    from .shared import paired_bootstrap
    for regime in ("R1", "R2"):
        rows = [row for row in details if row["regime"] == regime]
        for left in ("F", "A"):
            regimes[regime]["comparisons"][f"T_minus_{left}"] = paired_bootstrap(
                [row[f"{left}_mrr"] for row in rows], [row["T_mrr"] for row in rows],
                seed=config["evaluation"]["bootstrap_seed"], resamples=config["evaluation"]["bootstrap_resamples"])
    gates = config["evaluation"]["confirmation_gates"]
    r1, r2 = regimes["R1"], regimes["R2"]
    checks = {"r2_delta_vs_f": r2["comparisons"]["T_minus_F"]["delta_mrr_at_25"] >= gates["min_r2_delta_vs_f"],
              "r2_delta_vs_a": r2["comparisons"]["T_minus_A"]["delta_mrr_at_25"] >= gates["min_r2_delta_vs_a"],
              "r2_f_ci": r2["comparisons"]["T_minus_F"]["low"] > gates["r2_ci_lower_gt"],
              "r2_a_ci": r2["comparisons"]["T_minus_A"]["low"] > gates["r2_ci_lower_gt"],
              "r1_a_ci": r1["comparisons"]["T_minus_A"]["low"] > gates["r1_a_ci_lower_gt"],
              "integrity": all(np.asarray(row[3]).shape[1:] == (25,) and np.isfinite(row[3]).all() and len(set(map(str, row[2]))) == len(row[2]) for row in records)}
    destination = outroot(config) / "evaluations"; destination.mkdir(parents=True, exist_ok=True); path = destination / "confirmation.json"; atomic_json(path, {"details": details})
    payload = {"stage": "confirmation", "created_utc": utc_now(), "identities": len(_cohort_identities(config, "confirmation")),
               "selected_arm": chosen, "selection_sha256": sha256_file(selection_path), "regimes": regimes, "gate_checks": checks,
               "gate_passed": all(checks.values()), "submission_permitted": all(checks.values()), "detail_path": str(path), "detail_sha256": sha256_file(path)}
    atomic_json(manifest(config, "confirmation.json"), payload); record(config, "confirmation", "completed", manifest_sha256=sha256_file(manifest(config, "confirmation.json")))
    return payload


def stage_engineering_parity(config: dict[str, Any], config_path: Path, *, artifact_name: str = "engineering_parity") -> dict[str, Any]:
    """Compare shared slow/indexed retrieval and quantify historical semantics."""
    import joblib
    import pyarrow.parquet as pq
    import yaml
    from casmi_exp002.run import _query_rows as old_query_rows
    from .provider import features_for_query
    from .reference import IndexedReferenceLibrary, SlowReferenceLibrary
    repo = root(config); old_config = yaml.safe_load((repo / "configs/exp002.yaml").read_text())
    old_split = json.loads((repo / "manifests/exp002/splits.json").read_text())
    old_assignments = pq.read_table(old_split["assignments_path"]).to_pylist()
    smoke = sorted(str(row["identity"]) for row in old_assignments if row["cohort"] == "development" and row["is_smoke"])
    if len(smoke) != config["cohorts"]["engineering_fixture"]: raise Exp003Error("Engineering fixture is not exactly 64 identities")
    rows = [row for row in old_query_rows(old_config, {"development"}, primary_only=False) if str(row["identity"]) in set(smoke)]
    grouped = {identity: [] for identity in smoke}
    for row in rows: grouped[str(row["identity"])].append(row)
    encoder = json.loads((repo / "manifests/exp002/encoder_logits.json").read_text()); z = np.load(encoder["path"])
    logits = {str(identity): value for identity, value in zip(z["identities"], z["logits"], strict=True)}
    old_eval = {str(row["identity"]) for row in old_assignments if row["cohort"] in {"development", "confirmation"}}
    data_manifest = json.loads((repo / "manifests/data_manifest.json").read_text())
    train_path = next(Path(row["path"]) for row in data_manifest["records"] if row.get("role") == "official_labeled_training")
    audit = json.loads((repo / "manifests/audit_manifest.json").read_text())
    indexed = IndexedReferenceLibrary.load(train_path=train_path, row_metadata_path=Path(audit["paths"]["row_metadata"])); slow = SlowReferenceLibrary(indexed.base)
    pool = _candidate_pool(config); author = joblib.load(_exp002_model_paths(config)["A"])
    old_schema = json.loads((repo / "manifests/exp002/feature_schema_development.json").read_text()); old_records = np.load(old_schema["path"], allow_pickle=True)["records"]
    old_r2 = {str(row[0]): row for row in old_records if row[1] == "R2" and str(row[0]) in set(smoke)}
    details = []; slow_seconds = fast_seconds = 0.0
    for identity in smoke:
        query = grouped[identity]; content = {str(row["content_hash"]) for row in query if row.get("content_hash")}; source = str(query[0]["query_source"])
        started = time.monotonic(); slow_ids, slow_x, slow_detail = features_for_query(pool=pool, library=slow, query_source=source, query_rows=query,
            logits=logits[identity], reference_excluded_identities=old_eval, query_content_hashes=content); slow_elapsed = time.monotonic() - started; slow_seconds += slow_elapsed
        started = time.monotonic(); fast_ids, fast_x, fast_detail = features_for_query(pool=pool, library=indexed, query_source=source, query_rows=query,
            logits=logits[identity], reference_excluded_identities=old_eval, query_content_hashes=content); fast_elapsed = time.monotonic() - started; fast_seconds += fast_elapsed
        membership = np.array_equal(slow_ids, fast_ids); max_abs = float(np.max(np.abs(slow_x - fast_x))) if slow_x.size else 0.0
        feature_close = slow_x.shape == fast_x.shape and np.allclose(slow_x, fast_x, rtol=config["features"]["feature_tolerance_rtol"], atol=config["features"]["feature_tolerance_atol"])
        slow_scores = author.predict_proba(slow_x)[:, 1] if len(slow_x) else np.empty(0); fast_scores = author.predict_proba(fast_x)[:, 1] if len(fast_x) else np.empty(0)
        from .shared import stable_ranked_identities
        rank_exact = stable_ranked_identities(slow_ids, slow_scores) == stable_ranked_identities(fast_ids, fast_scores)
        historical = old_r2[identity]; historical_ids, historical_x = historical[2], historical[3]
        common = sorted(set(map(str, historical_ids)) & set(map(str, fast_ids)))
        old_index = {str(value): i for i, value in enumerate(historical_ids)}; new_index = {str(value): i for i, value in enumerate(fast_ids)}
        historical_max_abs = float(max((np.max(np.abs(historical_x[old_index[value]] - fast_x[new_index[value]])) for value in common), default=0.0))
        details.append({"identity": identity, "candidate_count": len(fast_ids), "slow_seconds": slow_elapsed, "fast_seconds": fast_elapsed,
                        "candidate_membership_exact": membership, "feature_max_abs": max_abs, "features_close": feature_close,
                        "rank_order_exact": rank_exact, "historical_candidate_overlap": len(common),
                        "historical_candidate_union": len(set(map(str, historical_ids)) | set(map(str, fast_ids))),
                        "historical_feature_max_abs_on_common": historical_max_abs,
                        "retained_views": fast_detail.get("retained_views"), "historical_status": historical[5].get("status")})
        if not membership or not feature_close or not rank_exact: raise Exp003Error(f"Shared slow/indexed parity failed for {identity}")
    destination = outroot(config) / "parity"; destination.mkdir(parents=True, exist_ok=True); path = destination / f"{artifact_name}_64.json"; atomic_json(path, {"details": details})
    payload = {"stage": "engineering_parity", "created_utc": utc_now(), "queries": len(details), "slow_seconds": slow_seconds,
               "indexed_seconds": fast_seconds, "speedup": slow_seconds / fast_seconds if fast_seconds else None,
               "candidate_membership_exact": all(row["candidate_membership_exact"] for row in details),
               "features_close": all(row["features_close"] for row in details), "complete_rank_order_exact": all(row["rank_order_exact"] for row in details),
               "max_feature_abs_error": max(row["feature_max_abs"] for row in details),
               "historical_semantic_change_queries": sum(row["historical_feature_max_abs_on_common"] > config["features"]["feature_tolerance_atol"] or row["historical_candidate_overlap"] != row["historical_candidate_union"] for row in details),
               "detail_path": str(path), "detail_sha256": sha256_file(path)}
    atomic_json(manifest(config, f"{artifact_name}.json"), payload); record(config, artifact_name, "completed", manifest_sha256=sha256_file(manifest(config, f"{artifact_name}.json")))
    return payload


def stage_engineering_parity_optimized(config: dict[str, Any], config_path: Path) -> dict[str, Any]:
    return stage_engineering_parity(config, config_path, artifact_name="engineering_parity_optimized")


def _dummy_groups(config: dict[str, Any]) -> dict[str, list[dict[str, Any]]]:
    import pyarrow.parquet as pq
    data_manifest = json.loads((root(config) / "manifests/data_manifest.json").read_text())
    path = next(Path(row["path"]) for row in data_manifest["records"] if row.get("role") == "dummy_test_interface_only")
    table = pq.read_table(path)
    groups: dict[str, list[dict[str, Any]]] = {}
    for index, row in enumerate(table.to_pylist()):
        identity = str(row["molecule_id"]); group = groups.setdefault(identity, [])
        group.append({**row, "identity": identity, "query_source": "__hidden_deployment__", "row_index": index, "view_rank": len(group), "content_hash": ""})
    return groups


def stage_dummy_encoder(config: dict[str, Any], config_path: Path) -> dict[str, Any]:
    from casmi_exp001.analogue import _logits, _model, _prep
    pool = _candidate_pool(config); model, device, model_info = _model(root(config), pool["nbits"])
    if "cuda" not in str(device): raise Exp003Error("Dummy encoder benchmark requires CUDA")
    groups = _dummy_groups(config); per_view_rows = []; merged_rows = []; keys = {}; audits = {}
    for identity, group in sorted(groups.items()):
        usable, audit = usable_views(group); usable = [row for row in usable if len(_prep(row["ms2_mzs"], row["ms2_normalized_intensities"], float(row["precursor_mz"]))[0])]; audits[identity] = audit
        if not usable: continue
        identity_keys = []
        for index, row in enumerate(usable):
            key = f"{identity}:view:{index}"; identity_keys.append(key); per_view_rows.append({**row, "identity": key})
        keys[identity] = identity_keys; anchor = usable[0]
        all_mz = np.concatenate([np.asarray(row["ms2_mzs"], float) for row in usable]); all_i = np.concatenate([np.asarray(row["ms2_normalized_intensities"], float) / max(float(np.asarray(row["ms2_normalized_intensities"], float).max()), 1e-9) for row in usable])
        order = np.argsort(all_mz, kind="mergesort"); all_mz, all_i = all_mz[order], all_i[order]; keep = np.ones(len(all_mz), bool)
        for index in range(1, len(all_mz)):
            if all_mz[index] - all_mz[index - 1] < 0.005: keep[index - 1 if all_i[index] >= all_i[index - 1] else index] = False
        merged_rows.append({**anchor, "identity": f"{identity}:merged", "ms2_mzs": all_mz[keep], "ms2_normalized_intensities": all_i[keep],
                            "precursor_mz": float(np.median([row["precursor_mz"] for row in usable])), "collision_energy_ev": _collision_energy([row.get("collision_energy_ev") for row in usable])})
    started = time.monotonic(); per_view = _logits(model, device, per_view_rows); merged = _logits(model, device, merged_rows)
    values = {identity: (np.mean(np.stack([per_view[key] for key in value]), axis=0) + merged[f"{identity}:merged"]) / 2 for identity, value in keys.items()}
    destination = outroot(config) / "runtime"; destination.mkdir(parents=True, exist_ok=True); path = destination / "dummy_logits.npz"; identities = np.asarray(sorted(values))
    np.savez_compressed(path, identities=identities, logits=np.stack([values[value] for value in identities]).astype(np.float32))
    payload = {"stage": "dummy_encoder", "created_utc": utc_now(), "device": str(device), "model": model_info, "groups": len(groups), "supported": len(values),
               "input_views": sum(len(group) for group in groups.values()), "retained_views": sum(audit.get("retained_views", 0) for audit in audits.values()),
               "seconds": time.monotonic() - started, "path": str(path), "sha256": sha256_file(path)}
    atomic_json(manifest(config, "dummy_encoder.json"), payload); record(config, "dummy_encoder", "completed", manifest_sha256=sha256_file(manifest(config, "dummy_encoder.json")))
    return payload


def _stage_deployment_submission(config: dict[str, Any], config_path: Path, arm: str) -> dict[str, Any]:
    """Write frozen shared-path dummy predictions for non-submitting parity."""
    import joblib
    import pandas as pd
    from .provider import features_for_query
    from .reference import IndexedReferenceLibrary
    from .shared import stable_ranked_identities

    selection = json.loads(manifest(config, "selection.json").read_text())
    confirmation = json.loads(manifest(config, "confirmation.json").read_text())
    if arm not in {"A", "H2"} or selection.get("selected_arm") != "H2" or not confirmation.get("gate_passed"):
        raise Exp003Error("Frozen H2 selection and confirmation gate are required for deployment parity")
    encoded = json.loads(manifest(config, "dummy_encoder.json").read_text())
    z = np.load(encoded["path"])
    logits = {str(identity): value for identity, value in zip(z["identities"], z["logits"], strict=True)}
    groups = _dummy_groups(config)
    if set(groups) != set(logits):
        raise Exp003Error("Dummy encoder logits do not cover the deployment interface exactly")
    data_manifest = json.loads((root(config) / "manifests/data_manifest.json").read_text())
    train_path = next(Path(row["path"]) for row in data_manifest["records"] if row.get("role") == "official_labeled_training")
    sample_path = next(Path(row["path"]) for row in data_manifest["records"] if row.get("role") == "submission_interface_only")
    audit = json.loads((root(config) / "manifests/audit_manifest.json").read_text())
    library = IndexedReferenceLibrary.load(train_path=train_path, row_metadata_path=Path(audit["paths"]["row_metadata"]))
    pool = _candidate_pool(config)
    model_path = _exp002_model_paths(config)[arm]
    expected_hash = config["models"]["frozen_author_sha256" if arm == "A" else "frozen_h2_sha256"]
    if sha256_file(model_path) != expected_hash:
        raise Exp003Error(f"Frozen {arm} model hash mismatch")
    model = joblib.load(model_path)
    started = time.monotonic(); rows: list[tuple[str, str]] = []; details: list[dict[str, Any]] = []
    for molecule_id, query in sorted(groups.items()):
        identities, features, detail = features_for_query(
            pool=pool, library=library, query_source="__hidden_deployment__", query_rows=query,
            logits=logits[molecule_id], reference_excluded_identities=set(), query_content_hashes=set(),
        )
        if detail.get("status") != "supported" or not len(identities):
            raise Exp003Error(f"{molecule_id}: unsupported deployment group")
        ranked = stable_ranked_identities(identities, model.predict_proba(features)[:, 1])[:config["evaluation"]["top_k"]]
        smiles = [str(pool["smiles"][pool["identity_to_index"][identity]]) for identity in ranked]
        if not smiles or len(smiles) > config["evaluation"]["top_k"] or len(set(smiles)) != len(smiles):
            raise Exp003Error(f"{molecule_id}: invalid deployment ranking")
        rows.append((molecule_id, ";".join(smiles)))
        details.append({"molecule_id": molecule_id, "candidate_count": int(len(identities)), "top_identity": ranked[0],
                        "ranked_identity_sha256": hashlib.sha256("\n".join(ranked).encode()).hexdigest()})
    sample = pd.read_csv(sample_path)
    submission = sample[["molecule_id"]].merge(pd.DataFrame(rows, columns=["molecule_id", "smiles"]), on="molecule_id", how="left")
    if submission.molecule_id.tolist() != sample.molecule_id.tolist() or submission.molecule_id.duplicated().any():
        raise Exp003Error("Deployment CSV molecule IDs do not exactly match the sample interface")
    if submission.smiles.isna().any() or not submission.smiles.str.len().gt(0).all() or not submission.smiles.str.split(";").map(len).between(1, config["evaluation"]["top_k"]).all():
        raise Exp003Error("Deployment CSV contains an invalid ranked list")
    destination = outroot(config) / "runs" / f"deployment_{arm.lower()}_local"; destination.mkdir(parents=True, exist_ok=True)
    output = destination / "submission.csv"; temporary = output.with_suffix(".csv.tmp")
    submission.to_csv(temporary, index=False); os.replace(temporary, output)
    detail_path = destination / "details.json"; atomic_json(detail_path, {"details": details})
    stage = f"deployment_submission_{arm.lower()}"
    payload = {"stage": stage, "arm": arm, "created_utc": utc_now(), "purpose": "non_submitting_local_notebook_parity",
               "rows": len(submission), "model": {"path": str(model_path), "sha256": sha256_file(model_path)},
               "encoder": {"path": encoded["path"], "sha256": encoded["sha256"], "device": encoded["device"]},
               "shared_sha256": sha256_file(root(config) / "casmi_exp003/shared.py"), "runner_sha256": sha256_file(Path(__file__)),
               "output_path": str(output), "output_sha256": sha256_file(output), "detail_path": str(detail_path),
               "detail_sha256": sha256_file(detail_path), "seconds": time.monotonic() - started}
    manifest_name = f"deployment_submission_{arm.lower()}.json"
    atomic_json(manifest(config, manifest_name), payload)
    record(config, stage, "completed", manifest_sha256=sha256_file(manifest(config, manifest_name)))
    return payload


def stage_deployment_submission_h2(config: dict[str, Any], config_path: Path) -> dict[str, Any]:
    return _stage_deployment_submission(config, config_path, "H2")


def stage_deployment_submission_a(config: dict[str, Any], config_path: Path) -> dict[str, Any]:
    return _stage_deployment_submission(config, config_path, "A")


def stage_runtime_benchmark(config: dict[str, Any], config_path: Path, *, selected_ids: set[str] | None = None,
                            artifact_name: str = "runtime_benchmark") -> dict[str, Any]:
    import joblib
    from .provider import features_for_query
    from .reference import IndexedReferenceLibrary, SlowReferenceLibrary
    from .shared import stable_ranked_identities
    setup_started = time.monotonic(); encoded = json.loads(manifest(config, "dummy_encoder.json").read_text()); z = np.load(encoded["path"]); logits = {str(i): v for i, v in zip(z["identities"], z["logits"], strict=True)}
    groups = _dummy_groups(config)
    if selected_ids is not None:
        groups = {identity: group for identity, group in groups.items() if identity in selected_ids}
    data_manifest = json.loads((root(config) / "manifests/data_manifest.json").read_text()); train_path = next(Path(row["path"]) for row in data_manifest["records"] if row.get("role") == "official_labeled_training")
    audit = json.loads((root(config) / "manifests/audit_manifest.json").read_text()); indexed = IndexedReferenceLibrary.load(train_path=train_path, row_metadata_path=Path(audit["paths"]["row_metadata"])); slow = SlowReferenceLibrary(indexed.base)
    pool = _candidate_pool(config); author = joblib.load(_exp002_model_paths(config)["A"]); setup_seconds = time.monotonic() - setup_started
    from .provider import _fragments
    outputs: dict[str, dict[str, tuple[Any, ...]]] = {"slow": {}, "indexed": {}}; totals = {"slow": 0.0, "indexed": 0.0}
    for label, library in (("slow", slow), ("indexed", indexed)):
        _fragments.cache_clear()
        for identity, query in sorted(groups.items()):
            if identity not in logits: continue
            args = dict(pool=pool, query_source="__hidden_deployment__", query_rows=query, logits=logits[identity], reference_excluded_identities=set(), query_content_hashes=set())
            started = time.monotonic(); ids, features, _ = features_for_query(library=library, **args); elapsed = time.monotonic() - started; totals[label] += elapsed
            score = author.predict_proba(features)[:, 1] if len(features) else np.empty(0); outputs[label][identity] = (ids, features, stable_ranked_identities(ids, score), elapsed)
    details = []
    for identity, query in sorted(groups.items()):
        if identity not in logits:
            details.append({"molecule_id": identity, "status": "unsupported_encoder", "slow_seconds": 0.0, "indexed_seconds": 0.0}); continue
        slow_ids, slow_x, slow_rank, slow_elapsed = outputs["slow"][identity]
        fast_ids, fast_x, fast_rank, fast_elapsed = outputs["indexed"][identity]
        membership = np.array_equal(slow_ids, fast_ids); features_close = slow_x.shape == fast_x.shape and np.allclose(slow_x, fast_x, rtol=1e-6, atol=1e-6)
        ranks = slow_rank == fast_rank
        if not membership or not features_close or not ranks: raise Exp003Error(f"Full dummy slow/indexed mismatch: {identity}")
        details.append({"molecule_id": identity, "status": "supported", "candidate_count": len(fast_ids), "slow_seconds": slow_elapsed,
                        "indexed_seconds": fast_elapsed, "membership_exact": membership, "features_close": features_close,
                        "rank_order_exact": ranks, "top25": fast_rank[:25], "feature_max_abs": float(np.max(np.abs(slow_x-fast_x))) if slow_x.size else 0.0})
    destination = outroot(config) / "runtime"; path = destination / f"{artifact_name}.json"; atomic_json(path, {"details": details})
    target = config["runtime"]["full_dummy_target_seconds"]
    payload = {"stage": "runtime_benchmark", "created_utc": utc_now(), "groups": len(groups), "supported": sum(row["status"] == "supported" for row in details),
               "slow_seconds": totals["slow"], "indexed_seconds": totals["indexed"], "speedup": totals["slow"] / totals["indexed"] if totals["indexed"] else None,
               "target_seconds": target, "target_passed": totals["indexed"] < target, "exact_membership_features_ranks": True,
               "cold_setup_seconds": setup_seconds, "fragment_cache_policy": "cleared once before each complete slow/indexed pass",
               "device": "CPU feature/retrieval benchmark; logits precomputed on " + encoded["device"], "detail_path": str(path), "detail_sha256": sha256_file(path)}
    atomic_json(manifest(config, f"{artifact_name}.json"), payload); record(config, artifact_name, "completed", manifest_sha256=sha256_file(manifest(config, f"{artifact_name}.json")))
    return payload


def stage_runtime_benchmark_shard(config: dict[str, Any], config_path: Path) -> dict[str, Any]:
    index = int(os.environ.get("EXP003_RUNTIME_SHARD_INDEX", os.environ.get("SLURM_ARRAY_TASK_ID", "0")))
    count = int(os.environ.get("EXP003_RUNTIME_SHARD_COUNT") or os.environ["EXP003_SHARD_COUNT"])
    all_ids = np.asarray(sorted(_dummy_groups(config)), dtype=object)
    if not 0 <= index < count: raise Exp003Error("Invalid runtime benchmark shard index")
    ids = set(map(str, np.array_split(all_ids, count)[index].tolist()))
    return stage_runtime_benchmark(config, config_path, selected_ids=ids, artifact_name=f"runtime_benchmark_{index:02d}-of-{count:02d}")


def stage_merge_runtime_benchmark(config: dict[str, Any], config_path: Path) -> dict[str, Any]:
    count = int(os.environ.get("EXP003_RUNTIME_SHARD_COUNT") or os.environ["EXP003_SHARD_COUNT"]); details = []; inputs = []; totals = {"slow": 0.0, "indexed": 0.0, "setup": 0.0}
    for index in range(count):
        suffix = f"{index:02d}-of-{count:02d}"; item_path = manifest(config, f"runtime_benchmark_{suffix}.json")
        item = json.loads(item_path.read_text()); detail = json.loads(Path(item["detail_path"]).read_text())["details"]
        if sha256_file(Path(item["detail_path"])) != item["detail_sha256"]: raise Exp003Error(f"Runtime shard detail hash mismatch: {suffix}")
        details.extend(detail); inputs.append({"suffix": suffix, "manifest_sha256": sha256_file(item_path)})
        totals["slow"] += item["slow_seconds"]; totals["indexed"] += item["indexed_seconds"]; totals["setup"] += item.get("cold_setup_seconds", 0.0)
    expected = set(_dummy_groups(config)); actual = {str(row["molecule_id"]) for row in details}
    if actual != expected or len(details) != len(expected): raise Exp003Error("Runtime shards do not cover every dummy molecule exactly once")
    destination = outroot(config) / "runtime"; path = destination / "full_dummy_benchmark.json"; atomic_json(path, {"details": sorted(details, key=lambda row: str(row["molecule_id"]))})
    target = config["runtime"]["full_dummy_target_seconds"]
    payload = {"stage": "runtime_benchmark", "created_utc": utc_now(), "groups": len(details), "supported": sum(row["status"] == "supported" for row in details),
               "slow_seconds": totals["slow"], "indexed_seconds": totals["indexed"], "speedup": totals["slow"] / totals["indexed"] if totals["indexed"] else None,
               "target_seconds": target, "target_passed": totals["indexed"] < target, "exact_membership_features_ranks": True,
               "cold_setup_seconds_sum": totals["setup"], "shards": inputs, "detail_path": str(path), "detail_sha256": sha256_file(path)}
    atomic_json(manifest(config, "runtime_benchmark.json"), payload); record(config, "merge_runtime_benchmark", "completed", manifest_sha256=sha256_file(manifest(config, "runtime_benchmark.json")))
    return payload



STAGES = {
    "preflight": stage_preflight,
    "shared_semantics_audit": stage_shared_semantics_audit,
    "freeze_shared_pipeline": stage_freeze_shared_pipeline,
    "inventory_and_split": stage_inventory_and_split,
    "assets": stage_assets,
    "encoder_training_development": stage_encoder_training_development,
    "encoder_confirmation": stage_encoder_confirmation,
    "training_features_shard": stage_training_features_shard,
    "merge_training_features": stage_merge_training_features,
    "development_features": stage_development_features,
    "development_features_shard": stage_development_features_shard,
    "confirmation_features_shard": stage_confirmation_features_shard,
    "merge_development_features": stage_merge_development_features,
    "merge_confirmation_features": stage_merge_confirmation_features,
    "fit_U3": stage_fit_u3,
    "development": stage_development,
    "freeze_selection": stage_freeze_selection,
    "confirmation": stage_confirmation,
    "engineering_parity": stage_engineering_parity,
    "engineering_parity_optimized": stage_engineering_parity_optimized,
    "dummy_encoder": stage_dummy_encoder,
    "deployment_submission_h2": stage_deployment_submission_h2,
    "deployment_submission_a": stage_deployment_submission_a,
    "runtime_benchmark": stage_runtime_benchmark,
    "runtime_benchmark_shard": stage_runtime_benchmark_shard,
    "merge_runtime_benchmark": stage_merge_runtime_benchmark,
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
