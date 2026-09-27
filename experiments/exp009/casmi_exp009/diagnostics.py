"""Full-denominator ranking diagnostics for frozen EXP009 comparisons."""

from __future__ import annotations

from collections.abc import Sequence

import numpy as np


def reciprocal_ranks(ranks: Sequence[int | None], cutoff: int = 25) -> np.ndarray:
    """Convert one-based ranks to reciprocal credit, with missing/outside as zero."""
    out = np.zeros(len(ranks), dtype=float)
    for index, rank in enumerate(ranks):
        if rank is not None and 1 <= int(rank) <= cutoff:
            out[index] = 1.0 / int(rank)
    return out


def rank_metrics(ranks: Sequence[int | None], cutoff: int = 25) -> dict[str, float | int]:
    """Return molecule-level metrics over every supplied query."""
    values = reciprocal_ranks(ranks, cutoff)
    numeric = np.asarray([cutoff + 1 if rank is None else int(rank) for rank in ranks])
    return {
        "queries": len(ranks),
        "mrr_at_25": float(values.mean()) if len(values) else 0.0,
        "top1": float(np.mean(numeric <= 1)) if len(numeric) else 0.0,
        "top5": float(np.mean(numeric <= 5)) if len(numeric) else 0.0,
        "top25": float(np.mean(numeric <= cutoff)) if len(numeric) else 0.0,
        "missing_or_over_25": int(np.sum(numeric > cutoff)),
    }


def paired_delta(
    baseline_ranks: Sequence[int | None],
    challenger_ranks: Sequence[int | None],
    *,
    seed: int = 41,
    resamples: int = 5000,
) -> dict[str, float | int]:
    """Paired identity bootstrap for challenger minus baseline MRR@25."""
    before = reciprocal_ranks(baseline_ranks)
    after = reciprocal_ranks(challenger_ranks)
    if before.shape != after.shape or not len(before):
        raise ValueError("paired rank vectors must have the same nonzero length")
    delta = after - before
    generator = np.random.default_rng(seed)
    draws = np.empty(resamples, dtype=float)
    for start in range(0, resamples, 256):
        stop = min(start + 256, resamples)
        indices = generator.integers(0, len(delta), size=(stop - start, len(delta)))
        draws[start:stop] = delta[indices].mean(axis=1)
    return {
        "delta_mrr_at_25": float(delta.mean()),
        "ci95_low": float(np.quantile(draws, 0.025)),
        "ci95_high": float(np.quantile(draws, 0.975)),
        "improved": int(np.sum(delta > 0)),
        "worsened": int(np.sum(delta < 0)),
        "tied": int(np.sum(delta == 0)),
        "queries": len(delta),
    }
