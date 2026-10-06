"""Build the official RDKit-2026.03.3 TRAIN identity asset with eight workers."""

from __future__ import annotations

import hashlib
import json
import multiprocessing as mp
import os
import sys
import time
from pathlib import Path

import pyarrow.parquet as pq
import rdkit


ROOT = Path(__file__).resolve().parents[3]
EXP = ROOT / "experiments/exp014"
PRIVATE = Path("/mnt/weka/mbedrosian/data/enveda-casmi-2026/CASMI_Experiment_014")
TRAIN = Path(
    "/mnt/weka/mbedrosian/data/enveda-casmi-2026/CASMI_Experiment_012/inputs/full/competition/train.parquet"
)
CHEM = Path(
    "/mnt/weka/mbedrosian/data/enveda-casmi-2026/CASMI_Experiment_012/assets/"
    "casmi26-v4b-models/code"
)
ASSET = PRIVATE / "assets/exp014-probe-assets"


def digest(path: Path) -> str:
    value = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1 << 24), b""):
            value.update(block)
    return value.hexdigest()


def score_one(value: str) -> str | None:
    from casmi import chem

    return chem.score_key(value)


def main() -> None:
    if rdkit.__version__ != "2026.03.3":
        raise RuntimeError(f"wrong RDKit: {rdkit.__version__}")
    for name in ("OMP_NUM_THREADS", "MKL_NUM_THREADS", "OPENBLAS_NUM_THREADS", "NUMEXPR_NUM_THREADS"):
        os.environ[name] = "1"
    sys.path.insert(0, str(CHEM))
    from casmi import chem

    if chem.score_key("CCO") != "LFQSCWFLJHTTHZ":
        raise RuntimeError("official score_key self-check failed")
    started = time.time()
    table = pq.read_table(TRAIN, columns=["normalized_smiles"])
    smiles = sorted(set(table.column(0).to_pylist()))
    if not smiles or any(value is None for value in smiles):
        raise RuntimeError("training SMILES are empty or null")
    context = mp.get_context("fork")
    with context.Pool(8) as pool:
        values = list(pool.imap(score_one, smiles, chunksize=256))
    failures = [smiles[i] for i, value in enumerate(values) if value is None]
    keys = sorted({value for value in values if value is not None})
    if failures:
        raise RuntimeError(f"score_key failed for {len(failures)} training structures")
    ASSET.mkdir(parents=True, exist_ok=True)
    output = ASSET / "train_keys.txt"
    output.write_text("\n".join(keys) + "\n")
    metadata = {
        "schema": "exp014-train-keys-v1",
        "created_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        "source": str(TRAIN.resolve()),
        "source_bytes": TRAIN.stat().st_size,
        "source_sha256": digest(TRAIN.resolve()),
        "source_rows": table.num_rows,
        "unique_normalized_smiles": len(smiles),
        "identity": "chem.score_key tautomer-canonical InChIKey14",
        "rdkit": rdkit.__version__,
        "workers": 8,
        "count": len(keys),
        "failures": len(failures),
        "path": str(output),
        "bytes": output.stat().st_size,
        "sha256": digest(output),
        "wall_s": round(time.time() - started, 3),
    }
    train_metadata = ASSET / "TRAIN_KEYS.json"
    train_metadata.write_text(json.dumps(metadata, indent=2, sort_keys=True) + "\n")
    dataset_metadata = ASSET / "dataset-metadata.json"
    dataset_metadata.write_text(json.dumps({
        "title": "EXP014 probe assets",
        "id": "menoobedrosian/exp014-probe-assets",
        "licenses": [{"name": "CC0-1.0"}],
        "isPrivate": True,
    }, indent=2) + "\n")
    asset_manifest = {
        "schema": "exp014-probe-assets-v1",
        "train_key_count": len(keys),
        "files": {
            output.name: {"bytes": output.stat().st_size, "sha256": digest(output)},
            train_metadata.name: {"bytes": train_metadata.stat().st_size, "sha256": digest(train_metadata)},
        },
        "fixture_complete": False,
    }
    (ASSET / "ASSET_MANIFEST.json").write_text(json.dumps(asset_manifest, indent=2, sort_keys=True) + "\n")
    (EXP / "manifests").mkdir(parents=True, exist_ok=True)
    (EXP / "manifests/assets.json").write_text(json.dumps({
        "train_keys": metadata,
        "private_dataset": {"slug": "menoobedrosian/exp014-probe-assets", "fixture_complete": False},
    }, indent=2, sort_keys=True) + "\n")
    print(json.dumps(metadata, indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
