"""EXP028 diagnostic (not a gate): decoder-only reach with the TRUE fingerprint and the true formula on G-MSG molecules (CPU or GPU). Separates MIST error from decoder error.
    oracle_fp_check.py --part I --nparts N --n 24 --out DIR    (released DLM, corpus token model by default; released-style settings)"""
import argparse, hashlib, json, sys
from pathlib import Path
import numpy as np, pandas as pd, torch
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE)); sys.path.insert(0, str(HERE.parent / "prep")); sys.path.insert(0, str(HERE.parents[2]))
import gen_lib as G, mist_data as MD
from casmi_harness import identity
D28 = Path("/mnt/weka/mbedrosian/data/enveda-casmi-2026/CASMI_Experiment_028")
ap = argparse.ArgumentParser(); ap.add_argument("--part", type=int, default=0); ap.add_argument("--nparts", type=int, default=1); ap.add_argument("--n", type=int, default=24)
ap.add_argument("--out", required=True); ap.add_argument("--token-model", default=str(D28 / "token_models/ngb_msgpubchem.joblib")); ap.add_argument("--device", default="cpu"); a = ap.parse_args()
sm = pd.read_parquet(D28 / "a6a2/sample.parquet"); sm = sm[sm.ionization == "[M+H]+"]
sm = sm.iloc[:a.n].iloc[a.part::a.nparts]
gen = G.Generator(str(D28 / "assets/frigid_ckpt/mist_msg.pt"), str(D28 / "assets/dlm_inference.ckpt"), a.token_model, 0.187, device=a.device)
out, rows = Path(a.out), []
out.mkdir(parents=True, exist_ok=True)
for r in sm.itertuples():
    fp = MD.morgan_bits(r.smiles).astype(np.float32)
    seed = int(hashlib.sha256(r.name.encode()).hexdigest()[:8], 16)
    smis, info = gen.run(fp, r.formula, seed, n_required=10, max_attempts=100)
    tk = identity.official_key(r.smiles, timeout_s=20)
    keys = [identity.official_key(s, timeout_s=20) for s in smis]
    rows.append({"name": r.name, "formula": r.formula, "top1": bool(keys and keys[0] == tk), "top10": tk in keys[:10], "n_kept": len(smis), **info})
    (out / f"oracle_{a.part}.json").write_text(json.dumps(rows, indent=1))
print("done", len(rows), "top1", sum(x["top1"] for x in rows), "top10", sum(x["top10"] for x in rows))
