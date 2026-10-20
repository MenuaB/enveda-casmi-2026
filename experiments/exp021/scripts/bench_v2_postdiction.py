"""EXP021: apply the hidden-composition weights to the half-C stratum deltas that were already read in EXP019/EXP020 (no new BENCH read) and set the prediction beside the public delta.

Weights = implied hidden share of molecules (manifests/hidden_profile.json, mid): LIB(TRAIN) x, POOL(OTHER) y, PUBCHEM z, ABSENT/unexplained gets 0 delta. Predicted delta = sum share_k x stratum delta_k.
The interval combines the stratum CI half-widths linearly (covariance ignored): it says how well the instrument can postdict at the stratum sizes it has, not a test.
"""

import json
from pathlib import Path

EXP = Path(__file__).resolve().parents[1]
prof = json.loads((EXP / "manifests/hidden_profile.json").read_text())
imp = prof["implied_composition"]
w = {"LIB": imp["TRAIN"]["share_mid"], "POOL": imp["OTHER"]["share_mid"], "PUBCHEM": imp["PUBCHEM"]["share_mid"]}
bench_v1 = {"LIB": 83 / 1135, "POOL": 112 / 1135, "PUBCHEM": 881 / 1135}
# half C, Mirror-clean (n = 17 / 15 / 221): diff and molecule-level 95% CI, from EXP020 SHORT_REPORT (FP, MF) and EXP019 SHORT_REPORT (R+U2)
cand = {
    "FP1 (EXP020; public .417, -.022 vs R)": {"public_delta": -0.022, "LIB": (0.0, 0.0, 0.0), "POOL": (0.0273, -0.0731, 0.1218), "PUBCHEM": (0.0389, 0.0213, 0.0586)},
    "MF1 (EXP020; public .415, -.024 vs R)": {"public_delta": -0.024, "LIB": (-0.0176, -0.0529, 0.0), "POOL": (-0.0060, -0.1398, 0.1102), "PUBCHEM": (0.0590, 0.0356, 0.0836)},
    "R+U2 (EXP019; public .439, 0.000 vs R)": {"public_delta": 0.000, "LIB": (0.0265, -0.0529, 0.1324), "POOL": (-0.0667, -0.1667, 0.0), "PUBCHEM": (0.0105, 0.0036, 0.0182)},
}
out = {"weights_hidden_mid": {k: round(v, 3) for k, v in w.items()}, "weights_bench_v1_molecule_share": {k: round(v, 3) for k, v in bench_v1.items()}, "candidates": {}}
for name, d in cand.items():
    row = {"public_delta": d["public_delta"]}
    for label, ww in (("hidden_weights", w), ("bench_v1_weights", bench_v1)):
        pred = sum(ww[s] * d[s][0] for s in ww)
        lo = sum(ww[s] * d[s][1] for s in ww)
        hi = sum(ww[s] * d[s][2] for s in ww)
        row[label] = {"predicted_delta": round(pred, 4), "interval_lo": round(lo, 4), "interval_hi": round(hi, 4), "observed_inside_interval": lo <= d["public_delta"] <= hi}
    out["candidates"][name] = row
out["note"] = "Intervals are sums of weight x stratum CI bounds (CIs of n = 17 / 15 / 221 molecules); observed public deltas are rounded to .001 and carry +-.001 on a difference. The OTHER (POOL) stratum has 15 clean half-C molecules and carries 31% of the hidden molecules / 55% of the credit."
(EXP / "manifests/bench_v2_postdiction.json").write_text(json.dumps(out, indent=2) + "\n")
print(json.dumps(out, indent=1))
