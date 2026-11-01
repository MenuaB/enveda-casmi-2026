"""EXP026 Part B: apply PLAN.md's NC decision rules verbatim to public scores (written before any probe score exists).

    python decide.py --nc-a0 X --nc-mir Y --nc-fpm Z [--arm-score S --arm best|mir|fpm] [--a0 .477]  -> manifests/decision.json (key "B")
Scores are public-split values (±.0005 rounding; one public molecule at rank 1 ~ .0077).
B1 kill     max(P-NC-MIR, P-NC-FPM) < .008                        -> NC-RET dead
B2 go       max(...) >= P-NC-A0 + .008                            -> submit A0+NC-best (best = the higher probe; ties -> MIR); expected = A0 - P-NC-A0 + P-NC-best
B3 adopt    A0+NC-best public >= A0 + .005                        -> new base
B4 fault    A0+NC-best public < expected - .005                   -> packaging fault: one repair, resubmit once
B5 between  .008 <= max(...) < P-NC-A0 + .008                     -> not adopted; the pre-registered NC-CAT+ variant may be submitted as a labelled variant
B6 compliance P-NC-FPM >= P-NC-MIR + .008                         -> the compliant scorer is insufficient: Idea 4 (WL-TRAIN) is the next experiment
"""
import argparse
import json
from pathlib import Path

REPO = Path(__file__).resolve().parents[3]
ap = argparse.ArgumentParser()
ap.add_argument("--nc-a0", type=float, required=True)
ap.add_argument("--nc-mir", type=float, required=True)
ap.add_argument("--nc-fpm", type=float, required=True)
ap.add_argument("--a0", type=float, default=0.477)
ap.add_argument("--arm-score", type=float, default=None, help="public score of A0+NC-best, once submitted")
a = ap.parse_args()
p0, pm, pf = a.nc_a0, a.nc_mir, a.nc_fpm
best = "MIR" if pm >= pf else "FPM"
pb = max(pm, pf)
out = dict(inputs=dict(P_NC_A0=p0, P_NC_MIR=pm, P_NC_FPM=pf, A0=a.a0), best=best, rules={})
r = out["rules"]
r["B1_kill"] = pb < 0.008
r["B2_go"] = (not r["B1_kill"]) and pb >= p0 + 0.008
r["B5_between"] = (not r["B1_kill"]) and (not r["B2_go"])
r["B6_compliance"] = pf >= pm + 0.008
if r["B2_go"]:
    out["expected_public_of_A0_NC_best"] = round(a.a0 - p0 + pb, 4)
    out["action"] = f"submit A0+NC-{best}"
if a.arm_score is not None and r["B2_go"]:
    r["B3_adopt"] = a.arm_score >= a.a0 + 0.005
    r["B4_fault"] = a.arm_score < out["expected_public_of_A0_NC_best"] - 0.005
    out["A0_NC_best_public"] = a.arm_score
if r["B1_kill"]:
    out["action"] = "NC-RET is dead: no NC arm; record; Parts C and D continue (both already negative)"
elif r["B5_between"]:
    out["action"] = "not adopted; the pre-registered NC-CAT+ variant may be submitted as a labelled variant; no other retune"
dec = json.loads((REPO / "experiments/exp026/manifests/decision.json").read_text()) if (REPO / "experiments/exp026/manifests/decision.json").exists() else {}
dec["B"] = out
(REPO / "experiments/exp026/manifests/decision.json").write_text(json.dumps(dec, indent=1))
print(json.dumps(out, indent=1))
