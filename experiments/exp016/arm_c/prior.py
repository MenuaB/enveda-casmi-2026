"""Fold-trained candidate-only LightGBM prior for EXP016 Arm C."""
from __future__ import annotations

import json
import math
import re
from pathlib import Path

import numpy as np

from casmi_harness.baselines import prior_score, tiebreak
from casmi_harness.types import Candidates


ELEMENTS = ("C", "H", "N", "O", "P", "S", "F", "Cl", "Br", "I")
FORM_RE = re.compile(r"([A-Z][a-z]?)(\d*)")
SOURCE_COLS = ("in_pubchem", "in_coconut_2026", "in_coconut_2022",
               "in_coconut_2021", "in_lotus_2022", "in_npatlas",
               "in_pubchemlite")


def _rank01(x: np.ndarray, descending: bool = True) -> np.ndarray:
    x = np.nan_to_num(np.asarray(x, dtype=np.float64), nan=-np.inf if descending else np.inf)
    order = np.argsort(-x if descending else x, kind="stable")
    out = np.empty(len(x), dtype=np.float32)
    out[order] = np.arange(len(x), dtype=np.float32) / max(1, len(x) - 1)
    return out


class FeatureBuilder:
    """Fast formula/source/count features; no query spectrum or truth fields."""

    def __init__(self, np_model=None):
        self.form_cache = {}
        self.np_model = np_model

    def _formula(self, form: str) -> np.ndarray:
        form = form if isinstance(form, str) else ""
        got = self.form_cache.get(form)
        if got is not None:
            return got
        d = {e: 0.0 for e in ELEMENTS}
        other = 0.0
        for el, n in FORM_RE.findall(form):
            v = float(n or 1)
            if el in d:
                d[el] += v
            else:
                other += v
        hal = d["F"] + d["Cl"] + d["Br"] + d["I"]
        dbe = max(0.0, 1.0 + d["C"] - 0.5 * d["H"] + 0.5 * d["N"] - 0.5 * hal)
        heavy = sum(d[e] for e in ELEMENTS if e != "H") + other
        got = np.asarray([d[e] for e in ELEMENTS] + [other, heavy, dbe], dtype=np.float32)
        self.form_cache[form] = got
        return got

    def base(self, c: Candidates) -> np.ndarray:
        n = len(c)
        pmid = np.asarray(c.feature("pmid"), dtype=np.float64)
        patent = np.asarray(c.feature("patent"), dtype=np.float64)
        sid = np.asarray(c.feature("sid"), dtype=np.float64)
        ncid = np.asarray(c.feature("n_cids"), dtype=np.float64)
        cid = np.asarray(c.feature("first_cid"), dtype=np.float64)
        cid_fill = np.where(np.isfinite(cid), cid, 2.5e8)
        year = np.asarray(c.feature("npatlas_year"), dtype=np.float64)
        mass = np.asarray(c.feature("mass"), dtype=np.float64)
        count = np.column_stack([np.log1p(pmid), np.log1p(patent), np.log1p(sid),
                                 np.log1p(ncid), -np.log10(cid_fill),
                                 np.nan_to_num((year - 1940.0) / 100.0), mass / 1000.0])
        src = np.column_stack([np.asarray(c.feature(x), dtype=np.float32) for x in SOURCE_COLS])
        forms = c.feature("formula")
        fmat = np.stack([self._formula(x) for x in forms])
        uniq, inv, cnt = np.unique(forms, return_inverse=True, return_counts=True)
        formula_freq = np.log1p(cnt[inv]).astype(np.float32)[:, None]
        fixed = prior_score(c)
        within = np.column_stack([_rank01(pmid), _rank01(patent), _rank01(sid),
                                  _rank01(cid_fill, descending=False), _rank01(fixed)])
        return np.asarray(np.column_stack([count, src, fmat, formula_freq, within]), dtype=np.float32)

    def transform(self, c: Candidates) -> np.ndarray:
        x = self.base(c)
        np_like = self.np_model.predict(x).astype(np.float32) if self.np_model is not None else np.zeros(len(x), np.float32)
        return np.column_stack([x, np_like]).astype(np.float32)


class LearnedPrior:
    name = "C_prior_v1"

    def __init__(self, model_dir: str | Path):
        self.model_dir = Path(model_dir)
        self.model = None
        self.builder = None
        self.cache = {}

    def fit(self, view):
        if view.regime != "C2" or view.fold != 0:
            raise ValueError("EXP016 prior is fitted only for C2 fold 0")
        assert view.audit()
        if self.model is not None:
            return
        import lightgbm as lgb
        self.np_model = lgb.Booster(model_file=str(self.model_dir / "np_likeness.txt"))
        self.model = lgb.Booster(model_file=str(self.model_dir / "prior_ltr.txt"))
        self.builder = FeatureBuilder(self.np_model)

    def scores(self, q, c):
        # Candidate lists are deterministic for a drawn query; avoid repeated feature work.
        key = (q.qid, hash(c.idx.tobytes()))
        got = self.cache.get(key)
        if got is None:
            got = self.model.predict(self.builder.transform(c)).astype(np.float64)
            self.cache[key] = got
        return got

    def rank(self, q, c):
        return np.argsort(-(self.scores(q, c) + tiebreak(c.keys)), kind="stable")


