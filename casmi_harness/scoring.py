"""Scoring. `official_mrr` runs the pinned official scorer notebook code; `fast_mrr` is the key-based equivalent
(checked against the official one in tests). Bootstrap intervals over molecules."""
from __future__ import annotations
import hashlib, json, types
import numpy as np, pandas as pd
from . import paths

SCORER_SHA256 = None  # filled at first load; tests compare against the recorded hash in manifests

def _load_official():
    nb = json.load(open(paths.SCORER_NB))
    src = "".join(next(c["source"] for c in nb["cells"] if c["cell_type"] == "code"))
    mod = types.ModuleType("official_scorer"); exec(compile(src, "official_scorer", "exec"), mod.__dict__)
    return mod, hashlib.sha256(open(paths.SCORER_NB, "rb").read()).hexdigest()

_OFF = None
def official():
    global _OFF
    if _OFF is None: _OFF = _load_official()
    return _OFF

def official_mrr(truth_smiles: dict, ranked_smiles: dict, max_rank=25) -> float:
    """truth_smiles: qid -> answer SMILES (stereo-stripped); ranked_smiles: qid -> list of SMILES (best first)."""
    mod, _ = official()
    sol = pd.DataFrame({"molecule_id": list(truth_smiles), "smiles": list(truth_smiles.values())})
    sub = pd.DataFrame({"molecule_id": list(truth_smiles), "smiles": [";".join(ranked_smiles.get(q, [])[:max_rank]) or "C" for q in truth_smiles]})
    return mod.score(sol, sub, "molecule_id", max_rank=max_rank)

def reciprocal_ranks(truth_keys, ranked_keys, max_rank=25):
    """Per-query reciprocal rank (0 if truth not in top max_rank)."""
    out = np.zeros(len(truth_keys))
    for i, (t, r) in enumerate(zip(truth_keys, ranked_keys)):
        r = list(r)[:max_rank]
        if t in r: out[i] = 1.0 / (r.index(t) + 1)
    return out

def fast_mrr(truth_keys, ranked_keys, max_rank=25): return float(reciprocal_ranks(truth_keys, ranked_keys, max_rank).mean())

def bootstrap_ci(values, n=2000, seed=0, alpha=0.05):
    v = np.asarray(values, dtype=float)
    if len(v) == 0: return (float("nan"),) * 3
    rng = np.random.default_rng(seed)
    idx = rng.integers(0, len(v), size=(n, len(v)))
    means = v[idx].mean(1)
    return float(v.mean()), float(np.quantile(means, alpha / 2)), float(np.quantile(means, 1 - alpha / 2))

def hit_at(truth_keys, ranked_keys, k):
    return float(np.mean([t in list(r)[:k] for t, r in zip(truth_keys, ranked_keys)]))

def full_rank(truth_key, ranked_keys):
    r = list(ranked_keys)
    return r.index(truth_key) + 1 if truth_key in r else None
