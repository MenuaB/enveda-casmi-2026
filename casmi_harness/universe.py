"""Structure universe: loaded columns + sorted mass array for 10 ppm window queries."""
from __future__ import annotations
import os
import numpy as np, pyarrow.parquet as pq, pandas as pd
from . import paths

COLS = ["key", "smiles", "formula", "mass", "n_frag", "charge", "first_cid", "n_cids", "pmid", "patent", "sid", "in_pubchem",
        "in_coconut_2026", "in_coconut_2022", "in_coconut_2021", "in_lotus_2022", "in_npatlas", "npatlas_year", "in_pubchemlite", "has_spectra", "n_spectra"]

class Universe:
    """df is sorted by mass. cand_ok marks rows allowed as candidates (single fragment unless it has spectra)."""
    def __init__(self, path=None, columns=None):
        path = path or os.path.join(paths.UNIVERSE, "universe.parquet")
        self.df = pq.read_table(path, columns=columns or COLS).to_pandas()
        assert self.df["mass"].is_monotonic_increasing
        self.mass = self.df["mass"].to_numpy()
        self.keys = self.df["key"].to_numpy()
        self.key_idx = pd.Series(np.arange(len(self.df)), index=self.df["key"])
        self.cand_ok = ((self.df["n_frag"] <= 1) | self.df["has_spectra"]).to_numpy()

    def __len__(self): return len(self.df)

    def window_idx(self, masses, ppm=10.0):
        """Row indices (sorted, unique) within +/-ppm of any of `masses` (neutral)."""
        out = []
        for m in masses:
            d = m * ppm * 1e-6
            lo, hi = np.searchsorted(self.mass, [m - d, m + d])
            out.append(np.arange(lo, hi))
        return np.unique(np.concatenate(out)) if out else np.array([], dtype=int)

    def candidates(self, masses, ppm=10.0, exclude_mask=None):
        """Candidate row indices. exclude_mask: boolean array over universe rows to drop (regime removals)."""
        idx = self.window_idx(masses, ppm)
        idx = idx[self.cand_ok[idx]]
        if exclude_mask is not None:
            idx = idx[~exclude_mask[idx]]
        return idx

    def rows(self, idx): return self.df.iloc[idx]
