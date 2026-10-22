"""EXP023 Part D1: the label-free "R is probably wrong here" detector.

    detector_fit.py build   features for BENCH (all strata, R's own run) and the dev sets (C3-time, C3-absent: R's lists with the truth deleted) -> DEV/detector_features.parquet
    detector_fit.py fit     logistic regression on label "R's top-1 is wrong" (BENCH all strata + dev), molecule-level CV, operating point chosen on BENCH + dev only -> manifests/detector.json
Selection criteria (EXP022 gate, restated): the selected set must hold <= 5% of R's BENCH credit while covering >= 30% of R's top-1 misses on BENCH + dev. Features: scripts/detector_features.py (label-free).
"""
from __future__ import annotations

import json
import pickle
import sys
from multiprocessing import Pool
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import dev_common as C  # noqa: E402
sys.path.insert(0, str(C.STAGE_DIR))
import detector_features as DF  # noqa: E402
import genlib as G  # noqa: E402

BENCH_RUN = C.D22 / "runs/obs_bench"
OUT = C.DEV / "detector_features.parquet"
_cache: dict = {}


def keyof(smiles):
    k = _cache.get(smiles, 0)
    if k == 0:
        k = G.official_key(smiles.split("|")[0], 10)
        _cache[smiles] = k
    return k


def one(args):
    mid, dump_part, truth_key = args
    f = DF.features(mid, dump_part, keyof)
    r = dump_part["R"].get(mid) or []
    keys = [keyof(s) for s in r[:25]]
    rank = (keys.index(truth_key) + 1) if truth_key in keys else 0
    f.update(mid=mid, top1_correct=int(bool(keys) and keys[0] == truth_key), r_credit=(1.0 / rank if rank else 0.0), r_in_25=int(rank > 0))
    return f


def bench_dump():
    st = pickle.load(open(BENCH_RUN / "exp017_stage_dump.pkl", "rb"))
    r = pd.read_csv(BENCH_RUN / "submission_R.csv")
    rows = {str(m): [x for x in str(v).split(";") if x] for m, v in zip(r.molecule_id, r.smiles)}
    fwd = {}
    for m, lst in rows.items():
        ice = st["ICE_SCORES"].get(m) or {}
        gl = (st["GL_SCORES"].get(m) or {}) if isinstance(st["GL_SCORES"], dict) else {}
        fwd[m] = {x: (ice.get(x), gl.get(x)) for x in lst[:5]}
    return dict(BASE={m: (v[0][:60], v[1][:60], v[2]) for m, v in st["BASE"].items()}, PC=st["PC"], ENG=st["ENG"], R=rows, FWD=fwd)


def build(workers=8):
    tasks = []
    labels = pd.read_parquet(C.D19 / "bench_v1/labels.parquet").set_index("molecule_id")
    strata = pd.read_parquet(C.D19 / "bench_v1/strata.parquet").set_index("molecule_id")
    d = bench_dump()
    for m in labels.index:
        tasks.append((m, {k: {m: v[m]} if m in v else {} for k, v in d.items()}, labels.loc[m, "truth_key"]))
    meta = {m: ("BENCH", strata.loc[m, "stratum"], strata.loc[m, "half"]) for m in labels.index}
    for dset in ("c3time", "c3abs"):
        dd = pickle.load(open(C.DEV / dset / "dump.pkl", "rb"))
        lab = pd.read_parquet(C.DEV / dset / "labels.parquet").set_index("molecule_id")
        for m in lab.index:
            if m in dd["R"]:
                tasks.append((m, {k: {m: v[m]} if m in v else {} for k, v in dd.items() if isinstance(v, dict)}, lab.loc[m, "truth_key"]))
                meta[m] = ("DEV", dset, "")
    with Pool(workers) as pool:
        rows = list(pool.imap_unordered(one, tasks, chunksize=8))
    df = pd.DataFrame(rows)
    df["source"] = df.mid.map(lambda m: meta[m][0])
    df["stratum"] = df.mid.map(lambda m: meta[m][1])
    df["half"] = df.mid.map(lambda m: meta[m][2])
    df.to_parquet(OUT)
    print(df.groupby(["source", "stratum"]).agg(n=("mid", "size"), top1=("top1_correct", "mean"), credit=("r_credit", "sum")).round(3))


