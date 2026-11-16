"""EXP030 Part C 3.2: every R1 feature is computable from files that exist in the hidden run at the stage's position: the table is built from F0's real T4 rehearsal
outputs (CASMI_Experiment_029/kaggle_out/f0_t4; visible spectra as the notebook reads them; no label) with the stage list = the list before the overlay, and the N-1c
neighbour score from the visible spectra's own network. Writes manifests/feature_proof_t4.json: columns present, NaN shares per feature, rows, seconds.
    prove_features_t4.py --features manifests/feature_list.json --out manifests/feature_proof_t4.json"""
import argparse, json, sys, time
from pathlib import Path
import numpy as np, pandas as pd
sys.path.insert(0, str(Path(__file__).resolve().parent))
import r1_features as RF, n1c_audited as NA, assemble_strata as AS, r1_network as RN
T4 = Path("/mnt/weka/mbedrosian/data/enveda-casmi-2026/CASMI_Experiment_029/kaggle_out/f0_t4")
VIS = Path("/mnt/weka/mbedrosian/data/enveda-casmi-2026/CASMI_Experiment_017/kaggle_served_competition/test.parquet")
POP = Path("/mnt/weka/mbedrosian/data/enveda-casmi-2026/CASMI_Experiment_029/inputs/f0_visible/casmi26-pubchem-popularity-prior/pool_popularity.csv")
ap = argparse.ArgumentParser(); ap.add_argument("--features", type=Path, required=True); ap.add_argument("--out", type=Path, required=True); a = ap.parse_args()
fl = json.loads(a.features.read_text()); t0 = time.time()
L0 = AS.read_lists(T4 / "submission_pre_apex_extlib.csv"); te = pd.read_parquet(VIS)
fp = NA.FP(); mols = sorted(L0)
L1, E, stats = RN.n1c_half(L0, te, mols, 0.25, fp)
nf = pd.read_parquet(T4 / "neural_candidate_features.parquet"); of = pd.read_parquet(T4 / "outsider_neural_features.parquet")
cands = pd.concat([nf[["molecule_id", "smiles"]], of[["molecule_id", "smiles"]]]).assign(m=lambda d: d.molecule_id.astype(str)).groupby("m").smiles.agg(lambda x: list(dict.fromkeys(x))).to_dict()
nbr = RN.nbr_for({m: list(dict.fromkeys(cands.get(m, []) + L0[m])) for m in mols}, L0, E, fp)
T = RF.build_table(L1, nf, of, te, RF.load_priors(POP), pd.read_csv(T4 / "spectral_parallax_audit.csv"), nbr)
feats = fl["features"] + fl.get("nbr_features_if_rule_n_adopts", [])
missing = [c for c in feats if c not in T.columns]
res = {"rows": int(len(T)), "molecules": int(T.molecule_id.nunique()), "inside_rows": int(T.inside.sum()), "outside_rows": int((T.inside == 0).sum()), "network": stats,
       "missing_columns": missing, "nan_share": {c: float(T[c].isna().mean()) for c in feats if c in T}, "all_nan": [c for c in feats if c in T and T[c].isna().all()],
       "seconds": round(time.time() - t0, 1), "label_read": False}
res["ok"] = not missing and not res["all_nan"]
a.out.write_text(json.dumps(res, indent=1) + "\n"); print(json.dumps(res, indent=1))
