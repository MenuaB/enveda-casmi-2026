"""Create deterministic no-label smoke/stress, replay, and full interface inputs."""

from __future__ import annotations

import hashlib
import json
import os
import sys
from pathlib import Path

import numpy as np
import pandas as pd


ROOT = Path(__file__).resolve().parents[3]
EXP = ROOT / "experiments/exp012"
PRIVATE = Path("/mnt/weka/mbedrosian/data/enveda-casmi-2026/CASMI_Experiment_012")
ASSETS = PRIVATE / "assets"
sys.dont_write_bytecode = True
RAW = Path("/mnt/weka/mbedrosian/data/enveda-casmi-2026/CASMI_Experiment_001/raw")
TEST = RAW / "release-2fa29c4aa06e93b4/test.parquet"
TRAIN = RAW / "release-9423f90ec08b941a/train.parquet"
SAMPLE = ROOT / "data/raw/release-34c45718efeb03b9/sample_submission.csv"
DATASET_NAMES = [
    "casmi26-fp-models-v2", "casmi26-pubchem-popularity-prior", "casmi26-ranker-features",
    "casmi26-simulated-ranker-rows", "casmi26-fpnet-full1", "casmi26-glacier", "casmi26-iceberg",
    "casmi26-pubchem-tier", "casmi26-v2-pool", "casmi26-v3-models", "casmi26-v4b-models",
    "chebi-lipidmaps-casmi26", "coconut-casmi26-candidates", "rdkit-2026-3-3-wheel",
]


def key(molecule_id: object) -> str:
    value = f"exp012|20261003|smoke|{molecule_id}".encode()
    return hashlib.sha256(value).hexdigest()


def link(source: Path, target: Path) -> None:
    if target.is_symlink():
        if target.resolve() != source.resolve():
            raise RuntimeError(f"existing symlink has wrong target: {target}")
        return
    if target.exists():
        raise RuntimeError(f"refusing to replace existing path: {target}")
    target.symlink_to(source)


def input_root(name: str, test: pd.DataFrame, sample_ids: list[object]) -> Path:
    root = PRIVATE / "inputs" / name
    root.mkdir(parents=True, exist_ok=True)
    for dataset in DATASET_NAMES:
        link(ASSETS / dataset, root / dataset)
    comp = root / "competition"
    comp.mkdir(exist_ok=True)
    test.to_parquet(comp / "test.parquet", index=False)
    link(TRAIN, comp / "train.parquet")
    pd.DataFrame({"molecule_id": sample_ids, "smiles": ""}).to_csv(comp / "sample_submission.csv", index=False)
    return root


def main() -> None:
    test = pd.read_parquet(TEST)
    sample = pd.read_csv(SAMPLE)
    ids = list(dict.fromkeys(test.molecule_id.tolist()))
    if ids != sample.molecule_id.tolist() or len(ids) != 400:
        raise RuntimeError("local full interface test/sample mismatch")

    regular = sorted(ids, key=lambda molecule_id: (key(molecule_id), str(molecule_id)))[:16]
    remaining = [molecule_id for molecule_id in ids if molecule_id not in set(regular)]
    pc_mass = np.load(ASSETS / "casmi26-pubchem-tier/pc_mass.npy", mmap_mode="r")
    sys.path.insert(0, str(ASSETS / "casmi26-v4b-models/code"))
    from casmi import chem

    stress_rows = []
    for molecule_id in remaining:
        group = test[test.molecule_id == molecule_id]
        neutral = chem.neutral_mass(group.precursor_mz.to_numpy(np.float64), group.adduct.to_numpy())
        neutral = neutral[np.isfinite(neutral)]
        target = float(np.median(neutral)) if len(neutral) else float("nan")
        if np.isfinite(target):
            tolerance = target * 10e-6
            count = int(np.searchsorted(pc_mass, target + tolerance, "right") -
                        np.searchsorted(pc_mass, target - tolerance, "left"))
        else:
            count = -1
        peaks = int(sum(len(value) for value in group.ms2_mzs))
        stress_rows.append((molecule_id, len(group), peaks, count, key(molecule_id)))
    stress_rows.sort(key=lambda row: (-row[1], -row[2], -row[3], row[4], str(row[0])))
    stress = [row[0] for row in stress_rows[:16]]
    selected = regular + stress

    smoke_test = test[test.molecule_id.isin(selected)].copy()
    order = {molecule_id: index for index, molecule_id in enumerate(selected)}
    smoke_test["_order"] = smoke_test.molecule_id.map(order)
    smoke_test = smoke_test.sort_values(["_order", "spectrum_id"]).drop(columns="_order")
    smoke_root = input_root("smoke_stress", smoke_test, selected)

    replay_ids = list(reversed(selected))
    replay = smoke_test.iloc[::-1].copy()
    replay["_order"] = replay.molecule_id.map({molecule_id: index for index, molecule_id in enumerate(replay_ids)})
    replay = replay.sort_values(["_order", "spectrum_id"], ascending=[True, False]).drop(columns="_order")
    replay_root = input_root("smoke_stress_reordered", replay, replay_ids)

    full_root = PRIVATE / "inputs/full"
    full_root.mkdir(parents=True, exist_ok=True)
    for dataset in DATASET_NAMES:
        link(ASSETS / dataset, full_root / dataset)
    comp = full_root / "competition"
    comp.mkdir(exist_ok=True)
    link(TEST, comp / "test.parquet")
    link(TRAIN, comp / "train.parquet")
    link(SAMPLE, comp / "sample_submission.csv")

    manifest = {
        "seed": 20261003,
        "hash_rule": "sha256(UTF8(exp012|20261003|smoke|molecule_id)), ascending hex then molecule_id",
        "stress_rule": "remaining: descending view count, peak count, 10ppm PubChem mass-window count, then hash",
        "labels_used": False,
        "regular_ids": [str(value) for value in regular],
        "stress": [{"molecule_id": str(row[0]), "views": row[1], "peaks": row[2], "mass_window_candidates": row[3]}
                   for row in stress_rows[:16]],
        "roots": {"smoke_stress": str(smoke_root), "reordered": str(replay_root), "full": str(full_root)},
    }
    (EXP / "manifests/interface_inputs.json").write_text(json.dumps(manifest, indent=2, sort_keys=True) + "\n")
    print(json.dumps(manifest, indent=2))


if __name__ == "__main__":
    main()
