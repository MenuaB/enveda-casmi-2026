"""Prepare deterministic EXP013 local interfaces without duplicating assets."""

from __future__ import annotations

import hashlib
import json
import os
from pathlib import Path

import numpy as np
import pandas as pd


ROOT = Path(__file__).resolve().parents[3]
EXP = ROOT / "experiments/exp013"
PRIVATE12 = Path("/mnt/weka/mbedrosian/data/enveda-casmi-2026/CASMI_Experiment_012")
PRIVATE13 = Path("/mnt/weka/mbedrosian/data/enveda-casmi-2026/CASMI_Experiment_013")
FULL12 = PRIVATE12 / "inputs/full"
PC_PARENT = PRIVATE12 / "runs/full/pc_lists.json"


def sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def hashed(mid: str) -> str:
    return hashlib.sha256(f"exp013|20261004|smoke|{mid}".encode()).hexdigest()


def link_assets(root: Path) -> None:
    root.mkdir(parents=True, exist_ok=True)
    for source in FULL12.iterdir():
        if source.name == "competition":
            continue
        target = root / source.name
        if target.exists() or target.is_symlink():
            continue
        target.symlink_to(source.resolve(), target_is_directory=True)


def main() -> None:
    PRIVATE13.mkdir(parents=True, exist_ok=True)
    (PRIVATE13 / "inputs").mkdir(parents=True, exist_ok=True)
    full = PRIVATE13 / "inputs/full"
    if not full.exists():
        full.symlink_to(FULL12, target_is_directory=True)

    source_comp = FULL12 / "competition"
    test = pd.read_parquet(source_comp / "test.parquet")
    sample = pd.read_csv(source_comp / "sample_submission.csv")
    ids = [str(value) for value in sample.molecule_id]
    regular = sorted(ids, key=lambda mid: (hashed(mid), mid))[:16]
    parent = json.loads(PC_PARENT.read_text())
    mass = np.load(PRIVATE12 / "assets/casmi26-pubchem-tier/pc_mass.npy", mmap_mode="r")
    counts = {}
    views = test.groupby(test.molecule_id.astype(str)).size().to_dict()
    for mid in ids:
        target = float(parent[mid]["target"])
        tol = target * 10e-6
        counts[mid] = int(
            np.searchsorted(mass, target + tol, "right")
            - np.searchsorted(mass, target - tol, "left")
        )
    remaining = [mid for mid in ids if mid not in set(regular)]
    stress = sorted(
        remaining,
        key=lambda mid: (-counts[mid], -int(views.get(mid, 0)), hashed(mid), mid),
    )[:16]
    selected = regular + stress
    smoke = PRIVATE13 / "inputs/smoke_stress"
    link_assets(smoke)
    comp = smoke / "competition"
    comp.mkdir(parents=True, exist_ok=True)
    chosen_test = test[test.molecule_id.astype(str).isin(selected)].copy()
    order = {mid: i for i, mid in enumerate(selected)}
    chosen_test["_order"] = chosen_test.molecule_id.astype(str).map(order)
    chosen_test = chosen_test.sort_values(["_order", "spectrum_id"], kind="mergesort").drop(columns="_order")
    chosen_sample = sample[sample.molecule_id.astype(str).isin(selected)].copy()
    chosen_sample["_order"] = chosen_sample.molecule_id.astype(str).map(order)
    chosen_sample = chosen_sample.sort_values("_order", kind="mergesort").drop(columns="_order")
    chosen_test.to_parquet(comp / "test.parquet", index=False)
    chosen_sample.to_csv(comp / "sample_submission.csv", index=False)
    train_target = comp / "train.parquet"
    if not train_target.exists():
        train_target.symlink_to((source_comp / "train.parquet").resolve())

    manifest = {
        "regular": regular,
        "stress": stress,
        "selected": selected,
        "window_counts": {mid: counts[mid] for mid in selected},
        "view_counts": {mid: int(views.get(mid, 0)) for mid in selected},
        "test_sha256": sha(comp / "test.parquet"),
        "sample_sha256": sha(comp / "sample_submission.csv"),
        "rules": {
            "regular": "sha256(UTF8(exp013|20261004|smoke|molecule_id)), ascending",
            "stress": "remaining descending PubChem 10ppm rows, then views, hash, molecule_id",
        },
    }
    path = EXP / "manifests/interface_inputs.json"
    path.write_text(json.dumps(manifest, indent=2, sort_keys=True) + "\n")
    print(json.dumps(manifest, indent=2))


if __name__ == "__main__":
    main()
