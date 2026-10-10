"""Regime views and the evaluation loop.

harness.evaluate(ranker, regime, panel, counts, draws) -> results dict (also written to a run directory).
Regimes: C1, C2, C3-time, C3-del.  Panels: HOST, EXT, ISO.  counts: target mean spectra per molecule (3 or 6).
"""
from __future__ import annotations
import hashlib, json, os, subprocess, time
import numpy as np, pandas as pd
from . import paths, design, scoring
from .adducts import TEST_LIKE
from .counts import draw_counts
from .dataset import Dataset
from .types import Query, Candidates

C3_CUTOFF_FILE = os.path.join(paths.HARNESS, "c3_time_cutoff.json")

class LeakageError(AssertionError): pass

def git_sha():
    try: return subprocess.check_output(["git", "-C", os.path.dirname(__file__), "rev-parse", "HEAD"], text=True).strip()
    except Exception: return "unknown"

class RegimeView:
    """What a model may use in (regime, fold). All masks are over packed spectra / structures / universe rows."""
    def __init__(self, ds: Dataset, regime: str, fold: int | None, scheme="scaffold"):
        self.ds, self.regime, self.fold, self.scheme = ds, regime, fold, scheme
        S, P, U = ds.S, ds.P, ds.U
        nS, nP = len(S), len(P)
        self.fold_of = S["fold_" + scheme].to_numpy()
        qall = ds.query_structures()
        self.cutoff = None
        self.universe_exclude = np.zeros(len(U), dtype=bool)
        spec_struct = ds.s_struct
        if regime in ("C1", "C2", "C3-del"):
            assert fold is not None
            self.query_structs = qall[self.fold_of[qall] == fold]
            held = np.zeros(nS, dtype=bool); held[np.where(self.fold_of == fold)[0]] = True
            if regime == "C1":
                self.query_structs = self.query_structs[S["n_query_sources"].to_numpy()[self.query_structs] >= 2]
                # the query's own source is removed for query structures only
                qsrc = S["query_source"].to_numpy().astype(object)
                lib = np.ones(nP, dtype=bool)
                qset = np.zeros(nS, dtype=bool); qset[self.query_structs] = True
                ok = spec_struct >= 0
                m = np.zeros(nP, dtype=bool)
                m[ok] = qset[spec_struct[ok]] & (ds.s_source[ok] == qsrc[spec_struct[ok]])
                lib[m] = False
                self.lib_mask = lib
                self.train_struct_mask = np.ones(nS, dtype=bool)
            else:
                twin_ok = self._twin_closure(held)
                self.lib_mask = ~twin_ok_spectra(ds, twin_ok)
                self.train_struct_mask = ~twin_ok
                if regime == "C3-del":
                    qk = set(S["key"].to_numpy()[self.query_structs])
                    self.universe_exclude = np.zeros(len(U), dtype=bool); ii = U.index_of(sorted(qk)); self.universe_exclude[ii[ii >= 0]] = True
        elif regime == "C3-time":
            info = json.load(open(C3_CUTOFF_FILE)); self.cutoff = info
            post = post_cutoff_mask(S, info)
            self.query_structs = qall[post[qall] & c3_query_mask(S, info)[qall]]
            self.lib_mask = ~twin_ok_spectra(ds, self._twin_closure(post))
            self.train_struct_mask = ~self._twin_closure(post)
            self.universe_exclude = post_cutoff_universe_mask(U, info)
        else:
            raise ValueError(regime)
        self._lib_by_struct = None
        self._universe_has_spectra = None

    def _twin_closure(self, struct_mask):
        """structure mask closed under key twins."""
        S = self.ds.S
        tw = S["twin"].to_numpy(); m = struct_mask.copy()
        has = pd.notna(tw)
        bad = set(tw[m & has])
        if bad: m |= has & pd.Series(tw).isin(bad).to_numpy()
        return m

    # ---- API used by rankers --------------------------------------------------------------------------------
    def train_spectra_mask(self): return self.lib_mask
    def train_structures(self): return np.where(self.train_struct_mask)[0]
    def library_spectra(self, key):
        if self._lib_by_struct is None:
            ds = self.ds; idx = np.where(self.lib_mask & ds.s_usable)[0]
            order = idx[np.argsort(ds.s_struct[idx], kind="stable")]
            self._ls = ds.s_struct[order]; self._lo = order
        s = self.ds.sidx.get(key)
        if s is None: return np.array([], dtype=np.int64)
        a, b = np.searchsorted(self._ls, [s, s + 1]); self._lib_by_struct = True
        return self._lo[a:b]
    def library(self): return self.lib_mask
    def universe_has_spectra(self):
        """Universe mask for structures with spectra available to this view.

        This must never use the universe's global ``has_spectra`` column: in
        identity-disjoint regimes that column reveals which held-out candidate
        is the query.  A structure is true only when at least one of its
        spectra survives the view's library/training-spectrum mask.
        """
        if self._universe_has_spectra is None:
            ds = self.ds
            allowed = self.lib_mask & (ds.s_struct >= 0)
            structs = np.unique(ds.s_struct[allowed])
            ui = ds.U.index_of(ds.S["key"].to_numpy()[structs])
            ui = ui[ui >= 0]
            mask = np.zeros(len(ds.U), dtype=bool)
            mask[ui] = True
            self._universe_has_spectra = mask
        return self._universe_has_spectra

    # ---- leakage audit ---------------------------------------------------------------------------------------
    def audit(self):
        """Raise LeakageError if any query structure (or twin) has a library/training spectrum it should not have."""
        ds = self.ds; S = ds.S
        q = np.zeros(len(S), dtype=bool); q[self.query_structs] = True
        if self.regime == "C1":
            qsrc = S["query_source"].to_numpy().astype(object); ok = ds.s_struct >= 0
            bad = np.zeros(len(ds.P), dtype=bool)
            bad[ok] = self.lib_mask[ok] & q[ds.s_struct[ok]] & (ds.s_source[ok] == qsrc[ds.s_struct[ok]])
            if bad.any(): raise LeakageError("C1: query source spectrum in library")
            return True
        qt = self._twin_closure(q)
        bad = np.where(self.lib_mask & qt[np.clip(ds.s_struct, 0, None)] & (ds.s_struct >= 0))[0]
        if len(bad): raise LeakageError(f"{self.regime}: {len(bad)} library spectra belong to query structures/twins")
        if (self.train_struct_mask & q).any(): raise LeakageError("query structure in training structures")
        if self.regime in ("C3-del", "C3-time"):
            ex = self.universe_exclude
            qkeys = ds.U.index_of(S["key"].to_numpy()[self.query_structs]); qkeys = qkeys[qkeys >= 0]
            if len(qkeys) and not ex[qkeys].all(): raise LeakageError(f"{self.regime}: query structure present in candidate universe")
        if self.regime == "C3-time":
            info = self.cutoff; post = post_cutoff_mask(S, info)
            if (self.train_struct_mask & post).any(): raise LeakageError("post-cutoff structure in training")
            if (self.lib_mask & post[np.clip(ds.s_struct, 0, None)] & (ds.s_struct >= 0)).any(): raise LeakageError("post-cutoff spectrum in library")
        return True

