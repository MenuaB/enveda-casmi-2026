import os, sys, json
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", ".."))
from casmi_harness.harness import Harness
from casmi_harness import iso, b2, baselines, paths
H = Harness(); out = []
for name, r in (("B1", baselines.B1Prior()), ("B2", b2.B2Fingerprint()), ("B3", b2.B3Fusion())):
    for c in (3, 6):
        res = iso.evaluate_iso(H, r, counts=c, draws=5); out.append(res); print("ISO", name, c, json.dumps(res)[:400], flush=True)
        json.dump(out, open(paths.HARNESS + "/iso_results.json", "w"), indent=1, default=float)
