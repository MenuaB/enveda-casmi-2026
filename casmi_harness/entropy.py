"""Spectral entropy similarity (Li et al. 2021), numba two-pointer matching at 0.02 Da."""
from __future__ import annotations
import numpy as np
from numba import njit

def prep(mz, inten):
    """Weight low-entropy spectra (w = 0.25 + 0.25*S for S<3) and normalise to sum 1."""
    mz = np.asarray(mz, dtype=np.float64); it = np.asarray(inten, dtype=np.float64)
    if len(it) == 0: return mz, it
    it = it / it.sum()
    S = -(it * np.log(it)).sum()
    if S < 3:
        it = it ** (0.25 + 0.25 * S); it = it / it.sum()
    return mz, it

@njit(cache=True)
def _sim(am, ai, bm, bi, tol):
    i = j = 0; sab = 0.0; sa = 0.0; sb = 0.0
    for k in range(len(ai)): sa += -ai[k] * np.log(ai[k]) if ai[k] > 0 else 0.0
    for k in range(len(bi)): sb += -bi[k] * np.log(bi[k]) if bi[k] > 0 else 0.0
    while i < len(am) and j < len(bm):
        d = am[i] - bm[j]
        if abs(d) <= tol:
            v = (ai[i] + bi[j]) / 2.0
            sab += -v * np.log(v) if v > 0 else 0.0; i += 1; j += 1
        elif d < 0:
            v = ai[i] / 2.0; sab += -v * np.log(v) if v > 0 else 0.0; i += 1
        else:
            v = bi[j] / 2.0; sab += -v * np.log(v) if v > 0 else 0.0; j += 1
    while i < len(am):
        v = ai[i] / 2.0; sab += -v * np.log(v) if v > 0 else 0.0; i += 1
    while j < len(bm):
        v = bi[j] / 2.0; sab += -v * np.log(v) if v > 0 else 0.0; j += 1
    return 1.0 - (2 * sab - sa - sb) / np.log(4.0)

def entropy_sim(a, b, tol=0.02):
    """a, b: output of prep()."""
    if len(a[0]) == 0 or len(b[0]) == 0: return 0.0
    return float(_sim(a[0], a[1], b[0], b[1], tol))
