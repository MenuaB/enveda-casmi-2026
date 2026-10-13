"""EXP020 B1: FPNet fingerprint logits z (A+B ensemble, exactly the PubChem channel's `molecule_logits`) for every BENCH molecule.

Uses the pinned v3 models and the pinned probe_core2 of the G1i run (the parent PubChem arm). CPU is enough (analysis only; the deployed channel needs CUDA and is unchanged).
Output: $D20/cand/fp_logits.npz (mids, Z float32 [n, nbits]). No label is read.
    python b1_logits.py [--device cpu|cuda] [--limit N]
"""
import argparse
import glob
import os
import sys
import time
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import common as C  # noqa: E402

A12 = Path("/mnt/weka/mbedrosian/data/enveda-casmi-2026/CASMI_Experiment_012/assets")
V3 = A12 / "casmi26-v3-models"
ap = argparse.ArgumentParser()
ap.add_argument("--device", default="cpu")
ap.add_argument("--limit", type=int, default=0)
a = ap.parse_args()
sys.path.insert(0, str(V3 / "code"))
sys.path.insert(0, str(C.G1_RUN))
import torch  # noqa: E402
from casmi import chem, fpnet  # noqa: E402
import probe_core2 as pc  # noqa: E402

torch.set_num_threads(int(os.environ.get("OMP_NUM_THREADS", "8")))
models = sorted(glob.glob(str(V3 / "fpnet_*.pt")))
assert len(models) == 2, models
bank = fpnet.ModelBank(models, device=a.device)
te = pd.read_parquet(C.BENCH / "test.parquet").sort_values(["molecule_id", "spectrum_id"], kind="mergesort").reset_index(drop=True)
te["nm"] = chem.neutral_mass(te.precursor_mz.values.astype(np.float64), te.adduct.values)
mids, Z = [], []
t0 = time.time()
for mid, sub in te.groupby("molecule_id", sort=True):
    if a.limit and len(mids) >= a.limit:
        break
    spectra = []
    for row in sub.itertuples():
        ce = row.collision_energy_ev
        ce_arr = np.atleast_1d(np.asarray(ce, dtype=float)) if ce is not None else np.zeros(0)
        spectra.append(dict(mz=np.asarray(row.ms2_mzs, np.float64), it=np.asarray(row.ms2_normalized_intensities, np.float64),
                            mode=1 if row.ionization_mode == "positive" else -1, adduct=row.adduct, prec=float(row.precursor_mz),
                            ce=float(ce_arr.mean()) if len(ce_arr) else np.nan, ce_n=int(len(ce_arr)) if len(ce_arr) else 1))
    z = pc.molecule_logits(bank, spectra[:16])
    if z is None:
        continue
    mids.append(str(mid)); Z.append(z.astype(np.float32))
    if len(mids) % 100 == 0:
        print(len(mids), f"{time.time()-t0:.0f}s", flush=True)
suffix = f"_limit{a.limit}" if a.limit else ""
np.savez(C.D20 / f"cand/fp_logits{suffix}.npz", mids=np.array(mids), Z=np.stack(Z))
print("done", len(mids), np.stack(Z).shape, f"{time.time()-t0:.0f}s")
