"""EXP031 AGR-OWN: train OUR ranker for the analog channel on the rows of agr_rows.py and write the dataset folder an own build mounts.

Recipe: the one the public ranker file states in its own header (LightGBM lambdarank, 300 trees, learning rate 0.05, 31 leaves, bagging 0.8 every round, feature
fraction 0.8), on our rows. The four fingerprint features of the public file stay empty in training, so our model never splits on them (they hold 4 % of the
public file's splits); the 19 feature names and their order are kept, because the public cell passes `model.feature_name()` columns.

Check before the final fit: five folds by molecule over the host's 250 example natural products (panel `np`: the test's chemistry on the test's instrument;
the other panels always train). Reported for the queries whose masked structure is among the products: the place our out-of-fold score gives it, beside the
place the public file gives it without fingerprint features (the public file may have seen these molecules, so its places are optimistic). Three training sets
are compared (all rows; without the host's large library `e180`, the test's instrument with a chemistry we have not classified; the example panel alone); the
final model is fitted on the set with the best out-of-fold MRR (a tie goes to the larger set).

Score scale: the public agreement cell reads the ranker's raw score (bonus for score >= -1, growing to score 3). A lambdarank score has no fixed scale, so ours
is mapped by one straight line (two numbers, `scale`) fitted so that the same shares of the example panel's rows pass -1 and pass 2 as under the public file's scores; the
line is written into the leaves (Booster.set_leaf_output) and the saved file is read back and checked. Nothing else of the public file is used.

    agr_train.py --rows DIR --module-dir DIR(pinned files) --out DIR [--pylib DIR] [--folds 5] [--threads 4] [--name own1]

Writes OUT/dataset/ (the four public code files, unchanged, + analog_ranker3.txt = OUR model under the name the public cell loads + dataset-metadata.json) and
OUT/MANIFEST.json (rows, recipe, the fold table, the scale, sha256 of every file). CPU.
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

import numpy as np
import pandas as pd

PARAMS = {"objective": "lambdarank", "learning_rate": 0.05, "num_leaves": 31, "min_data_in_leaf": 20, "bagging_fraction": 0.8, "bagging_freq": 1, "feature_fraction": 0.8,
          "seed": 0, "verbosity": -1, "deterministic": True, "force_col_wise": True}
ROUNDS = 300
REF = "np"                 # the reference panel: folds, the comparison and the scale
CODE_FILES = ("analog_core.py", "analog_fpnet.py", "analog_gen.py", "frag_rescore.py")
RANKER = "analog_ranker3.txt"
LO, HI = -1.0, 2.0          # the two anchor scores of the scale
CAP = 3000                  # products of one query that enter a fit: the masked structure and a seeded random sample of the others (LightGBM allows 10,000 rows per query;
                            # the public file's own header shows at most 1,962). The features were computed on the whole product set and stay as they are.


def sha(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()


def place_table(df: pd.DataFrame, col: str) -> dict:
    """Place of the masked structure per query (1 + the number of products scoring strictly higher), over the queries that hold it."""
    best = df[df.label == 1].groupby("qid")[col].max().rename("b")
    m = df.merge(best, left_on="qid", right_index=True)
    pl = (m[col] > m.b).groupby(m.qid).sum() + 1
    n = int(len(pl))
    return {"queries": n, "place_1": int((pl == 1).sum()), "place_le_5": int((pl <= 5).sum()), "place_le_25": int((pl <= 25).sum()),
            "mrr25": round(float(np.where(pl <= 25, 1.0 / pl, 0.0).mean()), 4) if n else None}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--rows", required=True)
    ap.add_argument("--module-dir", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--pylib", default=None)
    ap.add_argument("--folds", type=int, default=5)
    ap.add_argument("--threads", type=int, default=int(os.environ.get("EXP029_WORKERS", "4")))
    ap.add_argument("--name", default="own1")
    a = ap.parse_args()
    if a.pylib:
        sys.path.append(a.pylib)
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    import agr_port as AG
    import lightgbm as lgb

    t0 = time.time()
    out = Path(a.out); ds = out / "dataset"; ds.mkdir(parents=True, exist_ok=True)
    mod = Path(a.module_dir)
    for f in CODE_FILES:                                    # the public code files, unchanged: the same bytes as the pinned copy
        assert sha(mod / f) == AG.FILES[f][1], f
    core = (mod / "analog_core.py").read_text()
    import ast
    lit = {n.targets[0].id: ast.literal_eval(n.value) for n in ast.parse(core).body if isinstance(n, ast.Assign) and getattr(n.targets[0], "id", "") in ("FEATS", "PATH_CODES")}
    feats15, codes = lit["FEATS"], lit["PATH_CODES"]          # two literal lists of the module, read as text (nothing of it is run here)
    fp = ["fp_ab_z", "fp_ab_rank", "fp_f0_z", "fp_f0_rank"]
    assert "FP_FEATS = %r" % fp in core.replace('"', "'")
    pub = lgb.Booster(model_file=str(mod / RANKER))
    feats = pub.feature_name()
    assert feats == feats15 + fp, "the public file's feature order"

    rows, infos = [], []
    for p in ("np", "e180", "other"):
        f = Path(a.rows) / f"{p}_rows.parquet"
        if f.is_file():
            rows.append(pd.read_parquet(f).assign(panel=p)); infos.append(pd.read_parquet(Path(a.rows) / f"{p}_info.parquet").assign(panel=p))
    r = pd.concat(rows, ignore_index=True).sort_values(["panel", "qid"], kind="stable").reset_index(drop=True)
    info = pd.concat(infos, ignore_index=True)
    assert r.qid.nunique() == len(r[["panel", "qid"]].drop_duplicates()), "a molecule sits in one panel only"
    r["path_code"] = pd.Categorical(r.path_code, categories=codes)
    for c in fp:
        r[c] = np.nan
    r["fold"] = [int(hashlib.sha1(k.encode()).hexdigest()[:8], 16) % a.folds for k in r.key]
    r["host"] = r.panel == REF
    pos = r.groupby("qid").label.transform("sum") > 0
    r["trainable"] = pos & (r.groupby("qid").label.transform("size") >= 2)
    r["u"] = np.random.default_rng(0).random(len(r))
    r["fit_row"] = (r.label == 1) | (r.groupby("qid").u.rank(method="first") <= CAP)
    params = {**PARAMS, "num_threads": max(1, min(a.threads, 8))}

    def fit(mask):
        d = r[mask & r.trainable & r.fit_row]
        return lgb.train(params, lgb.Dataset(d[feats], d.label, group=d.groupby("qid", sort=False).size().to_numpy(), free_raw_data=False), num_boost_round=ROUNDS), int(d.qid.nunique()), int(len(d))

    sets = {"all": np.ones(len(r), bool), "no_e180": (r.panel != "e180").to_numpy(), "np_only": r.host.to_numpy()}
    sets = {k: v for k, v in sets.items() if k == "all" or not v.all()}
    oof = {k: np.full(len(r), np.nan) for k in sets}
    for k in sets:
        for fo in range(a.folds):
            held = (r.host & (r.fold == fo)).to_numpy()
            if not held.any():
                continue
            m, _, _ = fit(sets[k] & ~held)
            oof[k][held] = m.predict(r.loc[held, feats])
        print(f"folds done: {k}, {time.time() - t0:.0f}s", flush=True)
    for k in sets:
        r["s_" + k] = oof[k]
    table = {}
    h = r[r.host & pos]
    for dname, dmask in (("draw0", h.qid.str.endswith("#0")), ("draws", ~h.qid.str.endswith("#0")), ("every", np.ones(len(h), bool))):
        sub = h[dmask]
        if len(sub):
            table[f"{REF}/{dname}"] = {"public_no_fp": place_table(sub, "pub"), **{k: place_table(sub, "s_" + k) for k in sets}}
    print(json.dumps(table, indent=1), flush=True)
    order = list(sets)                                     # larger sets first: a tie goes to the larger one
    pick = max(order, key=lambda k: (table[f"{REF}/every"][k]["mrr25"], -order.index(k)))

    # the scale: one straight line so that the same shares of the reference panel's rows pass LO and HI as under the public file's scores
    hr = r[r.host]
    own_s, pub_s = hr["s_" + pick].to_numpy(), hr["pub"].to_numpy()
    f_lo, f_hi = float((pub_s >= LO).mean()), float((pub_s >= HI).mean())
    assert 0.0 < f_hi < f_lo < 1.0, (f_lo, f_hi)
    t_lo, t_hi = float(np.quantile(own_s, 1.0 - f_lo)), float(np.quantile(own_s, 1.0 - f_hi))
    assert t_hi > t_lo
    sa = (HI - LO) / (t_hi - t_lo); sb = LO - sa * t_lo
    cal = sa * own_s + sb
    bonus = lambda s: np.where(s >= -1.0, 0.5 * (1.0 + np.clip(s, -3.0, 3.0) / 3.0), 0.0)
    lab = hr.label.to_numpy() == 1
    scale = {"a": sa, "b": sb, "anchors": [LO, HI], "share_of_reference_rows_at_or_above": [round(f_lo, 5), round(f_hi, 5)], "own_scores_at_the_anchors": [t_lo, t_hi],
             "masked_structures_with_a_bonus": {"ours": round(float((cal[lab] >= -1).mean()), 4), "public_no_fp": round(float((pub_s[lab] >= -1).mean()), 4)},
             "other_products_with_a_bonus": {"ours": round(float((cal[~lab] >= -1).mean()), 4), "public_no_fp": round(float((pub_s[~lab] >= -1).mean()), 4)},
             "mean_bonus_masked_structures": {"ours": round(float(bonus(cal[lab]).mean()), 4), "public_no_fp": round(float(bonus(pub_s[lab]).mean()), 4)},
             "mean_bonus_other_products": {"ours": round(float(bonus(cal[~lab]).mean()), 4), "public_no_fp": round(float(bonus(pub_s[~lab]).mean()), 4)}}
    print(json.dumps({"final_training_set": pick, "scale": scale}, indent=1), flush=True)

    final, n_q, n_rows = fit(sets[pick])
    raw = final.predict(r[feats])
    for ti, tree in enumerate(final.dump_model()["tree_info"]):
        for li in range(int(tree["num_leaves"])):
            final.set_leaf_output(ti, li, sa * final.get_leaf_output(ti, li) + (sb if ti == 0 else 0.0))
    final.save_model(str(ds / RANKER))
    back = lgb.Booster(model_file=str(ds / RANKER))
    err = float(np.abs(back.predict(r[feats]) - (sa * raw + sb)).max())
    assert back.feature_name() == feats and back.num_trees() == ROUNDS and err < 1e-6, err
    imp = dict(zip(feats, (int(x) for x in back.feature_importance("split"))))
    assert all(imp[c] == 0 for c in fp), "our model must not read the fingerprint features"
    for f in CODE_FILES:
        shutil.copyfile(mod / f, ds / f)
    slug = f"menoobedrosian/exp031-analog-{a.name}"
    (ds / "dataset-metadata.json").write_text(json.dumps({"title": slug.split("/")[1], "id": slug, "licenses": [{"name": "other"}]}, indent=2) + "\n")
    q = info.merge(r[["qid", "panel"]].drop_duplicates(), on=["qid", "panel"], how="left")
    man = {"what": "the analog channel's files for an OWN build: the four public code files unchanged and OUR ranker under the file name the public cell loads",
           "dataset": slug, "files": {f: [(ds / f).stat().st_size, sha(ds / f)] for f in CODE_FILES + (RANKER,)},
           "public_code_files_identical_to_the_pinned_copy": True, "public_ranker_file_not_in_this_dataset_sha256": AG.FILES[RANKER][1],
           "recipe": {**PARAMS, "num_boost_round": ROUNDS, "features": feats, "fingerprint_features": "empty in training; zero splits", "products_per_query_cap": CAP},
           "rows": {p: {"molecules": int(info[info.panel == p].key.nunique()), "queries": int((info.panel == p).sum()), "queries_holding_the_masked_structure": int(r[(r.panel == p) & pos].qid.nunique()),
                        "products": int((r.panel == p).sum())} for p in sorted(r.panel.unique())},
           "final_training_set": pick, "final_queries": n_q, "final_products": n_rows, "folds": a.folds, "fold_table": table, "scale": scale, "scale_check_max_abs_error": err,
           "split_counts": imp, "labels": "training molecules of the competition's train.parquet, masked in the channel's library; no test data", "seconds": round(time.time() - t0, 1)}
    (out / "MANIFEST.json").write_text(json.dumps(man, indent=1) + "\n")
    print(json.dumps({k: man[k] for k in ("files", "rows", "final_training_set", "final_queries", "final_products", "scale_check_max_abs_error", "split_counts", "seconds")}, indent=1), flush=True)


if __name__ == "__main__":
    main()
