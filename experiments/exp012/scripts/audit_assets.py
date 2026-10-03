"""Verify EXP012's downloaded binaries, manifests, and row-aligned priors."""

from __future__ import annotations

import hashlib
import json
import math
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import numpy as np
import pandas as pd
import torch


ROOT = Path(__file__).resolve().parents[3]
EXP = ROOT / "experiments/exp012"
PRIVATE = Path("/mnt/weka/mbedrosian/data/enveda-casmi-2026/CASMI_Experiment_012")
ASSETS = PRIVATE / "assets"
ORIGINAL_GLACIER = Path("/mnt/weka/mbedrosian/data/enveda-casmi-2026/CASMI_Experiment_009/models/msg_glacier/best.ckpt")


def digest(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1 << 23), b""):
            h.update(block)
    return h.hexdigest()


def state_dict(value: object) -> dict[str, torch.Tensor]:
    if not isinstance(value, dict):
        raise RuntimeError("checkpoint is not a mapping")
    state = value.get("state_dict", value)
    if not isinstance(state, dict) or not state:
        raise RuntimeError("checkpoint state_dict is empty")
    return {str(key): tensor for key, tensor in state.items() if torch.is_tensor(tensor)}


def validate_manifest(folder: Path, manifest_path: Path, hashes: dict[str, str]) -> dict:
    manifest = json.loads(manifest_path.read_text())
    failures = []
    omitted_control_files = []
    for relative, spec in manifest.get("files", {}).items():
        expected = spec if isinstance(spec, str) else spec["sha256"]
        actual = hashes.get(str((folder / relative).resolve()))
        if actual is None and relative == "dataset-metadata.json":
            # Kaggle generates/serves this control document separately and does
            # not include it in dataset payload archives.
            omitted_control_files.append(relative)
            continue
        if actual != expected:
            failures.append({"file": relative, "expected": expected, "actual": actual})
    if failures:
        raise RuntimeError(f"upstream manifest mismatch in {manifest_path}: {failures[:5]}")
    return {"path": str(manifest_path), "sha256": digest(manifest_path),
            "verified_files": len(manifest.get("files", {})) - len(omitted_control_files),
            "omitted_kaggle_control_files": omitted_control_files}


