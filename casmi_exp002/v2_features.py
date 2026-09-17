"""Pinned v2 25-column ranking feature schema.

The numerical transformations are transcribed from the preserved full-v2
notebook.  It intentionally accepts evidence vectors as inputs so candidate
construction/exclusions remain outside this pure, answer-free function.
"""
from __future__ import annotations

import numpy as np


N_FEATURES = 25


def _rank_norm(values: np.ndarray) -> np.ndarray:
    order = np.argsort(-values, kind="mergesort")
    ranks = np.empty(len(values), dtype=np.float32)
    ranks[order] = np.arange(len(values), dtype=np.float32)
    return ranks / max(1, len(values) - 1)


def _z(values: np.ndarray) -> np.ndarray:
    sd = float(values.std())
    return (values - values.mean()) / sd if sd > 1e-9 else np.zeros_like(values)


def rank_features(
    candidate_fingerprints: np.ndarray,
    direct_library: np.ndarray,
    analogue_fingerprints: np.ndarray | None,
    analogue_similarity: np.ndarray,
    model_logits: np.ndarray,
    fragment_score: np.ndarray,
) -> np.ndarray:
    """Return the fixed, full v2 25-feature matrix.

    No candidate source, answer identity, formula, or mass-residual feature is
    accepted.  All ranks, maxima, and z-scores are computed on the complete
    admitted candidate list before callers sample training negatives.
    """
    cf = np.asarray(candidate_fingerprints, np.float32)
    nc = len(cf)
    if cf.ndim != 2 or np.asarray(model_logits).shape != (cf.shape[1],):
        raise ValueError("Candidate fingerprints/logits have incompatible shapes")
    lv = np.asarray(direct_library, np.float32)
    fr = np.asarray(fragment_score, np.float32)
    if lv.shape != (nc,) or fr.shape != (nc,):
        raise ValueError("Per-candidate evidence has incompatible shape")
    cs = cf.sum(1)
    lvmax = float(lv.max()) if nc else 0.0
    if analogue_fingerprints is not None and len(analogue_similarity):
        af = np.asarray(analogue_fingerprints, np.float32)
        w = np.clip(np.asarray(analogue_similarity, np.float32), 0, None)
        if af.ndim != 2 or af.shape[1] != cf.shape[1] or len(af) != len(w):
            raise ValueError("Analogue evidence has incompatible shape")
        asum = af.sum(1)
        inter = cf @ af.T
        tan = inter / (cs[:, None] + asum[None, :] - inter + 1e-9)
        wp = w**3.0
        analogue = (tan * wp[None, :]).max(1)
        analogue_linear = (tan * w[None, :]).max(1)
        best_tan = tan.max(1)
        top_tan = tan[:, 0]
        mean_tan = (tan * wp[None, :]).sum(1) / (wp.sum() + 1e-9)
        top_sim = float(w[0])
    else:
        analogue = analogue_linear = best_tan = top_tan = mean_tan = np.zeros(nc, np.float32)
        top_sim = 0.0
    analogue_max = float(analogue.max()) if nc else 0.0
    raw = cf @ np.asarray(model_logits, np.float32)
    corrected = raw / np.sqrt(np.maximum(cs, 1.0))
    return np.column_stack([
        lv, _rank_norm(lv), np.full(nc, lvmax), lv - lvmax, (lv > 0).astype(np.float32),
        analogue, _rank_norm(analogue), np.full(nc, analogue_max), analogue - analogue_max,
        analogue_linear, best_tan, top_tan, mean_tan, np.full(nc, top_sim),
        np.full(nc, np.log(max(nc, 1))),
        _z(raw), _rank_norm(raw), raw - raw.max(), _z(corrected), _rank_norm(corrected),
        (raw == raw.max()).astype(np.float32),
        fr, _rank_norm(fr), fr - fr.max(), _z(fr),
    ]).astype(np.float32)
