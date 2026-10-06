"""Spectra-count matching: resample each query molecule's spectra to test-like counts."""
from __future__ import annotations
import numpy as np

def count_distribution(mean: float, lo=1, hi=16):
    """Discrete distribution on lo..hi (truncated, shifted geometric-like) with the requested mean. Deterministic bisection."""
    ks = np.arange(lo, hi + 1)
    def m(q):
        p = q ** (ks - lo); p /= p.sum(); return (ks * p).sum(), p
    a, b = 1e-6, 0.9999
    for _ in range(80):
        c = (a + b) / 2
        if m(c)[0] < mean: a = c
        else: b = c
    return ks, m((a + b) / 2)[1]

def draw_counts(n_queries: int, mean: float, seed: int, available=None):
    """Counts per query, capped at available (capping lowers the realised mean; reported by the caller)."""
    rng = np.random.default_rng(seed)
    ks, p = count_distribution(mean)
    n = rng.choice(ks, size=n_queries, p=p)
    if available is not None: n = np.minimum(n, np.asarray(available))
    return n