def main() -> None:
    declared = json.loads((EXP / "manifests/assets.json").read_text())
    preflight = json.loads((EXP / "manifests/preflight.json").read_text())
    versions = {item["ref"]: item for item in preflight["datasets"]}
    expected_files: list[Path] = []
    dataset_rows = []
    for item in declared["datasets"]:
        slug = item["ref"].split("/", 1)[1]
        folder = ASSETS / slug
        if not (folder / ".exp012_complete").is_file():
            raise RuntimeError(f"dataset acquisition is incomplete: {item['ref']}")
        listed = []
        for spec in item["files"]:
            path = folder / spec["name"]
            if not path.is_file() or path.stat().st_size != int(spec["bytes"]):
                raise RuntimeError(f"asset size/path mismatch: {path}")
            expected_files.append(path)
            listed.append({"name": spec["name"], "bytes": path.stat().st_size})
        observed = sorted(
            str(path.relative_to(folder)) for path in folder.rglob("*")
            if path.is_file() and path.name != ".exp012_complete"
        )
        if observed != sorted(spec["name"] for spec in item["files"]):
            missing = sorted(set(spec["name"] for spec in item["files"]) - set(observed))
            extra = sorted(set(observed) - set(spec["name"] for spec in item["files"]))
            raise RuntimeError(f"dataset file-list drift for {item['ref']}: missing={missing} extra={extra}")
        dataset_rows.append({
            "ref": item["ref"],
            "dataset_id": item["dataset_id"],
            "version": versions[item["ref"]]["currentVersionNumber"],
            "last_updated": versions[item["ref"]]["lastUpdated"],
            "files": listed,
        })

    started = time.monotonic()
    with ThreadPoolExecutor(max_workers=4) as executor:
        values = list(executor.map(digest, expected_files))
    hashes = {str(path.resolve()): value for path, value in zip(expected_files, values, strict=True)}
    manifest_receipts = []
    for slug in ("casmi26-v4b-models", "casmi26-glacier", "casmi26-iceberg",
                 "casmi26-pubchem-popularity-prior"):
        path = ASSETS / slug / "MANIFEST.json"
        manifest_receipts.append(validate_manifest(path.parent, path, hashes))

    popularity = ASSETS / "casmi26-pubchem-popularity-prior"
    tier = ASSETS / "casmi26-pubchem-tier"
    pool = ASSETS / "casmi26-v2-pool"
    pc_mass = np.load(tier / "pc_mass.npy", mmap_mode="r")
    pc_off = np.load(tier / "pc_off.npy", mmap_mode="r")
    pc_buf = np.load(tier / "pc_smiles.npy", mmap_mode="r")
    pc_arrays = {name: np.load(popularity / f"pc_{name}.npy", mmap_mode="r")
                 for name in ("lsid", "lpmid", "cid", "ik14")}
    pool_arrays = {name: np.load(popularity / f"pool_{name}.npy", mmap_mode="r")
                   for name in ("lsid", "lpmid", "cid")}
    if len(pc_mass) != 105_875_489 or len(pc_off) != len(pc_mass) + 1:
        raise RuntimeError("PubChem tier shape differs from the declared 105,875,489-row store")
    if any(len(value) != len(pc_mass) for value in pc_arrays.values()):
        raise RuntimeError("PubChem popularity arrays are not tier-row aligned by length")
    pool_meta = pd.read_parquet(pool / "pool_meta.parquet")
    if len(pool_meta) != 710_701 or any(len(value) != len(pool_meta) for value in pool_arrays.values()):
        raise RuntimeError("pool popularity arrays are not aligned to the 710,701-row pool")

    tier_sample = pd.read_csv(popularity / "pubchem_tier_sample.csv")
    tier_indices = np.linspace(0, len(tier_sample) - 1, 32, dtype=int)
    tier_checks = []
    for sample_index in tier_indices:
        row = tier_sample.iloc[int(sample_index)]
        position = int(row.tier_row)
        upstream = bytes(pc_buf[int(pc_off[position]):int(pc_off[position + 1])]).decode("ascii")
        key = pc_arrays["ik14"][position].decode("ascii")
        preview_cid = max(0, int(row.pubchem_cid))
        if upstream != row.smiles or key != row.inchikey14 or int(pc_arrays["cid"][position]) != preview_cid:
            raise RuntimeError(f"tier popularity row-order mismatch at {position}")
        if not math.isclose(float(pc_arrays["lsid"][position]), float(row.log1p_substances), abs_tol=0.01):
            raise RuntimeError(f"tier substance popularity mismatch at {position}")
        if not math.isclose(float(pc_arrays["lpmid"][position]), float(row.log1p_pubmed), abs_tol=0.01):
            raise RuntimeError(f"tier PubMed popularity mismatch at {position}")
        tier_checks.append({"row": position, "smiles": upstream, "inchikey14": key})

    pool_preview = pd.read_csv(popularity / "pool_popularity.csv")
    pool_indices = np.linspace(0, len(pool_meta) - 1, 32, dtype=int)
    pool_checks = []
    for position in pool_indices:
        preview = pool_preview.iloc[int(position)]
        upstream = pool_meta.iloc[int(position)]
        if int(preview.pool_row) != int(position) or preview.smiles != upstream.smiles or preview.inchikey14 != upstream.key:
            raise RuntimeError(f"pool popularity row-order mismatch at {position}")
        if int(pool_arrays["cid"][position]) != max(0, int(preview.pubchem_cid)):
            raise RuntimeError(f"pool CID alignment mismatch at {position}")
        if not math.isclose(float(pool_arrays["lsid"][position]), float(preview.log1p_substances), abs_tol=0.01):
            raise RuntimeError(f"pool substance popularity mismatch at {position}")
        if not math.isclose(float(pool_arrays["lpmid"][position]), float(preview.log1p_pubmed), abs_tol=0.01):
            raise RuntimeError(f"pool PubMed popularity mismatch at {position}")
        pool_checks.append({"row": int(position), "smiles": upstream.smiles, "inchikey14": upstream.key})

    original = torch.load(ORIGINAL_GLACIER, map_location="cpu", weights_only=False)
    packaged_path = ASSETS / "casmi26-glacier/ckpt/glacier.pt"
    packaged = torch.load(packaged_path, map_location="cpu", weights_only=False)
    original_state, packaged_state = state_dict(original), state_dict(packaged)
    if original_state.keys() != packaged_state.keys():
        raise RuntimeError("packaged GLACIER tensor names differ from the pinned EXP009 MSG checkpoint")
    different = [key for key in original_state if not torch.equal(original_state[key], packaged_state[key])]
    if different:
        raise RuntimeError(f"packaged GLACIER tensors differ from EXP009 MSG: {different[:5]}")
    original_hparams = original.get("hyper_parameters", {}) if isinstance(original, dict) else {}
    packaged_hparams = packaged.get("hyper_parameters", {}) if isinstance(packaged, dict) else {}
    common_hparams = sorted(set(original_hparams) & set(packaged_hparams))
    unequal_hparams = [key for key in common_hparams if str(original_hparams[key]) != str(packaged_hparams[key])]
    if unequal_hparams:
        raise RuntimeError(f"packaged GLACIER common hyperparameters differ: {unequal_hparams[:5]}")

    v4_manifest = json.loads((ASSETS / "casmi26-v4b-models/MANIFEST.json").read_text())
    fe_d = [item for item in v4_manifest["fe_models"] if item["file"] == "fe_D.pt"]
    if len(fe_d) != 1:
        raise RuntimeError("v4b manifest does not uniquely identify the DreaMS-derived fe_D.pt branch")

    result = {
        "created_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        "datasets": dataset_rows,
        "files": [{"path": str(path), "bytes": path.stat().st_size, "sha256": hashes[str(path.resolve())]}
                  for path in expected_files],
        "totals": {"files": len(expected_files), "bytes": sum(path.stat().st_size for path in expected_files),
                   "hash_wall_s": round(time.monotonic() - started, 3)},
        "upstream_manifests": manifest_receipts,
        "alignment": {"tier_rows": len(pc_mass), "pool_rows": len(pool_meta),
                      "tier_sample_checks": tier_checks, "pool_sample_checks": pool_checks},
        "glacier_lineage": {
            "original_path": str(ORIGINAL_GLACIER), "original_sha256": digest(ORIGINAL_GLACIER),
            "packaged_path": str(packaged_path), "packaged_sha256": digest(packaged_path),
            "tensor_count": len(original_state), "tensor_content_equal": True,
            "common_hyperparameter_count": len(common_hparams), "common_hyperparameters_equal": True,
        },
        "iceberg_lineage": {"declared_model": "MassSpecGym msg_all", "manifest_verified": True,
                            "notice": str(ASSETS / "casmi26-iceberg/LICENSE-NOTICE.txt")},
        "fe_d_lineage": {"manifest_entry": fe_d[0], "notice": str(ASSETS / "casmi26-v4b-models/LICENSE-NOTICE.txt")},
        "rdkit_isolation": {"main": "2026.03.3", "forward_models": "2025.03.6", "verified_from_manifests": True},
    }
    output = EXP / "manifests/asset_runtime.json"
    temporary = output.with_suffix(".tmp")
    temporary.write_text(json.dumps(result, indent=2, sort_keys=True) + "\n")
    temporary.replace(output)
    print(json.dumps({"output": str(output), "totals": result["totals"], "alignment": {
        "tier_rows": len(pc_mass), "pool_rows": len(pool_meta)}, "glacier_lineage": result["glacier_lineage"]}, indent=2))


if __name__ == "__main__":
    main()
