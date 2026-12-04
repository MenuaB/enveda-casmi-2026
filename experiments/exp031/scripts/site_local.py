"""EXP031: the SITE step (site_step.py) on the final lists of a local 48-molecule replay. CPU, one process. Nothing is written into the replay.

    site_local.py --run <replay dir> --out <new json> [--margin 0.05] [--top-n 5] [--min-blind 0.3]
Prints the step's receipt: how many molecules have a leading formula group, a training relative, a comparison, a promotion."""
from __future__ import annotations

import argparse
import json
import os
import sys
from pathlib import Path

for _v in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS", "NUMEXPR_NUM_THREADS"):
    os.environ.setdefault(_v, "1")
sys.dont_write_bytecode = True
import pandas as pd

D31 = Path("/mnt/weka/mbedrosian/data/enveda-casmi-2026/CASMI_Experiment_031")
TRAIN = D31 / "inputs/vtown_n2vem2_mini/competitions/enveda-CASMI26-molecule-id-mass-spectra/train.parquet"
sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.insert(0, str(D31 / "vt_own/code"))            # our byte-identical copy of the pipeline's casmi/{chem,derive}.py


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--run", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--lists", default="submission.csv")
    ap.add_argument("--margin", type=float)
    ap.add_argument("--top-n", type=int)
    ap.add_argument("--min-blind", type=float)
    a = ap.parse_args()
    from rdkit import RDLogger
    RDLogger.DisableLog("rdApp.*")
    import site_step as SS
    import site_transfer as ST
    from casmi import chem as CH, derive as DV
    run = Path(a.run)
    sub = pd.read_csv(run / a.lists, dtype=str, keep_default_na=False)
    lists = {m: [t for t in s.split(";") if t] for m, s in zip(sub.molecule_id, sub.smiles)}
    q = pd.read_parquet(run / "effective_query_spectra.parquet")
    cfg = dict(SS.CFG_BASE)
    for k, v in (("margin", a.margin), ("top_n", a.top_n), ("min_blind", a.min_blind)):
        if v is not None:
            cfg[k] = v
    new, rec = SS.run_step(lists, q, TRAIN, ST, DV, CH, cfg)
    rec["cfg"] = cfg
    rec["changed"] = sum(new[m] != lists[m] for m in lists)
    assert all(sorted(new[m]) == sorted(lists[m]) for m in lists)
    Path(a.out).write_text(json.dumps(rec, indent=1))
    print(json.dumps({k: v for k, v in rec.items() if k != "details"}))
    for d in rec["details"]:
        print(d)


if __name__ == "__main__":
    main()
