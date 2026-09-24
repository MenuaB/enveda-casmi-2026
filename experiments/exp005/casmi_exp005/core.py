"""Frozen-expert routing primitives.

Nothing in this module accepts labels or regimes when choosing an expert.  The
small surface is intentional: EXP005 compares only the two protocol routes
over unchanged A/H2 rankings.
"""
from __future__ import annotations

import hashlib
import json
from pathlib import Path
from typing import Any, Iterable

import numpy as np


class Exp005Error(RuntimeError):
    """An immutable-input or scientific-contract violation."""


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for block in iter(lambda: handle.read(1 << 20), b""):
            digest.update(block)
    return digest.hexdigest()


def atomic_json(path: Path, payload: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_suffix(path.suffix + ".tmp")
    temporary.write_text(json.dumps(payload, indent=2, sort_keys=True, default=str) + "\n")
    temporary.replace(path)


def rank(ids: Iterable[object], scores: np.ndarray, answer: str) -> tuple[float, int | None, np.ndarray]:
    """Score the complete candidate list with the frozen canonical tie order."""
    values = np.asarray(scores, dtype=float)
    identities = np.asarray(list(ids), dtype=str)
    if len(identities) != len(values):
        raise Exp005Error("candidate IDs and scores have different lengths")
    if not np.isfinite(values).all():
        raise Exp005Error("nonfinite frozen expert score")
    order = np.lexsort((identities, -values))
    matched = np.flatnonzero(identities[order] == str(answer))
    if not len(matched):
        return 0.0, None, order
    result_rank = int(matched[0]) + 1
    return (1.0 / result_rank if result_rank <= 25 else 0.0), result_rank, order


def choose_route(policy: str, direct: np.ndarray, a_order: np.ndarray) -> str:
    """Return A/H2 from only column-zero direct evidence and A's frozen order."""
    evidence = np.asarray(direct, dtype=float)
    if evidence.ndim != 1:
        raise Exp005Error("direct_library must be one-dimensional")
    if not np.isfinite(evidence).all():
        raise Exp005Error("nonfinite direct_library evidence")
    if policy == "G_any":
        return "A" if bool(np.any(evidence > 0.0)) else "H2"
    if policy == "G_top":
        if not len(evidence):
            return "H2"
        if len(a_order) != len(evidence):
            raise Exp005Error("A ordering does not cover direct evidence")
        return "A" if evidence[int(a_order[0])] > 0.0 else "H2"
    raise Exp005Error(f"unknown frozen route: {policy}")


def score_record(record: Any, models: dict[str, Any]) -> dict[str, Any]:
    """Evaluate frozen A/H2 and both immutable routes for one cached record."""
    identity, regime, candidate_ids, features, _positions, detail = record
    ids = np.asarray(candidate_ids, dtype=object)
    matrix = np.asarray(features, dtype=float)
    if matrix.ndim != 2 or matrix.shape[1] != 25 or matrix.shape[0] != len(ids):
        raise Exp005Error("cached record violates the frozen 25-column candidate schema")
    if len(ids) and not np.isfinite(matrix).all():
        raise Exp005Error("nonfinite cached feature")
    scores: dict[str, np.ndarray] = {}
    ranks: dict[str, int | None] = {}
    mrr: dict[str, float] = {}
    orders: dict[str, np.ndarray] = {}
    for arm in ("A", "H2"):
        values = np.asarray(models[arm].predict_proba(matrix)[:, 1], dtype=float) if len(ids) else np.empty(0)
        value, result_rank, order = rank(ids, values, str(identity)) if len(ids) else (0.0, None, np.empty(0, dtype=int))
        scores[arm], ranks[arm], mrr[arm], orders[arm] = values, result_rank, value, order
    direct = matrix[:, 0] if len(ids) else np.empty(0)
    selected: dict[str, str] = {}
    for policy in ("G_any", "G_top"):
        expert = choose_route(policy, direct, orders["A"])
        selected[policy] = expert
        mrr[policy], ranks[policy] = mrr[expert], ranks[expert]
    supported = np.flatnonzero(direct > 0.0)
    answer_positions = np.flatnonzero(np.asarray(ids, str) == str(identity))
    answer_has_direct = bool(len(answer_positions) and direct[int(answer_positions[0])] > 0.0)
    return {
        "identity": str(identity), "regime": str(regime), "detail": dict(detail),
        "mrr": mrr, "rank": ranks, "route": selected,
        "candidate_count": int(len(ids)), "positive_direct_candidates": int(len(supported)),
        "answer_has_positive_direct": answer_has_direct,
        "top_a_has_positive_direct": bool(len(ids) and direct[int(orders["A"][0])] > 0.0),
    }


def bootstrap_delta(left: np.ndarray, right: np.ndarray, *, seed: int, resamples: int) -> dict[str, float]:
    """Shared identity bootstrap used for diagnostic (not selection) intervals."""
    if left.shape != right.shape or left.ndim != 1 or not len(left):
        raise Exp005Error("paired bootstrap needs aligned nonempty identity vectors")
    generator = np.random.default_rng(seed)
    delta = right - left
    indices = generator.integers(0, len(delta), size=(resamples, len(delta)))
    draws = delta[indices].mean(axis=1)
    return {"delta_mrr_at_25": float(delta.mean()), "low": float(np.quantile(draws, .025)), "high": float(np.quantile(draws, .975))}
