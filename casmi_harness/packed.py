"""Packed spectra: flat numpy arrays for fast library search and binning.

Peak cleaning (decision D-006): keep peaks >= 0.5% of base peak, at most 128 strongest, sorted by m/z.
Raw peaks stay in spectra_v1/*.parquet; the packed store is derived and rebuildable.
"""
from __future__ import annotations
import glob, os
import numpy as np, pyarrow.parquet as pq
from . import paths

PACKED = os.environ.get("CASMI_PACKED", os.path.join(paths.ART, "packed_v1"))
META_COLS = ["spec_id", "source", "official_key", "formula", "neutral_mass", "polarity", "adduct", "instrument_class",
             "precursor_mz", "ce_ev", "adduct_err_ppm", "adduct_alt", "flag_adduct_bad", "flag_isf", "flag_dup_conflict", "peak_hash", "shipped_key14"]

def _clean(mz, it, min_rel=0.005, max_peaks=128):
    mz = np.asarray(mz, dtype=np.float64); it = np.asarray(it, dtype=np.float32)
    if len(it) == 0: return mz, it
    m = it >= min_rel * it.max()
    mz, it = mz[m], it[m]
    if len(it) > max_peaks:
        top = np.argsort(-it)[:max_peaks]; top.sort(); mz, it = mz[top], it[top]
    return mz, it

def build_packed(src_glob=None, out=PACKED):
    os.makedirs(out, exist_ok=True)
    files = sorted(glob.glob(src_glob or os.path.join(paths.SPECTRA, "*.parquet")))
    files = [f for f in files if not f.endswith("keymap.parquet")]
    metas, mzs, its, lens = [], [], [], []
    for f in files:
        t = pq.read_table(f)
        meta = t.select([c for c in META_COLS if c in t.column_names]).to_pandas()
        ce = t.column("ce_ev").to_pylist()
        meta["ce_ev"] = [float(np.mean(c)) if c else np.nan for c in ce]
        for a, b in zip(t.column("mz").to_pylist(), t.column("inten").to_pylist()):
            m, i = _clean(a, b); mzs.append(m); its.append(i); lens.append(len(m))
        meta["file"] = os.path.basename(f); metas.append(meta); print("packed", f, len(meta), flush=True)
    import pandas as pd
    meta = pd.concat(metas, ignore_index=True)
    off = np.zeros(len(lens) + 1, dtype=np.int64); off[1:] = np.cumsum(lens)
    np.save(out + "/mz.npy", np.concatenate(mzs)); np.save(out + "/inten.npy", np.concatenate(its)); np.save(out + "/off.npy", off)
    meta.to_parquet(out + "/meta.parquet")
    return meta

class Packed:
    def __init__(self, path=PACKED):
        import pandas as pd
        self.meta = pd.read_parquet(path + "/meta.parquet")
        self.mz = np.load(path + "/mz.npy", mmap_mode="r"); self.inten = np.load(path + "/inten.npy", mmap_mode="r")
        self.off = np.load(path + "/off.npy")
    def peaks(self, i):
        a, b = self.off[i], self.off[i + 1]; return np.asarray(self.mz[a:b]), np.asarray(self.inten[a:b])
    def __len__(self): return len(self.meta)
