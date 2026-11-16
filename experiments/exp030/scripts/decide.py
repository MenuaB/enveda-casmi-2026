"""EXP030 Part B: Rules N and V on the three Part B scores (PLAN 2.5), written before any score was read (commit before 2026-11-16 13:00 UTC).

    decide.py --out manifests/decision.json

Rule N: a network weight is eligible if C_net >= 0 and dNPX >= -.005 (twin-free reading, manifests/network_reading.json). Builds below F0's .487 are excluded. Among the
eligible builds left, the higher public score is the base; two scores less than .004 apart (in thousandths, as Kaggle shows them) are a tie, broken by the higher C_net,
then by the smaller LAM. No build left -> F0 stays. N1 "reproduced" at >= .485 (reported). F0 becomes the fallback whenever the base changes.
Rule V: V1 <= .40 confirms the instrument; (.40, .48) proceed, the report says the weights overstate the loss; >= .48 contradicts it: Part C still reports its out-of-fold
table, but R1 is not pushed.
Each score is used only after its submission row shows COMPLETE with a public score (the receipts and kernel status were checked at the submit gates).
"""
import argparse
import json
from pathlib import Path

M = Path(__file__).resolve().parents[1] / "manifests"
F0 = 0.487


def score(label):
    if not (M / f"score_{label}.json").is_file():          # not scored yet (V1 arrives after N1 / N1b); the rule is applied again when it lands
        return None, {}
    d = json.loads((M / f"score_{label}.json").read_text())
    ok = "COMPLETE" in str(d.get("status", "")).upper() and d.get("public_score") not in (None, "")
    return (float(d["public_score"]) if ok else None), d


ap = argparse.ArgumentParser()
ap.add_argument("--out", type=Path, default=M / "decision.json")
a = ap.parse_args()
net = json.loads((M / "network_reading.json").read_text())["reading"]
builds = {"N1": {"lam": 0.25}, "N1b": {"lam": 0.35}}
for k, b in builds.items():
    s, row = score(k.lower())
    r = net[f"{b['lam']:.2f}"]
    b.update(public=s, status=row.get("status"), ref=row.get("ref"), C_net=r["C_net"], dNPX=r["dNPX"], eligible=bool(r["C_net"] >= 0 and r["dNPX"] >= -0.005))
cands = [k for k, b in builds.items() if b["eligible"] and b["public"] is not None and round(b["public"] * 1000) >= round(F0 * 1000)]
base, why = "F0", "no eligible build reached .487"
if cands:
    best = max(cands, key=lambda k: builds[k]["public"])
    tied = [k for k in cands if abs(round(builds[k]["public"] * 1000) - round(builds[best]["public"] * 1000)) < 4]
    if len(tied) > 1:
        base = sorted(tied, key=lambda k: (-builds[k]["C_net"], builds[k]["lam"]))[0]
        why = f"tie within .004 among {tied}: higher C_net, then smaller LAM -> {base}"
    else:
        base, why = best, f"{best} has the higher public score among eligible builds >= .487"
v1, v1row = score("v1")
if v1 is None:
    rule_v = "V1 has no score"
elif v1 <= 0.40:
    rule_v = "V1 <= .40: the instrument's direction holds; Part C proceeds as written"
elif v1 < 0.48:
    rule_v = "V1 in (.40, .48): proceed; the report says the strata weights overstate the loss"
else:
    rule_v = "V1 >= .48: the instrument is contradicted; Part C reports its out-of-fold table but R1 is not pushed (STATUS.md for the user)"
res = {"rule_N": {"builds": builds, "eligible_and_reaching_.487": cands, "base": base, "why": why, "fallback": "F0" if base != "F0" else "A0",
                  "n1_reproduced_ge_.485": bool(builds["N1"]["public"] is not None and builds["N1"]["public"] >= 0.485)},
       "rule_V": {"V1_public": v1, "V1_status": v1row.get("status"), "V1_ref": v1row.get("ref"), "expected": 0.19, "outcome": rule_v, "r1_may_be_pushed": not (v1 is not None and v1 >= 0.48)},
       "part_c_lam": builds[base]["lam"] if base in builds else None}
a.out.write_text(json.dumps(res, indent=1) + "\n")
print(json.dumps(res, indent=1))
