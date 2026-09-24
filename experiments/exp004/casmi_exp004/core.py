"""Small immutable-artifact and factorial helpers for EXP004.

This module deliberately has no model or query labels in its deployment-facing
helpers.  Formula access is confined to ``sample_training_rows``.
"""
from __future__ import annotations

import hashlib
import json
from pathlib import Path
from typing import Iterable, Sequence

import numpy as np


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for block in iter(lambda: handle.read(1 << 20), b""):
            digest.update(block)
    return digest.hexdigest()


def stable_hash(value: str) -> int:
    return int.from_bytes(hashlib.sha256(value.encode()).digest()[:8], "big")


def atomic_json(path: Path, payload: object) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_suffix(path.suffix + ".tmp")
    temporary.write_text(json.dumps(payload, indent=2, sort_keys=True, default=str) + "\n")
    temporary.replace(path)


def average_tie_quality(values: Sequence[float]) -> np.ndarray:
    """Return EXP004 q values, exactly including constant/singleton behaviour."""
    value = np.asarray(values, dtype=float)
    n = len(value)
    if n <= 1 or not np.isfinite(value).all() or np.all(value == value[0]):
        return np.zeros(n, dtype=np.float32)
    # Stable sorted equality groups define average ranks, independent of candidate ID.
    order = np.argsort(-value, kind="mergesort")
    ranked = value[order]
    ranks = np.empty(n, dtype=np.float64)
    start = 0
    while start < n:
        stop = start + 1
        while stop < n and ranked[stop] == ranked[start]:
            stop += 1
        ranks[order[start:stop]] = (start + stop - 1) / 2.0
        start = stop
    return (1.0 - ranks / (n - 1)).astype(np.float32)


def agreement_features(base: np.ndarray) -> np.ndarray:
    """Append the three frozen full-list agreement products to 25 shared columns."""
    x = np.asarray(base, dtype=np.float32)
    if x.ndim != 2 or x.shape[1] != 25:
        raise ValueError("EXP004 agreement requires exactly the shared 25-column matrix")
    # These columns are direct score, analogue-power score, and raw fingerprint score.
    direct, analogue, fingerprint = (average_tie_quality(x[:, col]) for col in (0, 5, 15))
    return np.column_stack((x, direct * analogue, direct * fingerprint, analogue * fingerprint)).astype(np.float32)


def _formula(smiles: str) -> str | None:
    try:
        from rdkit import Chem
        from rdkit.Chem.rdMolDescriptors import CalcMolFormula
        mol = Chem.MolFromSmiles(str(smiles))
        return CalcMolFormula(mol) if mol is not None else None
    except (ImportError, RuntimeError, TypeError, ValueError):
        return None


def sample_training_rows(*, identity: str, regime: str, candidate_ids: Sequence[object], base: np.ndarray,
                         candidate_smiles: Sequence[object], formula_preferred: bool, seed: int) -> tuple[np.ndarray, dict[str, object]]:
    """Frozen 16-hard/16-uniform sample. Formula is intentionally training-only."""
    ids = np.asarray(candidate_ids, dtype=object)
    positive = np.flatnonzero(ids == identity)
    if len(positive) != 1:
        return np.empty(0, dtype=np.int64), {"reason": "answer_not_unique_or_absent"}
    negatives = np.flatnonzero(ids != identity)
    if not len(negatives):
        return np.empty(0, dtype=np.int64), {"reason": "no_negative"}
    # Raw fingerprint score is frozen column 15; canonical identity resolves ties.
    hard_order = sorted(negatives.tolist(), key=lambda i: (-float(base[i, 15]), str(ids[i])))
    answer_formula = _formula(str(candidate_smiles[int(positive[0])])) if formula_preferred else None
    preferred: list[int] = []
    if answer_formula:
        preferred = [i for i in hard_order if _formula(str(candidate_smiles[i])) == answer_formula]
    hard = preferred[:16]
    if len(hard) < 16:
        selected = set(hard)
        hard.extend(i for i in hard_order if i not in selected)
        hard = hard[:16]
    remaining = np.asarray([i for i in negatives if i not in set(hard)], dtype=np.int64)
    priorities = sorted(remaining.tolist(), key=lambda i: stable_hash(f"{seed}|{identity}|{regime}|uniform|{ids[i]}"))
    uniform = np.asarray(priorities[:16], dtype=np.int64)
    take = np.asarray([int(positive[0]), *hard, *uniform.tolist()], dtype=np.int64)
    return take, {"reason": "ok", "same_formula_available": bool(preferred), "same_formula_hard": min(16, len(preferred)),
                  "changed_vs_ordinary": None, "n_negatives": int(len(negatives))}


def paired_interval(left: Sequence[float], right: Sequence[float], *, seed: int, resamples: int, level: float = 0.95) -> dict[str, float]:
    a, b = np.asarray(left, float), np.asarray(right, float)
    if a.shape != b.shape or a.ndim != 1 or not len(a):
        raise ValueError("paired interval requires aligned nonempty identity vectors")
    difference = b - a
    generator = np.random.default_rng(seed)
    # Chunked generation avoids a needless 5,000 x 512 allocation in stage summaries.
    draws = np.empty(resamples, dtype=float)
    for i in range(resamples):
        draws[i] = difference[generator.integers(0, len(difference), len(difference))].mean()
    alpha = (1 - level) / 2
    return {"delta_mrr_at_25": float(difference.mean()), "low": float(np.quantile(draws, alpha)), "high": float(np.quantile(draws, 1 - alpha))}
