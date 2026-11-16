"""EXP030 Part C 3.1 validity check (no labels): the replay started from F0's T4 frozen files must reproduce that run's neural_ours.parquet (max abs score difference
<= 1e-4) and its submission.csv (identical lists). Also compares neural_public, neural_candidate_features (the z-average), outsider features, the pre-overlay list and the
stage reports.   check_replay_validity.py --replay DIR --ref DIR --out manifests/replay_validity.json"""
import argparse, hashlib, json
from pathlib import Path
import numpy as np, pandas as pd
ap = argparse.ArgumentParser(); ap.add_argument("--replay", type=Path, required=True); ap.add_argument("--ref", type=Path, required=True); ap.add_argument("--out", type=Path, required=True)
a = ap.parse_args()
res = {"replay": str(a.replay), "ref": str(a.ref)}
def cmp_parquet(name, cols=("neural_score", "neural_cos", "neural_fp", "neural_std")):
    x, y = pd.read_parquet(a.replay / name), pd.read_parquet(a.ref / name)
    k = ["molecule_id", "smiles"]
    m = x.merge(y, on=k, how="outer", suffixes=("_r", "_t"), indicator=True)
    out = {"rows_replay": len(x), "rows_ref": len(y), "only_one_side": int((m._merge != "both").sum())}
    for c in cols:
        if f"{c}_r" in m:
            d = (pd.to_numeric(m[f"{c}_r"], errors="coerce") - pd.to_numeric(m[f"{c}_t"], errors="coerce")).abs()
            out[f"max_abs_diff_{c}"] = float(np.nanmax(d.to_numpy())) if d.notna().any() else None
            out[f"nan_mismatch_{c}"] = int((m[f"{c}_r"].isna() != m[f"{c}_t"].isna()).sum())
    return out
for n in ("neural_ours.parquet", "neural_public.parquet", "neural_candidate_features.parquet", "outsider_neural_features.parquet"):
    res[n] = cmp_parquet(n)
res["outsider_evidence_rows"] = [len(pd.read_parquet(a.replay / "outsider_evidence.parquet")), len(pd.read_parquet(a.ref / "outsider_evidence.parquet"))]
def lists(p):
    s = pd.read_csv(p, dtype=str, keep_default_na=False); return dict(zip(s.molecule_id, s.smiles))
for n in ("submission_control_V2.csv", "submission_before_mass_lead.csv", "submission_pre_apex_extlib.csv", "submission.csv"):
    if (a.replay / n).is_file() and (a.ref / n).is_file():
        r, t = lists(a.replay / n), lists(a.ref / n)
        diff = [m for m in t if r.get(m) != t[m]]
        res[n] = {"identical_bytes": hashlib.sha256((a.replay / n).read_bytes()).hexdigest() == hashlib.sha256((a.ref / n).read_bytes()).hexdigest(),
                  "molecules": len(t), "lists_differing": len(diff), "rank1_differing": sum(1 for m in diff if (r.get(m) or "").split(";")[0] != t[m].split(";")[0]), "examples": diff[:5]}
mx = res["neural_ours.parquet"].get("max_abs_diff_neural_score")
res["ok"] = bool(mx is not None and mx <= 1e-4 and res["neural_ours.parquet"]["only_one_side"] == 0 and res["submission.csv"]["lists_differing"] == 0)
a.out.write_text(json.dumps(res, indent=1, default=float) + "\n"); print(json.dumps(res, indent=1, default=float))
