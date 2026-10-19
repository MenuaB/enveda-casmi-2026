"""EXP021: execute the notebook's actual probe cell on CPU against a finished R run directory (its stage dump + submission_R.csv), with the provenance the cell
needs rebuilt from files. Engine-1 generated keys are not in the dump (the notebook captures them in cell 16), so they are passed empty here: this checks the cell's
mechanics (hash checks, sets, classes, closure, validation, files) and prints the class counts; the GPU rehearsal exercises the real capture.

    probe_cell_dryrun.py --run DIR --assets DIR --competition DIR --work DIR [--probe P2]
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import pickle
import shutil
import sys
import time
import types
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import build_probes as B  # noqa: E402

V4CODE = "/mnt/weka/mbedrosian/data/enveda-casmi-2026/CASMI_Experiment_012/assets/casmi26-v4b-models/code"


def sha256(path) -> str:
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--run", type=Path, required=True)
    ap.add_argument("--assets", type=Path, required=True)
    ap.add_argument("--competition", type=Path, required=True)
    ap.add_argument("--work", type=Path, required=True)
    ap.add_argument("--probe", default="P2")
    a = ap.parse_args()
    sys.path.insert(0, V4CODE)
    from casmi import chem
    a.work.mkdir(parents=True, exist_ok=True)
    os.chdir(a.work)
    shutil.copyfile(a.run / "submission_R.csv", "submission_R.csv")
    shutil.copyfile(a.run / "submission_R.csv", "submission.csv")
    dump = pickle.load(open(a.run / "exp017_stage_dump.pkl", "rb"))
    te = pd.read_parquet(a.competition / "test.parquet")
    pool_keys = pd.read_parquet(a.run / "work/pool_meta.parquet", columns=["key"]).key.values
    manifest = json.loads((a.assets / "FIXTURE_MANIFEST.json").read_text())
    ns = dict(time=time, pd=pd, os=os, hashlib=hashlib, json=json, sha256=sha256, COMP=str(a.competition), EXP017_FAST_COMMIT=False, EXP021_PROBE=a.probe,
              EXP017_ASSET_ROOT=a.assets, EXP017_ASSET_MANIFEST=manifest, EXP017_ASSET_MANIFEST_SHA256=sha256(a.assets / "FIXTURE_MANIFEST.json"),
              P=types.SimpleNamespace(key=pool_keys), PC=dump["PC"], ENG=dump["ENG"], BASE=dump["BASE"], _te=te, chem=chem, EXP021_GENERATED_KEYS={},
              torch=types.SimpleNamespace(cuda=types.SimpleNamespace(empty_cache=lambda: None)))
    code = B.PROBE_CELL.replace("__SRC__", repr(B.PROBE_MODULE.read_text())).replace("__SHA__", hashlib.sha256(B.PROBE_MODULE.read_text().encode()).hexdigest())
    exec(compile(code, "probe_cell", "exec"), ns)
    receipt = json.load(open("exp021_probe_receipt.json"))
    print(json.dumps({k: receipt["stats"][k] for k in ("rows", "candidates", "fallback_candidates", "orphans", "orphan_rows", "pubchem_and_engine2", "generated_in_pool", "class_counts", "bands", "core_adduct_rows")}))
    print(json.dumps(receipt["stats"]["by_probe"]))


if __name__ == "__main__":
    main()
