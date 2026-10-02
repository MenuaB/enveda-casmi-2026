"""Pure EXP011 formula grouping, RRF fusion, and evaluation semantics.

This module is deliberately independent of MIST and query labels.  The same
functions are embedded in the deployment notebook and exercised locally.
"""

from __future__ import annotations

from collections import defaultdict
from collections.abc import Mapping, Sequence
from typing import Any

import numpy as np


class ContractError(ValueError):
    """The frozen EXP011 ordering contract was violated."""


def selected_formula_groups(
    g_order: Sequence[int],
    formulas: Mapping[int, str | None],
    *,
    candidate_prefix: int = 256,
    max_groups: int = 16,
) -> list[tuple[str, list[int], list[int]]]:
    """Return eligible formula groups as (formula, candidates, G positions)."""
    order = [int(value) for value in g_order]
    if len(order) != len(set(order)):
        raise ContractError("G order must contain unique candidate indices")
    grouped: dict[str, list[tuple[int, int]]] = defaultdict(list)
    for position, candidate in enumerate(order[:candidate_prefix]):
        formula = formulas.get(candidate)
        if formula:
            grouped[str(formula)].append((position, candidate))
    eligible = [(values[0][0], formula, values) for formula, values in grouped.items() if len(values) >= 2]
    eligible.sort(key=lambda item: (item[0], item[1]))
    return [
        (formula, [candidate for _, candidate in values], [position for position, _ in values])
        for _, formula, values in eligible[:max_groups]
    ]


def fuse_formula_group(
    candidates: Sequence[int],
    mist_scores: Mapping[int, float],
    *,
    rrf_k: float = 10.0,
    g_weight: float = 0.40,
    mist_weight: float = 0.60,
) -> tuple[list[int], str]:
    """Fuse within-formula G and MIST ranks, breaking every tie by G order."""
    group = [int(value) for value in candidates]
    if len(group) < 2:
        return group, "singleton"
    values = np.asarray([mist_scores.get(candidate, np.nan) for candidate in group], dtype=float)
    if not np.isfinite(values).all():
        return group, "nonfinite_score"
    if np.all(values == values[0]):
        return group, "identical_scores"
    mist_order = sorted(range(len(group)), key=lambda index: (-values[index], index))
    mist_rank = {group[index]: rank for rank, index in enumerate(mist_order, 1)}
    fused = {
        candidate: g_weight / (rrf_k + g_rank) + mist_weight / (rrf_k + mist_rank[candidate])
        for g_rank, candidate in enumerate(group, 1)
    }
    return sorted(group, key=lambda candidate: (-fused[candidate], group.index(candidate))), "reranked"


def rerank_formula_positions(
    g_order: Sequence[int],
    groups: Sequence[tuple[str, Sequence[int], Sequence[int]]],
    scores: Mapping[str, Mapping[int, float]],
    *,
    rrf_k: float = 10.0,
    g_weight: float = 0.40,
    mist_weight: float = 0.60,
) -> tuple[list[int], dict[str, str]]:
    """Fill each group back into its sorted original positions."""
    result = [int(value) for value in g_order]
    reasons: dict[str, str] = {}
    occupied: set[int] = set()
    for formula, raw_candidates, raw_positions in groups:
        candidates = [int(value) for value in raw_candidates]
        positions = sorted(int(value) for value in raw_positions)
        if len(candidates) != len(positions):
            raise ContractError("formula candidates and positions differ in length")
        if any(position < 0 or position >= len(result) for position in positions):
            raise ContractError("formula destination is outside G order")
        if occupied.intersection(positions):
            raise ContractError("formula groups overlap")
        occupied.update(positions)
        if [result[position] for position in positions] != candidates:
            raise ContractError("formula candidates are not in G-position order")
        arranged, reason = fuse_formula_group(
            candidates,
            scores.get(formula, {}),
            rrf_k=rrf_k,
            g_weight=g_weight,
            mist_weight=mist_weight,
        )
        reasons[formula] = reason
        for position, candidate in zip(positions, arranged, strict=True):
            result[position] = candidate
    return result, reasons


def score_array_from_order(order: Sequence[int], raw_candidates: Sequence[int]) -> np.ndarray:
    """Create stable descending scores for every raw candidate, including duplicates."""
    rank_value = {int(candidate): len(order) - rank for rank, candidate in enumerate(order)}
    return np.asarray([rank_value.get(int(candidate), -1.0) for candidate in raw_candidates], dtype=float)


def reciprocal_rank(answer: str, order: Sequence[str], *, cutoff: int = 25) -> tuple[float, int | None]:
    try:
        rank = [str(value) for value in order].index(str(answer)) + 1
    except ValueError:
        return 0.0, None
    return (1.0 / rank if rank <= cutoff else 0.0), rank


def paired_identity_bootstrap(
    rows: Sequence[Mapping[str, Any]], *, seed: int, resamples: int = 2000
) -> dict[str, float | int]:
    """Bootstrap identities while keeping their R1/R2 observations together."""
    grouped: dict[str, list[float]] = defaultdict(list)
    for row in rows:
        grouped[str(row["identity"])].append(float(row["m_mrr"]) - float(row["g_mrr"]))
    values = np.asarray([np.mean(grouped[key]) for key in sorted(grouped)], dtype=float)
    if not len(values):
        raise ContractError("bootstrap requires at least one identity")
    rng = np.random.default_rng(seed)
    draws = values[rng.integers(0, len(values), size=(resamples, len(values)))].mean(axis=1)
    return {
        "delta": float(values.mean()),
        "low": float(np.quantile(draws, 0.025)),
        "high": float(np.quantile(draws, 0.975)),
        "identities": int(len(values)),
    }

