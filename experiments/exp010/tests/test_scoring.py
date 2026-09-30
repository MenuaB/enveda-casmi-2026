from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from casmi_exp010.scoring import ContractError, c_order, choose_prefix, error_bucket, group_weights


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


def test_checkpoint_selection_uses_full_query_mrr_and_fewer_tree_tie():
    rows = [{"query_id": "q", "query_source": "s", "g_order": ["x", "a"], "supported": ["x", "a"], "answer_identity": "a"}]
    prediction = {25: {"q": {"x": 0, "a": 1}}, 50: {"q": {"x": 0, "a": 1}}}
    chosen, scores = choose_prefix(rows, prediction, [25, 50])
    assert chosen == 25 and scores[25] == scores[50] == 1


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
