"""Validate full/fast EXP014 rehearsals and mask-position invariants."""

from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path

import pandas as pd


PROBES = ("A-TRAIN", "B-PUBCHEM", "C-GEN", "D-TOP1", "E-LIBGATE")
PLACEHOLDER = "[Xe]"
REFERENCE = Path(
    "/mnt/weka/mbedrosian/data/enveda-casmi-2026/CASMI_Experiment_013/runs/full_control/submission.csv"
)


def digest(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def split(value: str) -> list[str]:
    return [item for item in str(value).split(";") if item]


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--full", type=Path, required=True)
    parser.add_argument("--fast", type=Path)
    args = parser.parse_args()
    full = args.full.resolve()
    receipt = json.loads((full / "exp014_probe_receipt.json").read_text())
    if receipt.get("status") != "ok" or receipt.get("path") != "full":
        raise RuntimeError("full rehearsal receipt is not complete")
    control_path = full / "submission_p_control.csv"
    if digest(control_path) != digest(REFERENCE):
        raise RuntimeError("unmasked P-control does not byte-match EXP013 validated control")
    control = pd.read_csv(control_path)
    probes = {name: pd.read_csv(full / f"probe_{name}.csv") for name in PROBES}
    for name, frame in probes.items():
        if list(frame.molecule_id) != list(control.molecule_id):
            raise RuntimeError(f"{name}: molecule order mismatch")
        if digest(full / f"probe_{name}.csv") != receipt["probe_sha256"][name]:
            raise RuntimeError(f"{name}: receipt hash mismatch")
    protected = 0
    class_positions = 0
    for index, row in enumerate(control.itertuples(index=False)):
        base = split(row.smiles)
        a = split(probes["A-TRAIN"].iloc[index].smiles)
        b = split(probes["B-PUBCHEM"].iloc[index].smiles)
        c = split(probes["C-GEN"].iloc[index].smiles)
        d = split(probes["D-TOP1"].iloc[index].smiles)
        e = split(probes["E-LIBGATE"].iloc[index].smiles)
        if d != base[:1]:
            raise RuntimeError(f"D-TOP1 differs at {row.molecule_id}")
        if e == base:
            protected += 1
        elif e != [PLACEHOLDER]:
            raise RuntimeError(f"E-LIBGATE is neither full nor masked at {row.molecule_id}")
        for position, candidate in enumerate(base):
            kept = sum(position < len(values) and values[position] == candidate for values in (a, b, c))
            if kept > 1:
                raise RuntimeError(f"overlapping A/B/C class at {row.molecule_id} rank {position + 1}")
            class_positions += kept
    abc = sum(receipt["candidate_class_counts"][name] for name in ("TRAIN", "PUBCHEM", "GEN"))
    if class_positions != abc or protected != receipt["library_protected_rows"]:
        raise RuntimeError("aggregate mask counts differ from receipt")
    result = {
        "status": "ok",
        "full_run": str(full),
        "unmasked_p_control_sha256": digest(control_path),
        "reference_p_control_sha256": digest(REFERENCE),
        "class_partition_candidates": sum(receipt["candidate_class_counts"].values()),
        "abc_kept_positions": class_positions,
        "library_protected_rows": protected,
        "probe_sha256": receipt["probe_sha256"],
    }
    if args.fast:
        fast = args.fast.resolve()
        fast_receipt = json.loads((fast / "exp014_probe_receipt.json").read_text())
        selected = fast_receipt["selected_probe"]
        if fast_receipt.get("path") != "fast_commit" or digest(fast / "submission.csv") != receipt["probe_sha256"][selected]:
            raise RuntimeError("fast-path output does not match rehearsed fixture")
        result["fast_run"] = str(fast)
        result["fast_probe"] = selected
        result["fast_wall_s"] = json.loads((fast / "run_state.json").read_text())["wall_s"]
    print(json.dumps(result, indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
