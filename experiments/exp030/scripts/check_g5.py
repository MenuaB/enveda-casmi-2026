"""EXP030 Part C, gate G5 (b): the notebook stage reproduces the training table and the configuration's lists, given the same model.

    check_g5.py --data DIR --model DIR/g5_model.json --set npx --out manifests/g5_parity.json

Runs the R1 stage cell exactly as build_r1.py embeds it (exec of the generated cell text in a namespace holding ROOT / COMP / INPUT / pd / json, as the notebook does) on a
scratch ROOT built from the stratum's replay files, with submission.csv = the training lists L1 (and submission_pre_n1c.csv = L0 when the model uses the neighbour score).
Compares (1) the stage's own dumped feature table with the training table on the model's features (max |diff| <= 1e-6, NaN positions equal) and (2) the stage's lists
with the lists the training path produces for the same model and configuration (identical, before the overlay).
"""
import argparse, json, shutil, sys, tempfile
from pathlib import Path
import numpy as np, pandas as pd
sys.path.insert(0, str(Path(__file__).resolve().parent))
import assemble_strata as AS, build_r1 as BR, r1_stage as ST
ap = argparse.ArgumentParser(); ap.add_argument("--data", type=Path, required=True); ap.add_argument("--model", type=Path, required=True)
ap.add_argument("--set", default="npx"); ap.add_argument("--out", type=Path, required=True); a = ap.parse_args()
cfg = AS.SETS[a.set]; R = cfg["replay"]
shipped = json.loads(a.model.read_text()); model, msha = shipped["model"], shipped["sha256"]
use_nbr = any(f in ("nbr", "z_nbr") for f in model["features"])
lj = json.loads((a.data / f"lists_{a.set}.json").read_text()); L0, L1 = lj["L0"], lj["L1"]
T = pd.read_parquet(a.data / f"table_{a.set}.parquet")
if a.set == "cat2abs":                       # one twin-free half: the network inside it is what training used
    st = pd.read_parquet(cfg["strata"]); keep = set(st.molecule_id[st.origin == "BENCH"].astype(str))
else:
    keep = set(L1)
mols = sorted(m for m in L1 if m in keep)
res = {"set": a.set, "molecules": len(mols), "model_sha256": msha, "use": model["use"], "neighbour_score": use_nbr}
with tempfile.TemporaryDirectory(dir=str(a.out.parent)) as d:
    root = Path(d) / "working"; root.mkdir(); comp = Path(d) / "comp"; comp.mkdir()
    for n in ("neural_candidate_features.parquet", "outsider_neural_features.parquet", "spectral_parallax_audit.csv"):
        shutil.copyfile(R / n, root / n)
    pd.DataFrame({"molecule_id": mols, "smiles": [";".join(L1[m]) for m in mols]}).to_csv(root / "submission.csv", index=False)
    pd.DataFrame({"molecule_id": mols, "smiles": [";".join(L0[m]) for m in mols]}).to_csv(root / "submission_pre_n1c.csv", index=False)
    te = pd.read_parquet(cfg["test"]); te[te.molecule_id.astype(str).isin(set(mols))].to_parquet(comp / "test.parquet", index=False)
    cell = BR.stage_cell(model, msha, use_nbr)
    ns = {"ROOT": root, "COMP": comp, "INPUT": cfg["pop"].parent.parent, "pd": pd, "json": json}
    exec(compile(cell, "exp030_r1_stage", "exec"), ns)
    rec = ns["EXP030_R1"]; res["stage_receipt"] = {k: v for k, v in rec.items() if k != "exception"}; res["stage_exception"] = rec.get("exception")
    Ts = pd.read_parquet(root / "exp030_r1_table.parquet") if (root / "exp030_r1_table.parquet").is_file() else None
    out = pd.read_csv(root / "submission.csv", dtype=str, keep_default_na=False)
    stage_lists = {str(m): [x for x in s.split(";") if x] for m, s in zip(out.molecule_id, out.smiles)}
Tt = T[T.molecule_id.astype(str).isin(set(mols))].reset_index(drop=True)
feats = model["features"]
if Ts is None:
    res.update(table_ok=False, lists_ok=False)
else:
    Ts = Ts.reset_index(drop=True)
    same_rows = len(Ts) == len(Tt) and (Ts.molecule_id.astype(str).values == Tt.molecule_id.astype(str).values).all() and (Ts.smiles.values == Tt.smiles.values).all()
    A_, B_ = Ts[feats].to_numpy(float), Tt[feats].to_numpy(float)
    nan_eq = bool((np.isnan(A_) == np.isnan(B_)).all())
    diff = float(np.nanmax(np.abs(A_ - B_))) if A_.size else 0.0
    res.update(rows=len(Ts), same_rows=bool(same_rows), nan_positions_equal=nan_eq, max_abs_diff=diff, table_ok=bool(same_rows and nan_eq and diff <= 1e-6))
    sc = ST.score(model, B_)
    idx = Tt.groupby("molecule_id", sort=False).indices
    lib = Tt.groupby("molecule_id", sort=False).library_max.first().to_dict()
    train_lists = {}
    for m in mols:
        ix = idx[m]
        train_lists[m] = ST.molecule_list(Tt.smiles.to_numpy()[ix], Tt.inside.to_numpy()[ix], Tt.log_pos.to_numpy()[ix], sc[ix], float(lib.get(m, np.nan)), L1[m], model["use"])[0]
    bad = [m for m in mols if train_lists[m] != stage_lists.get(m)]
    res.update(lists_compared=len(mols), lists_differing=len(bad), lists_ok=not bad, changed_by_stage=sum(stage_lists[m] != L1[m][:25] for m in mols))
res["ok"] = bool(res.get("table_ok") and res.get("lists_ok") and res["stage_receipt"].get("status") == "ran")
a.out.write_text(json.dumps(res, indent=1, default=float) + "\n"); print(json.dumps(res, indent=1, default=float))
