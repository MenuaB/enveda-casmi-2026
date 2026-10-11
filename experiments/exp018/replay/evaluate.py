"""EXP018: score ranked lists on SHADOW with the official identity, per stratum, with paired bootstrap CIs.

Labels are read only here, never by a pipeline. Identity: stereo-strip -> RDKit 2026.03.3 tautomer canonical -> InChIKey14
(`casmi_harness.identity.official_key`). Reciprocal rank is the first position of the truth key in the submitted list
(max 25); `scoring.official_mrr` (the pinned official scorer notebook) is run alongside as a parity check.
"""

from __future__ import annotations

import pickle
from multiprocessing import Pool
from pathlib import Path

import numpy as np
import pandas as pd

from casmi_harness import identity, scoring

D18 = Path("/mnt/weka/mbedrosian/data/enveda-casmi-2026/CASMI_Experiment_018")
SHADOW = D18 / "shadow_v1"
CACHE = D18 / "cache/official_keys.pkl"
STRATA_AXES = ["source", "np_like", "stratum_truth", "polarity_stratum", "adduct_group", "mirror_seen", "half"]


def _key(s):
    return identity.official_key(s)


class KeyCache:
    """SMILES -> official key, persisted."""

    def __init__(self, path: Path = CACHE):
        self.path, self.map = path, {}
        if path.exists():
            self.map = pickle.load(open(path, "rb"))

    def fill(self, smiles, procs: int = 8) -> None:
        missing = sorted({s for s in smiles if s not in self.map})
        if missing:
            with Pool(procs) as pool:
                for s, k in zip(missing, pool.map(_key, missing, chunksize=256)):
                    self.map[s] = k
            self.path.parent.mkdir(parents=True, exist_ok=True)
            tmp = self.path.with_suffix(".tmp")
            pickle.dump(self.map, open(tmp, "wb"))
            tmp.replace(self.path)

    def __getitem__(self, s):
        if s not in self.map:
            self.map[s] = identity.official_key(s)
        return self.map[s]


def load_labels(shadow: Path = SHADOW) -> pd.DataFrame:
    lab = pd.read_parquet(shadow / "labels.parquet")
    st = pd.read_parquet(shadow / "strata.parquet")
    return lab.merge(st, on="molecule_id", how="left", validate="one_to_one")


def per_molecule_rr(lists: dict, labels: pd.DataFrame, kc: KeyCache, max_rank: int = 25) -> pd.DataFrame:
    """One row per labelled molecule: rr, rank (1-based, NaN if absent), n_listed, top1."""
    kc.fill([s for m in labels.molecule_id for s in lists.get(m, [])[:max_rank]])
    rows = []
    for mid, truth in zip(labels.molecule_id, labels.truth_key):
        lst = [s for s in lists.get(mid, [])[:max_rank]]
        keys = [kc[s] for s in lst]
        rank = keys.index(truth) + 1 if truth in keys else np.nan
        rows.append((mid, 0.0 if np.isnan(rank) else 1.0 / rank, rank, len(lst)))
    out = pd.DataFrame(rows, columns=["molecule_id", "rr", "rank", "n_listed"])
    out["top1"] = (out["rank"] == 1).astype(float)
    return out


def official_parity(lists: dict, labels: pd.DataFrame, max_rank: int = 25) -> dict:
    """The pinned official scorer on the same lists. Truth SMILES are the stored stereo-free structures."""
    truth = dict(zip(labels.molecule_id, labels.truth_smiles))
    ranked = {m: lists.get(m, [])[:max_rank] for m in truth}
    off = float(scoring.official_mrr(truth, ranked, max_rank=max_rank))
    return {"official_mrr": off}


def paired_bootstrap(diff: np.ndarray, clusters: np.ndarray | None = None, n: int = 10000, seed: int = 0, alpha: float = 0.05) -> dict:
    """Mean of per-molecule differences with a percentile CI; molecule-level, or cluster-level (scaffold) when clusters is given."""
    d = np.asarray(diff, dtype=float)
    if len(d) == 0:
        return {"mean": float("nan"), "lo": float("nan"), "hi": float("nan"), "n": 0}
    rng = np.random.default_rng(seed)
    if clusters is None:
        idx = rng.integers(0, len(d), size=(n, len(d)))
        means = d[idx].mean(1)
    else:
        codes, uniq = pd.factorize(pd.Series(clusters))
        sums = np.bincount(codes, weights=d, minlength=len(uniq))
        cnt = np.bincount(codes, minlength=len(uniq)).astype(float)
        pick = rng.integers(0, len(uniq), size=(n, len(uniq)))
        means = sums[pick].sum(1) / cnt[pick].sum(1)
    return {"mean": float(d.mean()), "lo": float(np.quantile(means, alpha / 2)), "hi": float(np.quantile(means, 1 - alpha / 2)), "n": int(len(d)),
            "p_le_0": float((means <= 0).mean())}


def mrr_table(df: pd.DataFrame, value: str = "rr", axes=STRATA_AXES, extra_masks: dict | None = None) -> pd.DataFrame:
    """MRR (mean of `value`) overall and per level of each stratum axis, with counts."""
    rows = [("all", "all", len(df), float(df[value].mean()))]
    for ax in axes:
        for lvl, g in df.groupby(ax):
            rows.append((ax, str(lvl), len(g), float(g[value].mean())))
    for name, mask in (extra_masks or {}).items():
        rows.append(("subset", name, int(mask.sum()), float(df.loc[mask, value].mean())))
    return pd.DataFrame(rows, columns=["axis", "level", "n", "mrr"])


def diff_table(a: pd.DataFrame, b: pd.DataFrame, strata: pd.DataFrame, axes=STRATA_AXES, extra_masks: dict | None = None,
               n: int = 5000, seed: int = 0, cluster_col: str | None = "scaffold") -> pd.DataFrame:
    """Per-stratum paired difference b - a (mean RR) with bootstrap CI. a, b: per_molecule_rr frames; strata: labels+strata frame."""
    m = strata.merge(a[["molecule_id", "rr"]].rename(columns={"rr": "rr_a"}), on="molecule_id").merge(
        b[["molecule_id", "rr"]].rename(columns={"rr": "rr_b"}), on="molecule_id")
    m["d"] = m.rr_b - m.rr_a
    rows = []

    def add(axis, level, sub):
        cl = None if cluster_col is None else sub[cluster_col].fillna("").where(sub[cluster_col].fillna("") != "", "acyc:" + sub.molecule_id).to_numpy()
        mol = paired_bootstrap(sub.d.to_numpy(), None, n=n, seed=seed)
        clu = paired_bootstrap(sub.d.to_numpy(), cl, n=n, seed=seed) if cl is not None and len(sub) > 1 else mol
        rows.append(dict(axis=axis, level=level, n=len(sub), mrr_a=float(sub.rr_a.mean()), mrr_b=float(sub.rr_b.mean()), diff=mol["mean"],
                         lo=mol["lo"], hi=mol["hi"], lo_cluster=clu["lo"], hi_cluster=clu["hi"]))

    add("all", "all", m)
    for ax in axes:
        for lvl, g in m.groupby(ax):
            add(ax, str(lvl), g)
    for name, mask in (extra_masks or {}).items():
        add("subset", name, m[m.molecule_id.isin(strata.molecule_id[mask.reindex(strata.index).fillna(False)])])
    return pd.DataFrame(rows)
