import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from casmi_exp009.scoring import (  # noqa: E402
    aggregate_state_scores,
    greedy_peak_cosine,
    rerank_supported_positions,
    unique_by_key,
)


def test_one_to_one_match_and_precursor_removal():
    score = greedy_peak_cosine(
        [100.0, 100.006, 200.0], [1.0, 4.0, 100.0],
        [100.005, 200.0], [9.0, 100.0], precursor_mz=200.0,
    )
    assert np.isclose(score, 6.0 / (np.sqrt(5.0) * 3.0))


def test_state_aggregation_does_not_overweight_repeated_views():
    score = aggregate_state_scores([
        (("[M+H]+", "QTOF"), 1.0),
        (("[M+H]+", "QTOF"), 0.0),
        (("[M+Na]+", "QTOF"), 1.0),
    ])
    assert score == 0.75


def test_partial_support_preserves_unsupported_positions():
    baseline = [10, 11, 12, 13]
    got = rerank_supported_positions(baseline, {10: 0.0, 12: 1.0}, learned_weight=0.9)
    assert got == [12, 11, 10, 13]


def test_ties_and_less_than_two_supported_are_exact_noops():
    baseline = [1, 2, 3]
    assert rerank_supported_positions(baseline, {1: 0.5, 2: 0.5}) == baseline
    assert rerank_supported_positions(baseline, {2: 1.0}) == baseline


def test_stable_unique_before_limit():
    assert unique_by_key([2, 0, 1, 3], ["a", "b", "a", "c"], limit=3) == [2, 1, 3]
