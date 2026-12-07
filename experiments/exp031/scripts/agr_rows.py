"""EXP031 AGR-OWN: training rows for a ranker of OUR OWN for the analog channel (so that an own build can use the channel without the public ranker file).

The channel (public code, `analog_core.py`): library spectra one or two biotransformations away from the query -> the best parent structures by modified cosine ->
every product of the edit rules -> 15 features per product (+ 4 fingerprint features we leave empty) -> a LightGBM ranker. The public ranker file is a trained
model of unverified provenance; this script writes the rows a ranker of our own is trained on.

A query is a training molecule whose structure is masked in the library (`exclude_struct`: every library spectrum of the same structure), queried with its own
spectra in the public cell's scan order. Label of a product = it is the masked structure (first 14 characters of the InChIKey). Labels are used for training and
scoring only; no test data is read.

Panels:  np     the 250 natural products of the host's example library (`ingest_lib == 'enveda-np-examples'`)
         e180   N molecules of the host's large library (`enveda-180`, 182,941 molecules, which the channel's library leaves out, so they are held out by
                construction), in a seeded hash order
         other  N molecules of the other source libraries (the source with the most spectra per molecule, at least two spectra), in a seeded hash order;
                molecules of the two host libraries are left out

Draws: a test molecule comes with about three spectra, a library molecule often with dozens. Draw 0 of a molecule is the public cell's query (its scans by base
peak, the first six count); each further draw is a seeded random subset of two to four of its scans in the same order. A draw is one ranking group (`qid`);
the folds of the trainer are by molecule.

    agr_rows.py --panel np|e180|other --module-dir DIR(pinned files) --lib-prefix DIR/analog_lib --train FILE --out DIR [--n 2000] [--seed 1] [--parents 32]
                [--draws 1] [--workers 8] [--pylib DIR] [--limit N]

Writes OUT/<panel>_rows.parquet (one row per product: key, ik14, label, the 15 features, `pub` = the public ranker's score without fingerprint features, kept for
the comparison and for the score scale only), OUT/<panel>_info.parquet (one row per query) and OUT/<panel>.json. The pinned module is public code: imported from a
private copy, as the notebook does it. CPU; one process per worker, numerical libraries on one thread.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import shutil
import sys
import time
from pathlib import Path

for _v in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS", "NUMEXPR_NUM_THREADS", "NUMBA_NUM_THREADS"):
    os.environ.setdefault(_v, "1")
import numpy as np
import pandas as pd

HOST = {"np": "enveda-np-examples", "e180": "enveda-180"}
COLS = ["ingest_lib", "inchikey14", "normalized_smiles", "adduct", "precursor_mz", "ms2_mzs", "ms2_normalized_intensities", "base_peak_intensity"]
G = {}


def pick(train: str, panel: str, n: int, seed: int) -> pd.DataFrame:
    if panel in HOST:                                   # the whole panel, or its first n molecules in a seeded hash order (enveda-180 holds 182,941 molecules)
        keys = sorted(set(pd.read_parquet(train, columns=["ingest_lib", "inchikey14"], filters=[("ingest_lib", "==", HOST[panel])]).inchikey14))
        print(f"{HOST[panel]}: {len(keys)} molecules", flush=True)
        if n and len(keys) > n:
            keys = sorted(keys, key=lambda k: hashlib.sha1(f"{seed}:{k}".encode()).hexdigest())[:n]
        return pd.read_parquet(train, columns=COLS, filters=[("ingest_lib", "==", HOST[panel]), ("inchikey14", "in", keys)])
    head = pd.read_parquet(train, columns=["ingest_lib", "inchikey14"])
    host_keys = set(head[head.ingest_lib.isin(list(HOST.values()))].inchikey14)
    print("source libraries (spectra):", head.ingest_lib.value_counts().to_dict(), flush=True)
    cnt = head[~head.ingest_lib.isin(list(HOST.values()))].groupby(["inchikey14", "ingest_lib"]).size().rename("n").reset_index()
    cnt = cnt[~cnt.inchikey14.isin(host_keys) & (cnt.n >= 2)]
    best = cnt.sort_values(["inchikey14", "n", "ingest_lib"], ascending=[True, False, True]).drop_duplicates("inchikey14")
    best = best.assign(h=[hashlib.sha1(f"{seed}:{k}".encode()).hexdigest() for k in best.inchikey14]).sort_values("h").head(n)
    print("sampled molecules per source library:", best.ingest_lib.value_counts().to_dict(), flush=True)
    df = pd.read_parquet(train, columns=COLS, filters=[("inchikey14", "in", list(best.inchikey14))])
    return df.merge(best[["inchikey14", "ingest_lib"]], on=["inchikey14", "ingest_lib"])


def one(item):
    key, g = item
    ac = G["ac"]
    out = []
    try:
        q = []
        for r in g.itertuples(index=False):
            m, i = ac.top_peaks(r.ms2_mzs, r.ms2_normalized_intensities, r.precursor_mz)
            if len(m) >= 3:
                q.append((r.adduct, float(r.precursor_mz), m, i))
        seen = set()
        for d in range(G["draws"]):
            if d == 0:
                idx = tuple(range(min(len(q), ac.MAX_QUERY_SPECTRA)))
            else:
                rng = np.random.default_rng(int(hashlib.sha1(f"{G['seed']}:{key}:{d}".encode()).hexdigest()[:12], 16))
                idx = tuple(sorted(rng.choice(len(q), size=min(len(q), int(rng.integers(2, 5))), replace=False).tolist())) if q else ()
            if idx in seen:
                continue
            seen.add(idx)
            out.append(draw(key, str(g.ingest_lib.iloc[0]), len(g), d, [q[j] for j in idx]))
    except Exception as e:  # noqa: BLE001 - one molecule must not stop the job
        out.append(({"key": key, "qid": f"{key}#0", "draw": 0, "lib": str(g.ingest_lib.iloc[0]), "rows": len(g), "error": repr(e)[:200]}, None))
    return out


def draw(key, src_lib, n_rows, d, q):
    ac, lib, model, feats = G["ac"], G["lib"], G["model"], G["feats"]
    info = {"key": key, "qid": f"{key}#{d}", "draw": d, "lib": src_lib, "rows": n_rows}
    try:
        ex = G["sidx"].get(key, -1)
        info.update(scans=len(q), masked=ex >= 0, adducts=";".join(sorted({x[0] for x in q})))
        if not q:
            return info, None
        info["direct"] = float(ac.direct_match(lib, q, exclude_struct=ex)[0])
        nb = ac.neighbours(lib, q, exclude_struct=ex)
        info["parents"] = len(nb)
        c = ac.generate_candidates(lib, nb) if nb else []
        if not len(c):
            return info, None
        f = ac.add_fp_features(ac.features(c, q, frag_cache=G["cache"]), None, None, None)
        if len(G["cache"]) > 20000:
            G["cache"].clear()
        f["pub"] = model.predict(f[feats])
        f["label"] = (f.ik14 == key).astype(np.int8)
        f["key"] = key
        f["qid"] = info["qid"]
        f["path_code"] = f.path_code.astype(object)
        info.update(cands=len(f), reached=int(f.label.sum()), pub_place=int((f.pub > f.pub[f.label == 1].max()).sum()) + 1 if f.label.any() else None)
        return info, f.drop(columns=["smiles", "path"] + list(ac.FP_FEATS))
    except Exception as e:  # noqa: BLE001 - one draw must not stop the job
        info["error"] = repr(e)[:200]
        return info, None


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--panel", required=True, choices=["np", "e180", "other"])
    ap.add_argument("--module-dir", required=True)
    ap.add_argument("--lib-prefix", required=True)
    ap.add_argument("--train", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--n", type=int, default=2000)
    ap.add_argument("--seed", type=int, default=1)
    ap.add_argument("--parents", type=int, default=32)
    ap.add_argument("--draws", type=int, default=1)
    ap.add_argument("--workers", type=int, default=int(os.environ.get("EXP029_WORKERS", "4")))
    ap.add_argument("--limit", type=int, default=0)
    ap.add_argument("--pylib", default=None, help="a folder with lightgbm (the harness interpreter has none; -I ignores PYTHONPATH)")
    a = ap.parse_args()
    if a.pylib:
        sys.path.append(a.pylib)
    out = Path(a.out); out.mkdir(parents=True, exist_ok=True)
    src = out / f"_src_{a.panel}"
    shutil.copytree(a.module_dir, src, dirs_exist_ok=True)
    sys.path.insert(0, str(src))
    import analog_core as ac
    import lightgbm as lgb
    from multiprocessing import get_context

    t0 = time.time()
    ac.TOP_NEIGHBOURS = a.parents
    lib = ac.library_from_npz(a.lib_prefix)
    model = lgb.Booster(model_file=str(src / "analog_ranker3.txt"))
    ac.modcos(np.array([100.0, 200.0], np.float32), np.array([0.6, 0.8], np.float32), np.array([100.0, 190.0], np.float32), np.array([0.6, 0.8], np.float32), 10.0, 0.02)
    G.update(ac=ac, lib=lib, model=model, feats=model.feature_name(), sidx={k: i for i, k in enumerate(lib.structs.ik14)}, cache={}, draws=max(1, a.draws), seed=a.seed)
    df = pick(str(Path(a.train).resolve()), a.panel, a.n, a.seed).sort_values("base_peak_intensity", ascending=False)       # the public cell's scan order
    mols = list(df.groupby("inchikey14", sort=False))
    if a.limit:
        mols = mols[:a.limit]
    print(f"{a.panel}: {len(mols)} molecules, {len(df)} spectra, {a.parents} parents, {a.draws} draws, {a.workers} workers, library loaded in {time.time() - t0:.0f}s", flush=True)
    infos, rows = [], []
    with get_context("fork").Pool(max(1, min(a.workers, 8))) as pool:
        for n, res in enumerate(pool.imap_unordered(one, mols, chunksize=2)):
            for info, f in res:
                infos.append(info)
                if f is not None:
                    rows.append(f)
            if (n + 1) % 100 == 0:
                print(f"{n + 1}/{len(mols)} molecules, {time.time() - t0:.0f}s", flush=True)
    info = pd.DataFrame(infos)
    info.to_parquet(out / f"{a.panel}_info.parquet", index=False)
    r = pd.concat(rows, ignore_index=True) if rows else pd.DataFrame()
    r.to_parquet(out / f"{a.panel}_rows.parquet", index=False)
    col = lambda c: info[c] if c in info else pd.Series([np.nan] * len(info))
    reached = col("reached").fillna(0) > 0
    place = col("pub_place")
    rec = {"panel": a.panel, "parents": a.parents, "seed": a.seed, "draws": a.draws, "molecules": int(info.key.nunique()), "queries": int(len(info)), "errors": int(col("error").notna().sum()), "with_a_parent": int((col("parents").fillna(0) > 0).sum()),
           "with_products": int(col("cands").notna().sum()), "masked_structure_among_the_products": int(reached.sum()), "rows": int(len(r)),
           "median_products": float(col("cands").dropna().median()) if col("cands").notna().any() else None,
           "public_ranker_no_fingerprint_place": {"1": int((place == 1).sum()), "le_5": int((place <= 5).sum()), "le_25": int((place <= 25).sum())},
           "per_source_library": {str(k): int(v) for k, v in info.lib.value_counts().items()}, "seconds": round(time.time() - t0, 1)}
    (out / f"{a.panel}.json").write_text(json.dumps(rec, indent=1) + "\n")
    print(json.dumps(rec, indent=1), flush=True)


if __name__ == "__main__":
    main()
