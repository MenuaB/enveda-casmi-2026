"""EXP030 Part C, descriptive only (after the one gate reading; nothing is refitted or re-gated): what the reading rests on.
    diagnose_r1.py --data DIR --train DIR --out manifests/r1_diagnostics.json
(1) the CAT2 rank-1 losses by identity and half; (2) the shipped logistic model's largest standardized coefficients and the first outer fold's LightGBM split gains;
(3) per stratum, the share of truths vs other rows with spec_lib = 1, np_flag = 1, inside = 1, and the mean pop / z_neural_score, i.e. how far the chain's priors alone separate
truths (a transfer check: the proxies' truths are, by construction, structures with deposited spectra)."""
import argparse, json, hashlib
from pathlib import Path
import numpy as np, pandas as pd
ap = argparse.ArgumentParser(); ap.add_argument("--data", type=Path); ap.add_argument("--train", type=Path); ap.add_argument("--out", type=Path); a = ap.parse_args()
T = pd.concat([pd.read_parquet(a.data / f"table_{n}.parquet") for n in ("npx", "cat2abs", "nit")], ignore_index=True)
oof = pd.read_parquet(a.train / "oof.parquet")
res = {}
st = pd.read_parquet("/mnt/weka/mbedrosian/data/enveda-casmi-2026/CASMI_Experiment_027/proxy/cat2abs/strata.parquet")
hmap = {hashlib.sha256(m.encode()).hexdigest()[:16]: (o, c) for m, o, c in zip(st.molecule_id.astype(str), st.origin, st.cluster)}
lost = oof[(oof.stratum == "CAT2") & (oof.base_rr == 1.0) & (oof.new_rr < 1.0)]
res["cat2_rank1_lost"] = [{"half": hmap[h][0], "identity_hash": hashlib.sha256(hmap[h][1].encode()).hexdigest()[:10], "new_rr": float(r)} for h, r in zip(lost.molecule_hash, lost.new_rr)]
res["cat2_rank1_lost_identities"] = len({x["identity_hash"] for x in res["cat2_rank1_lost"]})
m = json.loads((a.train / "model.json").read_text())["model"]
if m["kind"] == "logit":
    names = m["prep"]["names"]; coef = np.asarray(m["coef"])
    o = np.argsort(-np.abs(coef))[:15]
    res["shipped_logit_top_coefficients"] = [[names[i], round(float(coef[i]), 3)] for i in o]
g5 = json.loads((a.train / "g5_model.json").read_text())["model"]
if g5["kind"] == "lgbm":
    gain = {}
    def walk(n):
        if "leaf_value" in n: return
        f = g5["features"][int(n["split_feature"])]; gain[f] = gain.get(f, 0.0) + float(n.get("split_gain", 0.0)); walk(n["left_child"]); walk(n["right_child"])
    for t in g5["trees"]: walk(t["tree_structure"])
    tot = sum(gain.values()) or 1.0
    res["fold0_lgbm_gain_share_top"] = sorted([[k, round(v / tot, 3)] for k, v in gain.items()], key=lambda x: -x[1])[:15]
sep = {}
for s in ("NPX", "CAT2", "NIT"):
    d = T[T.stratum == s]
    t, o = d[d.target == 1], d[d.target == 0]
    sep[s] = {"truth_rows": int(len(t)), "other_rows": int(len(o)),
              "spec_lib_truth": float(t.spec_lib.mean()), "spec_lib_other": float(o.spec_lib.mean()),
              "np_flag_truth": float(t.np_flag.mean()), "np_flag_other": float(o.np_flag.mean()),
              "inside_truth": float(t.inside.mean()), "inside_other": float(o.inside.mean()),
              "pop_truth_mean": float(t["pop"].mean()), "pop_other_mean": float(o["pop"].mean()),
              "z_neural_truth_mean": float(t.z_neural_score.mean()), "z_neural_other_mean": float(o.z_neural_score.mean())}
res["prior_separation"] = sep
a.out.write_text(json.dumps(res, indent=1) + "\n"); print(json.dumps(res, indent=1))
