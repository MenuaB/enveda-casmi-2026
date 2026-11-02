"""EXP028 A6a gate (PLAN A6a): released MIST-MSG + FRIGID-base on G-MSG; top-1 must be within 3 points of FRIGID's 16.09 %.
    a6a_gate.py RESULTS_DIR -> RESULTS_DIR/../gate.json, exit code 0 always; prints PASS / FAIL (read by the chain script)."""
import json, sys
from pathlib import Path
res = Path(sys.argv[1])
a = json.loads((res / "aggregate_statistics.json").read_text())
top1 = 100 * a["exact_match_top1"]; top10 = 100 * a["exact_match_top10"]
n = a.get("total_spectra")
out = {"top1_pct": top1, "top10_pct": top10, "n_spectra": n, "frigid_reported_top1_pct": 16.09, "frigid_reported_top10_pct": 18.19, "band_points": 3.0,
       "pass": abs(top1 - 16.09) <= 3.0, "binomial_se_points": (100 * (top1 / 100 * (1 - top1 / 100) / n) ** 0.5) if n else None,
       "formula_match_success_rate": a.get("formula_match_success_rate"), "mist_tanimoto_mean": a.get("mist_tanimoto_mean"), "elapsed_s": a.get("elapsed_time_seconds")}
(res.parent / "gate.json").write_text(json.dumps(out, indent=1))
print("PASS" if out["pass"] else "FAIL", json.dumps(out))
