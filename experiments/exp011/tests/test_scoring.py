from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pytest

EXP = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(EXP))

from casmi_exp011.mist_runtime import candidate_formula, selected_h_views, spectrum_cache_key
from casmi_exp011.scoring import (
    ContractError,
    fuse_formula_group,
    rerank_formula_positions,
    score_array_from_order,
    selected_formula_groups,
)


def test_groups_are_selected_by_earliest_g_position_then_formula():
    order = list(range(10))
    formulas = {0: "Z", 3: "Z", 1: "A", 5: "A", 2: "B", 4: "B", 6: "single"}
    assert selected_formula_groups(order, formulas, max_groups=2) == [
        ("Z", [0, 3], [0, 3]),
        ("A", [1, 5], [1, 5]),
    ]


def test_noncontiguous_group_fills_sorted_destination_positions_and_cross_formula_is_fixed():
    order = [10, 20, 30, 40, 50]
    groups = [("C2H6O", [10, 40], [0, 3])]
    arranged, reasons = rerank_formula_positions(order, groups, {"C2H6O": {10: 0.1, 40: 0.9}})
    assert arranged == [40, 20, 30, 10, 50]
    assert reasons == {"C2H6O": "reranked"}


def test_two_isomer_reversal_changes_rank_one_with_fixed_point_four_point_six_weights():
    assert fuse_formula_group([1, 2], {1: 0.0, 2: 1.0}) == ([2, 1], "reranked")


def test_same_formula_candidate_at_g_rank_40_can_reach_first_25_slot():
    order = list(range(60))
    groups = [("C8H8O", [3, 39], [3, 39])]
    arranged, _ = rerank_formula_positions(order, groups, {"C8H8O": {3: 0.0, 39: 1.0}})
    assert arranged[3] == 39 and arranged[39] == 3


@pytest.mark.parametrize("scores,reason", [
    ({1: np.nan, 2: 1.0}, "nonfinite_score"),
    ({1: 0.5, 2: 0.5}, "identical_scores"),
    ({}, "nonfinite_score"),
])
def test_invalid_group_scores_preserve_g(scores, reason):
    assert fuse_formula_group([1, 2], scores) == ([1, 2], reason)


def test_explicit_g_ties_are_preserved():
    arranged, _ = fuse_formula_group([1, 2, 3], {1: 0.5, 2: 0.5, 3: 0.1})
    assert arranged.index(1) < arranged.index(2)


def test_invalid_group_destinations_fail_closed():
    with pytest.raises(ContractError):
        rerank_formula_positions([1, 2], [("x", [2, 1], [0, 1])], {"x": {1: 0, 2: 1}})


def test_score_array_reproduces_order_and_duplicate_identity_position():
    scores = score_array_from_order([4, 2, 9], [9, 4, 2, 4])
    assert np.argsort(-scores, kind="mergesort").tolist() == [1, 3, 2, 0]


def test_formula_derivation_rejects_charged_multicomponent_and_unsupported():
    assert candidate_formula("CCO") == "C2H6O"
    assert candidate_formula("C[NH3+]") is None
    assert candidate_formula("CCO.Cl") is None
    assert candidate_formula("C[Hg]") is None


def test_only_genuine_positive_protonated_views_are_selected_stably():
    spectrum = (np.array([10.0]), np.array([1.0]))
    record = {
        "specs": [spectrum] * 7,
        "adducts": ["[M-H]-", "[M+Na]+", "M+H", "[M+H]+", "[M+H]+", "[M+H]+", "[M+H]+"],
        "modes": [-1, 1, 1, -1, 1, 1, 1],
        "instruments": ["i"] * 7,
    }
    assert [view["index"] for view in selected_h_views(record)] == [2, 4, 5, 6]


def test_cache_key_separates_formula_hypotheses_and_is_answer_independent():
    mz, intensity = np.array([10.0]), np.array([1.0])
    left = spectrum_cache_key(mz, intensity, "C2H6O", "[M+H]+")
    right = spectrum_cache_key(mz, intensity, "C3H8", "[M+H]+")
    assert left != right
    # There is no answer/target argument to this key or any ordering primitive.
    assert left == spectrum_cache_key(mz, intensity, "C2H6O", "[M+H]+")