def fit():
    from sklearn.linear_model import LogisticRegression
    from sklearn.metrics import roc_auc_score
    from sklearn.model_selection import GroupKFold
    from sklearn.preprocessing import StandardScaler
    df = pd.read_parquet(OUT)
    feats = [f for f in DF.FEATURES if f not in ("gen_gap", "has_gen", "r_rank_fit")]
    y = 1 - df.top1_correct.to_numpy()
    X = df[feats].to_numpy(float)
    import hashlib
    groups = df.mid.map(lambda m: int(hashlib.md5(m.encode()).hexdigest()[:8], 16) % 5).to_numpy()
    bench = (df.source == "BENCH").to_numpy()
    pred = np.zeros(len(df))
    for tr, te in GroupKFold(5).split(X, y, groups):
        sc = StandardScaler().fit(X[tr])
        model = LogisticRegression(C=0.5, max_iter=2000, class_weight="balanced").fit(sc.transform(X[tr]), y[tr])
        pred[te] = model.predict_proba(sc.transform(X[te]))[:, 1]
    res = {"features": feats, "n": int(len(df)), "n_bench": int(bench.sum()), "n_dev": int((~bench).sum()), "auc_cv_all": float(roc_auc_score(y, pred)), "auc_cv_bench": float(roc_auc_score(y[bench], pred[bench]))}
    # operating points: threshold on the CV score; credit share of R on BENCH and miss coverage on BENCH + dev
    total_credit = df.loc[bench, "r_credit"].sum()
    rows = []
    for q in np.linspace(0.5, 0.99, 50):
        thr = np.quantile(pred, q)
        sel = pred >= thr
        credit_share = df.loc[bench & sel, "r_credit"].sum() / total_credit
        cover = (sel & (y == 1)).sum() / max((y == 1).sum(), 1)
        cover_bench = (sel & bench & (y == 1)).sum() / max((bench & (y == 1)).sum(), 1)
        rows.append({"quantile": round(float(q), 3), "threshold": float(thr), "selected": int(sel.sum()), "r_credit_share_bench": round(float(credit_share), 4), "miss_coverage_all": round(float(cover), 4), "miss_coverage_bench": round(float(cover_bench), 4)})
    res["operating_points"] = rows
    ok = [r for r in rows if r["r_credit_share_bench"] <= 0.05]
    res["best_under_5pct_credit"] = max(ok, key=lambda r: r["miss_coverage_all"]) if ok else None
    sc = StandardScaler().fit(X)
    model = LogisticRegression(C=0.5, max_iter=2000, class_weight="balanced").fit(sc.transform(X), y)
    res["final_model"] = {"mean": sc.mean_.tolist(), "scale": sc.scale_.tolist(), "coef": model.coef_[0].tolist(), "intercept": float(model.intercept_[0])}
    final_scores = model.predict_proba(sc.transform(X))[:, 1]
    for r in rows:      # the deployed model is the all-data fit: its threshold at each quantile is that quantile of its own scores on the same molecules
        r["final_threshold"] = float(np.quantile(final_scores, r["quantile"]))
    (C.REPO / "experiments/exp023/manifests/detector.json").write_text(json.dumps(res, indent=1))
    print(json.dumps({k: v for k, v in res.items() if k not in ("operating_points", "final_model")}, indent=1))
    print(pd.DataFrame(rows).iloc[::5].to_string(index=False))


if __name__ == "__main__":
    {"build": build, "fit": fit}[sys.argv[1]]()
