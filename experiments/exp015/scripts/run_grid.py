#!/usr/bin/env python3
"""usage: run_grid.py NAME BASELINES REGIMES PANELS COUNTS DRAWS MAXQ   (comma lists)  -> harness_v1/grids/NAME.json"""
import os, sys, json, time
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", ".."))
from casmi_harness.harness import Harness
from casmi_harness import baselines, paths
name, bl, regs, panels, counts, draws, maxq = sys.argv[1:8]
H = Harness(); out = []
for b in bl.split(","):
    if b in ("B2", "B3"):
        from casmi_harness import b2; r = b2.B2Fingerprint() if b == "B2" else b2.B3Fusion()
    else: r = {"B0": baselines.B0Library, "B1": baselines.B1Prior}[b]()
    for reg in regs.split(","):
        for p in panels.split(","):
            for c in counts.split(","):
                t = time.time()
                try:
                    res = H.evaluate(r, reg, None if p == "ALL" else p, float(c), int(draws), max_queries=int(maxq))
                except Exception as e:
                    res = dict(ranker=b, regime=reg, panel=p, counts_target=float(c), error=repr(e))
                out.append(res); print(b, reg, p, c, {k: res.get(k) for k in ("n_queries", "mrr_official", "mrr_ci95", "hit1", "candidate_recall", "window_median", "error")}, f"{time.time()-t:.0f}s", flush=True)
                os.makedirs(paths.HARNESS + "/grids", exist_ok=True)
                json.dump(out, open(paths.HARNESS + f"/grids/{name}.json", "w"), indent=1, default=float)
