"""Small resumable stage interface for EXP009 manifests and validation."""

from __future__ import annotations

import argparse
import hashlib
import json
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
EXP = ROOT / "experiments/exp009"
PRIVATE = Path("/mnt/weka/mbedrosian/data/enveda-casmi-2026/CASMI_Experiment_009")


def digest(path: Path) -> str:
    block = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            block.update(chunk)
    return block.hexdigest()


def write_json(path: Path, value: object) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_suffix(path.suffix + ".tmp")
    temporary.write_text(json.dumps(value, indent=2) + "\n")
    temporary.replace(path)


def acquire() -> None:
    source = PRIVATE / "sources/ms-pred.tar.gz"
    checkpoint_zip = PRIVATE / "models/GLACIER_checkpoint.zip"
    files = [source, checkpoint_zip]
    missing = [str(path) for path in files if not path.is_file()]
    if missing:
        raise SystemExit(f"acquisition incomplete: {missing}")
    extracted = sorted((PRIVATE / "models/msg_glacier").rglob("*"))
    extracted = [path for path in extracted if path.is_file()]
    if not extracted:
        raise SystemExit("checkpoint archive has not been extracted")
    receipt = {
        "stage": "acquire",
        "completed_utc": datetime.now(timezone.utc).isoformat(),
        "source_commit": "708148c2a8eb0c32120644436fefd2fe90cd2214",
        "source_archive": {"path": str(source), "sha256": digest(source), "bytes": source.stat().st_size},
        "checkpoint_archive": {
            "path": str(checkpoint_zip), "sha256": digest(checkpoint_zip), "bytes": checkpoint_zip.stat().st_size,
            "provenance": "official README MassSpecGym GLACIER Dropbox folder",
        },
        "checkpoint_files": [
            {"path": str(path), "sha256": digest(path), "bytes": path.stat().st_size} for path in extracted
        ],
    }
    write_json(EXP / "manifests/acquire.json", receipt)
    print(json.dumps(receipt, indent=2))


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--stage", required=True, choices=["acquire"])
    args = parser.parse_args()
    if args.stage == "acquire":
        acquire()


if __name__ == "__main__":
    main()

