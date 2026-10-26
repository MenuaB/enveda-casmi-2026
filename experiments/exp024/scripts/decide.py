"""EXP024: apply the fixed decision rules exactly (definitions recorded in STATUS.md before any BENCH or public result of B1 / B2 existed).

Rule 1: B0 is the new base if its public score >= .455.
Rule 2: adopt B1 (or B2) over B0 if public >= B0 - .003, BENCH shows no stratum (LIB / POOL / PUBCHEM) or adduct group (HAS_H / NH4_WL / NEG_ONLY / OTHER) significantly worse
        (molecule-level 95% CI upper bound < 0; Mirror-clean AND all-molecule populations, either blocks), and the no-[M+H]+ groups (NH4_WL / NEG_ONLY / OTHER) do not decline in
        point estimate (Mirror-clean). Between two passes: the larger pooled no-[M+H]+ Mirror-clean BENCH gain, B1 on a tie (< .0025).
Variants never decide. Usage: decide.py PART_C_SUMMARY.json SUBMISSIONS_JSON OUT.json  (SUBMISSIONS_JSON: {"B0": .463, "B1": ..., "B2": ..., "B1W05": ..., "B1W20": ...}, null if pending)"""
import json
import sys

summ = json.load(open(sys.argv[1]))
pub = json.load(open(sys.argv[2]))
out = {"public": pub}
b0 = pub.get("B0")
out["rule1"] = {"threshold": 0.455, "b0_public": b0, "met": bool(b0 is not None and b0 >= 0.455)}
rule2 = {}
for arm in ("B1", "B2"):
    chk = summ["rule2_mechanism_checks"][arm]
    p = pub.get(arm)
    clean, allm = chk["CLEAN"], chk["ALL"]
    r = {
        "public": p,
        "public_non_inferior": None if p is None or b0 is None else bool(p >= b0 - 0.003 - 1e-9),
        "no_significant_harm_clean": not (clean["any_stratum_significantly_worse"] or clean["any_group_significantly_worse"]),
        "no_significant_harm_all": not (allm["any_stratum_significantly_worse"] or allm["any_group_significantly_worse"]),
        "no_H_groups_nonneg_clean": clean["no_H_groups_all_nonneg"],
        "no_H_groups_point_estimates_clean": clean["no_H_groups_point_estimates"],
        "has_H_rows_changed": allm["HAS_H_changed"],
        "pooled_no_H_gain_clean": (clean["no_H_pooled"] or {}).get("diff"),
    }
    r["bench_ok"] = bool(r["no_significant_harm_clean"] and r["no_significant_harm_all"] and r["no_H_groups_nonneg_clean"])
    r["adopt"] = False if not r["bench_ok"] else (None if r["public_non_inferior"] is None else bool(r["public_non_inferior"]))
    rule2[arm] = r
out["rule2"] = rule2
adopted = [a for a in ("B1", "B2") if rule2[a]["adopt"]]
if len(adopted) == 2:
    d = rule2["B2"]["pooled_no_H_gain_clean"] - rule2["B1"]["pooled_no_H_gain_clean"]
    out["choice"] = "B2" if d >= 0.0025 else "B1"
else:
    out["choice"] = adopted[0] if adopted else ("pending" if any(rule2[a]["adopt"] is None for a in rule2) else "B0")
out["new_base"] = out["choice"] if out["choice"] in ("B1", "B2") else ("B0" if out["rule1"]["met"] else "R")
json.dump(out, open(sys.argv[3], "w"), indent=2)
print(json.dumps(out, indent=1))
