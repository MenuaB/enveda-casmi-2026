"""Pure scoring logic shared by local checks and the deployment notebook."""

from __future__ import annotations

from collections.abc import Iterable, Sequence

import numpy as np


def greedy_peak_cosine(
    predicted_mz: Sequence[float],
    predicted_intensity: Sequence[float],
    observed_mz: Sequence[float],
    observed_intensity: Sequence[float],
    precursor_mz: float,
    tolerance_da: float = 0.01,
    precursor_exclusion_da: float = 0.01,
) -> float:
    """One-to-one greedy maximum-product cosine after square-root scaling."""
    pmz = np.asarray(predicted_mz, dtype=np.float64)
    pit = np.asarray(predicted_intensity, dtype=np.float64)
    omz = np.asarray(observed_mz, dtype=np.float64)
    oit = np.asarray(observed_intensity, dtype=np.float64)
    if pmz.shape != pit.shape or omz.shape != oit.shape:
        raise ValueError("m/z and intensity arrays must have matching shapes")
    pk = np.isfinite(pmz) & np.isfinite(pit) & (pit > 0) & (
        np.abs(pmz - precursor_mz) > precursor_exclusion_da
    )
    ok = np.isfinite(omz) & np.isfinite(oit) & (oit > 0) & (
        np.abs(omz - precursor_mz) > precursor_exclusion_da
    )
    pmz, pit, omz, oit = pmz[pk], np.sqrt(pit[pk]), omz[ok], np.sqrt(oit[ok])
    pn = float(np.linalg.norm(pit))
    on = float(np.linalg.norm(oit))
    if pn == 0 or on == 0:
        return 0.0
    pairs = []
    for i, mass in enumerate(pmz):
        for j in np.flatnonzero(np.abs(omz - mass) <= tolerance_da):
            pairs.append((float(pit[i] * oit[j]), i, int(j)))
    pairs.sort(key=lambda item: (-item[0], item[1], item[2]))
    used_p: set[int] = set()
    used_o: set[int] = set()
    dot = 0.0
    for product, i, j in pairs:
        if i not in used_p and j not in used_o:
            used_p.add(i)
            used_o.add(j)
            dot += product
    return dot / (pn * on)


def aggregate_state_scores(values: Iterable[tuple[tuple[str, str], float]]) -> float | None:
    """Average views inside adduct/instrument state, then average states."""
    by_state: dict[tuple[str, str], list[float]] = {}
    for state, value in values:
        if np.isfinite(value):
            by_state.setdefault(state, []).append(float(value))
    if not by_state:
        return None
    return float(np.mean([np.mean(group) for group in by_state.values()]))


def rerank_supported_positions(
    baseline: Sequence[int],
    learned_scores: dict[int, float],
    rrf_k: float = 10.0,
    learned_weight: float = 0.25,
) -> list[int]:
    """RRF-rerank supported candidates without moving unsupported positions."""
    out = list(baseline)
    supported_positions = [i for i, candidate in enumerate(out) if candidate in learned_scores]
    if len(supported_positions) < 2:
        return out
    candidates = [out[i] for i in supported_positions]
    values = np.asarray([learned_scores[candidate] for candidate in candidates], dtype=float)
    if not np.isfinite(values).all() or np.all(values == values[0]):
        return out
    learned_order = sorted(range(len(candidates)), key=lambda i: (-values[i], i))
    learned_rank = {candidates[index]: rank for rank, index in enumerate(learned_order, 1)}
    scores = {
        candidate: (1.0 - learned_weight) / (rrf_k + base_rank)
        + learned_weight / (rrf_k + learned_rank[candidate])
        for base_rank, candidate in enumerate(candidates, 1)
    }
    reranked = sorted(candidates, key=lambda candidate: (-scores[candidate], candidates.index(candidate)))
    for position, candidate in zip(supported_positions, reranked):
        out[position] = candidate
    return out


def unique_by_key(candidates: Sequence[int], keys: Sequence[str], limit: int | None = None) -> list[int]:
    """Stable identity deduplication used before shortlist truncation."""
    out: list[int] = []
    seen: set[str] = set()
    for candidate in candidates:
        key = str(keys[candidate])
        if key in seen:
            continue
        seen.add(key)
        out.append(int(candidate))
        if limit is not None and len(out) == limit:
            break
    return out

