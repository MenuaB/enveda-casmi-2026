"""EXP028 shared paths and small helpers (harness venv, RDKit 2026.03.3)."""
from __future__ import annotations
import hashlib
import json
import os
from pathlib import Path

DATA = Path("/mnt/weka/mbedrosian/data/enveda-casmi-2026")
D28 = DATA / "CASMI_Experiment_028"
D27 = DATA / "CASMI_Experiment_027"
A15 = DATA / "CASMI_Experiment_015"
REPO = Path(__file__).resolve().parents[3]
MAN = REPO / "experiments/exp028/manifests"
PREP = D28 / "prep"
TRAIN_PARQUET = DATA / "CASMI_Experiment_001/raw/release-9423f90ec08b941a/train.parquet"
MSG_TSV = DATA / "external_v2/massspecgym/MassSpecGym1.5.tsv"
FRIGID = DATA / "external_v2/code/FRIGID"
STRUCTS = A15 / "harness_v1/structures.parquet"
PACKED_META = A15 / "packed_v1/meta.parquet"
EXCL27 = D27 / "proxy/exclusion_keys.json"
PROXY27 = D27 / "proxy"
SEED = 28
WORKERS = int(os.environ.get("EXP028_WORKERS", "8"))


def sha256(path, block=1 << 24) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for b in iter(lambda: f.read(block), b""):
            h.update(b)
    return h.hexdigest()


def write_json(path, obj):
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    Path(path).write_text(json.dumps(obj, indent=1, sort_keys=True, default=str) + "\n")
