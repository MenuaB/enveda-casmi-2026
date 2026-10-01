from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from casmi_exp010.scoring import ContractError, c_order, choose_prefix, error_bucket, group_weights, identity_grouped_bootstrap
from casmi_exp010.deployment import FEATURES, c_scores
from extract_features import combined_polarity_analogs, reference_mask


def test_disabled_or_unusable_c_is_exact_g():
    g = ["a", "b", "c", "d"]
    assert c_order(g, {"a"}, {"a": .2}) == (g, "fewer_than_two_supported")
    assert c_order(g, {"a", "b"}, {"a": 1, "b": 1}) == (g, "all_scores_tie")
    assert c_order(g, {"a", "b"}, {"a": 1, "b": np.nan}) == (g, "nonfinite_prediction")


def test_candidate_at_baseline_rank_five_can_become_first_without_fusion():
    g = ["a", "b", "c", "d", "e", "tail"]
    order, reason = c_order(g, set(g[:5]), {"a": 0, "b": .1, "c": .2, "d": .3, "e": 1})
    assert reason == "reranked"
    assert order == ["e", "d", "c", "b", "a", "tail"]


def test_scores_fill_supported_slots_in_g_order_not_b_order():
    # Review fixture: candidates traverse B as a,b,c but occupy G as b,a,c.
    order, reason = c_order(["b", "a", "c"], {"a", "b", "c"}, {"a": 0, "b": 1, "c": 2}, b_order=["a", "b", "c"])
    assert reason == "reranked"
    assert order == ["c", "b", "a"]


def test_equal_scores_use_g_position_and_preserve_partial_support_slots():
    order, reason = c_order(["b", "u", "a", "c", "tail"], {"a", "b", "c"}, {"a": 1, "b": 1, "c": 2}, b_order=["a", "c", "b"])
    assert reason == "reranked"
    assert order == ["c", "u", "b", "a", "tail"]


def test_reference_mask_keeps_independent_r1_reference_but_r2_removes_it():
    library = {"source": np.asarray(["query_lab", "independent_lab", "other"]),
               "row_p": np.asarray([10, 10, 11])}
    # The independent copy of a training identity is legitimate in R1.
    r1 = reference_mask(library, "query_lab", "training", "R1", np.asarray([99]))
    # R2's query identity is removed by the per-query exclusion before retrieval.
    r2 = reference_mask(library, "query_lab", "training", "R2", np.asarray([10, 99]))
    assert r1.tolist() == [False, True, True]
    assert r2.tolist() == [False, False, True]


def test_polarity_analogs_are_combined_before_parent_dedup_and_topk():
    class Parent:
        @staticmethod
        def top_analogs(identities, values):
            best = {}
            for identity, value in zip(identities, values, strict=True):
                best[int(identity)] = max(best.get(int(identity), -np.inf), float(value))
            return sorted(best.items(), key=lambda item: -item[1])[:2]

    result = combined_polarity_analogs(Parent(), [(np.array([1, 2]), np.array([.9, .8])), (np.array([2, 3]), np.array([.95, .85]))])
    # Per-polarity top-1 truncation would lose identity 3 or retain stale 2=.8.
    assert result == [(2, .95), (1, .9)]


def test_only_b_prefix_candidates_can_move_g_positions():
    g = ["x", "a", "b", "c", "d", "tail"]
    b = ["a", "b", "c", "d", "e"]
    order, reason = c_order(g, {"a", "b", "c", "d", "e"}, {"a": 0, "b": .1, "c": .2, "d": .3, "e": 1}, b_order=b)
    assert reason == "reranked"
    assert order == ["x", "d", "c", "b", "a", "tail"]


def test_partial_support_and_tail_are_preserved():
    g = ["a", "u", "b", "v", "tail"]
    order, _ = c_order(g, {"a", "b"}, {"a": 0, "b": 1}, k=4)
    assert order == ["b", "u", "a", "v", "tail"]


def test_duplicate_g_identities_fail_closed():
    with pytest.raises(ContractError):
        c_order(["a", "a"], {"a"}, {"a": 1})


