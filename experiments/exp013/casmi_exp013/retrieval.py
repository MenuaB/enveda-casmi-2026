"""Exact exhaustive retrieval while preserving the EXP012 S0 calibration.

The functions in this module deliberately know nothing about the notebook or
RDKit.  The deployed worker supplies the native fingerprint and score-key
functions from the pinned v29 environment.
"""

from __future__ import annotations

import hashlib
import json
from dataclasses import dataclass
from typing import Callable, Iterable, Sequence

import numpy as np


SIGMA_EPSILON = 1e-9
POPULARITY_WEIGHT = 0.25


@dataclass(frozen=True)
class RankedCandidates:
    smiles: list[str]
    scores: list[float]
    keys: list[str]
    local_rows: list[int]
    raw_fz_top: float | None
    keyed: int
    in_pool: int
    duplicate_identities: int


def parent_s0_indices(
    partial_scores: np.ndarray,
    valid: np.ndarray,
    popularity: np.ndarray,
    *,
    topk: int = 5000,
    popularity_union: int = 200,
) -> np.ndarray:
    """Reproduce the parent's argpartition/union selection exactly."""

    partial_scores = np.asarray(partial_scores)
    valid = np.asarray(valid, dtype=bool)
    popularity = np.asarray(popularity)
    if partial_scores.shape != valid.shape or popularity.shape != valid.shape:
        raise ValueError("S0 arrays must have identical one-dimensional shape")
    n_valid = int(valid.sum())
    if n_valid == 0:
        return np.empty(0, dtype=np.int64)
    work = partial_scores.copy()
    work[~valid] = -np.inf
    n1 = min(int(topk), n_valid)
    selected = (
        np.argpartition(-work, n1 - 1)[:n1]
        if n1 < len(work)
        else np.where(valid)[0]
    )
    if popularity_union > 0:
        pop = np.where(valid, popularity, -np.inf)
        ku = min(int(popularity_union), n_valid)
        selected = np.union1d(
            selected, np.argpartition(-pop, ku - 1)[:ku]
        )
    return np.asarray(selected, dtype=np.int64)


def calibration(s0_full_scores: Sequence[float]) -> tuple[float, float]:
    """Return the exact float64 mean/std convention used by the parent."""

    values = np.asarray(s0_full_scores, dtype=np.float64)
    if values.size == 0:
        raise ValueError("S0 has no full-fingerprint-valid row")
    return float(values.mean()), float(values.std())


def calibrated_scores(
    raw_scores: Sequence[float],
    popularity: Sequence[float],
    mu0: float,
    sigma0: float,
    *,
    popularity_weight: float = POPULARITY_WEIGHT,
) -> np.ndarray:
    raw = np.asarray(raw_scores, dtype=np.float64)
    pop = np.asarray(popularity, dtype=np.float32)
    if raw.shape != pop.shape:
        raise ValueError("raw score and popularity shapes differ")
    return (raw - mu0) / (sigma0 + SIGMA_EPSILON) + popularity_weight * pop


def _descending_order(values: np.ndarray, global_rows: np.ndarray) -> np.ndarray:
    """Score descending, then global PubChem row ascending."""

    return np.lexsort((global_rows.astype(np.int64), -values.astype(np.float64)))


def rank_exhaustive(
    smiles: Sequence[str],
    local_rows: Sequence[int],
    raw_scores: Sequence[float],
    popularity: Sequence[float],
    *,
    global_start: int,
    mu0: float,
    sigma0: float,
    pool_keys: set[str],
    score_key: Callable[[str], str | None],
    limit: int = 25,
) -> RankedCandidates:
    """Rank all supported rows with the EXP013 tie and identity contract."""

    rows = np.asarray(local_rows, dtype=np.int64)
    raw = np.asarray(raw_scores, dtype=np.float64)
    pop = np.asarray(popularity, dtype=np.float32)
    if not (len(smiles) == rows.size == raw.size == pop.size):
        raise ValueError("candidate arrays are not aligned")
    global_rows = rows + int(global_start)
    combined = calibrated_scores(raw, pop, mu0, sigma0)

    key_cache: dict[int, str | None] = {}

    def key(i: int) -> str | None:
        i = int(i)
        if i not in key_cache:
            key_cache[i] = score_key(str(smiles[i]))
        return key_cache[i]

    raw_fz_top = None
    for i in _descending_order(raw, global_rows):
        candidate_key = key(int(i))
        if candidate_key is not None and candidate_key not in pool_keys:
            raw_fz_top = float(raw[i])
            break

    out_smiles: list[str] = []
    out_scores: list[float] = []
    out_keys: list[str] = []
    out_rows: list[int] = []
    seen: set[str] = set()
    in_pool = 0
    duplicates = 0
    for i in _descending_order(combined, global_rows):
        candidate_key = key(int(i))
        if candidate_key is None:
            continue
        if candidate_key in seen:
            duplicates += 1
            continue
        seen.add(candidate_key)
        if candidate_key in pool_keys:
            in_pool += 1
            continue
        out_smiles.append(str(smiles[i]))
        out_scores.append(float(combined[i]))
        out_keys.append(candidate_key)
        out_rows.append(int(rows[i]))
        if len(out_smiles) >= int(limit):
            break
    return RankedCandidates(
        smiles=out_smiles,
        scores=out_scores,
        keys=out_keys,
        local_rows=out_rows,
        raw_fz_top=raw_fz_top,
        keyed=len(key_cache),
        in_pool=in_pool,
        duplicate_identities=duplicates,
    )


