import numpy as np


def test_pool_mask_definition(fx):
    from casmi_harness.harness import Harness
    h = Harness(fx["ds"])
    view = h.view("C2", 0)
    u = h.ds.U.df
    got = h._pool_universe_mask(view)
    want = view.universe_has_spectra().copy()
    for col in ("in_coconut_2026", "in_coconut_2022", "in_coconut_2021", "in_lotus_2022", "in_npatlas"):
        if col in h.ds.U.tbl.column_names:
            want |= u[col].to_numpy(dtype=bool)
    assert got.dtype == np.bool_
    assert np.array_equal(got, want)


def test_view_spectra_mask_hides_heldout_truths(fx):
    from casmi_harness.harness import Harness
    h = Harness(fx["ds"]); view = h.view("C2", 0)
    qidx = h.ds.U.index_of(h.ds.S.key.to_numpy()[view.query_structs])
    train = view.train_structures()
    tidx = h.ds.U.index_of(h.ds.S.key.to_numpy()[train])
    got = view.universe_has_spectra()
    assert h.ds.U.df["has_spectra"].to_numpy(dtype=bool)[qidx].all()
    assert not got[qidx].any()
    assert got[tidx[tidx >= 0]].all()


def test_multifragment_candidate_rule_is_view_relative(fx, monkeypatch):
    from casmi_harness.harness import Harness
    h = Harness(fx["ds"]); view = h.view("C2", 0); u = h.ds.U
    qst = int(view.query_structs[0]); qidx = int(u.index_of([h.ds.S.key.iloc[qst]])[0])
    single = u.single_fragment.copy(); single[qidx] = False
    monkeypatch.setattr(u, "single_fragment", single)
    idx = u.candidates([u.mass[qidx]], 10.0, view.universe_exclude,
                       has_spectra=view.universe_has_spectra())
    assert qidx not in idx


def test_prior_features_exclude_global_has_spectra():
    from experiments.exp016.arm_c.prior import SOURCE_COLS
    assert "has_spectra" not in SOURCE_COLS
