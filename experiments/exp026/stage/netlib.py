"""EXP026 Part C: the spectral network over the hidden spectra (SIB). Pure numpy + numba, CPU only. Details fixed in experiments/exp026/DECISIONS.md items 12-14.

    prep_spectra(df, neutral_mass_fn)   -> Spec (arrays) for every spectrum of a test table (labels never read)
    mod_cos_all(spec)                    -> (cos float32 [n, n], nmatch uint8 [n, n]), only same-polarity pairs, i < j filled (symmetric)
    table_masses(path)                   -> sorted array of |delta| masses (both signs are tested by abs(dnm))
    build_edges(spec, cos, nmatch, tau, table) -> list of molecule edges (a, b, cos, nmatch, via) with the best spectrum pair per molecule pair

A molecule edge needs (cos >= tau and nmatch >= 5) OR (|d neutral mass| in the table within 5 ppm and cos >= tau / 2). Identical-molecule pairs are never edges.
"""
from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path

import numpy as np
import numba as nb

PREC_WINDOW = 1.5
MIN_REL = 0.01
MAX_PEAKS = 100
TOL_DA = 0.01
TOL_PPM = 10.0
MIN_MATCH = 5
TABLE_PPM = 5.0
MONO = {"H": 1.00782503207, "C": 12.0, "N": 14.0030740048, "O": 15.99491461956, "F": 18.99840322, "P": 30.97376163, "S": 31.972071, "Cl": 34.96885268, "Br": 78.9183371, "I": 126.904473}


@dataclass
class Spec:
    mids: list
    prec: np.ndarray
    nm: np.ndarray
    pos: np.ndarray
    mz: np.ndarray        # [n, MAX_PEAKS] padded with 0
    w: np.ndarray         # [n, MAX_PEAKS] sqrt-intensity, L2-normalised
    npk: np.ndarray       # [n]
    mol_idx: np.ndarray   # [n] index of the molecule (order of `mols`)
    mols: list


def prep_spectra(df, neutral_mass_fn) -> Spec:
    n = len(df)
    prec = df.precursor_mz.values.astype(float)
    nm = np.asarray(neutral_mass_fn(prec, df.adduct.values), float)
    pos = (df.ionization_mode.values == "positive")
    mz = np.zeros((n, MAX_PEAKS)); w = np.zeros((n, MAX_PEAKS)); npk = np.zeros(n, np.int32)
    for i, (m, it, p) in enumerate(zip(df.ms2_mzs.values, df.ms2_normalized_intensities.values, prec)):
        m = np.asarray(m, float); it = np.asarray(it, float)
        if len(m) == 0 or it.max() <= 0:
            continue
        keep = (it >= MIN_REL * it.max()) & (np.abs(m - p) > PREC_WINDOW)
        m, it = m[keep], it[keep]
        if len(m) > MAX_PEAKS:
            o = np.argsort(-it)[:MAX_PEAKS]
            m, it = m[o], it[o]
        o = np.argsort(m)
        m, v = m[o], np.sqrt(it[o])
        nrm = np.sqrt((v ** 2).sum())
        if nrm <= 0:
            continue
        k = len(m)
        mz[i, :k], w[i, :k], npk[i] = m, v / nrm, k
    mids = [str(x) for x in df.molecule_id.values]
    mols = sorted(set(mids))
    ix = {m: j for j, m in enumerate(mols)}
    return Spec(mids, prec, nm, pos, mz, w, npk, np.array([ix[m] for m in mids]), mols)


@nb.njit(cache=True)
def _one(pa, mza, wa, na, pb, mzb, wb, nbk):
    shift = pa - pb
    cap = na * 4 + 4
    prod = np.empty(cap); ia = np.empty(cap, np.int32); jb = np.empty(cap, np.int32)
    c = 0
    for i in range(na):
        ta = max(TOL_DA, mza[i] * TOL_PPM * 1e-6)
        for j in range(nbk):
            d = mza[i] - mzb[j]
            if abs(d) <= ta or abs(d - shift) <= ta:
                if c < cap:
                    prod[c] = wa[i] * wb[j]; ia[c] = i; jb[c] = j; c += 1
    if c == 0:
        return 0.0, 0
    o = np.argsort(-prod[:c])
    ua = np.zeros(na, np.bool_); ub = np.zeros(nbk, np.bool_)
    s = 0.0; n = 0
    for k in o:
        i = ia[k]; j = jb[k]
        if not ua[i] and not ub[j]:
            ua[i] = True; ub[j] = True
            s += prod[k]; n += 1
    return s, n


@nb.njit(parallel=True, cache=True)
def _all(prec, pos, mz, w, npk):
    n = len(prec)
    cos = np.zeros((n, n), np.float32); nm_ = np.zeros((n, n), np.uint8)
    for i in nb.prange(n):
        if npk[i] == 0:
            continue
        for j in range(i + 1, n):
            if npk[j] == 0 or pos[i] != pos[j]:
                continue
            s, k = _one(prec[i], mz[i, :npk[i]], w[i, :npk[i]], npk[i], prec[j], mz[j, :npk[j]], w[j, :npk[j]], npk[j])
            cos[i, j] = s; cos[j, i] = s
            kk = min(k, 255)
            nm_[i, j] = kk; nm_[j, i] = kk
    return cos, nm_


def mod_cos_all(spec: Spec):
    return _all(spec.prec, spec.pos, spec.mz, spec.w, spec.npk)


def table_masses(path) -> np.ndarray:
    t = json.loads(Path(path).read_text())
    out = []
    for grp in ("genlib_v10", "genlib_v11", "extras"):
        for d in t[grp].values():
            out.append(abs(sum(MONO[e] * n for e, n in d.items())))
    return np.unique(np.round(np.array(out), 6))


def in_table(dnm: np.ndarray, table: np.ndarray, ppm: float = TABLE_PPM, mass_ref: np.ndarray | float = 400.0) -> np.ndarray:
    d = np.abs(dnm)
    tol = np.maximum(np.asarray(mass_ref, float) * ppm * 1e-6, 1e-4)
    idx = np.clip(np.searchsorted(table, d), 1, len(table) - 1)
    near = np.minimum(np.abs(d - table[idx - 1]), np.abs(d - table[idx]))
    return near <= tol


def build_edges(spec: Spec, cos: np.ndarray, nmatch: np.ndarray, tau: float, table: np.ndarray) -> list:
    n = len(spec.mids)
    iu, ju = np.triu_indices(n, 1)
    m_i, m_j = spec.mol_idx[iu], spec.mol_idx[ju]
    c, k = cos[iu, ju], nmatch[iu, ju]
    sel = (m_i != m_j) & (c > 0)
    iu, ju, m_i, m_j, c, k = iu[sel], ju[sel], m_i[sel], m_j[sel], c[sel], k[sel]
    dnm = spec.nm[iu] - spec.nm[ju]
    tab = in_table(dnm, table, mass_ref=np.maximum(spec.nm[iu], spec.nm[ju]))
    direct = (c >= tau) & (k >= MIN_MATCH)
    via_t = tab & (c >= tau / 2.0)
    ok = direct | via_t
    best: dict = {}
    for a, b, cc, kk, d, t in zip(m_i[ok], m_j[ok], c[ok], k[ok], direct[ok], via_t[ok]):
        key = (int(min(a, b)), int(max(a, b)))
        cur = best.get(key)
        if cur is None or cc > cur[0]:
            best[key] = (float(cc), int(kk), "cos" if d else "table")
    return [(spec.mols[a], spec.mols[b], v[0], v[1], v[2]) for (a, b), v in sorted(best.items())]
