import numpy as np


def test_pool_mask_definition(fx):
    from casmi_harness.harness import Harness
    h = Harness(fx["ds"])
    u = h.ds.U.df
    got = h._pool_universe_mask()
    want = u["has_spectra"].to_numpy(dtype=bool).copy()
    for col in ("in_coconut_2026", "in_coconut_2022", "in_coconut_2021", "in_lotus_2022", "in_npatlas"):
        if col in h.ds.U.tbl.column_names:
            want |= u[col].to_numpy(dtype=bool)
    assert got.dtype == np.bool_
    assert np.array_equal(got, want)
