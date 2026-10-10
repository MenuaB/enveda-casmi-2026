import os, sys, json
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", ".."))
import numpy as np, pandas as pd
from casmi_harness import paths, iso
from casmi_harness.design import h32
D = paths.ART + "/tmp/b4_iso"; o = pd.read_parquet(D + "/out.parquet"); panel = pd.read_parquet(paths.HARNESS + "/iso_panel.parquet")
pmap = dict(zip(panel.sidx.astype(str), panel.panel)); truth = dict(zip(panel.sidx.astype(str), panel.truth))
o["sidx"], o["c"], o["d"] = zip(*o.qid.map(lambda q: q.split("_")))
o["score"] = o.score.fillna(-1.0); res = []
cov = o.groupby("qid").agg(n_scored=("n_scored", "max"), n_obs=("n_obs", "max"))
for c in ("3", "6"):
    recs = []
    for (sidx, d), g in o[o.c == c].groupby(["sidx", "d"]):
        g = g.assign(tb=g.key.map(h32) * 1e-12).sort_values(["score", "tb"], ascending=False).reset_index(drop=True)
        recs.append(dict(sidx=sidx, panel=pmap[sidx], draw=int(d), rank=int(g.index[g.key == truth[sidx]][0]) + 1, n=len(g)))
    R = pd.DataFrame(recs); r = iso.summarize_iso(R, "B4_glacier_msg", float(c), 5)
    q = cov[cov.index.str.split("_").str[1] == c]; r["coverage_any_scored"] = float((q.n_scored > 0).mean()); r["coverage_all_obs_scored"] = float((q.n_scored == q.n_obs).mean())
    res.append(r); print(json.dumps(r)[:500])
json.dump(res, open(paths.HARNESS + "/iso_b4_results.json", "w"), indent=1, default=float)
