"""EXP027 Part M (M2): spectral twins among the training structures.

A pair of different identities (official key) with the same neutral formula and a train spectrum each, same adduct, whose cosine on sqrt-intensity vectors binned at 0.02 Da is >= 0.99.
Key twins of the harness (`structures.twin`, identity-convention duplicates of one structure) are never a pair. The proxy exclusions of prep_pools.py apply (no NPX identity or twin,
no CAT2 / ABS identity). Spectra with `flag_adduct_bad` are skipped. Output keeps, per structure, up to T_MAX twin keys by cosine.

    prep_twins.py --out DIR [--limit-groups N] [--workers 8]   -> DIR/twins.parquet, DIR/twins_manifest.json
"""
from __future__ import annotations

import argparse
import json
import sys
import time
from multiprocessing import Pool
from pathlib import Path

import numpy as np
import pandas as pd
import scipy.sparse as sp

REPO = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(REPO))
sys.path.insert(0, str(Path(__file__).resolve().parent))
from casmi_harness.packed import Packed  # noqa: E402
import prep_pools as PP  # noqa: E402

BIN, COS, T_MAX, BLOCK = 0.02, 0.99, 16, 1500
_P = {}


def _init():
    _P["packed"] = Packed()


def _vec(rows):
    pk = _P["packed"]
    ind, dat, ptr = [], [], [0]
    for r in rows:
        mz, it = pk.peaks(int(r))
        if len(mz) == 0:
            ptr.append(ptr[-1])
            continue
        b = np.round(np.asarray(mz) / BIN).astype(np.int64)
        w = np.sqrt(np.asarray(it, dtype=np.float64) / float(np.max(it)))
        ub, inv = np.unique(b, return_inverse=True)
        ww = np.zeros(len(ub))
        np.add.at(ww, inv, w)
        nrm = float(np.linalg.norm(ww)) or 1.0
        ind.append(ub)
        dat.append(ww / nrm)
        ptr.append(ptr[-1] + len(ub))
    n = len(rows)
    if not ind:
        return sp.csr_matrix((n, 1))
    return sp.csr_matrix((np.concatenate(dat), np.concatenate(ind), np.asarray(ptr)), shape=(n, int(max(x.max() for x in ind)) + 1))


def _group(job):
    """job = (rows, keys): cross-key pairs with cosine >= COS (max over the spectra of the two structures)."""
    rows, keys = job
    keys = np.asarray(keys)
    X = _vec(rows)
    best = {}
    for lo in range(0, X.shape[0], BLOCK):
        S = (X[lo:lo + BLOCK] @ X.T).tocoo()
        m = (S.data >= COS) & (keys[S.row + lo] != keys[S.col])
        for r, c, v in zip(S.row[m] + lo, S.col[m], S.data[m]):
            a, b = keys[r], keys[c]
            k = (a, b) if a < b else (b, a)
            if v > best.get(k, 0):
                best[k] = float(v)
    return [(a, b, v) for (a, b), v in best.items()]


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("--limit-groups", type=int, default=0)
    ap.add_argument("--workers", type=int, default=8)
    a = ap.parse_args()
    a.out.mkdir(parents=True, exist_ok=True)
    t0 = time.time()
    structs = pd.read_parquet(PP.STRUCTS, columns=["key", "twin", "is_np_examples"])
    bad, exinfo = PP.excluded_keys(pd.read_parquet(PP.STRUCTS, columns=["key", "smiles", "formula", "twin", "fold_scaffold", "is_np_examples", "n_spectra"]))
    pairs = structs.dropna(subset=["twin"])
    twin_set = {(min(k, t), max(k, t)) for k, t in zip(pairs.key, pairs.twin)}
    meta = pd.read_parquet(PP.PACKED_META.parent / "meta.parquet", columns=["source", "official_key", "formula", "adduct", "flag_adduct_bad"])
    meta["row"] = np.arange(len(meta))
    tm = meta[meta.source.str.startswith("train") & ~meta.flag_adduct_bad & ~meta.official_key.isin(bad)]
    groups = []
    for (f, ad), g in tm.groupby(["formula", "adduct"], sort=False):
        if g.official_key.nunique() >= 2:
            groups.append((len(g), g.row.to_numpy(), g.official_key.to_numpy()))
    groups.sort(key=lambda x: -x[0])
    if a.limit_groups:
        groups = groups[len(groups) // 2:][:a.limit_groups]
    print("spectra", len(tm), "groups with >=2 identities", len(groups), "largest", [g[0] for g in groups[:5]], f"{time.time() - t0:.0f}s", flush=True)
    res = []
    with Pool(a.workers, initializer=_init) as p:
        for i, r in enumerate(p.imap_unordered(_group, [(g[1], g[2]) for g in groups], chunksize=4)):
            res.extend(r)
            if i % 5000 == 0:
                print("groups done", i, len(res), f"{time.time() - t0:.0f}s", flush=True)
    df = pd.DataFrame(res, columns=["key_a", "key_b", "cos"])
    df = df[[(min(x, y), max(x, y)) not in twin_set for x, y in zip(df.key_a, df.key_b)]].drop_duplicates(["key_a", "key_b"])
    long = pd.concat([df.rename(columns={"key_a": "key", "key_b": "twin"}), df.rename(columns={"key_b": "key", "key_a": "twin"})[["key", "twin", "cos"]]])
    long = long.sort_values(["key", "cos"], ascending=[True, False])
    per = long.groupby("key").head(T_MAX).groupby("key").agg(twins=("twin", list), cos=("cos", list)).reset_index()
    per.to_parquet(a.out / "twins.parquet", index=False)
    man = {"exclusions": exinfo, "pairs": int(len(df)), "structures_with_twin": int(len(per)), "twins_per_structure": {"mean": float(per.twins.map(len).mean()), "median": float(per.twins.map(len).median())},
           "cosine_threshold": COS, "bin_da": BIN, "t_max": T_MAX, "limit_groups": a.limit_groups, "wall_s": round(time.time() - t0)}
    (a.out / "twins_manifest.json").write_text(json.dumps(man, indent=1))
    print(json.dumps(man, indent=1))


if __name__ == "__main__":
    main()
