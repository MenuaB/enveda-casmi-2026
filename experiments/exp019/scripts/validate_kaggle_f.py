"""Validate a completed F-arm Kaggle commit: fast-path receipt, fixture identity, output structure."""

from __future__ import annotations

import argparse
import csv
import hashlib
import json
from pathlib import Path

from rdkit import Chem, RDLogger
from rdkit.Chem.MolStandardize import rdMolStandardize

RDLogger.DisableLog("rdApp.*")
SAMPLE = Path("/mnt/weka/mbedrosian/data/enveda-casmi-2026/CASMI_Experiment_017/kaggle_served_competition/sample_submission.csv")
TAUT = rdMolStandardize.TautomerEnumerator()


def digest(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def key(value: str):
    mol = Chem.MolFromSmiles(value)
    return Chem.MolToInchiKey(TAUT.Canonicalize(mol))[:14] if mol is not None else None


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--arm", required=True)
    parser.add_argument("--kaggle-dir", type=Path, required=True)
    parser.add_argument("--fixture", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    receipt = json.loads((args.kaggle_dir / "exp017_receipt.json").read_text())
    output = args.kaggle_dir / "submission.csv"
    problems = []
    if receipt.get("status") != "ok" or receipt.get("arm") != args.arm:
        problems.append("receipt status/arm")
    if receipt.get("path") != "fast_commit":
        problems.append(f"execution path is {receipt.get('path')!r}, expected fast_commit")
    decision = receipt.get("fast_path_decision", {})
    if not decision.get("fast") or decision.get("rerun_env_present"):
        problems.append("fast-path decision")
    if digest(output) != receipt.get("submission_sha256") or digest(output) != digest(args.fixture):
        problems.append("submission differs from receipt/fixture")
    ids = [r["molecule_id"] for r in csv.DictReader(SAMPLE.open())]
    rows = list(csv.DictReader(output.open()))
    if [r["molecule_id"] for r in rows] != ids:
        problems.append("molecule order")
    for r in rows:
        values = [v for v in r["smiles"].split(";") if v]
        keys = [key(v) for v in values]
        if not 1 <= len(values) <= 25 or any(k is None for k in keys) or len(set(keys)) != len(keys):
            problems.append(f"bad row {r['molecule_id']}")
    result = {"arm": args.arm, "receipt_sha256": digest(args.kaggle_dir / "exp017_receipt.json"),
              "execution_path": receipt.get("path"), "submission_sha256": digest(output), "rows": len(rows),
              "fast_path_decision_checks": decision.get("checks"), "mirror_smoke": receipt.get("mirror_smoke"),
              "problems": problems, "valid": not problems}
    args.out.write_text(json.dumps(result, indent=2, sort_keys=True) + "\n")
    print(json.dumps(result, indent=2, sort_keys=True))
    if problems:
        raise SystemExit("validation failed")


if __name__ == "__main__":
    main()
