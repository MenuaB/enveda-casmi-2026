"""vt_own_prior: label construction, parent-grouped folds, base-rate correction and the feature layout, on hand-made data (no RDKit, no LightGBM, no data files)."""
import sys
from pathlib import Path

import numpy as np

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import vt_own_prior as L  # noqa: E402

B = L.B


def test_labels_from_pool_hits():
    # records (parent, pool structure): structure 7 is given by parents 30 and 12 (12 gives it twice, by two transforms), structure 3 by parent 40 only
    parent = np.array([30, 40, 12], np.int32); pool_row = np.array([7, 3, 7], np.int32)
    tfmask = np.array([1 << 4, 1 << 9, (1 << 2) | (1 << 30)], np.uint64); products = np.array([1, 1, 2], np.uint16)
    g = L.aggregate_hits(parent, pool_row, tfmask, products)
    assert g["pool_row"].tolist() == [3, 7]                                   # one positive per pool structure, in pool-row order
    assert g["first_parent"].tolist() == [40, 12]                             # the lowest parent row is the first parent
    assert g["tfmask"].tolist() == [1 << 9, (1 << 2) | (1 << 4) | (1 << 30)]
    assert g["npar"].tolist() == [1, 3] and g["nparents"].tolist() == [1, 2]  # npar counts products, nparents distinct parents
    e = L.aggregate_hits(parent[:0], pool_row[:0], tfmask[:0], products[:0])
    assert len(e["pool_row"]) == 0 and len(e["npar"]) == 0


def test_no_parent_in_two_folds():
    n_pool = 5000; pf = L.parent_folds(n_pool)
    assert pf.shape == (n_pool,) and set(pf.tolist()) == set(range(L.FOLDS)) and np.array_equal(pf, L.parent_folds(n_pool))      # seeded: the same every time
    assert np.bincount(pf).max() - np.bincount(pf).min() <= 1
    rng = np.random.default_rng(0); par = rng.integers(0, n_pool, 200_000)                                                       # rows -> their first parent
    first = (par.astype(np.uint64) << np.uint64(B.P_SHIFT)) | rng.integers(0, 1 << 18, 200_000).astype(np.uint64)
    fold, held = L.row_folds(dict(first=first), n_pool)
    for p in np.unique(par)[:500]:
        assert len(set(fold[par == p].tolist())) == 1 and len(set(held[par == p].tolist())) == 1   # a parent's rows: one fold, and all or none held back
    assert 0.05 < held.mean() < 0.15


def test_base_rate_correction():
    # true odds o; training keeps a share r of the negatives, so the model sees odds o / r; the correction must give back ln(o)
    for p, r in ((0.005, 0.1), (0.3, 0.1), (0.02, 0.25)):
        o = p / (1 - p); z_sample = np.log(o / r)
        assert abs(float(L.correct_logodds(z_sample, r)) - np.log(o)) < 1e-12
    # the same on counts: 1,000 positives, 99,000 negatives, 10 % of the negatives kept
    keep = L.negative_sample(99_000); assert np.array_equal(keep, L.negative_sample(99_000)) and abs(keep.mean() - L.NEG_RATE) < 0.005
    z = np.log(1000 / keep.sum()); assert abs(float(L.correct_logodds(z)) - np.log(1000 / 99_000)) < 0.03
    assert abs(L.log_loss(np.array([0, 1]), np.array([0.0, 0.0])) - np.log(2)) < 1e-12


