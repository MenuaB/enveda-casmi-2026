"""Baselines B0 (library entropy search), B1 (prior only). B2-B4 live in casmi_harness/b2.py etc."""
from __future__ import annotations
import numpy as np
from .entropy import prep, entropy_sim
from .design import h32

def tiebreak(keys): return np.array([h32(k) for k in keys], dtype=np.float64) * 1e-12

def prior_score(c):
    """B1 fixed prior (D-007): literature/patent/depositor counts, COCONUT membership, early CID."""
    pm, pa, sd = c.feature("pmid"), c.feature("patent"), c.feature("sid")
    coco = (c.feature("in_coconut_2026")).astype(float)
    cid = c.feature("first_cid").astype(float); cid = np.where(np.isnan(cid), 2e8, cid)
    return np.log1p(pm) + np.log1p(pa) + np.log1p(sd) + 1.0 * coco - 0.5 * np.log10(cid)

class B1Prior:
    name = "B1_prior"
    def fit(self, view): pass
    def rank(self, q, c):
        s = prior_score(c) + tiebreak(c.keys)
        return np.argsort(-s, kind="stable")

class B0Library:
    """Entropy-similarity library search. Candidate score = mean over query spectra of max similarity to that structure's
    allowed library spectra of the same polarity. Candidates without library spectra score -1 (tie-broken by key hash)."""
    name = "B0_library_entropy"
    def __init__(self, tol=0.02): self.tol = tol; self.cache = {}
    def fit(self, view):
        self.view = view; self.cache = {}
    def _lib(self, i):
        p = self.cache.get(i)
        if p is None:
            p = prep(*self.view.ds.P.peaks(i)); self.cache[i] = p
        return p
    def rank(self, q, c):
        v = self.view
        score = np.full(len(c), -1.0)
        qp = [prep(m, it) for m, it in zip(q.mz, q.inten)]
        for ci, key in enumerate(c.keys):
            lib = v.library_spectra(key)
            if len(lib) == 0: continue
            pol_l = v.ds.P.meta["polarity"].to_numpy()[lib]
            tot = 0.0
            for j, pj in enumerate(qp):
                best = 0.0
                for li, pl in zip(lib, pol_l):
                    if pl != q.polarity[j]: continue
                    s = entropy_sim(pj, self._lib(li), self.tol)
                    if s > best: best = s
                tot += best
            score[ci] = tot / len(qp)
        return np.argsort(-(score + tiebreak(c.keys)), kind="stable")
