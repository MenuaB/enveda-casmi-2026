"""Exact C inference applied to the frozen B/G notebook's in-memory objects."""
from __future__ import annotations

import math
from typing import Any

import numpy as np

try:  # The notebook materializes this exact source as exp010_ordering.py.
    from exp010_ordering import c_order
except ModuleNotFoundError:  # Local unit tests import the package directly.
    from .scoring import c_order


FEATURES = (
    "b_rank", "g_rank", "b_score", "b_score_minus_max", "b_fp_ranker_score",
    "b_analogue_ranker_score", "candidate_direct", "query_max_direct", "baseline_fragment",
    "cosine_e10", "cosine_e20", "cosine_e40", "missing_e10", "missing_e20", "missing_e40",
    "g_cosine", "cosine_margin_other", "state_min", "state_max", "state_std",
    "mean_within_state_view_std", "observed_matched_peak_fraction",
    "observed_matched_intensity_fraction", "predicted_matched_intensity_fraction",
    "observed_high_mass_matched_intensity_fraction", "supported_view_fraction",
    "log1p_view_count", "log1p_state_count", "positive_view_fraction", "inferred_neutral_mass",
)
OPTIONAL = {"cosine_e10", "cosine_e20", "cosine_e40"}


def _unique_order(candidates: np.ndarray, scores: np.ndarray, keys: np.ndarray) -> list[int]:
    output: list[int] = []
    seen: set[str] = set()
    for candidate in candidates[np.argsort(-scores, kind="mergesort")]:
        key = str(keys[int(candidate)])
        if key not in seen:
            seen.add(key)
            output.append(int(candidate))
    return output


def c_scores(
    recs: list[dict[str, Any]],
    b_scores: dict[str, np.ndarray],
    g_scores: dict[str, np.ndarray],
    fp_scores: dict[str, np.ndarray],
    analogue_scores: dict[str, np.ndarray],
    evidence: dict[str, dict[int, dict[str, float]]],
    pool: dict[str, np.ndarray],
    model: Any,
    selected_trees: int,
) -> tuple[dict[str, np.ndarray], dict[str, int]]:
    """Return dense candidate scores whose stable order is frozen C exactly."""
    output: dict[str, np.ndarray] = {}
    changed_rows = changed_top1 = fallbacks = 0
    keys = pool["keys"]
    for rec in recs:
        mid = str(rec["mid"])
        candidates = np.asarray(rec["cand"], dtype=np.int64)
        b_order = _unique_order(candidates, b_scores[mid], keys)
        # This is the actual frozen parent G output, not a second approximation.
        g_order = _unique_order(candidates, g_scores[mid], keys)
        raw_position = {int(candidate): index for index, candidate in enumerate(candidates)}
        b_position = {candidate: index + 1 for index, candidate in enumerate(b_order)}
        g_position = {candidate: index + 1 for index, candidate in enumerate(g_order)}
        maximum = float(np.max(b_scores[mid])) if len(candidates) else 0.0
        states = len(set(zip(rec.get("adducts", []), rec.get("instruments", []))))
        modes = np.asarray(rec.get("modes", []))
        positive_fraction = float(np.mean(modes > 0)) if len(modes) else 0.0
        candidate_features: dict[int, dict[str, float]] = {}
        supported: list[int] = []
        for candidate in b_order[:32]:
            index = raw_position[candidate]
            values = evidence.get(mid, {}).get(candidate)
            feature = {name: float("nan") for name in FEATURES}
            feature.update({
                "b_rank": float(b_position[candidate]),
                "g_rank": float(g_position.get(candidate, len(g_order) + 1)),
                "b_score": float(b_scores[mid][index]),
                "b_score_minus_max": float(b_scores[mid][index] - maximum),
                "b_fp_ranker_score": float(fp_scores[mid][index]),
                "b_analogue_ranker_score": float(analogue_scores[mid][index]),
                "candidate_direct": float(rec["lib"][index]),
                "query_max_direct": float(np.max(rec["lib"])) if len(rec["lib"]) else 0.0,
                "baseline_fragment": float(rec["frag"][index]),
                "log1p_view_count": math.log1p(len(rec.get("specs", []))),
                "log1p_state_count": math.log1p(states),
                "positive_view_fraction": positive_fraction,
                "inferred_neutral_mass": float(rec.get("target", float("nan"))),
            })
            if values:
                feature.update(values)
                feature.update({
                    "missing_e10": float(not np.isfinite(feature["cosine_e10"])),
                    "missing_e20": float(not np.isfinite(feature["cosine_e20"])),
                    "missing_e40": float(not np.isfinite(feature["cosine_e40"])),
                })
            candidate_features[candidate] = feature
            if values and all(np.isfinite(feature[name]) for name in FEATURES if name not in OPTIONAL):
                supported.append(candidate)
        predictions: dict[str, float] = {}
        if supported:
            matrix = np.asarray([[candidate_features[item][name] for name in FEATURES] for item in supported], dtype=np.float32)
            values = model.predict(matrix, iteration_range=(0, selected_trees))
            predictions = {str(keys[item]): float(value) for item, value in zip(supported, values, strict=True)}
        c_order_ids, reason = c_order(
            [str(keys[item]) for item in g_order],
            [str(keys[item]) for item in supported],
            predictions,
            b_order=[str(keys[item]) for item in b_order],
        )
        if reason != "reranked":
            fallbacks += 1
        g_by_key = {str(keys[item]): item for item in g_order}
        c_order_indices = [g_by_key[key] for key in c_order_ids]
        rank = {candidate: len(c_order_indices) - index for index, candidate in enumerate(c_order_indices)}
        if set(rank) != set(candidates.tolist()):
            raise RuntimeError("C order no longer covers the frozen candidate list")
        output[mid] = np.asarray([rank[int(candidate)] for candidate in candidates], dtype=float)
        changed_rows += c_order_indices != g_order
        changed_top1 += bool(c_order_indices) and c_order_indices[0] != g_order[0]
    return output, {"changed_rows": changed_rows, "changed_top1": changed_top1, "fallback_rows": fallbacks}
