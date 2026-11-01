"""EXP027 Part P: apply PLAN.md §1 rules P1-P3 verbatim to the two public probe scores (written before any EXP027 score exists).

    python decide.py --top1 X --catfwd Y [--a0 .477]      -> manifests/decision.json (key "P")
H_in  = A0 - P-TOP1       A0's credit at ranks 2-25 (the in-list headroom)
H_out = P-CAT-FWD         credit of the Mirror-ordered same-formula catalogue set beyond A0's 25 (fall-back reads .000)
P1 stop         H_in < .015 and H_out < .008     -> EXP027 ends at Part P (no Part M training)
P2 Arm R        H_in >= .015
P3 Arm X        H_out >= .008
Scores are public-split values (+-.0005 rounding; one public molecule at rank 1 is about .0077). Later keys of decision.json ("M", "I", "S") are written by other scripts.
"""
import argparse
import json
from pathlib import Path

REPO = Path(__file__).resolve().parents[3]
PATH = REPO / "experiments/exp027/manifests/decision.json"
ap = argparse.ArgumentParser()
ap.add_argument("--top1", type=float, required=True)
ap.add_argument("--catfwd", type=float, required=True)
ap.add_argument("--a0", type=float, default=0.477)
a = ap.parse_args()
h_in, h_out = round(a.a0 - a.top1, 4), round(a.catfwd, 4)
out = dict(inputs=dict(A0=a.a0, P_TOP1=a.top1, P_CAT_FWD=a.catfwd), H_in=h_in, H_out=h_out, rules={})
r = out["rules"]
r["P1_stop"] = bool(h_in < 0.015 and h_out < 0.008)
r["P2_arm_R_eligible"] = bool(h_in >= 0.015)
r["P3_arm_X_eligible"] = bool(h_out >= 0.008)
if r["P1_stop"]:
    out["action"] = ("P1 fires: EXP027 ends at Part P. The remaining public credit is novel structures. No Part M training; write the report and docs/FINAL_CANDIDATES.md "
                     "(robust A0; aggressive MIRROR-W2 if >= A0), run Part F only, recommend the user's three options (hedge, merge, compliant base).")
else:
    out["action"] = "Part M continues: " + ", ".join(k for k, v in (("Arm R", r["P2_arm_R_eligible"]), ("Arm X", r["P3_arm_X_eligible"])) if v)
dec = json.loads(PATH.read_text()) if PATH.exists() else {}
dec["P"] = out
PATH.parent.mkdir(parents=True, exist_ok=True)
PATH.write_text(json.dumps(dec, indent=1))
print(json.dumps(out, indent=1))
