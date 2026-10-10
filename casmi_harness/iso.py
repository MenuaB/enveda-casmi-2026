"""ISO panel v1.1: truth + unbiased same-formula decoys, frozen once.

Decoys are 15 highest-B1-prior candidates plus 15 uniformly sampled from the
remaining same-formula candidates.  This deliberately preserves a difficult
prior-selected half without selecting the whole panel against B2/B3.

Frozen content per entry: structure, fold, 5 spectra draws for each count setting (packed row ids), and the 31 candidate keys.
Metrics: top-1 accuracy among 31, pairwise accuracy (truth above each decoy), MRR, with bootstrap intervals over structures.
"""
from __future__ import annotations
import json, os, time
import numpy as np, pandas as pd
from . import paths, scoring
from .counts import draw_counts
from .types import Candidates, Query

ISO_PATH = os.path.join(paths.HARNESS, "iso_panel.parquet")

def build_panel(H, prior, n_per_fold=100, seed=0, k_prior=15, k_random=15, folds=None):
    ds = H.ds; S = ds.S; rng = np.random.default_rng(seed); rows = []
    folds = list(range(ds.n_folds)) if folds is None else list(folds)
    for f in folds:
        view = H.view("C2", f); view.audit(); prior.fit(view)
        qs = view.query_structs
        for panel in ("HOST", "EXT"):
            qp = qs[S["panel"].to_numpy()[qs] == panel]
            qp = rng.permutation(qp)
            got = 0
            for s in qp:
                if got >= n_per_fold // 2: break
                q, _ = H.make_query(int(s), 3, rng, view)
                if q.n == 0: continue
                c = H.candidates(q, view); truth = S["key"].to_numpy()[s]
                form = S["formula"].to_numpy()[s]; same = np.where((c.U.df["formula"].to_numpy()[c.idx] == form) & (c.keys != truth))[0]
                if len(same) < k_prior + k_random or truth not in set(c.keys): continue
                sub = Candidates(idx=c.idx[same], keys=c.keys[same], U=c.U)
                hard = np.asarray(prior.rank(q, sub))[:k_prior]
                remaining = np.setdiff1d(np.arange(len(sub)), hard, assume_unique=True)
                random = rng.choice(remaining, size=k_random, replace=False)
                chosen = np.concatenate([hard, random])
                rec = dict(sidx=int(s), fold=f, panel=panel, truth=truth, formula=form,
                           decoys=list(sub.keys[chosen]), n_same_formula=int(len(same)),
                           n_prior_decoys=int(k_prior), n_random_decoys=int(k_random),
                           panel_version="1.1", seed=int(seed))
                for setting in (3, 6):
                    pool = ds.spectra_of(int(s)); pool = pool[ds.s_query_ok[pool]]
                    for d in range(5):
                        n = int(draw_counts(1, float(setting), seed * 7919 + d * 31 + setting, [len(pool)])[0])
                        rec[f"spec_c{setting}_d{d}"] = [int(x) for x in np.sort(np.random.default_rng(seed * 101 + d + setting).choice(pool, size=min(n, len(pool)), replace=False))]
                rows.append(rec); got += 1
        print("fold", f, len(rows), flush=True)
    df = pd.DataFrame(rows); df.to_parquet(ISO_PATH); return df

def evaluate_iso(H, ranker, counts=3, draws=5, tag=""):
    """ranker.rank(query, candidates) over the 31 frozen candidates. Returns metrics by panel (HOST/EXT/ALL)."""
    ds = H.ds; S = ds.S; P = ds.P; df = pd.read_parquet(ISO_PATH); recs = []
    for f in sorted(df.fold.unique()):
        view = H.view("C2", int(f)); ranker.fit(view)
        for r in df[df.fold == f].itertuples():
            keys = np.array([r.truth] + list(r.decoys)); idx = ds.U.index_of(keys).astype(float); idx[idx < 0] = np.nan
            if np.isnan(idx).any(): continue
            c = Candidates(idx=idx.astype(int), keys=keys, U=ds.U)
            for d in range(draws):
                pick = np.array(getattr(r, f"spec_c{int(counts)}_d{d}")); m = P.meta
                mz, it = zip(*[P.peaks(i) for i in pick])
                q = Query(qid=f"q{r.sidx}", mz=list(mz), inten=list(it), precursor_mz=m["precursor_mz"].to_numpy()[pick], adduct=list(ds.s_adduct[pick]),
                          polarity=m["polarity"].to_numpy()[pick], ce_ev=m["ce_ev"].to_numpy()[pick], instrument=list(m["instrument_class"].to_numpy()[pick]),
                          neutral_mass=ds.s_neutral[pick], source=list(ds.s_source[pick]))
                order = np.asarray(ranker.rank(q, c)); rank = int(np.where(order == 0)[0][0]) + 1
                recs.append(dict(sidx=r.sidx, panel=r.panel, draw=d, rank=rank, n=len(keys)))
    return summarize_iso(pd.DataFrame(recs), getattr(ranker, "name", str(ranker)), counts, draws, tag)

def summarize_iso(R, name, counts, draws, tag=""):
    """R columns: sidx, panel, draw, rank (1 = truth first), n (candidates incl. truth)."""
    out = {}
    for pn, g in [("ALL", R)] + [(p, R[R.panel == p]) for p in ("HOST", "EXT")]:
        if g.empty: continue
        per = g.groupby("sidx").agg(top1=("rank", lambda x: float((x == 1).mean())), pair=("rank", lambda x: float(((g.n.iloc[0] - x) / (g.n.iloc[0] - 1)).mean())),
                                    rr=("rank", lambda x: float((1.0 / x).mean())))
        out[pn] = dict(n=int(len(per)), top1=scoring.bootstrap_ci(per.top1.to_numpy()), pairwise=scoring.bootstrap_ci(per.pair.to_numpy()), mrr=scoring.bootstrap_ci(per.rr.to_numpy()))
    out["ranker"] = name; out["counts"] = counts; out["draws"] = draws; out["tag"] = tag
    return out
