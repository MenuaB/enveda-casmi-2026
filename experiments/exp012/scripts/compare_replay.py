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
    first_state = json.loads((PRIVATE / "runs/smoke_stress/run_state.json").read_text())
    replay_state = json.loads((PRIVATE / "runs/smoke_stress_reordered/run_state.json").read_text())
    if first_state.get("status") != "complete" or replay_state.get("status") != "complete":
        raise RuntimeError("both reordered-replay runs must be complete")
    if first_state.get("notebook_sha256") != replay_state.get("notebook_sha256"):
        raise RuntimeError("reordered replay used a different notebook build")
    first_input = first_state["receipt"]["input"]
    replay_input = replay_state["receipt"]["input"]
    if first_input.get("canonical_test_sha256") != replay_input.get("canonical_test_sha256"):
        raise RuntimeError("canonicalized test payloads differ")
    first_path = PRIVATE / "runs/smoke_stress/submission.csv"
    replay_path = PRIVATE / "runs/smoke_stress_reordered/submission.csv"
    first = pd.read_csv(first_path).set_index("molecule_id").smiles.to_dict()
    replay = pd.read_csv(replay_path).set_index("molecule_id").smiles.to_dict()
    if first != replay:
        changed = sorted(str(key) for key in first if first.get(key) != replay.get(key))
        raise RuntimeError(f"reordered replay changed molecule-identity outputs: {changed}")
    result = {
        "molecules": len(first), "identity_mapping_equal": True,
        "notebook_sha256": first_state["notebook_sha256"],
        "canonical_test_sha256": first_input["canonical_test_sha256"],
        "first_sha256": hashlib.sha256(first_path.read_bytes()).hexdigest(),
        "reordered_sha256": hashlib.sha256(replay_path.read_bytes()).hexdigest(),
        "first_receipt_sha256": first_state["receipt_sha256"],
        "reordered_receipt_sha256": replay_state["receipt_sha256"],
    }
    (EXP / "manifests/reordered_replay.json").write_text(json.dumps(result, indent=2, sort_keys=True) + "\n")
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
