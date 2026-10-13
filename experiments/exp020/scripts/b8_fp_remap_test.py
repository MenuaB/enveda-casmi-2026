"""EXP020 B8 (half T, analysis only): does re-labelling the adduct of non-core spectra for FPNet (NH4 / water-loss / formate / chloride -> [M+H]+ / [M-H]- of the same neutral molecule) repair the fingerprint score?
Recomputes the FPNet logits z' for the half-T molecules that have remappable spectra, then the full fingerprint score fz' of their candidate sets (b2 files) and the rank of the truth (labels for counting only).
    python b8_fp_remap_test.py [--limit N] [--procs P]"""
import argparse, glob, os, sys, time
from multiprocessing import Pool
from pathlib import Path
import numpy as np, pandas as pd
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import common as C
A12 = Path("/mnt/weka/mbedrosian/data/enveda-casmi-2026/CASMI_Experiment_012/assets"); V3 = A12 / "casmi26-v3-models"
sys.path.insert(0, str(V3 / "code")); sys.path.insert(0, str(C.G1_RUN))
from casmi import chem, fpnet
import probe_core2 as pc
REMAP = {"[M+NH4]+": "[M+H]+", "[M-H2O+H]+": "[M+H]+", "[M-2H2O+H]+": "[M+H]+", "[M-H2O-H]-": "[M-H]-", "[M+CH2O2-H]-": "[M-H]-", "[M+Cl]-": "[M-H]-"}
BITS = np.load(A12 / "casmi26-v2-pool/fp_bits.npy")
_Z = {}
def fz_job(args):
    mid, = args
    d = pd.read_parquet(C.D20 / f"cand/mol/{mid}.parquet", columns=["smiles", "key"])
    z = _Z[mid]
    fz = np.full(len(d), -np.inf, np.float32)
    for i, s in enumerate(d.smiles):
        fp = chem.raw_fingerprint(s)
        if fp is not None:
            fz[i] = float((fp[BITS].astype(np.float32) * z).sum())
    return mid, fz
if __name__ == "__main__":
    ap = argparse.ArgumentParser(); ap.add_argument("--limit", type=int, default=0); ap.add_argument("--procs", type=int, default=16); a = ap.parse_args()
    import torch, glob as g
    torch.set_num_threads(8)
    bank = fpnet.ModelBank(sorted(g.glob(str(V3 / "fpnet_*.pt"))), device="cpu")
    lab = pd.read_parquet(C.BENCH / "labels.parquet").merge(pd.read_parquet(C.BENCH / "strata.parquet"), on="molecule_id")
    lab = lab[(lab.half == "T") & (lab.stratum == "PUBCHEM")]
    te = pd.read_parquet(C.BENCH / "test.parquet").sort_values(["molecule_id", "spectrum_id"], kind="mergesort")
    te = te[te.molecule_id.isin(lab.molecule_id)]
    mids = []
    t0 = time.time()
    for mid, sub in te.groupby("molecule_id", sort=True):
        if not sub.adduct.isin(REMAP).any(): continue
        spectra = []
        for row in sub.itertuples():
            ce = row.collision_energy_ev; arr = np.atleast_1d(np.asarray(ce, dtype=float)) if ce is not None else np.zeros(0)
            ad, prec = row.adduct, float(row.precursor_mz)
            if ad in REMAP:
                nm = float(chem.neutral_mass([prec], [ad])[0]); ad = REMAP[ad]; prec = float(chem.precursor_mz_from_mass(nm, ad))
            spectra.append(dict(mz=np.asarray(row.ms2_mzs, np.float64), it=np.asarray(row.ms2_normalized_intensities, np.float64), mode=1 if row.ionization_mode == "positive" else -1,
                                adduct=ad, prec=prec, ce=float(arr.mean()) if len(arr) else np.nan, ce_n=int(len(arr)) if len(arr) else 1))
        z = pc.molecule_logits(bank, spectra[:16])
        if z is not None:
            _Z[str(mid)] = z.astype(np.float32); mids.append(str(mid))
        if a.limit and len(mids) >= a.limit: break
    print("logits for", len(mids), "molecules", f"{time.time()-t0:.0f}s", flush=True)
    with Pool(a.procs) as pool:
        res = dict(pool.map(fz_job, [(m,) for m in mids], chunksize=1))
    truth = dict(zip(lab.molecule_id, lab.truth_key)); grp = dict(zip(lab.molecule_id, lab.adduct_group)); seen = dict(zip(lab.molecule_id, lab.mirror_seen))
    rows = []
    for m in mids:
        d = pd.read_parquet(C.D20 / f"cand/mol/{m}.parquet", columns=["key", "fz", "pop"])
        t = np.flatnonzero((d.key == truth[m]).values)
        if not len(t): continue
        t = t[0]
        def z_(x): x = np.where(np.isfinite(x), x, np.nan); return np.nan_to_num((x - np.nanmean(x)) / (np.nanstd(x) + 1e-9), nan=-10.0)
        old = z_(d.fz.to_numpy(float)) + z_(d["pop"].to_numpy(float)); new = z_(res[m].astype(float)) + z_(d["pop"].to_numpy(float))
        rows.append(dict(mid=m, group=grp[m], clean=not seen[m], rank_old=int((old > old[t]).sum()) + 1, rank_new=int((new > new[t]).sum()) + 1))
    df = pd.DataFrame(rows)
    for g_, sub in df.groupby("group"):
        print(g_, "n", len(sub), {f"top{N}": (round((sub.rank_old <= N).mean(), 3), round((sub.rank_new <= N).mean(), 3)) for N in (25, 200, 1000, 3000)}, "median rank", sub.rank_old.median(), "->", sub.rank_new.median())
    df.to_csv(C.D20 / "eval/b8_fp_remap_T.csv", index=False)
