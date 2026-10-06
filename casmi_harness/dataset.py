"""Dataset: spectra metadata + structures + universe, with the study design (folds, twins, query eligibility).

Spectrum eligibility (D-005): usable = official key present, adduct parseable, and either the labelled adduct fits within 10 ppm
or an alternative regular adduct does (then the spectrum is relabelled); isf/dup-conflict spectra stay in the store but are
never query spectra. Query spectra additionally need adduct in TEST_LIKE.
"""
from __future__ import annotations
import os
import numpy as np, pandas as pd
from . import paths, design
from .adducts import TEST_LIKE, parse, normalise, neutral_from_mz
from .packed import Packed
from .spectra_flags import spectrum_flags
from .universe import Universe

class Dataset:
    def __init__(self, packed: Packed | None = None, universe: Universe | None = None, structures_path=None, n_folds=5, fold_scheme="scaffold"):
        self.P = packed or Packed()
        self.U = universe or Universe()
        m = self.P.meta
        st = pd.read_parquet(structures_path or os.path.join(paths.HARNESS, "structures.parquet"))
        self.S = st.reset_index(drop=True)
        self.sidx = pd.Series(np.arange(len(self.S)), index=self.S["key"])
        # per-spectrum arrays
        fl = spectrum_flags(m, self.P.off[1:] - self.P.off[:-1])
        ss = self.sidx.reindex(m["official_key"]).to_numpy()
        self.s_struct = np.where(np.isnan(ss), -1, ss).astype(np.int64)
        self.s_adduct, self.s_rescued, self.s_neutral = fl["adduct"], fl["rescued"], fl["neutral"]
        self.s_usable = fl["usable"] & (self.s_struct >= 0)
        self.s_query_ok = fl["query_ok"] & (self.s_struct >= 0)
        self.s_source = m["source"].to_numpy()
        self.s_lib = pd.Series(self.s_source).str.replace(r"^train/", "", regex=True).to_numpy()   # ingest library
        self.fold_col = "fold_" + fold_scheme
        self.n_folds = n_folds
        # spectra grouped by structure
        order = np.argsort(self.s_struct, kind="stable")
        self._order = order
        bounds = np.searchsorted(self.s_struct[order], np.arange(len(self.S) + 1))
        self._bounds = bounds

    def spectra_of(self, sidx: int) -> np.ndarray:
        return self._order[self._bounds[sidx]:self._bounds[sidx + 1]]

    # ---- query structures --------------------------------------------------------------------------------------
    def query_structures(self, panel=None) -> np.ndarray:
        """Indices of query-eligible structures (NP-like, mass in range, >=1 query-eligible spectrum), optionally in a panel."""
        S = self.S
        ok = S["np_like"].to_numpy() & S["mass"].between(*design.QUERY_MASS).to_numpy() & (S["n_query_spectra"].to_numpy() > 0)
        if panel in ("HOST", "EXT"): ok &= (S["panel"].to_numpy() == panel)
        return np.where(ok)[0]
