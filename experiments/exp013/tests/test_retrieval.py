from __future__ import annotations

import numpy as np
import pytest

from casmi_exp013.retrieval import (
    calibration,
    compatibility_key,
    parent_s0_indices,
    rank_exhaustive,
    score_exhaustive_window,
    validate_complete_receipt,
)


def test_parent_s0_uses_native_argpartition_and_popularity_union():
    partial = np.array([3.0, 7.0, 2.0, 5.0, 4.0, 6.0])
    valid = np.array([1, 1, 0, 1, 1, 1], dtype=bool)
    pop = np.array([0, 0, 99, 0, 20, 0], dtype=np.float32)
    got = parent_s0_indices(partial, valid, pop, topk=2, popularity_union=1)
    assert got.tolist() == [1, 4, 5]


def test_s0_calibration_is_unchanged_by_appended_candidates():
    mu0, sigma0 = calibration([1.0, 2.0, 6.0])
    ranked = rank_exhaustive(
        ["a", "b", "c", "new"],
        [0, 1, 2, 7000],
        [1.0, 2.0, 6.0, 20.0],
        [0.0, 0.0, 0.0, 0.0],
        global_start=100,
        mu0=mu0,
        sigma0=sigma0,
        pool_keys=set(),
        score_key=lambda value: value,
    )
    assert (mu0, sigma0) == calibration([1.0, 2.0, 6.0])
    assert ranked.smiles[0] == "new"


def test_candidate_below_partial_rank_5000_is_scored_and_can_enter():
    smiles = [f"s{i}" for i in range(5002)]
    # S0 is deliberately the first 5,000 rows; row 5,001 wins on full score.
    s0_rows = np.arange(5000)
    s0_fz = np.linspace(-1.0, 1.0, 5000)

    def fp(smi):
        row = int(smi[1:])
        return np.array([100.0 if row == 5001 else 0.0], dtype=np.float32)

    ranked, diag = score_exhaustive_window(
        smiles,
        global_start=1234,
        logits=np.array([1.0], dtype=np.float32),
        selected_bits=np.array([0]),
        popularity=np.zeros(len(smiles), dtype=np.float32),
        s0_rows=s0_rows,
        s0_full_scores=s0_fz,
        raw_fingerprint=fp,
        pool_keys=set(),
        score_key=lambda value: value,
    )
    assert ranked is not None and ranked.smiles[0] == "s5001"
    assert diag["outside_s0_attempted"] == 2
    assert diag["outside_s0_full_scored"] == 2
    assert diag["full_scored_rows"] == len(smiles)


def test_every_outside_s0_row_is_accounted_for_including_invalid():
    ranked, diag = score_exhaustive_window(
        ["s0", "bad", "s2", "s3"],
        global_start=0,
        logits=np.array([1.0]),
        selected_bits=np.array([0]),
        popularity=np.zeros(4),
        s0_rows=[0],
        s0_full_scores=[1.0],
        raw_fingerprint=lambda s: None if s == "bad" else np.array([2.0]),
        pool_keys=set(),
        score_key=lambda value: value,
    )
    assert ranked is not None
    assert diag["outside_s0_attempted"] == 3
    assert diag["outside_s0_full_scored"] == 2
    assert diag["unsupported_full_fingerprint"] == 1
    validate_complete_receipt([diag])


def test_raw_fz_top_is_not_normalized_or_popularity_augmented():
    ranked = rank_exhaustive(
        ["pool", "external"],
        [0, 1],
        [1000.0, 3.5],
        [0.0, 100.0],
        global_start=0,
        mu0=0.0,
        sigma0=1.0,
        pool_keys={"pool"},
        score_key=lambda value: value,
    )
    assert ranked.raw_fz_top == 3.5
    assert ranked.smiles == ["external"]


def test_duplicate_pool_and_global_tie_contract():
    key = {"a": "dup", "b": "dup", "pool": "pool", "late": "late", "early": "early"}
    ranked = rank_exhaustive(
        ["late", "a", "pool", "early", "b"],
        [9, 2, 5, 3, 7],
        [4, 5, 10, 4, 5],
        [0, 0, 0, 0, 0],
        global_start=100,
        mu0=0,
        sigma0=1,
        pool_keys={"pool"},
        score_key=key.get,
    )
    assert ranked.keys[:3] == ["dup", "early", "late"]
    assert ranked.in_pool == 1


def test_no_calibration_preserves_parent_fallback():
    ranked, diag = score_exhaustive_window(
        ["a"],
        global_start=0,
        logits=np.array([1.0]),
        selected_bits=np.array([0]),
        popularity=np.zeros(1),
        s0_rows=[],
        s0_full_scores=[],
        raw_fingerprint=lambda _: np.array([1]),
        pool_keys=set(),
        score_key=lambda value: value,
    )
    assert ranked is None
    assert diag["unsupported_calibration"]


def test_incomplete_receipt_fails():
    with pytest.raises(RuntimeError, match="incomplete"):
        validate_complete_receipt([
            {"window_rows": 3, "full_scored_rows": 1, "unsupported_full_fingerprint": 1}
        ])


def test_complete_cache_key_separates_scientific_context():
    base = {
        "checkpoint": "abc", "source": "def", "rdkit": "2026.03.3",
        "candidate": "CCO", "adduct": "[M+H]+", "instrument": "Orbitrap",
        "collision_energy": [20.0], "spectrum_sha256": "123", "aggregation": "views-v1",
    }
    original = compatibility_key(base)
    for field in ("checkpoint", "source", "rdkit", "candidate", "adduct", "instrument",
                  "collision_energy", "spectrum_sha256", "aggregation"):
        changed = dict(base)
        changed[field] = str(changed[field]) + "x"
        assert compatibility_key(changed) != original
