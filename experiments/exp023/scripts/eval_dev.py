"""EXP023 Part B: score a local stage run against a dev set's labels (engineering and weights only; never selection).

    eval_dev.py --set absent59 --run V2_tmp1 [--weights mirror=1,fz=.5,np=.25,edit=.1] [--grid]
Reports per subset (all / mirror-clean): molecules, stage reached, truth among all products, truth in the pool, truth top-1 / top-10 / top-25 after the scorer, MRR over all molecules.
`--grid` re-scores the stored pool arrays (Mirror / f.z / NP prior / edit prior) for a small weight grid; GLACIER enters only through the stage's own re-rank and is not part of the grid.
"""
from __future__ import annotations

import argparse
import itertools
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import dev_common as C  # noqa: E402

sys.path.insert(0, str(C.STAGE_DIR))
import genlib as G  # noqa: E402
from rdkit import Chem  # noqa: E402


def plain_smiles(smi):
    m = Chem.MolFromSmiles(smi)
    return Chem.MolToSmiles(m, isomericSmiles=False) if m is not None else None


def rank_from_pool(pool, weights, truth_key):
    parts = {"mirror": np.array([np.nan if x is None else x for x in pool["mirror"]], float), "fz": np.array([np.nan if x is None else x for x in pool["fz"]], float),
             "np": np.array([np.nan if x is None else x for x in pool["np"]], float), "edit": np.array(pool["edit_lp"], float)}
    total = G.combine_scores(parts, weights)
    order = np.argsort(-total, kind="stable")
    keys = [pool["keys"][i] for i in order]
    return keys.index(truth_key) + 1 if truth_key in keys else None


def summarize(rows):
    n = len(rows)
    if not n:
        return {}
    ranks = [r["rank"] for r in rows]
    rr = [1.0 / r if r else 0.0 for r in ranks]
    f = lambda k: sum(1 for r in ranks if r and r <= k)    # noqa: E731
    return {"n": n, "stage_reached": sum(r["reached"] for r in rows), "truth_in_products": sum(r["in_products"] for r in rows), "truth_in_pool": sum(r["in_pool"] for r in rows),
            "top1": f(1), "top10": f(10), "top25": f(25), "mrr": round(float(np.mean(rr)), 4), "mean_pool": round(float(np.mean([r["pool"] for r in rows])), 1)}


def evaluate(dset, run, weights=None):
    d = C.DEV / dset
    lab = pd.read_parquet(d / "labels.parquet").set_index("molecule_id")
    flags = pd.read_parquet(d / "flags.parquet").set_index("molecule_id") if (d / "flags.parquet").exists() else None
    res = json.loads((d / "runs" / run / "gen_lists.json").read_text())
    rows = []
    for mid, r in lab.iterrows():
        e = res.get(mid)
        tk = r.truth_key
        row = {"mid": mid, "reached": e is not None, "in_products": False, "in_pool": False, "rank": None, "pool": 0,
               "mirror_seen": bool(flags.loc[mid, "mirror_seen"]) if flags is not None and "mirror_seen" in flags else False}
        if e is not None:
            pool = e.get("pool")
            row["pool"] = e["n_pool"]
            ts = plain_smiles(r.truth_smiles)
            row["in_products"] = bool(e.get("products")) and ts in set(e["products"])
            row["in_pool"] = tk in (pool["keys"] if pool else e["keys"])
            if weights is not None and pool:
                row["rank"] = rank_from_pool(pool, weights, tk)
            elif tk in e["keys"]:
                row["rank"] = e["keys"].index(tk) + 1
        rows.append(row)
    out = {"all": summarize(rows), "mirror_clean": summarize([r for r in rows if not r["mirror_seen"]])}
    return out, rows


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--set", dest="dset", required=True)
    ap.add_argument("--run", required=True)
    ap.add_argument("--weights", default="")
    ap.add_argument("--grid", action="store_true")
    a = ap.parse_args()
    w = {k: float(v) for k, v in (kv.split("=") for kv in a.weights.split(","))} if a.weights else None
    out, _rows = evaluate(a.dset, a.run, w)
    print(json.dumps({"set": a.dset, "run": a.run, "weights": w, **out}, indent=1))
    if a.grid:
        res = []
        for wf, wp, we in itertools.product((0.5, 1.0, 2.0, 3.0, 4.0, 6.0), (0.0, 0.1, 0.25), (0.0, 0.1, 0.25, 0.5)):
            ww = {"mirror": 1.0, "fz": wf, "np": wp, "edit": we}
            o, _ = evaluate(a.dset, a.run, ww)
            res.append({"w": ww, **{k: o["all"].get(k) for k in ("top1", "top10", "top25", "mrr")}, "clean_mrr": o["mirror_clean"].get("mrr")})
        print(pd.DataFrame(res).sort_values("mrr", ascending=False).head(15).to_string())


if __name__ == "__main__":
    main()
