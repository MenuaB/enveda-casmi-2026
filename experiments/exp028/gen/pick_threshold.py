"""EXP028 B1/B4: fix the fingerprint binarisation threshold on G-HOLD only (DECISIONS 11). Reads the best-checkpoint record of a MIST-ours run.
    pick_threshold.py CASMI_Experiment_028/mist/run1   -> prints the threshold and writes RUN/threshold.json
Rule: the grid value with the highest mean Tanimoto (binarised prediction vs true fingerprint) at the evaluation of the best-cosine step; ties -> the lower value."""
import json, sys
from pathlib import Path
run = Path(sys.argv[1])
res = json.loads((run / "result.json").read_text())
best = max(res["history"], key=lambda r: r["eval"]["cos"])
t = best["eval"]["tanimoto"]
tau = min((k for k in t if t[k] == max(t.values())), key=float)
out = {"threshold": float(tau), "step": best["step"], "hold_cosine": best["eval"]["cos"], "tanimoto_by_threshold": t}
(run / "threshold.json").write_text(json.dumps(out, indent=1))
print(json.dumps(out))
