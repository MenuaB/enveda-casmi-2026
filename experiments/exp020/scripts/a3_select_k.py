"""EXP020 A3: choose how many formulas to keep per molecule on half T (cross-validated Part A scores): fixed k or posterior coverage. Writes manifests/formula_k_T.json."""
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import common as C  # noqa: E402

h = pd.read_parquet(C.D20 / "cand/hyp_scored.parquet")
T = h[h.half == "T"]
rules = [("k=1", 1, None), ("k=2", 2, None), ("k=3", 3, None)] + [(f"cum>={t}", 3, t) for t in (0.5, 0.8, 0.9, 0.95, 0.99)] + [("cum>=0.95,kmax5", 5, 0.95)]
rows = []
for name, kmax, t in rules:
    out = []
    for mid, g in T.groupby("molecule_id"):
        g = g.sort_values("fscore_cv", ascending=False)
        p = np.exp(g.fscore_cv - g.fscore_cv.max()).to_numpy().copy(); p /= p.sum()
        k = kmax if t is None else int(min(kmax, np.searchsorted(np.cumsum(p), t) + 1))
        sel = g.iloc[:k]
        out.append(dict(stratum=g.stratum.iloc[0], hit=bool(sel.is_truth.any()), cost=int(sel.n_cand.sum()), k=k))
    d = pd.DataFrame(out)
    rec = dict(rule=name, n=len(d), mean_k=d.k.mean(), cost_med=d.cost.median(), cost_mean=d.cost.mean(), cost_p90=d.cost.quantile(.9))
    for s in ("LIB", "POOL", "PUBCHEM", "ABSENT"):
        rec[f"recall_{s}"] = float(d[d.stratum == s].hit.mean()); rec[f"n_{s}"] = int((d.stratum == s).sum())
    rec["recall_all"] = float(d.hit.mean())
    rows.append(rec)
tab = pd.DataFrame(rows)
pd.set_option("display.width", 250)
print(tab.round(3).to_string(index=False))
(C.MAN / "formula_k_T.json").write_text(json.dumps({"model": "full_noR (conditional logit, 5-fold CV by scaffold cluster on half T)", "rows": tab.to_dict("records"), "chosen": "cum>=0.95, kmax 3"}, indent=1))
