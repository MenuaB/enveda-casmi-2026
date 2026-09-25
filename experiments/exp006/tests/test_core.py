import numpy as np

from casmi_exp006.core import bootstrap, rank
from casmi_exp006.run import _candidate_indices


def test_rank_is_identity_stable_and_zero_credit() -> None:
    value, position = rank(np.asarray(["B", "A"]), np.asarray([1.0, 1.0]), "A")
    assert (value, position) == (1.0, 1)
    assert rank(np.asarray(["B"]), np.asarray([1.0]), "A") == (0.0, None)


def test_bootstrap_is_deterministic() -> None:
    delta = np.asarray([0.0, 0.5, -0.25])
    assert bootstrap(delta, seed=20260925, resamples=100) == bootstrap(delta, seed=20260925, resamples=100)


def test_legacy_fallback_never_reintroduces_ineligible_candidates() -> None:
    pool = {"mass": np.asarray([100.0, 100.002]), "sources": np.asarray([("held",), ("other",)], object)}
    indices, window = _candidate_indices(pool, 100.0, "held", "legacy")
    assert window == "tight"
    assert len(indices) == 0


def test_shared_fallback_filters_before_deciding() -> None:
    pool = {"mass": np.asarray([100.0, 100.002]), "sources": np.asarray([("held",), ("other",)], object)}
    indices, window = _candidate_indices(pool, 100.0, "held", "shared")
    assert window == "fallback"
    assert indices.tolist() == [1]
