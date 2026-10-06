#!/usr/bin/env python3
"""Cache B2 inputs: binned CSR features for every query-eligible spectrum and fingerprints per structure.
Writes harness_v1/b2/{feats.npz, fps.npy, fps_index.parquet}."""
import os, sys, time
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", ".."))
import numpy as np, pandas as pd
from multiprocessing import Pool
from casmi_harness import paths, b2
from casmi_harness.dataset import Dataset
out = paths.HARNESS + "/b2"; os.makedirs(out, exist_ok=True)

def fp(s):
    v = b2.fingerprints(s); return np.packbits(v) if v is not None else np.zeros(b2.FP_DIM // 8 + 1, dtype=np.uint8)

if __name__ == "__main__":
    t = time.time(); ds = Dataset(); P = ds.P; m = P.meta
    idx = np.arange(len(P))
    indptr, ind, val, meta = b2.featurize(P, idx, ds.s_adduct, m["polarity"].to_numpy(), m["ce_ev"].to_numpy(), m["instrument_class"].to_numpy(), ds.s_neutral)
    np.savez(out + "/feats.npz", indptr=indptr, ind=ind, val=val, meta=meta); print("features", len(idx), f"{time.time()-t:.0f}s", flush=True)
    S = ds.S
    with Pool(int(os.environ.get("SLURM_CPUS_PER_TASK", 4))) as p:
        F = p.map(fp, S["smiles"].fillna("").tolist(), chunksize=500)
    np.save(out + "/fps.npy", np.stack(F)); S[["key"]].to_parquet(out + "/fps_index.parquet"); print("fps", len(F), f"{time.time()-t:.0f}s")