def score_exhaustive_window(
    smiles: Sequence[str],
    *,
    global_start: int,
    logits: np.ndarray,
    selected_bits: np.ndarray,
    popularity: np.ndarray,
    s0_rows: Sequence[int],
    s0_full_scores: Sequence[float],
    raw_fingerprint: Callable[[str], np.ndarray | None],
    pool_keys: set[str],
    score_key: Callable[[str], str | None],
    limit: int = 25,
) -> tuple[RankedCandidates | None, dict]:
    """Score every native-supported row, reusing rather than recomputing S0.

    A ``None`` candidate result is the specified unsupported-calibration
    fallback.  Every other return has an accounting identity proving that each
    window row was either full-scored or explicitly rejected by the native
    fingerprint function.
    """

    n = len(smiles)
    s0_rows_arr = np.asarray(s0_rows, dtype=np.int64)
    s0_scores_arr = np.asarray(s0_full_scores, dtype=np.float64)
    if s0_rows_arr.size != s0_scores_arr.size:
        raise ValueError("S0 index/score length mismatch")
    if s0_rows_arr.size and (
        int(s0_rows_arr.min()) < 0 or int(s0_rows_arr.max()) >= n
    ):
        raise ValueError("S0 index outside mass window")
    if np.unique(s0_rows_arr).size != s0_rows_arr.size:
        raise ValueError("duplicate S0 row index")
    if s0_rows_arr.size == 0:
        return None, {
            "window_rows": n,
            "s0_full_scored": 0,
            "outside_s0_attempted": 0,
            "outside_s0_full_scored": 0,
            "unsupported_full_fingerprint": 0,
            "full_scored_rows": 0,
            "coverage_fraction": 0.0,
            "unsupported_calibration": True,
        }

    mu0, sigma0 = calibration(s0_scores_arr)
    s0_map = {int(row): float(score) for row, score in zip(s0_rows_arr, s0_scores_arr)}
    supported_smiles: list[str] = []
    supported_rows: list[int] = []
    raw_scores: list[float] = []
    supported_popularity: list[float] = []
    unsupported = 0
    outside_attempted = 0
    outside_scored = 0
    z = np.asarray(logits, dtype=np.float32)
    bits = np.asarray(selected_bits, dtype=np.int64)
    pop = np.asarray(popularity, dtype=np.float32)
    if pop.shape != (n,):
        raise ValueError("popularity does not match mass window")

    for row, smi in enumerate(smiles):
        if row in s0_map:
            value = s0_map[row]
        else:
            outside_attempted += 1
            fp = raw_fingerprint(str(smi))
            if fp is None:
                unsupported += 1
                continue
            value = float(np.asarray(fp)[bits].astype(np.float32) @ z)
            outside_scored += 1
        supported_smiles.append(str(smi))
        supported_rows.append(row)
        raw_scores.append(value)
        supported_popularity.append(float(pop[row]))

    if len(supported_rows) + unsupported != n:
        raise RuntimeError("incomplete exhaustive enumeration")
    ranked = rank_exhaustive(
        supported_smiles,
        supported_rows,
        raw_scores,
        supported_popularity,
        global_start=global_start,
        mu0=mu0,
        sigma0=sigma0,
        pool_keys=pool_keys,
        score_key=score_key,
        limit=limit,
    )
    full_scored = len(supported_rows)
    diag = {
        "window_rows": n,
        "s0_full_scored": int(s0_rows_arr.size),
        "outside_s0_attempted": outside_attempted,
        "outside_s0_full_scored": outside_scored,
        "unsupported_full_fingerprint": unsupported,
        "full_scored_rows": full_scored,
        "coverage_fraction": (full_scored / n) if n else 1.0,
        "unsupported_calibration": False,
        "mu0": mu0,
        "sigma0": sigma0,
        "listed": len(ranked.smiles),
        "keyed": ranked.keyed,
        "in_pool": ranked.in_pool,
        "duplicate_identities": ranked.duplicate_identities,
    }
    return ranked, diag


def compatibility_key(fields: dict) -> str:
    """Stable digest for a complete, caller-supplied cache contract."""

    encoded = json.dumps(fields, sort_keys=True, separators=(",", ":")).encode()
    return hashlib.sha256(encoded).hexdigest()


def validate_complete_receipt(diags: Iterable[dict]) -> dict:
    rows = list(diags)
    incomplete = [
        i
        for i, row in enumerate(rows)
        if not row.get("unsupported_calibration")
        and int(row["full_scored_rows"])
        + int(row["unsupported_full_fingerprint"])
        != int(row["window_rows"])
    ]
    if incomplete:
        raise RuntimeError(f"incomplete exhaustive queries: {incomplete[:10]}")
    return {
        "queries": len(rows),
        "unsupported_calibration": sum(bool(x.get("unsupported_calibration")) for x in rows),
        "window_rows": sum(int(x.get("window_rows", 0)) for x in rows),
        "full_scored_rows": sum(int(x.get("full_scored_rows", 0)) for x in rows),
        "unsupported_full_fingerprint": sum(
            int(x.get("unsupported_full_fingerprint", 0)) for x in rows
        ),
        "outside_s0_full_scored": sum(
            int(x.get("outside_s0_full_scored", 0)) for x in rows
        ),
    }
