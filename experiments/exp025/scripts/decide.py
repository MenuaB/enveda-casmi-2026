"""EXP025: apply the pre-registered decision rules exactly (PLAN.md Parts A and D) to the public scores.

    decide.py SCORES.json OUT.json
SCORES.json = {"B0": .463, "A0": ..., "NOHP": ..., "A0N": ..., "A0M": ..., "A0V1": ..., "A0V2": ...} (null = not scored yet)
Rule A: A0 becomes the base if public >= .470, otherwise B0 stays (check the receipts).
Rule D: a fix is adopted as the new base if public >= base - .003 AND the half-C acceptance holds AND the NOH probe bound <= .005; a public score >= base + .008 is noted as a measured gain.
"""
import json
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[3]
scores = json.loads(Path(sys.argv[1]).read_text())
accept = {"A0N": True, "A0M": True}      # half-C acceptance (manifests/c_ledger.jsonl, reports/part_c/C): FP and MIR pass, FPR fails (not submitted)
b0 = scores.get("B0", 0.463)
a0 = scores.get("A0")
out = {"B0": b0, "A0": a0}
rule_a = None if a0 is None else bool(a0 >= 0.470)
base_name = "A0" if rule_a else "B0"
base = a0 if rule_a else b0
out["rule_A"] = {"threshold": 0.470, "A0_public": a0, "met": rule_a, "base": base_name if a0 is not None else None}
probe = scores.get("NOHP")
out["noh_probe"] = {"public": probe, "bound_le_0_005": None if probe is None else bool(probe <= 0.005), "note": "B0's credit on molecules without an [M+H]+ spectrum"}
fixes = {}
for arm in ("A0N", "A0M", "A0V1", "A0V2"):
    pub = scores.get(arm)
    if pub is None or a0 is None or probe is None:
        fixes[arm] = {"public": pub, "decided": False}
        continue
    ok_pub = pub >= base - 0.003
    ok_acc = accept.get(arm, None)
    ok_probe = probe <= 0.005
    fixes[arm] = {"public": pub, "delta_vs_base": round(pub - base, 4), "public_ge_base_minus_003": ok_pub, "half_C_acceptance": ok_acc, "probe_le_005": ok_probe,
                  "adopted_as_base": bool(ok_pub and ok_acc and ok_probe) if ok_acc is not None else None, "measured_gain_ge_008": bool(pub >= base + 0.008), "variant": arm in ("A0V1", "A0V2")}
out["fixes"] = fixes
out["new_base"] = base_name if a0 is not None else None
if a0 is not None and probe is not None and any(v.get("adopted_as_base") for v in fixes.values() if not v.get("variant")):
    out["new_base"] = [k for k, v in fixes.items() if v.get("adopted_as_base") and not v.get("variant")][0]
Path(sys.argv[2]).write_text(json.dumps(out, indent=1) + "\n")
print(json.dumps(out, indent=1))