def twin_ok_spectra(ds, struct_mask):
    m = np.zeros(len(ds.P), dtype=bool)
    ok = ds.s_struct >= 0
    m[ok] = struct_mask[ds.s_struct[ok]]
    # spectra without a structure never enter a held-out set
    return m

def _b(x): return x.fillna(False).astype(bool).to_numpy()

def _first_cid(df): return df["first_cid"].to_numpy(dtype=float)

def post_cutoff_mask(S, info):
    """structures that did not exist before the cutoff (not in old PubChem, COCONUT 2021/2022, LOTUS frozen, NPAtlas<=year)."""
    cid = _first_cid(S); c = info["cutoff_cid"]
    # D-014: only structures with a PubChem deposition date after the cutoff count as post-cutoff; structures absent from PubChem
    # (no CID) are undated and stay on the pre side (they are reported separately as the C3-absent diagnostic).
    pre = ~(cid > c) | _b(S["in_coconut_2021"]) | _b(S["in_coconut_2022"]) | _b(S["in_lotus_2022"])
    npy = S["npatlas_year"].to_numpy(dtype=float)
    pre |= _b(S["in_npatlas"]) & (npy <= info["cutoff_year"])
    return ~pre

def c3_query_mask(S, info):
    return S["np_like"].to_numpy() & S["mass"].between(*design.QUERY_MASS).to_numpy() & (S["n_query_spectra"].to_numpy() > 0)

