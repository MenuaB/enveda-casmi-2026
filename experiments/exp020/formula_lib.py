"""EXP020 Part A/B library: universe windows, formula hypotheses, subformula explanation of MS/MS peaks. No labels in here.

Everything uses the compact universe index written by scripts/a0_build_index.py (rows are those of universe.parquet, mass-sorted).
"""
from __future__ import annotations

import json
import re
import sys
from functools import lru_cache
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import common as C  # noqa: E402

CHEM_DIR = C.D14 / "casmi26-v4b-models/code"
sys.path.insert(0, str(CHEM_DIR))
from casmi import chem  # noqa: E402

# flags.npy bits (NOTE: FLAG_SPECTRA is the harness `has_spectra` flag and is NOT deployable: every BENCH truth carries it; never use it as a feature or a filter)
FLAG_NEUTRAL, FLAG_SPECTRA, FLAG_COCONUT, FLAG_PUBCHEM, FLAG_NP = 1, 2, 4, 8, 16
# flags2.npy bits (scripts/a0b_pool_flags.py): in the pipeline pool, in train (library), eligible candidate
FLAG2_POOL, FLAG2_TRAIN, FLAG2_ELIG = 1, 2, 4


class Index:
    """Memory-mapped universe columns."""

    def __init__(self, root: Path = C.UIDX, load_keys: bool = False):
        self.mass = np.load(root / "mass.npy", mmap_mode="r")
        self.fid = np.load(root / "formula_id.npy", mmap_mode="r")
        self.flags = np.load(root / "flags.npy", mmap_mode="r")
        self.flags2 = np.load(root / "flags2.npy", mmap_mode="r")
        self.sid = np.load(root / "sid.npy", mmap_mode="r")
        self.pmid = np.load(root / "pmid.npy", mmap_mode="r")
        self.patent = np.load(root / "patent.npy", mmap_mode="r")
        self.ncid = np.load(root / "ncid.npy", mmap_mode="r")
        self.key = np.load(root / "key.npy", mmap_mode="r") if load_keys else None
        self.formulas = json.loads((root / "formulas.json").read_text())
        self._fid_of = None

    def fid_of(self, formula: str):
        if self._fid_of is None:
            self._fid_of = {s: i for i, s in enumerate(self.formulas)}
        return self._fid_of.get(formula)

    def window(self, target: float, ppm: float = 10.0):
        tol = target * ppm * 1e-6
        a = int(np.searchsorted(self.mass, target - tol, "left"))
        b = int(np.searchsorted(self.mass, target + tol, "right"))
        return a, b


# ------------------------------------------------------------------------------------------------------------- adducts
_ATOMS = {"H": chem.MASS["H"]}


def _delta(spec: str) -> dict:
    """'+H' / '-H2O+H' style atom delta of an adduct -> {element: signed count}."""
    out: dict = {}
    for sign, body in re.findall(r"([+-])([A-Za-z0-9]+)", spec):
        s = 1 if sign == "+" else -1
        for el, n in re.findall(r"([A-Z][a-z]?)(\d*)", body):
            out[el] = out.get(el, 0) + s * (int(n) if n else 1)
    return out


ADDUCT_ATOMS = {
    "[M+H]+": _delta("+H"), "[M+NH4]+": _delta("+N+H4"), "[M+Na]+": _delta("+Na"), "[M+K]+": _delta("+K"),
    "[M-H2O+H]+": _delta("-H2O+H"), "[M-2H2O+H]+": _delta("-H4O2+H"), "[M]+": {}, "[M-H]-": _delta("-H"),
    "[M-H2O-H]-": _delta("-H2O-H"), "[M+CH2O2-H]-": _delta("+CH2O2-H"), "[M+Cl]-": _delta("+Cl"),
}
for _k, _v in list(ADDUCT_ATOMS.items()):
    ADDUCT_ATOMS[_k] = {e: n for e, n in _v.items() if n}


def ion_counts(formula_counts: dict, adduct: str):
    """Formula counts of the precursor ion (None when the adduct would remove atoms the formula does not have, or is unknown)."""
    delta = ADDUCT_ATOMS.get(adduct)
    if delta is None:
        return None
    out = dict(formula_counts)
    for el, n in delta.items():
        out[el] = out.get(el, 0) + n
        if out[el] < 0:
            return None
        if out[el] == 0:
            del out[el]
    return out


# --------------------------------------------------------------------------------------- subformula explanation
HEAVY_SPLIT = ("C", "H")


def _group_sums(counts: dict, elems) -> np.ndarray:
    tot = np.zeros(1)
    for el in elems:
        n = counts.get(el, 0)
        if n:
            tot = (tot[:, None] + (np.arange(n + 1) * chem.MASS[el])[None, :]).ravel()
    return tot


class SubformulaIndex:
    """All sub-multiset masses of an ion formula, split in two groups (C,H) x (the rest) for a meet-in-the-middle peak query."""

    def __init__(self, ion: dict):
        self.ch = np.sort(_group_sums(ion, HEAVY_SPLIT))
        rest = [e for e in sorted(ion) if e not in HEAVY_SPLIT]
        self.rest = _group_sums(ion, rest)
        self.total = sum(chem.MASS[e] * n for e, n in ion.items())

    def explained(self, targets: np.ndarray, tol_da: np.ndarray) -> np.ndarray:
        """bool per target neutral-sum mass (ion mass + e for a cation): is there a sub-multiset within tol_da?"""
        ok = np.zeros(len(targets), bool)
        for j, (t, tol) in enumerate(zip(targets, tol_da)):
            need = t - self.rest
            lo = np.searchsorted(self.ch, need - tol, "left")
            hi = np.searchsorted(self.ch, need + tol, "right")
            ok[j] = bool((hi > lo).any())
        return ok


def explained_fraction(formula_counts: dict, spectra: list, ppm: float = 5.0, abs_da: float = 0.001, top_peaks: int = 30, min_rel: float = 0.01):
    """Intensity- and count-weighted fraction of the peaks (per spectrum, then averaged) explained by a sub-formula of the adduct's ion formula.

    spectra: list of dict(mz, it, prec, adduct, positive). Returns (frac_int, frac_cnt, n_spectra_scored, n_adduct_impossible).
    """
    fi, fc, n, bad = [], [], 0, 0
    cache: dict = {}
    for s in spectra:
        ion = ion_counts(formula_counts, s["adduct"])
        if ion is None:
            bad += 1
            continue
        key = tuple(sorted(ion.items()))
        sub = cache.get(key)
        if sub is None:
            sub = cache[key] = SubformulaIndex(ion)
        mz = np.asarray(s["mz"], float)
        it = np.asarray(s["it"], float)
        if len(mz) == 0:
            continue
        keep = it >= min_rel * it.max()
        mz, it = mz[keep], it[keep]
        if len(mz) > top_peaks:
            o = np.argsort(-it)[:top_peaks]
            mz, it = mz[o], it[o]
        # ion mass = sum of atoms -/+ electron; the sub-multiset sum therefore equals mz + e (cation) or mz - e (anion)
        shift = chem.ELECTRON if s["positive"] else -chem.ELECTRON
        tol = np.maximum(mz * ppm * 1e-6, abs_da)
        ok = sub.explained(mz + shift, tol)
        w = it / it.sum()
        fi.append(float((w * ok).sum()))
        fc.append(float(ok.mean()))
        n += 1
    if n == 0:
        return None, None, 0, bad
    return float(np.mean(fi)), float(np.mean(fc)), n, bad


@lru_cache(maxsize=None)
def parse_formula_cached(f: str):
    return chem.parse_formula(f)
