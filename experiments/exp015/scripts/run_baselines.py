#!/usr/bin/env python3
"""usage: run_baselines.py BASELINE REGIME PANEL COUNTS DRAWS MAXQ [scorer]  e.g. B0 C2 HOST 3 5 600"""
import os, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", ".."))
from casmi_harness.harness import Harness
from casmi_harness import baselines
b, reg, panel, counts, draws, maxq = sys.argv[1:7]; scorer = sys.argv[7] if len(sys.argv) > 7 else "official"
R = {"B0": baselines.B0Library, "B1": baselines.B1Prior}
if b == "B2":
    from casmi_harness.b2 import B2Fingerprint; R["B2"] = B2Fingerprint
r = R[b]()
res = Harness().evaluate(r, reg, None if panel == "ALL" else panel, float(counts), int(draws), max_queries=int(maxq), scorer=scorer)
print({k: res[k] for k in res if k not in ("mrr_official_draws",)})
