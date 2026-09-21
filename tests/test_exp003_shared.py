import numpy as np
import pytest

from casmi_exp001.adducts import REQUIRED_ADDUCTS
from casmi_exp003.shared import (
    FEATURE_NAMES, FailureAccounting, SharedSemanticsError, cache_key,
    candidate_indices, deterministic_uniform_negatives, paired_bootstrap,
    stable_ranked_identities, usable_views,
)


def _view(**overrides):
    row = {"view_rank": 0, "row_index": 2, "precursor_mz": 101.007276466621,
           "adduct": "[M+H]+", "ionization_mode": "positive",
           "instrument_type": "Orbitrap",
           "ms2_mzs": [20.0, 40.0], "ms2_normalized_intensities": [1.0, 0.4],
           "content_hash": "x"}
    row.update(overrides)
    return row


def test_feature_contract_is_exactly_25_columns():
    assert len(FEATURE_NAMES) == 25
    assert len(set(FEATURE_NAMES)) == 25


def test_all_official_adducts_round_trip():
    for spec in REQUIRED_ADDUCTS:
        assert spec.neutral_mass(spec.precursor_mz(500.123456)) == pytest.approx(500.123456, abs=1e-9)


def test_view_alignment_filters_invalid_and_heterogeneous_rows_together():
    rows = [_view(), _view(view_rank=1, row_index=3, adduct="bad"),
            _view(view_rank=2, row_index=4, precursor_mz=98.992723533379, adduct="[M-H]-", ionization_mode="negative"),
            _view(view_rank=3, row_index=5, ms2_mzs=[], ms2_normalized_intensities=[])]
    retained, audit = usable_views(rows)
    assert [row["row_index"] for row in retained] == [2]
    assert audit["excluded"] == {"unsupported_adduct_or_precursor": 1, "empty_or_misaligned_spectrum": 1, "heterogeneous_physical_state": 1}
    assert retained[0]["content_hash"] == "x"


def test_view_alignment_does_not_attach_mixed_instrument_peaks_to_anchor_metadata():
    retained, audit = usable_views([_view(), _view(view_rank=1, row_index=9, instrument_type="timsTOF")])
    assert [row["row_index"] for row in retained] == [2]
    assert audit["anchor_instrument"] == "Orbitrap"


def test_source_filter_is_applied_before_fallback_decision():
    masses = np.array([100.0005, 100.0020])
    sources = np.empty(2, dtype=object); sources[0] = ["query"]; sources[1] = None
    indices, mode = candidate_indices(sorted_masses=masses, sources=sources, target_mass=100.0,
                                      query_source="query", tight_ppm=10, fallback_ppm=30)
    assert mode == "fallback"
    assert indices.tolist() == [1]


def test_ranking_deduplicates_and_breaks_ties_by_identity():
    assert stable_ranked_identities(["B", "A", "C"], [1, 1, 0]) == ["A", "B", "C"]
    with pytest.raises(SharedSemanticsError):
        stable_ranked_identities(["A", "A"], [1, 0])


def test_uniform_sampling_uses_full_list_and_is_repeatable():
    ids = np.asarray(["ANSWER"] + [f"N{i:02d}" for i in range(50)], dtype=object)
    a = deterministic_uniform_negatives("ANSWER", "R2", ids)
    b = deterministic_uniform_negatives("ANSWER", "R2", ids)
    assert len(a) == 32 and np.array_equal(a, b) and 0 not in a


def test_cache_key_changes_for_reference_exposure_controls():
    base = dict(asset_hashes={"release": "a"}, shared_code_sha256="b", regime="R2", fold="0",
                excluded_identities=["A"], query_source="s", content_hashes=["c"])
    assert cache_key(**base) != cache_key(**{**base, "excluded_identities": ["A", "B"]})
    assert cache_key(**base) != cache_key(**{**base, "regime": "R1"})


def test_zero_credit_and_paired_aggregation_include_declared_failures():
    result = paired_bootstrap([0, 0, 0], [1, 0, 0], resamples=50)
    assert result["delta_mrr_at_25"] == pytest.approx(1 / 3)
    accounting = FailureAccounting(10, 9, 8, 7, 6, 5)
    accounting.validate()
    with pytest.raises(SharedSemanticsError):
        FailureAccounting(10, 11, 8, 7, 6, 5).validate()
