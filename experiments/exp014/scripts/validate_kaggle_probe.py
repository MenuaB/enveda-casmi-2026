"""Validate a completed Kaggle probe commit against its receipt and the local fixture.

Checks (all must hold): receipt/output agreement, schema and ID order vs the
sample submission, 1-25 valid SMILES per row, no duplicate identity per row
(placeholders included), placeholders only from the allowed list, and the
real-candidate positions compared with the local rehearsal's probe file.
Differences from the local file are reported, not failed: the champion path is
not bit-reproducible across environments (see EXP017 report), and hidden scoring
reruns the notebook anyway.
"""

from __future__ import annotations

import argparse
import csv
import hashlib
import json
from pathlib import Path

from rdkit import Chem, RDLogger
from rdkit.Chem.MolStandardize import rdMolStandardize

from experiments.exp014.exp014_probe import PLACEHOLDERS

RDLogger.DisableLog("rdApp.*")
SAMPLE = Path("/mnt/weka/mbedrosian/data/enveda-casmi-2026/CASMI_Experiment_017/kaggle_served_competition/sample_submission.csv")
TAUT = rdMolStandardize.TautomerEnumerator()


def digest(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def key(value: str) -> str | None:
    mol = Chem.MolFromSmiles(value)
    return Chem.MolToInchiKey(TAUT.Canonicalize(mol))[:14] if mol is not None else None


def rows(path: Path) -> list[tuple[str, list[str]]]:
    with path.open() as stream:
        return [(r["molecule_id"], [v for v in r["smiles"].split(";") if v]) for r in csv.DictReader(stream)]


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--probe", required=True)
    parser.add_argument("--kaggle-dir", type=Path, required=True)
    parser.add_argument("--local-probe", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    receipt = json.loads((args.kaggle_dir / "exp014_probe_receipt.json").read_text())
    output = args.kaggle_dir / "submission.csv"
    actual = digest(output)
    problems: list[str] = []
    if receipt.get("status") != "ok" or receipt.get("selected_probe") != args.probe:
        problems.append("receipt status/probe")
    if receipt.get("submission_sha256") != actual:
        problems.append("receipt/output sha mismatch")
    if receipt.get("path") == "full" and receipt["probe_sha256"].get(args.probe) != actual:
        problems.append("probe_sha256 mismatch")
    expected_ids = [r["molecule_id"] for r in csv.DictReader(SAMPLE.open())]
    got = rows(output)
    if [m for m, _ in got] != expected_ids:
        problems.append("molecule order/ids differ from sample submission")
    placeholders = set(PLACEHOLDERS)
    stats = {"rows": len(got), "real_candidates": 0, "placeholders": 0, "guess_min": 99, "guess_max": 0}
    for mid, values in got:
        if not 1 <= len(values) <= 25:
            problems.append(f"{mid}: {len(values)} guesses")
        keys = [key(v) for v in values]
        if any(k is None for k in keys):
            problems.append(f"{mid}: invalid SMILES")
        if len(set(keys)) != len(keys):
            problems.append(f"{mid}: duplicate identity")
        stats["guess_min"], stats["guess_max"] = min(stats["guess_min"], len(values)), max(stats["guess_max"], len(values))
        stats["placeholders"] += sum(v in placeholders for v in values)
        stats["real_candidates"] += sum(v not in placeholders for v in values)
    local = dict(rows(args.local_probe))
    same_rows = same_real_positions = real_in_local = 0
    for mid, values in got:
        ref = local.get(mid, [])
        same_rows += values == ref
        mine = {i: v for i, v in enumerate(values) if v not in placeholders}
        theirs = {i: v for i, v in enumerate(ref) if v not in placeholders}
        same_real_positions += sum(theirs.get(i) == v for i, v in mine.items())
        real_in_local += len(theirs)
    result = {
        "probe": args.probe, "kaggle_dir": str(args.kaggle_dir), "execution_path": receipt.get("path"),
        "submission_sha256": actual, "receipt_sha256": digest(args.kaggle_dir / "exp014_probe_receipt.json"),
        "unmasked_p_control_sha256": receipt.get("unmasked_p_control_sha256"),
        "candidate_class_counts": receipt.get("candidate_class_counts"), "stats": stats,
        "local_probe": str(args.local_probe), "local_probe_sha256": digest(args.local_probe),
        "vs_local": {"identical_rows": same_rows, "kaggle_real_candidates_at_same_position_in_local": same_real_positions,
                     "kaggle_real_candidates": stats["real_candidates"], "local_real_candidates": real_in_local},
        "problems": problems, "valid": not problems,
    }
    args.out.write_text(json.dumps(result, indent=2, sort_keys=True) + "\n")
    print(json.dumps(result, indent=2, sort_keys=True))
    if problems:
        raise SystemExit("validation failed")


if __name__ == "__main__":
    main()
