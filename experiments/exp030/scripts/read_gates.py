"""EXP030 Part C 3.3: read the five gates once, from the outer out-of-fold reading (cv_report.json) and the notebook-stage parity check (g5_parity.json).

    read_gates.py --cv manifests/cv_report.json --g5 manifests/g5_parity.json --out manifests/gates.json

Bars (PLAN 3.3, fixed):
  G1 composite C = .16 dNPX + .31 dCAT2 + .13 dNIT >= +.008 and its 95 % lower bound > 0
  G2 every gated stratum (NPX, CAT2, NIT): delta >= -.005 and 95 % lower bound >= -.020
  G3 every gated stratum: of the molecules the base answers at rank 1, <= 2 % lose rank 1
  G4 truth tied with another candidate's ordering score in < 1 % of the gated strata's molecules (pooled; the per-stratum shares are reported); MRR quoted tie-split
  G5 folds by identity (0 identities split across outer folds) and the notebook stage reproduces the training table (max |diff| <= 1e-6) and the lists on a stratum sample
     given the same model (when every outer fold chose "no stage", there is no stage to reproduce: G5 (b) is recorded as not applicable and G1 fails anyway)
NIT leaves the gates and its weight goes to nobody if it has fewer than 150 molecules (PLAN 3.1).
"""
import argparse
import json
from pathlib import Path

ap = argparse.ArgumentParser()
ap.add_argument("--cv", type=Path, required=True)
ap.add_argument("--g5", type=Path, default=None)
ap.add_argument("--out", type=Path, required=True)
a = ap.parse_args()
cv = json.loads(a.cv.read_text())
r = cv["reading"]
strata = [s for s in ("NPX", "CAT2", "NIT") if s in r and (s != "NIT" or r[s]["n"] >= 150)]
g = {}
c = r["composite"]
g["G1"] = {"bar": "C >= .008 and lower bound > 0", "C": c["C"], "ci95": c["ci95"], "pass": bool(c["C"] >= 0.008 and c["lower_bound"] > 0)}
g["G2"] = {"bar": "each stratum delta >= -.005 and lower bound >= -.020", "strata": {s: {"delta": r[s]["delta"], "ci95": r[s]["ci95"]} for s in strata},
           "pass": all(r[s]["delta"] >= -0.005 and r[s]["ci95"][0] >= -0.020 for s in strata)}
g["G3"] = {"bar": "each stratum: <= 2 % of the base's rank-1 answers lose rank 1", "strata": {s: {"base_rank1": r[s]["base_rank1"], "lost": r[s]["rank1_lost"], "share": r[s]["rank1_lost_share"]} for s in strata},
           "pass": all(r[s]["rank1_lost_share"] <= 0.02 for s in strata)}
n = sum(r[s]["n"] for s in strata)
ties = sum(r[s]["ties"] for s in strata)
g["G4"] = {"bar": "truth tied in < 1 % of the gated strata's molecules", "ties": ties, "molecules": n, "share": ties / n if n else 0.0,
           "per_stratum": {s: r[s]["tie_share"] for s in strata}, "pass": bool(n and ties / n < 0.01)}
g5 = json.loads(a.g5.read_text()) if a.g5 and a.g5.is_file() else None
any_stage = any(v is not None for v in cv["outer_chosen"].values())
g["G5"] = {"bar": "0 identities split across folds; notebook stage = training table (<= 1e-6) and lists on a stratum sample", "split_identities": cv["folds_split_identities"],
           "stage_parity": g5, "applicable": any_stage,
           "pass": bool(cv["folds_split_identities"] == 0 and ((g5 is not None and g5.get("ok")) if any_stage else True))}
res = {"strata_in_gates": strata, "weights": cv["weights"], "gates": g, "all_pass": all(v["pass"] for v in g.values()),
       "equal_weight_composite": r.get("composite_equal_weights"), "outer_chosen": cv["outer_chosen"], "full_data_choice": cv["full_data_choice"], "shipped_sha256": cv["shipped_sha256"]}
a.out.write_text(json.dumps(res, indent=1, default=float) + "\n")
print(json.dumps(res, indent=1, default=float))
