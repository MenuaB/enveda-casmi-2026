"""Recompute only frozen G ordering/evidence from a successful raw B capture.

The B candidate channels are immutable in the raw capture.  This repair exists
solely to replace an initially incorrect pure-cosine control order with the
parent's frozen 75/25 rank-reciprocal fusion, without repeating B extraction.
"""
from __future__ import annotations

import argparse
import json
import os
import pickle
from pathlib import Path

from extract_features import PRIVATE, digest, prepare_parent_modules
from casmi_exp010.glacier_evidence import rerank_with_evidence


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--shard", required=True, type=int)
    args = parser.parse_args()
    part_root = PRIVATE / "features" / "parts" / f"shard-{args.shard}"
    previous = json.loads((part_root / "latest.json").read_text())
    previous_path = Path(previous["path"])
    raw_path = previous_path / "raw.pkl"
    if digest(raw_path) != previous["raw_sha256"]:
        raise RuntimeError(f"shard {args.shard} source raw cache hash mismatch")
    attempt = os.environ.get("SLURM_JOB_ID", "manual")
    output = part_root / f"g-repair-{attempt}"
    output.mkdir(parents=True, exist_ok=False)
    with raw_path.open("rb") as stream:
        payload = pickle.load(stream)
    _, runtime, lookup = prepare_parent_modules(output / "modules")
    orders, evidence, diagnostics = rerank_with_evidence(
        payload["recs"], payload["baseline"], payload["pool"],
        lookup["glacier_msg_best.ckpt"], runtime,
    )
    payload["orders"] = orders
    payload["evidence"] = evidence
    payload["diagnostics"] = diagnostics
    with (output / "raw.pkl").open("wb") as stream:
        pickle.dump(payload, stream, protocol=5)
    receipt = {
        "shard": args.shard,
        "queries": len(payload["context"]),
        "diagnostics": diagnostics,
        "raw_sha256": digest(output / "raw.pkl"),
        "path": str(output),
        "repaired_from_raw_sha256": previous["raw_sha256"],
        "repair": "exact_exp009_rrf_g_order",
    }
    (output / "receipt.json").write_text(json.dumps(receipt, indent=2) + "\n")
    temporary = part_root / "latest.json.tmp"
    temporary.write_text(json.dumps(receipt, indent=2) + "\n")
    temporary.replace(part_root / "latest.json")


if __name__ == "__main__":
    main()
