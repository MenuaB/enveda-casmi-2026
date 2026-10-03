"""Verify reordered-input replay is identical by molecule identity."""

from __future__ import annotations

import hashlib
import json
from pathlib import Path

import pandas as pd


ROOT = Path(__file__).resolve().parents[3]
EXP = ROOT / "experiments/exp012"
PRIVATE = Path("/mnt/weka/mbedrosian/data/enveda-casmi-2026/CASMI_Experiment_012")


def main() -> None:
    first_path = PRIVATE / "runs/smoke_stress/submission.csv"
    replay_path = PRIVATE / "runs/smoke_stress_reordered/submission.csv"
    first = pd.read_csv(first_path).set_index("molecule_id").smiles.to_dict()
    replay = pd.read_csv(replay_path).set_index("molecule_id").smiles.to_dict()
    if first != replay:
        changed = sorted(str(key) for key in first if first.get(key) != replay.get(key))
        raise RuntimeError(f"reordered replay changed molecule-identity outputs: {changed}")
    result = {
        "molecules": len(first), "identity_mapping_equal": True,
        "first_sha256": hashlib.sha256(first_path.read_bytes()).hexdigest(),
        "reordered_sha256": hashlib.sha256(replay_path.read_bytes()).hexdigest(),
    }
    (EXP / "manifests/reordered_replay.json").write_text(json.dumps(result, indent=2, sort_keys=True) + "\n")
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
