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


def evaluate_score(qdf, data, score_col, ranker, h, tag):
    """Evaluate one score over the frozen prior shortlist."""
    eval_q = qdf[qdf.split == "eval"]
    dmap = {q: g for q, g in data[data.qid.isin(eval_q.qid)].groupby("qid", sort=False)}
    recs = []
    for q in eval_q.itertuples():
        g = dmap[q.qid].sort_values(score_col, ascending=False, kind="stable")
        pos = np.flatnonzero(g.key.to_numpy() == q.truth)
        recs.append({"fold": 0, "draw": int(q.draw), "sidx": int(q.sidx), "key": q.truth,
                     "n_spec": int(q.n_spec), "n_cands": int(q.n_cands), "in_cands": bool(q.in_cands),
                     "rank": int(pos[0]) + 1 if len(pos) else 0, "top25": g.key.head(25).tolist(),
                     "panel": q.panel, "universe": q.universe})
    recs = pd.DataFrame(recs); results = []
    for universe in ("full", "pool"):
        for panel in ("HOST", "EXT"):
            sub = recs[(recs.universe == universe) & (recs.panel == panel)].copy()
            r = summarize(sub, h.ds, "C2", panel, 3, 5, scorer="official")
            r.update({"ranker": ranker, "regime": "C2", "panel": panel,
                      "universe": universe, "counts_target": 3, "draws": 5,
                      "folds": [0], "tag": tag})
            results.append(r); print(json.dumps(r), flush=True)
    return results


def main():
    art = Path(os.environ["EXP016_ART"])
    root = art / os.environ.get("FUSION_DIR_NAME", "fusion")
    tag = os.environ.get("FUSION_TAG", "exp016_fold0_prior_top100")
    cand = pd.read_parquet(root / "candidates.parquet")
    judge = pd.read_parquet(root / "judge_scores.parquet")
    mirror = pd.read_parquet(root / "mirror_scores.parquet").rename(columns={"score": "mirror_score"})
    qdf = pd.read_parquet(root / "queries.parquet")
    data = cand.merge(judge, on=["qid", "key"], validate="one_to_one").merge(
        mirror[["qid", "key", "mirror_score"]], on=["qid", "key"], validate="one_to_one")
    data["mirror_score"] = data.mirror_score.fillna(-1.0)
    glacier_file = os.environ.get("GLACIER_SCORE_FILE")
    if glacier_file:
        glacier = pd.read_parquet(root / glacier_file).rename(columns={"score": "glacier_score"})
        data = data.merge(glacier[["qid", "key", "glacier_score"]], on=["qid", "key"], validate="one_to_one")
        data["glacier_score"] = data.glacier_score.fillna(-1.0)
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
    model_path = art / "models" / os.environ.get("FUSION_MODEL_NAME", "fusion_ltr.txt")
    model_path.parent.mkdir(exist_ok=True)
    model.booster_.save_model(str(model_path))
    data["fusion_score"] = model.predict(data[FEATURES])
    h = Harness(); assert h.view("C2", 0).audit()
    results = evaluate_score(qdf, data, "fusion_score",
                             os.environ.get("FUSION_RANKER", "Fusion_LTR"), h, tag)
    component_results = []
    for score_col, ranker in (("prior_score", "C_prior_v1_top100"),
                              ("judge_score", "B_Judge_top100"),
                              ("mirror_score", "A_Mirror_top100")):
        component_results.extend(evaluate_score(qdf, data, score_col, ranker, h, tag))
    if glacier_file:
        component_results.extend(evaluate_score(qdf, data, "glacier_score", "B4_GLACIER_top100", h, tag))
    eval_q = qdf[qdf.split == "eval"]
    shortlist_recall = {}
    for (universe, panel), g in eval_q.groupby(["universe", "panel"], sort=False):
        shortlist_recall[f"{universe}:{panel}"] = {
            "25": float(g.truth_in_top25.mean()), "100": float(g.truth_in_top100.mean()),
            "300": float(g.truth_in_top300.mean())}
    receipt = {"model": str(model_path), "model_sha256": sha256(model_path), "features": FEATURES,
               "n_internal_queries": int((qdf.split == "train").sum()),
               "n_ltr_queries": int(len(train_q)), "best_iteration": int(model.best_iteration_),
               "shortlist_recall": shortlist_recall,
               "component_results": component_results, "results": results}
    manifest = os.environ.get("FUSION_MANIFEST", "fusion.json")
    (art / "manifests" / manifest).write_text(json.dumps(receipt, indent=2) + "\n")


if __name__ == "__main__": main()
