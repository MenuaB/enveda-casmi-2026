"""Pure, testable EXP010 ordering and evaluation semantics.

This module deliberately knows nothing about molecule labels or feature extraction.
The deployment notebook imports the same ordering implementation.
"""
from __future__ import annotations

from collections import defaultdict
from typing import Iterable, Sequence

import numpy as np


class ContractError(ValueError):
    """The fixed ordering/evaluation contract has been violated."""


def c_order(g_order: Sequence[str], supported: Iterable[str], predicted: dict[str, float], *, b_order: Sequence[str] | None = None, k: int = 32) -> tuple[list[str], str]:
    """Permute G positions occupied by supported candidates from B's unique prefix."""
    order = [str(x) for x in g_order]
    if len(order) != len(set(order)):
        raise ContractError("G order must already be stable and identity-unique")
    b = [str(x) for x in (b_order if b_order is not None else order)]
    if len(b) != len(set(b)):
        raise ContractError("B order must already be stable and identity-unique")
    prefix = b[:min(k, len(b))]
    support = set(map(str, supported))
    g_positions = {candidate: position for position, candidate in enumerate(order[:min(k, len(order))])}
    candidates = [candidate for candidate in prefix if candidate in support and candidate in g_positions]
    # B supplies eligibility, but G supplies the slots.  Keep the slots in G
    # order before assigning scores: B and G need not have the same ordering.
    candidates.sort(key=lambda candidate: g_positions[candidate])
    positions = [g_positions[candidate] for candidate in candidates]
    if len(positions) < 2:
        return order, "fewer_than_two_supported"
    values = np.asarray([predicted.get(candidate, np.nan) for candidate in candidates], dtype=float)
    if not np.isfinite(values).all():
        return order, "nonfinite_prediction"
    if np.all(values == values[0]):
        return order, "all_scores_tie"
    # Score ties are explicitly resolved by the original G position, not B
    # traversal order.  This makes local and packaged behavior identical.
    arranged = sorted(candidates, key=lambda candidate: (-float(predicted[candidate]), g_positions[candidate]))
    result = list(order)
    for position, candidate in zip(positions, arranged, strict=True):
        result[position] = candidate
    return result, "reranked"


def reciprocal_rank(answer: str, order: Sequence[str], *, cutoff: int = 25) -> tuple[float, int | None]:
    try:
        rank = list(order).index(str(answer)) + 1
    except ValueError:
        return 0.0, None
    return (1.0 / rank if rank <= cutoff else 0.0), rank


def source_macro_mrr(rows: Sequence[dict[str, object]], arm: str) -> float:
    """Mean identity MRR per source, then mean nonempty sources; all queries count."""
    by_source: dict[str, list[float]] = defaultdict(list)
    for row in rows:
        by_source[str(row["query_source"])].append(float(row[f"{arm}_mrr"]))
    if not by_source:
        raise ContractError("cannot compute source macro MRR for no rows")
    return float(np.mean([np.mean(values) for _, values in sorted(by_source.items())]))


def choose_prefix(rows: Sequence[dict[str, object]], predictions: dict[int, dict[str, float]], prefixes: Sequence[int], *, tolerance: float = 1e-12) -> tuple[int, dict[int, float]]:
    """Select using full-list deployed C output across both regimes, with fewer-tree ties."""
    if not rows:
        raise ContractError("development rows are empty")
    scores: dict[int, float] = {}
    for trees in prefixes:
        current = []
        for row in rows:
            order, _ = c_order(row["g_order"], row["supported"], predictions[trees].get(str(row["query_id"]), {}), b_order=row.get("b_order"))
            mrr, _ = reciprocal_rank(str(row["answer_identity"]), order)
            current.append({"query_source": row["query_source"], "c_mrr": mrr})
        scores[int(trees)] = source_macro_mrr(current, "c")
    best = max(scores.values())
    return min(trees for trees in prefixes if best - scores[int(trees)] <= tolerance), scores


def group_weights(rows: Sequence[dict[str, object]]) -> np.ndarray:
    """Equal source, identity, informative-regime weight, then mean-one normalization."""
    by_source: dict[str, dict[str, set[str]]] = defaultdict(lambda: defaultdict(set))
    for row in rows:
        by_source[str(row["query_source"])][str(row["identity"])].add(str(row["regime"]))
    weights = []
    source_count = len(by_source)
    if not source_count:
        raise ContractError("no informative groups")
    for row in rows:
        source = str(row["query_source"]); identity = str(row["identity"])
        weights.append(1 / source_count / len(by_source[source]) / len(by_source[source][identity]))
    result = np.asarray(weights, dtype=float)
    return result / result.mean()


def paired_bootstrap(g: Sequence[float], c: Sequence[float], *, seed: int, resamples: int = 2000) -> dict[str, float]:
    left, right = np.asarray(g, float), np.asarray(c, float)
    if left.shape != right.shape or left.ndim != 1 or not len(left):
        raise ContractError("paired bootstrap needs aligned nonempty identity values")
    delta = right - left
    rng = np.random.default_rng(seed)
    draws = np.mean(delta[rng.integers(0, len(delta), size=(resamples, len(delta)))], axis=1)
    return {"delta": float(delta.mean()), "low": float(np.quantile(draws, .025)), "high": float(np.quantile(draws, .975))}


def identity_grouped_bootstrap(rows: Sequence[dict[str, object]], *, seed: int, resamples: int = 2000) -> dict[str, float]:
    """Paired bootstrap at molecular identity, keeping its regimes together."""
    grouped: dict[str, list[float]] = defaultdict(list)
    for row in rows:
        grouped[str(row["identity"])].append(float(row["c_mrr"]) - float(row["g_mrr"]))
    values = np.asarray([np.mean(grouped[key]) for key in sorted(grouped)], float)
    if not len(values):
        raise ContractError("identity bootstrap needs at least one identity")
    rng = np.random.default_rng(seed)
    draws = np.mean(values[rng.integers(0, len(values), size=(resamples, len(values)))], axis=1)
    return {"delta": float(values.mean()), "low": float(np.quantile(draws, .025)), "high": float(np.quantile(draws, .975)), "identities": int(len(values))}


def error_bucket(row: dict[str, object]) -> str:
    """Mutually exclusive denominator accounting, in the frozen priority order."""
    if not bool(row.get("valid_query", True)):
        return "invalid_query"
    if not bool(row.get("catalog_answer_present", False)):
        return "absent_from_legitimate_catalog"
    if bool(row.get("local_source_excluded", False)):
        return "local_source_exclusion"
    if not bool(row.get("mass_answer_present", False)):
        return "mass_filter_loss"
    if not bool(row.get("top32_answer_present", False)):
        return "outside_top32"
    if not bool(row.get("answer_supported", False)):
        return "unsupported_inside_top32"
    if float(row.get("c_mrr", 0.0)) == 0.0:
        return "supported_top32_rank_error"
    return "success"
