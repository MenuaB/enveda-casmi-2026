"""Study design: NP-likeness threshold, scaffold folds, key twins, panels. Pure functions over the structure/spectra tables."""
from __future__ import annotations
import hashlib
import numpy as np, pandas as pd

QUERY_MASS = (157.0, 1159.0)

def h32(s: str) -> int:
    return int.from_bytes(hashlib.sha256(s.encode()).digest()[:4], "big")

def np_threshold(st: pd.DataFrame):
    """Pick the NP-likeness cutoff by maximising Youden J between NP-database members (positives) and structures from
    the synthetic Enamine-style Enveda-180 population that are in no NP database (negatives). Returns (thr, stats)."""
    member = (st.in_coconut_2026 | st.in_lotus_2022 | st.in_npatlas).fillna(False).to_numpy()
    neg = (~member) & st.sources.str.contains("enveda-180") & ~st.sources.str.contains("np-examples")
    s = st.np_likeness.to_numpy()
    pos_s = s[member & ~np.isnan(s)]; neg_s = s[neg.to_numpy() & ~np.isnan(s)]
    grid = np.linspace(-3, 3, 241)
    J = [(pos_s >= t).mean() - (neg_s >= t).mean() for t in grid]
    # D-015: smallest threshold with false-positive rate <= 1% on the synthetic (Enamine-style) negatives; Youden's J alone (-0.52) admitted 6% of them.
    ok = [k for k, t in enumerate(grid) if (neg_s >= t).mean() <= 0.0105]
    i = ok[0] if ok else int(np.argmax(J))
    return float(grid[i]), dict(n_pos=int(len(pos_s)), n_neg=int(len(neg_s)), sens=float((pos_s >= grid[i]).mean()), fpr=float((neg_s >= grid[i]).mean()), J=float(J[i]))

def assign_folds(group_keys: pd.Series, sizes: pd.Series | None, n_folds=5, acyclic_fallback: pd.Series | None = None):
    """Deterministic size-balanced grouping. group_keys: group label per structure ('' / None -> hashed by fallback key)."""
    g = group_keys.copy()
    if acyclic_fallback is not None:
        miss = g.isna() | (g == "")
        g[miss] = "acyc:" + acyclic_fallback[miss]
    sz = g.value_counts()
    order = sorted(sz.index, key=lambda x: (-sz[x], h32(str(x))))
    load = np.zeros(n_folds); fold_of = {}
    for grp in order:
        if str(grp).startswith("acyc:"):
            fold_of[grp] = h32(grp) % n_folds; load[fold_of[grp]] += sz[grp]; continue
        f = int(np.argmin(load)); fold_of[grp] = f; load[f] += sz[grp]
    return g.map(fold_of).astype(int)

def key_twins(meta: pd.DataFrame) -> dict:
    """Union-find over official_key <-> shipped_key14 links. Returns key -> component id (only for keys in a link)."""
    parent = {}
    def find(x):
        while parent.setdefault(x, x) != x:
            parent[x] = parent[parent[x]]; x = parent[x]
        return x
    d = meta[["official_key", "shipped_key14"]].dropna().drop_duplicates()
    for a, b in zip(d.official_key, d.shipped_key14):
        ra, rb = find(a), find(b)
        if ra != rb: parent[ra] = rb
    return {k: find(k) for k in list(parent)}
