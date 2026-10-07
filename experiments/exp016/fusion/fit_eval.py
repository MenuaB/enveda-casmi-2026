#!/usr/bin/env python
from __future__ import annotations

import hashlib
import json
import os
from pathlib import Path

import lightgbm as lgb
import numpy as np
import pandas as pd

from casmi_harness.harness import Harness, summarize


def rank01(x):
    x = np.asarray(x, dtype=float); order = np.argsort(-x, kind="stable")
    out = np.empty(len(x), dtype=np.float32); out[order] = np.arange(len(x)) / max(1, len(x) - 1)
    return out


def add_features(frame):
    parts = []
    for _, g in frame.groupby("qid", sort=False):
        g = g.copy()
        g["prior_rank01"] = rank01(g.prior_score)
        g["judge_rank01"] = rank01(g.judge_score)
        g["mirror_rank01"] = rank01(g.mirror_score)
        parts.append(g)
    return pd.concat(parts, ignore_index=True)


FEATURES = ["prior_score", "judge_score", "mirror_score", "prior_rank01", "judge_rank01", "mirror_rank01"]


def sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for b in iter(lambda: f.read(1024 * 1024), b""): h.update(b)
    return h.hexdigest()


def main():
    art = Path(os.environ["EXP016_ART"]); root = art / "fusion"
    cand = pd.read_parquet(root / "candidates.parquet")
    judge = pd.read_parquet(root / "judge_scores.parquet")
    mirror = pd.read_parquet(root / "mirror_scores.parquet").rename(columns={"score": "mirror_score"})
    qdf = pd.read_parquet(root / "queries.parquet")
    data = cand.merge(judge, on=["qid", "key"], validate="one_to_one").merge(
        mirror[["qid", "key", "mirror_score"]], on=["qid", "key"], validate="one_to_one")
    data["mirror_score"] = data.mirror_score.fillna(-1.0)
    data = add_features(data)
    train_q = qdf[(qdf.split == "train") & qdf.truth_in_shortlist].qid.tolist()
    train = data[data.qid.isin(train_q)].copy()
    qids = np.asarray(train_q); rng = np.random.default_rng(16); rng.shuffle(qids)
    cut = max(1, int(0.8 * len(qids))); fit_q, val_q = set(qids[:cut]), set(qids[cut:])
    fit = train[train.qid.isin(fit_q)]; val = train[train.qid.isin(val_q)]
    fg = fit.groupby("qid", sort=False).size().tolist(); vg = val.groupby("qid", sort=False).size().tolist()
    model = lgb.LGBMRanker(objective="lambdarank", metric="ndcg", ndcg_at=[1, 5, 25],
                           n_estimators=800, num_leaves=31, learning_rate=0.03,
                           min_child_samples=20, reg_lambda=2.0, random_state=16,
                           n_jobs=16, verbosity=-1)
    fit_order = pd.concat([g for _, g in fit.groupby("qid", sort=False)], ignore_index=True)
    val_order = pd.concat([g for _, g in val.groupby("qid", sort=False)], ignore_index=True)
    model.fit(fit_order[FEATURES], fit_order.label, group=fg,
              eval_set=[(val_order[FEATURES], val_order.label)], eval_group=[vg],
              callbacks=[lgb.early_stopping(50, verbose=False)])
    model_path = art / "models" / "fusion_ltr.txt"; model_path.parent.mkdir(exist_ok=True)
    model.booster_.save_model(str(model_path))
    data["fusion_score"] = model.predict(data[FEATURES])
    h = Harness(); assert h.view("C2", 0).audit(); results = []
    eval_q = qdf[qdf.split == "eval"]
    dmap = {q: g for q, g in data[data.qid.isin(eval_q.qid)].groupby("qid", sort=False)}
    recs = []
    for q in eval_q.itertuples():
        g = dmap[q.qid].sort_values("fusion_score", ascending=False, kind="stable")
        pos = np.flatnonzero(g.key.to_numpy() == q.truth)
        recs.append({"fold": 0, "draw": int(q.draw), "sidx": int(q.sidx), "key": q.truth,
                     "n_spec": int(q.n_spec), "n_cands": int(q.n_cands), "in_cands": bool(q.in_cands),
                     "rank": int(pos[0]) + 1 if len(pos) else 0, "top25": g.key.head(25).tolist(),
                     "panel": q.panel, "universe": q.universe})
    recs = pd.DataFrame(recs)
    for universe in ("full", "pool"):
        for panel in ("HOST", "EXT"):
            sub = recs[(recs.universe == universe) & (recs.panel == panel)].copy()
            r = summarize(sub, h.ds, "C2", panel, 3, 5, scorer="official")
            r.update({"ranker": "Fusion_LTR", "regime": "C2", "panel": panel,
                      "universe": universe, "counts_target": 3, "draws": 5,
                      "folds": [0], "tag": "exp016_fold0_prior_top100"})
            results.append(r); print(json.dumps(r), flush=True)
    receipt = {"model": str(model_path), "model_sha256": sha256(model_path), "features": FEATURES,
               "n_internal_queries": int((qdf.split == "train").sum()),
               "n_ltr_queries": int(len(train_q)), "best_iteration": int(model.best_iteration_),
               "results": results}
    (art / "manifests" / "fusion.json").write_text(json.dumps(receipt, indent=2) + "\n")


if __name__ == "__main__": main()

