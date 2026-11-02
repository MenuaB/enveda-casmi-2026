"""EXP027 Part Q/M/I: shared helpers for reading a finished A0 run on a proxy set (labels are used for scoring only; identity bootstraps; official keys)."""
from __future__ import annotations

import pickle
import sys
from functools import lru_cache
from multiprocessing import Pool
from pathlib import Path

import numpy as np
import pandas as pd

REPO = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(REPO))
from casmi_harness.identity import official_key  # noqa: E402

D = Path("/mnt/weka/mbedrosian/data/enveda-casmi-2026")
D27 = D / "CASMI_Experiment_027"
PROXY = D27 / "proxy"
BANDS = [("hi", 0.9, 9.0), ("mid", 0.7, 0.9), ("weak", -9.0, 0.7)]


def _key(s):
    return official_key(s, timeout_s=5)


def keys_of(smiles, workers=8):
    """official keys of a list of SMILES (None for unparseable), cached across calls in this process."""
    todo = sorted({s for s in smiles if s not in _CACHE})
    if todo:
        with Pool(workers) as p:
            for s, k in zip(todo, p.map(_key, todo, chunksize=64)):
                _CACHE[s] = k
    return [_CACHE[s] for s in smiles]


_CACHE: dict = {}


def load_proxy(name: str) -> dict:
    """name in npx | cat2abs. -> test (spectra), truth (molecule_id -> key, smiles), strata (set, origin, cluster, adduct_group ...)."""
    d = PROXY / name
    lab = pd.read_parquet(d / "labels.parquet").set_index("molecule_id")
    st = pd.read_parquet(d / "strata.parquet").set_index("molecule_id")
    if "cluster" not in st:
        st["cluster"] = st.truth_key
    return {"test": pd.read_parquet(d / "test.parquet"), "truth_key": lab.truth_key.to_dict(), "truth_smiles": lab.truth_smiles.to_dict(), "strata": st}


def read_submission(path: Path) -> dict:
    sub = pd.read_csv(path)
    return {m: str(s).split(";") for m, s in zip(sub.molecule_id, sub.smiles)}


def read_dump(run: Path) -> dict:
    return pickle.load(open(run / "exp025_stage_dump.pkl", "rb"))


def lib_max(dump: dict, mid: str) -> float:
    b = dump["BASE"].get(mid)
    return float(b[2]) if b is not None and len(b) > 2 and b[2] is not None else float("nan")


def band(x: float) -> str:
    if not np.isfinite(x):
        return "nan"
    for name, lo, hi in BANDS:
        if lo <= x < hi:
            return name
    return "nan"


def rr_of(rows: dict, truth_key: dict, mids=None, workers=8) -> pd.Series:
    """reciprocal rank@25 per molecule from SMILES rows (first occurrence of each official key counts; the official scorer skips repeats)."""
    mids = list(mids if mids is not None else truth_key)
    flat = [s for m in mids for s in rows.get(m, [])[:25]]
    ks = keys_of(flat, workers)
    out, pos = {}, 0
    for m in mids:
        n = len(rows.get(m, [])[:25])
        seen, rank = [], 0
        for k in ks[pos:pos + n]:
            if k is None or k in seen:
                continue
            seen.append(k)
            if k == truth_key[m]:
                rank = len(seen)
                break
        out[m] = 1.0 / rank if rank else 0.0
        pos += n
    return pd.Series(out)


def cluster_bootstrap(values: pd.Series, clusters: pd.Series, n=1000, seed=27, alpha=0.05):
    """mean and percentile interval resampling identity clusters (every query of a cluster moves together)."""
    g = pd.DataFrame({"v": values, "c": clusters.reindex(values.index)}).groupby("c").v.agg(["sum", "count"])
    rng = np.random.default_rng(seed)
    idx = rng.integers(0, len(g), size=(n, len(g)))
    s, c = g["sum"].to_numpy(), g["count"].to_numpy()
    means = s[idx].sum(1) / c[idx].sum(1)
    return float(values.mean()), float(np.quantile(means, alpha / 2)), float(np.quantile(means, 1 - alpha / 2))


def paired_cluster_bootstrap(a: pd.Series, b: pd.Series, clusters: pd.Series, n=1000, seed=27, alpha=0.05):
    """mean(b - a) with an identity-cluster percentile interval (paired)."""
    return cluster_bootstrap(b - a.reindex(b.index), clusters, n, seed, alpha)
