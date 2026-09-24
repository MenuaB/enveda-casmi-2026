from __future__ import annotations

import numpy as np
import pytest

from casmi_exp005.core import Exp005Error, choose_route, rank, score_record


class FixedModel:
    def __init__(self, scores: list[float]):
        self.scores = np.asarray(scores, dtype=float)

    def predict_proba(self, features: np.ndarray) -> np.ndarray:
        assert len(features) == len(self.scores)
        return np.column_stack((1 - self.scores, self.scores))


def test_routes_no_support_select_h2() -> None:
    order = np.array([1, 0])
    assert choose_route("G_any", np.array([0.0, -0.1]), order) == "H2"
    assert choose_route("G_top", np.array([0.0, -0.1]), order) == "H2"


def test_non_top_support_separates_the_fixed_policies() -> None:
    order = np.array([0, 1])
    assert choose_route("G_any", np.array([0.0, 1.0]), order) == "A"
    assert choose_route("G_top", np.array([0.0, 1.0]), order) == "H2"


def test_top_support_and_empty_list() -> None:
    assert choose_route("G_any", np.array([0.0, 2.0]), np.array([1, 0])) == "A"
    assert choose_route("G_top", np.array([0.0, 2.0]), np.array([1, 0])) == "A"
    assert choose_route("G_any", np.empty(0), np.empty(0, dtype=int)) == "H2"
    assert choose_route("G_top", np.empty(0), np.empty(0, dtype=int)) == "H2"


def test_supported_a_winner_keeps_a_ranking() -> None:
    features = np.zeros((2, 25), dtype=float)
    features[0, 0] = 1.0
    record = ("answer", "R1", np.array(["answer", "other"], dtype=object), features, np.array([0]), {"status": "supported"})
    result = score_record(record, {"A": FixedModel([.9, .1]), "H2": FixedModel([.1, .9])})
    assert result["route"] == {"G_any": "A", "G_top": "A"}
    assert result["rank"]["G_any"] == result["rank"]["G_top"] == result["rank"]["A"] == 1


def test_route_is_independent_of_regime_and_identity_labels() -> None:
    features = np.zeros((2, 25), dtype=float)
    features[:, 0] = [0.0, .5]
    models = {"A": FixedModel([.8, .2]), "H2": FixedModel([.2, .8])}
    first = score_record(("first", "R1", np.array(["first", "other"], object), features, np.array([0]), {"status": "supported"}), models)
    second = score_record(("other", "R2", np.array(["first", "other"], object), features, np.array([1]), {"status": "supported"}), models)
    assert first["route"] == second["route"] == {"G_any": "A", "G_top": "H2"}


def test_empty_candidates_are_zero_credit() -> None:
    record = ("answer", "R1", np.array([], dtype=object), np.empty((0, 25)), np.array([], dtype=int), {"status": "unsupported_encoder"})
    result = score_record(record, {"A": FixedModel([]), "H2": FixedModel([])})
    assert result["mrr"] == {"A": 0.0, "H2": 0.0, "G_any": 0.0, "G_top": 0.0}
    assert result["route"] == {"G_any": "H2", "G_top": "H2"}


def test_rank_tie_order_is_canonical_identity() -> None:
    value, result_rank, order = rank(["z", "a", "m"], np.array([.4, .4, .2]), "z")
    assert order.tolist() == [1, 0, 2]
    assert result_rank == 2 and value == .5


def test_record_uses_raw_column_zero_and_emits_unchanged_expert_result() -> None:
    features = np.zeros((2, 25), dtype=float)
    features[:, 0] = [-1.0, .00001]
    record = ("answer", "R2", np.array(["answer", "other"], dtype=object), features, np.array([0]), {"status": "supported"})
    result = score_record(record, {"A": FixedModel([.9, .1]), "H2": FixedModel([.1, .9])})
    assert result["route"] == {"G_any": "A", "G_top": "H2"}
    assert result["mrr"]["G_any"] == result["mrr"]["A"] == 1.0
    assert result["mrr"]["G_top"] == result["mrr"]["H2"] == .5


def test_nonfinite_direct_evidence_is_integrity_failure() -> None:
    with pytest.raises(Exp005Error, match="nonfinite"):
        choose_route("G_any", np.array([np.nan]), np.array([0]))