def test_group_weights_equalize_sources_identities_and_regimes():
    rows = [
        {"query_source": "s1", "identity": "i1", "regime": "R1"},
        {"query_source": "s1", "identity": "i1", "regime": "R2"},
        {"query_source": "s1", "identity": "i2", "regime": "R1"},
        {"query_source": "s2", "identity": "i3", "regime": "R1"},
    ]
    got = group_weights(rows)
    assert np.isclose(got.mean(), 1)
    assert np.isclose(got[0], got[1])
    assert np.isclose(got[0] * 2, got[2])
    # Total source weight, not each group weight, is equalized.
    assert np.isclose(got[:3].sum(), got[3])


def test_identity_bootstrap_keeps_regimes_together():
    result = identity_grouped_bootstrap([
        {"identity": "a", "g_mrr": 0, "c_mrr": 1}, {"identity": "a", "g_mrr": 1, "c_mrr": 0},
        {"identity": "b", "g_mrr": 0, "c_mrr": 1},
    ], seed=1, resamples=20)
    # Identity a contributes its regime average (zero), rather than two draws.
    assert result["identities"] == 2 and np.isclose(result["delta"], .5)


def test_checkpoint_selection_uses_full_query_mrr_and_fewer_tree_tie():
    rows = [{"query_id": "q", "query_source": "s", "g_order": ["x", "a"], "supported": ["x", "a"], "answer_identity": "a"}]
    prediction = {25: {"q": {"x": 0, "a": 1}}, 50: {"q": {"x": 0, "a": 1}}}
    chosen, scores = choose_prefix(rows, prediction, [25, 50])
    assert chosen == 25 and scores[25] == scores[50] == 1


def test_deployment_scores_only_permute_supported_b_prefix_g_positions():
    class Model:
        def predict(self, matrix, iteration_range):
            assert matrix.shape == (2, len(FEATURES)) and iteration_range == (0, 25)
            return np.array([0.0, 1.0])

    evidence = {name: 0.1 for name in (
        "cosine_e10", "cosine_e20", "cosine_e40", "g_cosine", "cosine_margin_other",
        "state_min", "state_max", "state_std", "mean_within_state_view_std",
        "observed_matched_peak_fraction", "observed_matched_intensity_fraction",
        "predicted_matched_intensity_fraction", "observed_high_mass_matched_intensity_fraction",
        "supported_view_fraction",
    )}
    rec = {"mid": "q", "cand": np.array([0, 1, 2]), "lib": np.ones(3), "frag": np.ones(3),
           "specs": [(np.array([1.]), np.array([1.]))], "adducts": ["[M+H]+"],
           "instruments": ["Orbitrap"], "modes": np.array([1.]), "target": 10.0}
    scores, detail = c_scores([rec], {"q": np.array([3., 2., 1.])}, {"q": np.array([3., 2., 1.])},
                              {"q": np.zeros(3)}, {"q": np.zeros(3)},
                              {"q": {0: dict(evidence), 1: dict(evidence)}},
                              {"keys": np.array(["a", "b", "c"])}, Model(), 25)
    assert scores["q"].tolist() == [2., 3., 1.]
    assert detail == {"changed_rows": 1, "changed_top1": 1, "fallback_rows": 0}


@pytest.mark.parametrize(("row", "expected"), [
    ({"valid_query": False}, "invalid_query"),
    ({"catalog_answer_present": False}, "absent_from_legitimate_catalog"),
    ({"catalog_answer_present": True, "local_source_excluded": True}, "local_source_exclusion"),
    ({"catalog_answer_present": True, "mass_answer_present": False}, "mass_filter_loss"),
    ({"catalog_answer_present": True, "mass_answer_present": True, "top32_answer_present": False}, "outside_top32"),
    ({"catalog_answer_present": True, "mass_answer_present": True, "top32_answer_present": True, "answer_supported": False}, "unsupported_inside_top32"),
])
def test_error_buckets_are_mutually_ordered(row, expected):
    assert error_bucket(row) == expected
