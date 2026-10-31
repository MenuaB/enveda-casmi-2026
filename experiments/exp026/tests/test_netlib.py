"""EXP026 netlib tests: self-similarity, shifted-peak (modified cosine) behaviour, polarity, table lookup, agreement with a naive reference on real BENCH pairs."""
import sys
from pathlib import Path

import numpy as np
import pandas as pd

REPO = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(REPO / "experiments/exp026/stage"))
import netlib as N  # noqa: E402


def make(rows):
    return pd.DataFrame(rows, columns=["molecule_id", "precursor_mz", "adduct", "ionization_mode", "ms2_mzs", "ms2_normalized_intensities"])


def naive(pa, ma, wa, pb, mb, wb):
    shift = pa - pb
    cand = []
    for i, x in enumerate(ma):
        tol = max(N.TOL_DA, x * N.TOL_PPM * 1e-6)
        for j, y in enumerate(mb):
            d = x - y
            if abs(d) <= tol or abs(d - shift) <= tol:
                cand.append((wa[i] * wb[j], i, j))
    cand.sort(key=lambda t: -t[0])
    ua, ub, s, n = set(), set(), 0.0, 0
    for p, i, j in cand:
        if i not in ua and j not in ub:
            ua.add(i); ub.add(j); s += p; n += 1
    return s, n


def test_synthetic():
    mz = np.array([100.0, 150.0, 200.0, 250.0, 300.0])
    it = np.array([1.0, 0.8, 0.6, 0.5, 0.4])
    sh = 14.01565
    a = ("a", 500.0, "[M+H]+", "positive", mz, it)
    b = ("b", 500.0 + sh, "[M+H]+", "positive", np.array([100.0, 150.0 + sh, 200.0 + sh, 250.0 + sh, 300.0 + sh]), it)
    c = ("c", 500.0, "[M-H]-", "negative", mz, it)
    sp = N.prep_spectra(make([a, b, c]), lambda p, ad: p - 1.007276)
    cos, nm = N.mod_cos_all(sp)
    assert abs(cos[0, 1] - 1.0) < 1e-5 and nm[0, 1] == 5, (cos[0, 1], nm[0, 1])      # all five peaks match, one directly and four shifted
    assert cos[0, 2] == 0 and nm[0, 2] == 0                                          # different polarity: never compared
    sp2 = N.prep_spectra(make([a, a]), lambda p, ad: p - 1.007276)
    c2, n2 = N.mod_cos_all(sp2)
    assert abs(c2[0, 1] - 1.0) < 1e-5 and n2[0, 1] == 5


def test_table():
    t = N.table_masses(REPO / "experiments/exp026/stage/transformations.json")
    assert N.in_table(np.array([14.01565]), t, mass_ref=400.0)[0] and N.in_table(np.array([-15.99491]), t, mass_ref=400.0)[0]
    assert not N.in_table(np.array([13.5]), t, mass_ref=400.0)[0]


def test_reference_on_bench():
    sys.path.insert(0, "/mnt/weka/mbedrosian/data/enveda-casmi-2026/CASMI_Experiment_012/assets/casmi26-v3-models/code")
    from casmi import chem
    te = pd.read_parquet("/mnt/weka/mbedrosian/data/enveda-casmi-2026/CASMI_Experiment_019/bench_v1/test.parquet").iloc[:300].reset_index(drop=True)
    sp = N.prep_spectra(te, chem.neutral_mass)
    cos, nm = N.mod_cos_all(sp)
    rng = np.random.default_rng(1)
    bad = 0
    for _ in range(60):
        i, j = sorted(rng.integers(0, len(te), 2))
        if i == j or sp.pos[i] != sp.pos[j] or sp.npk[i] == 0 or sp.npk[j] == 0:
            continue
        s, n = naive(sp.prec[i], sp.mz[i, :sp.npk[i]], sp.w[i, :sp.npk[i]], sp.prec[j], sp.mz[j, :sp.npk[j]], sp.w[j, :sp.npk[j]])
        if abs(s - cos[i, j]) > 1e-4 or n != nm[i, j]:
            bad += 1
    assert bad == 0, bad


if __name__ == "__main__":
    for f in (test_synthetic, test_table, test_reference_on_bench):
        f(); print("ok", f.__name__)
