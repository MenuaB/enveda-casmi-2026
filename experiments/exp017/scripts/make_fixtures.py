"""Build one immutable fixture dataset directory for an arm from its completed full rehearsal."""

from __future__ import annotations

import argparse
import hashlib
import json
import shutil
from pathlib import Path


def digest(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--arm", choices=("F1", "F3"), required=True)
    parser.add_argument("--run", type=Path, required=True, help="completed full rehearsal output dir")
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    receipt = json.loads((args.run / "exp017_receipt.json").read_text())
    if receipt.get("status") != "ok" or receipt.get("path") != "full" or receipt.get("arm") != args.arm:
        raise RuntimeError("rehearsal receipt is not a completed full-path run of this arm")
    if digest(args.run / "submission.csv") != receipt["output"]["sha256"]:
        raise RuntimeError("rehearsal submission.csv differs from its receipt")
    args.out.mkdir(parents=True, exist_ok=True)
    target = args.out / f"fixture_{args.arm}.csv"
    shutil.copyfile(args.run / "submission.csv", target)
    manifest = {
        "schema": "exp017-fixture-v1", "arm": args.arm,
        "source_run": str(args.run), "source_receipt_sha256": digest(args.run / "exp017_receipt.json"),
        "files": {target.name: {"bytes": target.stat().st_size, "sha256": digest(target)}},
    }
    (args.out / "FIXTURE_MANIFEST.json").write_text(json.dumps(manifest, indent=2, sort_keys=True) + "\n")
    print(json.dumps(manifest, indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
