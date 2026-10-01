"""Freeze the permitted EXP010 2,048-identity training downscale and shards."""
from __future__ import annotations

import hashlib
import json
import os
from pathlib import Path

import pyarrow as pa
import pyarrow.parquet as pq

ROOT = Path(__file__).resolve().parents[3]
EXP = ROOT / "experiments/exp010"
PRIVATE = Path(os.environ.get("EXP010_PRIVATE_ROOT", "/mnt/weka/mbedrosian/data/enveda-casmi-2026/CASMI_Experiment_010"))


def digest(path: Path) -> str:
    value = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1 << 20), b""):
            value.update(block)
    return value.hexdigest()


def order(identity: str, purpose: str) -> tuple[str, str]:
    return hashlib.sha256(f"exp010|20260929|{purpose}|{identity}".encode()).hexdigest(), identity


def main() -> None:
    spec = json.loads((EXP / "config.json").read_text())
    split = PRIVATE / "splits"
    assignments = pq.read_table(split / "assignments.parquet").to_pylist()
    query_rows = pq.read_table(split / "query_spectra.parquet").to_pylist()
    training = sorted((row for row in assignments if row["cohort"] == "training"), key=lambda row: order(str(row["identity"]), "training_downscale"))
    limit = int(spec["cohorts"]["training_downscale"][-1])
    if len(training) < limit:
        raise RuntimeError(f"cannot downscale to {limit}; only {len(training)} frozen training identities")
    chosen_training = training[:limit]
    selected = chosen_training + [row for row in assignments if row["cohort"] != "training"]
    selected_ids = {str(row["identity"]) for row in selected}
    shards = int(spec["limits"]["concurrent_local_gpus"])
    for row in selected:
        row["shard"] = int(order(str(row["identity"]), "execution_shard")[0], 16) % shards
    shard_by_identity = {str(row["identity"]): row["shard"] for row in selected}
    selected_query = [dict(row, shard=shard_by_identity[str(row["identity"])]) for row in query_rows if str(row["identity"]) in selected_ids]
    if {str(row["identity"]) for row in selected_query} != selected_ids:
        raise RuntimeError("execution selection contains an identity with no frozen query view")
    out = PRIVATE / "execution"; out.mkdir(parents=True, exist_ok=True)
    assignment_path = out / "assignments.parquet"
    query_path = out / "query_spectra.parquet"
    pq.write_table(pa.Table.from_pylist(selected), assignment_path, compression="zstd")
    pq.write_table(pa.Table.from_pylist(selected_query), query_path, compression="zstd")
    counts: dict[str, int] = {}
    for row in selected:
        counts[str(row["cohort"])] = counts.get(str(row["cohort"]), 0) + 1
    manifest = {
        "purpose": "PLAN S2 permitted downscale before fitting; independent of outcomes",
        "training_hash_rule": "sha256(UTF8(exp010|20260929|training_downscale|canonical_identity)); ascending hex, identity tie break",
        "shard_hash_rule": "sha256(UTF8(exp010|20260929|execution_shard|canonical_identity)) mod 4",
        "counts": counts,
        "shards": shards,
        "assignments": {"path": str(assignment_path), "sha256": digest(assignment_path)},
        "query_spectra": {"path": str(query_path), "sha256": digest(query_path)},
    }
    (out / "manifest.json").write_text(json.dumps(manifest, indent=2, sort_keys=True) + "\n")


if __name__ == "__main__":
    main()