def post_cutoff_universe_mask(U, info):
    df = U.df
    cid = df["first_cid"].to_numpy(dtype=float); c = info["cutoff_cid"]
    pre = ~(cid > c) | df["in_coconut_2021"].to_numpy() | df["in_coconut_2022"].to_numpy() | df["in_lotus_2022"].to_numpy()
    npy = df["npatlas_year"].to_numpy(dtype=float)
    pre |= df["in_npatlas"].to_numpy() & (npy <= info["cutoff_year"])
    return ~pre

class Harness:
    def __init__(self, ds: Dataset | None = None, run_root=None):
        self.ds = ds or Dataset(); self.run_root = run_root or os.path.join(paths.HARNESS, "runs")
        self._views = {}

    def view(self, regime, fold):
        k = (regime, fold)
        if k not in self._views: self._views[k] = RegimeView(self.ds, regime, fold)
        return self._views[k]

    def make_query(self, sidx, n, rng, view):
        ds = self.ds; P = ds.P; m = P.meta
        pool = ds.spectra_of(sidx); pool = pool[ds.s_query_ok[pool]]
        if view.regime == "C1":
            qs = ds.S["query_source"].to_numpy()[sidx]; pool = pool[ds.s_source[pool] == qs]
        n = min(n, len(pool))
        pick = np.sort(rng.choice(pool, size=n, replace=False)) if n else pool
        mz, it = zip(*[P.peaks(i) for i in pick])
        pol = m["polarity"].to_numpy()[pick]
        q = Query(qid=f"q{sidx}", mz=list(mz), inten=list(it), precursor_mz=m["precursor_mz"].to_numpy()[pick], adduct=list(ds.s_adduct[pick]),
                  polarity=pol, ce_ev=m["ce_ev"].to_numpy()[pick], instrument=list(m["instrument_class"].to_numpy()[pick]),
                  neutral_mass=ds.s_neutral[pick], source=list(ds.s_source[pick]))
        return q, len(pool)

    def _pool_universe_mask(self, view):
        """View-visible spectra or membership in at least one NP database."""
        if not hasattr(view, "_pool_mask"):
            u = self.ds.U.df
            cols = [c for c in ("in_coconut_2026", "in_coconut_2022", "in_coconut_2021",
                                "in_lotus_2022", "in_npatlas") if c in self.ds.U.tbl.column_names]
            mask = view.universe_has_spectra().copy()
            for col in cols:
                mask |= u[col].to_numpy(dtype=bool)
            view._pool_mask = mask
        return view._pool_mask

    def candidates(self, q, view, universe="full"):
        if universe not in ("full", "pool"):
            raise ValueError(f"unknown candidate universe: {universe}")
        masses = np.unique(np.round(q.neutral_mass[~np.isnan(q.neutral_mass)], 5))
        idx = self.ds.U.candidates(masses, 10.0, view.universe_exclude,
                                   has_spectra=view.universe_has_spectra())
        if universe == "pool":
            idx = idx[self._pool_universe_mask(view)[idx]]
        return Candidates(idx=idx, keys=self.ds.U.keys_of(idx), U=self.ds.U)

    def evaluate(self, ranker, regime, panel, counts=3.0, draws=5, folds=None, max_queries=None, seed=0, scorer="official", tag="", universe="full"):
        t0 = time.time(); ds = self.ds; S = ds.S
        folds = folds if folds is not None else ([None] if regime == "C3-time" else list(range(ds.n_folds)))
        recs = []; counts_real = []
        for f in folds:
            view = self.view(regime, f); view.audit()
            qs = view.query_structs
            if panel in ("HOST", "EXT"): qs = qs[S["panel"].to_numpy()[qs] == panel]
            if max_queries and len(qs) > max_queries // len(folds) + 1:
                r = np.random.default_rng(seed + 17); qs = np.sort(r.choice(qs, size=max_queries // len(folds) + 1, replace=False))
            if len(qs) == 0: continue
            ranker.fit(view)
            avail = np.array([int(ds.s_query_ok[ds.spectra_of(s)].sum()) for s in qs])
            for d in range(draws):
                rng = np.random.default_rng(seed * 1000 + d)
                ns = draw_counts(len(qs), counts, seed * 1000 + d, avail)
                for s, n in zip(qs, ns):
                    q, npool = self.make_query(s, int(n), rng, view)
                    if q.n == 0: continue
                    c = self.candidates(q, view, universe=universe)
                    truth = S["key"].to_numpy()[s]
                    order = np.asarray(ranker.rank(q, c)) if len(c) else np.array([], dtype=int)
                    ranked = c.keys[order] if len(order) else np.array([], dtype=object)
                    pos = np.where(ranked == truth)[0]
                    recs.append(dict(fold=-1 if f is None else f, draw=d, sidx=int(s), key=truth, n_spec=q.n, n_cands=len(c), in_cands=bool((c.keys == truth).any()),
                                     rank=int(pos[0]) + 1 if len(pos) else 0, top25=list(ranked[:25])))
                    counts_real.append(q.n)
        df = pd.DataFrame(recs)
        res = summarize(df, ds, regime, panel, counts, draws, scorer)
        res.update(dict(ranker=getattr(ranker, "name", str(ranker)), regime=regime, panel=panel, counts_target=counts, draws=draws, seed=seed, tag=tag,
                        universe=universe,
                        realised_mean_spectra=float(np.mean(counts_real)) if counts_real else None, git_sha=git_sha(), seconds=time.time() - t0,
                        max_queries=max_queries, folds=[-1 if f is None else f for f in folds]))
        self._write(res, df)
        return res

    def _write(self, res, df):
        cfg = {k: res[k] for k in ("ranker", "regime", "panel", "counts_target", "draws", "seed", "tag", "max_queries", "universe")}
        h = hashlib.sha256(json.dumps(cfg, sort_keys=True).encode()).hexdigest()[:10]
        d = os.path.join(self.run_root, f"{res['ranker']}__{res['regime']}__{res['panel']}__c{res['counts_target']}__{h}"); os.makedirs(d, exist_ok=True)
        res["config_hash"] = h; res["run_dir"] = d
        json.dump(res, open(d + "/results.json", "w"), indent=1, default=float)
        df.drop(columns=["top25"]).to_parquet(d + "/per_query.parquet")

def summarize(df, ds, regime, panel, counts, draws, scorer="official"):
    if df.empty: return dict(n_queries=0)
    S = ds.S
    df = df.assign(rr=np.where((df["rank"] > 0) & (df["rank"] <= 25), 1.0 / df["rank"].clip(lower=1), 0.0))
    per = df.groupby("sidx").agg(rr=("rr", "mean"), n_cands=("n_cands", "mean"), in_c=("in_cands", "mean"), rank=("rank", "median"))
    mrr, lo, hi = scoring.bootstrap_ci(per.rr.to_numpy())
    out = dict(n_queries=int(len(per)), mrr=mrr, mrr_ci95=[lo, hi],
               hit1=float(((df["rank"] == 1)).mean()), hit5=float(((df["rank"] > 0) & (df["rank"] <= 5)).mean()), hit25=float(((df["rank"] > 0) & (df["rank"] <= 25)).mean()),
               candidate_recall=float(df.in_cands.mean()), window_median=float(df.n_cands.median()), window_p90=float(df.n_cands.quantile(0.9)),
               window_mean=float(df.n_cands.mean()))
    out["shortlist_recall"] = {
        "25": float(((df["rank"] > 0) & (df["rank"] <= 25)).mean()),
        "100": float(((df["rank"] > 0) & (df["rank"] <= 100)).mean()),
        "300": float(((df["rank"] > 0) & (df["rank"] <= 300)).mean()),
    }
    out["hit1_ci95"] = list(scoring.bootstrap_ci(df.groupby("sidx")["rank"].apply(lambda r: float((r == 1).mean())).to_numpy())[1:])
    if scorer == "official":
        per_draw = []
        for d, g in df.groupby("draw"):
            truth = {f"m{i}": S["smiles"].to_numpy()[s] for i, s in enumerate(g.sidx)}
            ranked = {f"m{i}": list(ds.U.smiles_of(ds.U.index_of(list(t)))) if len(t) else [] for i, t in enumerate(g.top25)}
            per_draw.append(scoring.official_mrr(truth, ranked))
        out["mrr_official_draws"] = per_draw; out["mrr_official"] = float(np.mean(per_draw))
        out["mrr_parity_gap"] = float(abs(out["mrr_official"] - float(df.groupby("draw").rr.mean().mean())))
    return out