def test_feature_layout():
    names = L.feature_names([f"t{i}" for i in range(45)]); n = 6; rng = np.random.default_rng(1)
    par = np.array([3, 3, 9, 1, 0, 9]); t1 = np.array([0, 44, 7, 7, 2, 2]); j1 = np.array([0, 63, 5, 1, 0, 2])
    D = dict(first=(par.astype(np.uint64) << np.uint64(B.P_SHIFT)) | (t1.astype(np.uint64) << np.uint64(B.T_SHIFT)) | j1.astype(np.uint64),
             tfmask=np.array([1, 1 << 44, (1 << 7) | 1, 1 << 7, 4, 4], np.uint64), mass=np.arange(100.0, 106.0), npar=np.arange(1, 7, dtype=np.uint16),
             nparents=np.ones(n, np.uint16), slen=np.full(n, 20, np.uint32), pc=np.array([0, 1, 0, 0, 1, 0], np.uint8),
             u1=rng.integers(0, 50, (n, len(L.DESC_U1))).astype(np.uint8), nH=np.full(n, 12, np.uint16), q=np.zeros(n, np.int8), f=np.ones((n, 2), np.float16),
             n_sib=np.full(n, 3, np.uint16), n_par=np.full(n, 9, np.uint16))
    P = dict(mass=np.arange(90.0, 100.0), n_heavy=np.arange(10, dtype=np.float32), src=np.ones(10, np.float32), np_likeness=np.full(10, np.nan, np.float32))
    X = L.features(D, P, np.arange(n))
    assert X.shape == (n, len(names)) and X.dtype == np.float32 and len(set(names)) == len(names)
    col = {c: X[:, names.index(c)] for c in names}
    assert col["first_transform"].tolist() == t1.tolist() and col["first_match"].tolist() == j1.tolist() and col["tf_t44"].tolist() == [0, 1, 0, 0, 0, 0]
    assert col["n_transforms"].tolist() == [1, 1, 2, 1, 1, 1] and col["pubchem"].tolist() == [0, 1, 0, 0, 1, 0]
    assert np.allclose(col["parent_mass"], 90.0 + par) and np.allclose(col["mass_step"], np.arange(100.0, 106.0) - (90.0 + par))
    assert np.isnan(col["parent_np_likeness"]).all()
    assert not any(c.startswith("pool_") or "label" in c for c in names)             # nothing of the product's own pool record is a feature
    assert L.group_counts(np.array([5, 7, 5, 5, 9])).tolist() == [3, 1, 3, 3, 1]


def test_version_2_layout_has_fingerprint_and_no_pubchem():
    tf = [f"t{i}" for i in range(45)]; n1, n2 = L.feature_names(tf, 1), L.feature_names(tf, 2); n = 4; rng = np.random.default_rng(2)
    assert n1[-1] == "pubchem" and "pubchem" not in n2 and n2[:len(n1) - 1] == n1[:-1] and n2[len(n1) - 1:] == [f"fp_{i}" for i in range(L.FP_BITS)]
    bits = rng.integers(0, 2, (n, L.FP_BITS)).astype(np.uint8)
    D = dict(first=np.zeros(n, np.uint64), tfmask=np.ones(n, np.uint64), mass=np.arange(100.0, 104.0), npar=np.ones(n, np.uint16), nparents=np.ones(n, np.uint16),
             slen=np.full(n, 20, np.uint32), u1=rng.integers(0, 50, (n, len(L.DESC_U1))).astype(np.uint8), nH=np.full(n, 12, np.uint16), q=np.zeros(n, np.int8),
             f=np.ones((n, 2), np.float16), n_sib=np.full(n, 3, np.uint16), n_par=np.full(n, 9, np.uint16), fp=np.packbits(bits, axis=1))
    P = dict(mass=np.arange(90.0, 100.0), n_heavy=np.arange(10, dtype=np.float32), src=np.ones(10, np.float32), np_likeness=np.zeros(10, np.float32))
    X = L.features(D, P, np.array([2, 0, 3]), ver=2)                                     # the version-2 table has no 'pc' field at all
    assert X.shape == (3, len(n2)) and X.dtype == np.float32 and np.array_equal(X[:, len(n1) - 1:], bits[[2, 0, 3]].astype(np.float32))
    assert np.array_equal(X[:, :len(n1) - 1], L.features(dict(D, pc=np.zeros(n, np.uint8)), P, np.array([2, 0, 3]), ver=1)[:, :-1])


def test_version_3_is_version_2_with_a_higher_round_cap():
    tf = [f"t{i}" for i in range(45)]; before = (L.VER, L.OUT, L.WORK, L.MAX_ROUNDS)
    try:
        L.use_version(3)
        assert L.MAX_ROUNDS == 6000 and L.OUT.name == "lp3" and L.WORK.name == "lp3_work" and L.lp_file() == "vt_lp_own3.npy"
        assert L.feature_names(tf) == L.feature_names(tf, 2)                             # the same 599 columns: no PubChem flag, the fingerprint
        L.use_version(2); assert L.MAX_ROUNDS == 1500 and L.lp_file() == "vt_lp_own2.npy"
    finally:
        L.VER, L.OUT, L.WORK, L.MAX_ROUNDS = before
