"""EXP028: MIST peak preprocessing and subformula assignment (no SIRIUS), exactly the released MIST path.

`process_peaks` = `mist.utils.spectra_utils.process_spec_file` on one merged spectrum (peaks above parent m/z + 1 dropped, 4-decimal
merge by max, max-normalise, sqrt, top 60 with sqrt-intensity > 0.001); `assign` = `assign_subforms(form, spec, ion, 20 ppm)`.
The output is stored as dense element vectors (mist.utils.VALID_ELEMENTS order) so no JSON file per spectrum is needed.
Runs in the FRIGID venv (needs `mist` from FRIGID/src); the same function is the stage's featuriser.
"""
from __future__ import annotations

import numpy as np

import functools

from mist import utils as mu
from mist.utils import spectra_utils as _su
from mist.utils.spectra_utils import assign_subforms, max_inten_spec

# Spectra of one molecule share the formula: cache the subset enumeration (identical outputs, shards are sorted by formula).
_su.get_all_subsets = functools.lru_cache(maxsize=2)(_su.get_all_subsets)

MASS_DIFF_PPM = 20.0
INTEN_THRESH = 0.001
MAX_PEAKS = 60
MAX_SUBSETS = 2_000_000       # skip a spectrum whose formula has more subsets than this (cost guard; counted by the caller)
ELEMENT_DIM = mu.ELEMENT_DIM  # 18


def n_subsets(form: str) -> int:
    vec = mu.formula_to_dense(form)
    return int(np.prod(vec.astype(np.int64) + 1))


def process_peaks(mz, inten, parentmass: float, max_peaks: int = MAX_PEAKS, inten_thresh: float = INTEN_THRESH):
    mz = np.asarray(mz, dtype=np.float64)
    inten = np.asarray(inten, dtype=np.float64)
    if mz.size == 0:
        return None
    merged: dict = {}       # MIST keeps the FIRST peak's own m/z for a 4-decimal key and the maximum intensity (rounding the stored m/z flips ties between isobaric formulas)
    for m, i in zip(mz, inten):
        k = np.round(m, 4)
        if k not in merged:
            merged[k] = [m, i]
        elif i > merged[k][1]:
            merged[k][1] = i
    spec = np.array(list(merged.values()), dtype=np.float64)
    spec = spec[spec[:, 0] <= (parentmass + 1)]
    if spec.shape[0] == 0 or spec[:, 1].max() <= 0:
        return None
    spec[:, 1] = spec[:, 1] / spec[:, 1].max()
    spec[:, 1] = np.sqrt(spec[:, 1])
    spec = max_inten_spec(spec, max_num_inten=max_peaks, inten_thresh=inten_thresh)
    return spec if spec.shape[0] else None


def ion_name(adduct: str):
    """Harmonised adduct -> MIST ion type, or None (negative mode and unsupported adducts have no slot)."""
    try:
        return mu.standardize_adduct(adduct)
    except ValueError:
        return None


def assign(form: str, mz, inten, parentmass: float, adduct: str):
    """-> dict(form_vec uint8 [P,18], inten float32 [P], ion str) or None (no peak assigned / unsupported ion / formula too large)."""
    ion = ion_name(adduct)
    if ion is None or not mu.has_valid_els(form):
        return None
    if n_subsets(form) > MAX_SUBSETS:
        return None
    spec = process_peaks(mz, inten, parentmass)
    if spec is None:
        return None
    out = assign_subforms(form, spec, ion, mass_diff_thresh=MASS_DIFF_PPM)
    tbl = out["output_tbl"]
    if tbl is None:
        return None
    vecs = np.stack([mu.formula_to_dense(f) for f in tbl["formula"]]).astype(np.uint8)
    return {"form_vec": vecs, "inten": np.asarray(tbl["ms2_inten"], dtype=np.float32), "ion": ion}
