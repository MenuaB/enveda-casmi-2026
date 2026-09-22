#!/usr/bin/env python3
"""Fail closed unless two EXP003 deployment CSVs are byte-for-byte rank equivalent."""
from __future__ import annotations

import argparse
import csv
import hashlib
import json
from pathlib import Path


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def read_submission(path: Path) -> list[tuple[str, str]]:
    with path.open(newline="", encoding="utf-8") as handle:
        rows = list(csv.DictReader(handle))
    if not rows or set(rows[0]) != {"molecule_id", "smiles"}:
        raise ValueError(f"{path}: expected only molecule_id,smiles columns and at least one row")
    output = [(str(row["molecule_id"]), str(row["smiles"])) for row in rows]
    ids = [row[0] for row in output]
    if any(not value for value in ids) or len(ids) != len(set(ids)):
        raise ValueError(f"{path}: molecule IDs are empty or duplicated")
    for molecule_id, value in output:
        ranked = value.split(";")
        if not value or not 1 <= len(ranked) <= 25 or any(not item for item in ranked) or len(ranked) != len(set(ranked)):
            raise ValueError(f"{path}: {molecule_id} has an invalid ranked list")
    return output


def compare(local: Path, kaggle: Path) -> dict[str, object]:
    expected, actual = read_submission(local), read_submission(kaggle)
    expected_ids, actual_ids = [row[0] for row in expected], [row[0] for row in actual]
    id_order_exact = expected_ids == actual_ids
    mismatches = []
    if id_order_exact:
        mismatches = [molecule_id for (molecule_id, left), (_, right) in zip(expected, actual, strict=True) if left != right]
    return {
        "local_path": str(local), "local_sha256": sha256(local), "kaggle_path": str(kaggle), "kaggle_sha256": sha256(kaggle),
        "rows": len(expected), "molecule_id_order_exact": id_order_exact,
        "ranked_smiles_exact": id_order_exact and not mismatches,
        "mismatch_count": len(mismatches) if id_order_exact else max(len(expected), len(actual)),
        "mismatch_examples": mismatches[:10],
    }


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--local", type=Path, required=True)
    parser.add_argument("--kaggle", type=Path, required=True)
    parser.add_argument("--report", type=Path, required=True)
    args = parser.parse_args()
    result = compare(args.local, args.kaggle)
    args.report.parent.mkdir(parents=True, exist_ok=True)
    args.report.write_text(json.dumps(result, indent=2, sort_keys=True) + "\n")
    if not result["ranked_smiles_exact"]:
        raise SystemExit("EXP003 local/Kaggle ranked output mismatch")
    print(json.dumps(result, sort_keys=True))


if __name__ == "__main__":
    main()