def train_prior(h, out_dir: str | Path, n_queries: int = 1600, n_hard: int = 100,
                n_random: int = 100, seed: int = 16):
    """Train the NP-likeness proxy and LambdaRank on fold-0-allowed structures."""
    import lightgbm as lgb

    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    view = h.view("C2", 0)
    assert view.audit()
    ds, rng = h.ds, np.random.default_rng(seed)
    s = ds.S
    train_structs = view.train_structures()

    # Fit a candidate-only proxy for the expensive RDKit NP-likeness descriptor.
    known = train_structs[np.isfinite(s["np_likeness"].to_numpy()[train_structs])]
    known = rng.choice(known, size=min(150_000, len(known)), replace=False)
    ui = ds.U.index_of(s["key"].to_numpy()[known])
    ok = ui >= 0
    known, ui = known[ok], ui[ok]
    cb = FeatureBuilder()
    cx = Candidates(idx=ui, keys=ds.U.keys_of(ui), U=ds.U)
    x_np = cb.base(cx)
    y_np = s["np_likeness"].to_numpy(dtype=float)[known]
    np_model = lgb.LGBMRegressor(n_estimators=300, num_leaves=63, learning_rate=0.05,
                                 subsample=0.8, colsample_bytree=0.85, reg_lambda=1.0,
                                 n_jobs=16, random_state=seed, verbosity=-1)
    np_model.fit(x_np, y_np)
    np_model.booster_.save_model(str(out_dir / "np_likeness.txt"))
    builder = FeatureBuilder(np_model.booster_)

    eligible = train_structs[(s["n_query_spectra"].to_numpy()[train_structs] > 0)
                             & s["mass"].between(157, 1159).to_numpy()[train_structs]]
    eligible = rng.permutation(eligible)[:n_queries]
    xs, ys, groups = [], [], []
    prior = __import__("casmi_harness.baselines", fromlist=["B1Prior"]).B1Prior()
    prior.fit(view)
    train_mask = view.train_spectra_mask()
    for j, st in enumerate(eligible):
        pool = ds.spectra_of(int(st))
        if not np.all(train_mask[pool]):
            continue
        q, _ = h.make_query(int(st), 3, rng, view)
        if q.n == 0:
            continue
        c = h.candidates(q, view)
        truth = s["key"].to_numpy()[st]
        pos = np.flatnonzero(c.keys == truth)
        if len(pos) != 1 or len(c) < 2:
            continue
        hard = np.asarray(prior.rank(q, c))
        hard = hard[hard != pos[0]][:n_hard]
        remain = np.setdiff1d(np.arange(len(c)), np.r_[pos, hard], assume_unique=False)
        rnd = rng.choice(remain, size=min(n_random, len(remain)), replace=False)
        pick = np.r_[pos, hard, rnd]
        cc = Candidates(idx=c.idx[pick], keys=c.keys[pick], U=c.U)
        xs.append(builder.transform(cc))
        yy = np.zeros(len(pick), dtype=np.int8)
        yy[0] = 1
        ys.append(yy)
        groups.append(len(pick))
        if (j + 1) % 100 == 0:
            print(f"prior groups {len(groups)}/{len(eligible)}", flush=True)
    x = np.concatenate(xs)
    y = np.concatenate(ys)
    model = lgb.LGBMRanker(objective="lambdarank", metric="ndcg", ndcg_at=[1, 5, 25],
                           n_estimators=650, num_leaves=63, learning_rate=0.035,
                           min_child_samples=30, subsample=0.85, colsample_bytree=0.9,
                           reg_lambda=2.0, n_jobs=16, random_state=seed, verbosity=-1)
    model.fit(x, y, group=groups)
    model.booster_.save_model(str(out_dir / "prior_ltr.txt"))
    meta = {"fold": 0, "audit_passed": True, "n_groups": len(groups), "n_rows": len(y),
            "n_features": int(x.shape[1]), "n_np_proxy_rows": int(len(y_np)),
            "feature_note": "candidate-only; excludes global has_spectra; NP-likeness is a fold-disjoint LightGBM proxy",
            "seed": seed}
    (out_dir / "training.json").write_text(json.dumps(meta, indent=2) + "\n")
    return meta
