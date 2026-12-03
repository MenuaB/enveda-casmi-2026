"""EXP031: the SITE tier form (site_tier.py) on the library step's record of a local 48-molecule replay. CPU, one process; the replay is not changed.

    site_tier_local.py --run <replay dir> --root <replay input root> --out <json> [--min-score 0.5] [--min-gap 0.05] [--pos 0|1|rank2]
Prints the receipt: molecules with a positive [M+H]+ spectrum, with a spectral parent among the record's rows, scored, promoted."""
from __future__ import annotations

import argparse
import json
import os
import sys
from pathlib import Path

for _v in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS", "NUMEXPR_NUM_THREADS"):
    os.environ.setdefault(_v, "1")
sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--run", required=True)
    ap.add_argument("--root", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--min-score", type=float)
    ap.add_argument("--min-gap", type=float)
    ap.add_argument("--pos")
    ap.add_argument("--only", help="a file with one molecule id per line: the stratum")
    a = ap.parse_args()
    from rdkit import RDLogger
    RDLogger.DisableLog("rdApp.*")
    import site_tier as TI
    import site_transfer as ST
    root = Path(a.root)
    one = lambda name: (lambda h: h[0] if len(h) == 1 else sys.exit(f"{name}: {len(h)} copies under the root"))(sorted(root.rglob(name)))
    R = json.loads((Path(a.run) / "vt_lists.json").read_text())
    before = {m: list(d["smiles"]) for m, d in R.items()}
    cfg = dict(TI.CFG_BASE)
    if a.min_score is not None:
        cfg["min_score"] = a.min_score
    if a.min_gap is not None:
        cfg["min_gap"] = a.min_gap
    if a.pos is not None:
        cfg["pos"] = a.pos if a.pos == "rank2" else int(a.pos)
    import csv
    tw = {r["molecule_id"]: [x for x in r["smiles"].split(";") if x] for r in csv.DictReader(open(Path(a.run) / "submission_before_vt.csv"))}
    rec = TI.apply(R, one("test.parquet"), one("vt_mass.npy").parent, one("vt_pid.npy"), one("pool_meta.parquet"), one("train.parquet"), ST, cfg,
                   rule={"c": 0.3, "c1": 0.8}, tower=tw, only=set(Path(a.only).read_text().split()) if a.only else None)
    rec["cfg"] = cfg
    rec["records_changed"] = sum(before[m] != R[m]["smiles"] for m in R)
    assert all(sorted(before[m]) == sorted(R[m]["smiles"]) for m in R)
    Path(a.out).write_text(json.dumps(rec, indent=1))
    print(json.dumps({k: v for k, v in rec.items() if k != "details"}))
    for d in rec["details"]:
        print(d)


if __name__ == "__main__":
    main()
