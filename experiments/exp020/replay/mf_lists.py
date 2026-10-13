"""EXP020 C: the Mirror-first lists of BENCH molecules from the candidate sets (b2) and the per-spectrum forward scores (b4).

mf_state(tag, mids, a, b, agg, n)  ->  {molecule_id: dict(
        all=dict(smiles, keys, score, in_pool),        # top-K over every scored candidate (pool and non-pool)
        nonpool=dict(smiles, keys, score),             # top-25 non-pool candidates (the PubChem channel's population)
        fwd={smiles: mean forward score},              # forward score of every scored candidate in the top-K lists (for the GL slot of the replay)
        n_scored, n_sp)}
Label-free: nothing here reads a truth.
"""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1] / "exp020/scripts"))
import b5_combine as B5  # noqa: E402

KALL = 60


def mf_one(d: pd.DataFrame, a: float, b: float, agg: str, n: int, k_all: int = KALL, k_np: int = 25) -> dict:
    d = d[d.pre_rank < n]
    if not len(d):
        return {}
    if agg == "nofwd":          # ablation: the same candidate set and fingerprint/prior terms, no forward-model evidence in the ordering
        fwd = np.zeros(len(d))
    else:
        fwd = B5.z(d["fwd_" + agg].to_numpy(float)) if d["fwd_" + agg].notna().any() else np.zeros(len(d))
    s = fwd + a * B5.z(d["pop"].to_numpy(float)) + b * B5.z(d["fz"].to_numpy(float))
    o = np.argsort(-s, kind="stable")
    top = o[:k_all]
    nonpool = o[~d.in_pool.to_numpy()[o]][:k_np]
    f = d["fwd_mean"].to_numpy(float)
    out = dict(all=dict(smiles=d.smiles.to_numpy()[top].tolist(), keys=d.key.to_numpy()[top].tolist(), score=s[top].tolist(), in_pool=d.in_pool.to_numpy()[top].tolist()),
               nonpool=dict(smiles=d.smiles.to_numpy()[nonpool].tolist(), keys=d.key.to_numpy()[nonpool].tolist(), score=s[nonpool].tolist()),
               fwd={sm: float(v) for sm, v in zip(d.smiles.to_numpy()[np.union1d(top, nonpool)], f[np.union1d(top, nonpool)]) if np.isfinite(v)},
               n_scored=int(len(d)), n_sp=int(d.n_sp.iat[0]), has_fwd=bool(d["fwd_mean"].notna().any()))
    return out


def mf_state(tag: str, mids, a: float, b: float, agg: str, n: int, two_step_x: int = 0, max_spectra: int = 0) -> dict:
    out = {}
    for m in mids:
        d = B5.load_molecule(m, tag, two_step_x, max_spectra)
        if d is None:
            continue
        r = mf_one(d, a, b, agg, n)
        if r:
            out[m] = r
    return out
