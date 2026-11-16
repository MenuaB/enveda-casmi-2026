"""EXP030 Part C 3.2-3.3: R1, nested identity-grouped cross-validation over the fixed search space, and the one gate reading.

    train_reranker.py --data DIR --features manifests/feature_list.json --out DIR [--manifests experiments/exp030/manifests]

Search space (PLAN 3.2, fixed): model settings {logit C .01 / .1 / 1 (L2, class weights balanced per molecule), LightGBM LambdaRank 200 trees lr .05 num_leaves 7 / 15
min_data_in_leaf 20} x use {alpha .25 / .5 / 1 / 2, score alone} x gate {library_max < .7, < .9, everywhere} x scope {final 25, 25 + outsiders} = 150, seed 30.
Rows: the stage list's candidates and the outside candidates (r1_features); target: key = truth key. ABS molecules are bystanders: not fitted, reported.
Folds: StratifiedGroupKFold(5) by identity (cluster = truth key; CAT2 twins together), stratified by stratum, seed 30. Inner folds (5) inside each outer training part pick
the configuration with the largest composite C = .16 dNPX + .31 dCAT2 + .13 dNIT among those whose every stratum's inner delta >= -.005; "no stage" (C = 0) is always
permitted. The outer out-of-fold lists give the gate reading (read once). The shipped model: the same selection on all data, refitted on all rows.
Every list is scored after the extlib overlay (exact emulation from the replay's recorded matches). Scores in float64; ties broken by the incoming order.
"""
from __future__ import annotations

import argparse
import hashlib
import itertools
import json
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.insert(0, str(Path(__file__).resolve().parents[3]))
import r1_features as RF  # noqa: E402
import r1_stage as ST  # noqa: E402

SEED = 30
W = {"NPX": 0.16, "CAT2": 0.31, "NIT": 0.13}
MODELS = [("logit", 0.01), ("logit", 0.1), ("logit", 1.0), ("lgbm", 7), ("lgbm", 15)]
USES = [{"alpha": a, "gate": g, "scope": s} for a in (0.25, 0.5, 1.0, 2.0, None) for g in (0.7, 0.9, None) for s in ("25", "25+out")]
FIT_STRATA = ("NPX", "CAT2", "NIT")


def overlay(lst, hit):
    if not hit:
        return list(lst)
    ms = hit[0]
    return [ms] + [s for s in lst if s != ms] if ms in lst else ([ms] + list(lst))[:25]


class Data:
    def __init__(self, ddir: Path, feats: list):
        tabs, self.L1, self.hits = [], {}, {}
        for n in ("npx", "cat2abs", "nit"):
            p = ddir / f"table_{n}.parquet"
            if not p.is_file():
                continue
            tabs.append(pd.read_parquet(p))
            lj = json.loads((ddir / f"lists_{n}.json").read_text())
            self.L1.update(lj["L1"])
            self.hits.update({m: h for m, h in lj["hits"].items()})
        T = pd.concat(tabs, ignore_index=True)
        T["molecule_id"] = T.molecule_id.astype(str)
        self.T = T
        self.feats = feats
        self.X = T[feats].to_numpy(dtype=np.float64)
        self.mols = list(dict.fromkeys(T.molecule_id))
        g = T.groupby("molecule_id", sort=False).indices
        self.idx = {m: np.asarray(g[m]) for m in self.mols}
        first = T.groupby("molecule_id", sort=False).first()
        self.stratum = first.stratum.to_dict()
        self.cluster = first.cluster.astype(str).to_dict()
        self.libmax = first.library_max.to_dict()
        self.key = dict(zip(T.smiles, T.key14))
        tk = T[T.target == 1].groupby("molecule_id").key14.first().to_dict()
        self.truth = {m: tk.get(m) for m in self.mols}            # None when the truth is in no row (it can then only enter through the overlay)
        self.truth_any = {}                                                   # molecule -> truth key (for overlay insertions and absent truths)
        for n in ("npx", "cat2abs", "nit"):
            if (ddir / f"truth_{n}.json").is_file():
                self.truth_any.update(json.loads((ddir / f"truth_{n}.json").read_text()))
        self.base_rr = {m: self.rr(m, overlay(self.L1[m], self.hits.get(m))) for m in self.mols}

    def keyof(self, s):
        k = self.key.get(s)
        if k is None:
            from casmi_harness.identity import official_key       # 5 s tautomer timeout (overlay insertions of large structures)
            try:
                k = official_key(s, 5)
            except Exception:
                k = None
            self.key[s] = k
        return k

    def rr(self, m, lst):
        t = self.truth_any[m]
        for i, s in enumerate(lst[:25]):
            if self.keyof(s) == t:
                return 1.0 / (i + 1)
        return 0.0


def fit(data: Data, rows: np.ndarray, kind, param):
    X, y = data.X[rows], data.T.target.to_numpy()[rows]
    mol = data.T.molecule_id.to_numpy()[rows]
    if kind == "logit":
        from sklearn.linear_model import LogisticRegression
        prep = ST.prep_fit(X, data.feats)
        Z = ST.prep_apply(X, prep)
        w = np.zeros(len(y))
        df = pd.DataFrame({"m": mol, "y": y})
        npos = df.groupby("m").y.transform("sum").to_numpy()
        nneg = df.groupby("m").y.transform(lambda v: (v == 0).sum()).to_numpy()
        w = np.where(y == 1, 0.5 / np.maximum(npos, 1), 0.5 / np.maximum(nneg, 1))
        clf = LogisticRegression(C=param, l1_ratio=0, max_iter=5000, tol=1e-8, solver="lbfgs", random_state=SEED)
        clf.fit(Z, y, sample_weight=w)
        return {"kind": "logit", "features": data.feats, "prep": prep, "coef": clf.coef_[0].astype(float).tolist(), "intercept": float(clf.intercept_[0]), "C": param}
    import lightgbm as lgb
    order = np.argsort(mol, kind="stable")
    Xs, ys, ms = X[order], y[order], mol[order]
    grp = pd.Series(ms).groupby(ms, sort=False).size().to_numpy()
    rk = lgb.LGBMRanker(objective="lambdarank", n_estimators=200, learning_rate=0.05, num_leaves=param, min_child_samples=20, random_state=SEED,
                        n_jobs=8, deterministic=True, force_row_wise=True, verbose=-1)
    rk.fit(Xs, ys, group=grp)
    dump = rk.booster_.dump_model()
    return {"kind": "lgbm", "features": data.feats, "trees": dump["tree_info"], "num_leaves": param, "_booster": rk.booster_}


def predict(model, data: Data, rows):
    return ST.score(model, data.X[rows])


def evaluate(data: Data, mols, scores: dict, use: dict, want_detail=False):
    """per molecule: (delta vs base, new rr, base rr, acted, tie) for the configuration; scores: molecule -> score array over its rows"""
    out = {}
    T = data.T
    sm, ins, lp = T.smiles.to_numpy(), T.inside.to_numpy(), T.log_pos.to_numpy()
    tg = T.target.to_numpy()
    for m in mols:
        ix = data.idx[m]
        lst, acted, comb = ST.molecule_list(sm[ix], ins[ix], lp[ix], scores[m], float(data.libmax.get(m, np.nan)), data.L1[m], use)
        new = data.rr(m, overlay(lst, data.hits.get(m)))
        tie, new_ts = False, new
        if acted and comb is not None:
            sel = np.ones(len(ix), bool) if use["scope"] == "25+out" else ins[ix].astype(bool)
            t = tg[ix][sel]
            if t.sum() == 1:
                tv = comb[t == 1][0]
                tie = bool((comb == tv).sum() > 1)
                if tie and not data.hits.get(m):      # tie-split RR: the truth equally likely at every position of its tie group (lists the overlay leaves alone)
                    srt = np.sort(-comb)
                    lo, hi = int(np.searchsorted(srt, -tv, "left")), int(np.searchsorted(srt, -tv, "right")) - 1
                    new_ts = float(np.mean([1.0 / (k + 1) if k < 25 else 0.0 for k in range(lo, hi + 1)]))
        out[m] = (new - data.base_rr[m], new, data.base_rr[m], acted, tie, new_ts)
    return out


def composite(data: Data, ev: dict, strata=FIT_STRATA):
    d = {}
    for s in strata:
        v = [ev[m][0] for m in ev if data.stratum[m] == s]
        if v:
            d[s] = float(np.mean(v))
    return sum(W[s] * d[s] for s in d), d


def oof_scores(data: Data, mols, folds_of, kind, param):
    """inner OOF scores over `mols` with the given inner fold assignment"""
    sc = {}
    for f in sorted(set(folds_of.values())):
        tr = [m for m in mols if folds_of[m] != f and data.stratum[m] in FIT_STRATA]
        va = [m for m in mols if folds_of[m] == f]
        rows = np.concatenate([data.idx[m] for m in tr])
        mdl = fit(data, rows, kind, param)
        for m in va:
            sc[m] = predict(mdl, data, data.idx[m])
    return sc


def make_folds(data: Data, mols, seed):
    from sklearn.model_selection import StratifiedGroupKFold
    y = [data.stratum[m] for m in mols]
    g = [data.cluster[m] for m in mols]
    skf = StratifiedGroupKFold(n_splits=5, shuffle=True, random_state=seed)
    fo = {}
    for k, (_, va) in enumerate(skf.split(np.zeros(len(mols)), y, g)):
        for i in va:
            fo[mols[i]] = k
    return fo


def select(data: Data, mols, seed, log: list, tag: str):
    """inner selection over the 150 configurations; returns (config or None, table of inner readings)"""
    inner = make_folds(data, mols, seed)
    best, best_c, table = None, 0.0, []
    for kind, param in MODELS:
        sc = oof_scores(data, mols, inner, kind, param)
        for use in USES:
            ev = evaluate(data, mols, sc, use)
            c, d = composite(data, ev)
            feasible = all(v >= -0.005 for v in d.values())
            table.append({"model": [kind, param], "use": use, "C": c, "deltas": d, "feasible": feasible})
            if feasible and c > best_c + 1e-12:
                best, best_c = {"model": [kind, param], "use": use}, c
    log.append({"tag": tag, "chosen": best, "C_inner": best_c, "n_feasible": sum(r["feasible"] for r in table), "n": len(table)})
    return best, table


def boot_gates(data: Data, ev: dict, rng, n=2000):
    res = {}
    per = {}
    for s in ("NPX", "CAT2", "NIT", "ABS"):
        ms = [m for m in ev if data.stratum[m] == s]
        if not ms:
            continue
        g = {}
        for m in ms:
            g.setdefault(data.cluster[m], []).append(ev[m][0])
        ids = list(g)
        v = np.array([np.mean(g[i]) for i in ids])
        b = rng.integers(0, len(v), (n, len(v)))
        draws = v[b].mean(1)
        per[s] = draws
        base1 = [m for m in ms if ev[m][2] == 1.0]
        lost1 = [m for m in base1 if ev[m][1] < 1.0]
        res[s] = {"n": len(ms), "identities": len(ids), "delta": float(v.mean()), "ci95": [float(np.quantile(draws, .025)), float(np.quantile(draws, .975))],
                  "base_mrr": float(np.mean([ev[m][2] for m in ms])), "new_mrr": float(np.mean([ev[m][1] for m in ms])),
                  "acted": int(sum(ev[m][3] for m in ms)), "gained": int(sum(ev[m][0] > 1e-12 for m in ms)), "lost": int(sum(ev[m][0] < -1e-12 for m in ms)),
                  "base_rank1": len(base1), "rank1_lost": len(lost1), "rank1_lost_share": (len(lost1) / len(base1)) if base1 else 0.0,
                  "ties": int(sum(ev[m][4] for m in ms)), "tie_share": float(np.mean([ev[m][4] for m in ms])),
                  "new_mrr_tie_split": float(np.mean([ev[m][5] for m in ms]))}
    cd = sum(W[s] * per[s] for s in W if s in per)
    res["composite"] = {"C": float(sum(W[s] * res[s]["delta"] for s in W if s in res)), "ci95": [float(np.quantile(cd, .025)), float(np.quantile(cd, .975))],
                        "lower_bound": float(np.quantile(cd, .025)), "strata_in": [s for s in W if s in res]}
    eq = sum(per[s] for s in W if s in per) / max(1, len([s for s in W if s in per]))
    res["composite_equal_weights"] = {"C": float(np.mean([res[s]["delta"] for s in W if s in res])), "ci95": [float(np.quantile(eq, .025)), float(np.quantile(eq, .975))]}
    return res


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--data", type=Path, required=True)
    ap.add_argument("--features", type=Path, required=True)
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("--manifests", type=Path, required=True)
    ap.add_argument("--with-nbr", action="store_true", help="Rule N adopted N-1c: add the list's nbr features (feature_list.json nbr_features_if_rule_n_adopts)")
    ap.add_argument("--smoke-permute", action="store_true", help="code test only: every molecule's target moved to a random row (no signal); writes nothing to manifests")
    a = ap.parse_args()
    t0 = time.time()
    fl = json.loads(a.features.read_text())
    if a.with_nbr:
        fl["features"] = list(fl["features"]) + list(fl["nbr_features_if_rule_n_adopts"])
    data = Data(a.data, fl["features"])
    if a.smoke_permute:                       # a code path test that cannot read the gates: the truth becomes a random candidate of each molecule
        r = np.random.default_rng(12345)
        tg = np.zeros(len(data.T), int)
        for m in data.mols:
            ix = data.idx[m]
            j = ix[r.integers(0, len(ix))]
            tg[j] = 1
            data.truth_any[m] = data.T.key14.iat[j]
        data.T["target"] = tg
        data.base_rr = {m: data.rr(m, overlay(data.L1[m], data.hits.get(m))) for m in data.mols}
        a.manifests = a.out / "smoke_manifests"
        a.manifests.mkdir(parents=True, exist_ok=True)
    mols = data.mols
    log: list = []
    outer = make_folds(data, mols, SEED)
    # G5 (a): folds by identity
    by_cluster = {}
    for m, f in outer.items():
        by_cluster.setdefault(data.cluster[m], set()).add(f)
    split_ids = [c for c, f in by_cluster.items() if len(f) > 1]
    a.out.mkdir(parents=True, exist_ok=True)
    folds = pd.DataFrame({"molecule_hash": [hashlib.sha256(m.encode()).hexdigest()[:16] for m in mols], "identity_hash": [hashlib.sha256(data.cluster[m].encode()).hexdigest()[:16] for m in mols],
                          "stratum": [data.stratum[m] for m in mols], "fold": [outer[m] for m in mols]})
    folds.to_parquet(a.manifests / "folds.parquet", index=False)
    oof_ev, chosen, inner_tables = {}, {}, {}
    for k in range(5):
        tr = [m for m in mols if outer[m] != k]
        va = [m for m in mols if outer[m] == k]
        cfg, table = select(data, tr, SEED + 1 + k, log, f"outer{k}")
        chosen[k] = cfg
        inner_tables[k] = table
        if cfg is None:
            for m in va:
                oof_ev[m] = (0.0, data.base_rr[m], data.base_rr[m], False, False, data.base_rr[m])
            continue
        rows = np.concatenate([data.idx[m] for m in tr if data.stratum[m] in FIT_STRATA])
        mdl = fit(data, rows, *cfg["model"])
        sc = {m: predict(mdl, data, data.idx[m]) for m in va}
        if not (a.out / "g5_model.json").is_file():     # G5 (b): the first outer fold's fitted model and configuration, for the notebook-stage parity check
            g5 = {k: v for k, v in mdl.items() if k != "_booster"}
            g5["use"] = cfg["use"]
            g5["outer_fold"] = k
            body = json.dumps(g5, sort_keys=True, separators=(",", ":"), default=float)
            (a.out / "g5_model.json").write_text(json.dumps({"sha256": hashlib.sha256(body.encode()).hexdigest(), "model": json.loads(body)}, sort_keys=True) + "\n")
        oof_ev.update(evaluate(data, va, sc, cfg["use"]))
        print(f"outer {k}: chosen {cfg} ({time.time() - t0:.0f}s)", flush=True)
    rng = np.random.default_rng(SEED)
    reading = boot_gates(data, oof_ev, rng)
    # full-data selection (the shipped configuration)
    cfg_all, table_all = select(data, mols, SEED + 99, log, "full")
    shipped = None
    if cfg_all is not None:
        rows = np.concatenate([data.idx[m] for m in mols if data.stratum[m] in FIT_STRATA])
        mdl = fit(data, rows, *cfg_all["model"])
        booster = mdl.pop("_booster", None)
        if booster is not None:                    # the numpy evaluator must equal LightGBM's own prediction (version-proof stage)
            ref = booster.predict(data.X[rows])
            mine = ST.score(mdl, data.X[rows])
            mdl["numpy_vs_lightgbm_max_abs_diff"] = float(np.max(np.abs(ref - mine)))
        mdl["use"] = cfg_all["use"]
        mdl["feature_list_sha256"] = fl.get("sha256")
        body = json.dumps(mdl, sort_keys=True, separators=(",", ":"), default=float)
        shipped = {"sha256": hashlib.sha256(body.encode()).hexdigest(), "model": json.loads(body)}
        (a.out / "model.json").write_text(json.dumps(shipped, sort_keys=True, default=float) + "\n")
    for k in list(chosen):
        if chosen[k] is not None:
            chosen[k] = {"model": chosen[k]["model"], "use": chosen[k]["use"]}
    oof = pd.DataFrame([{"molecule_hash": hashlib.sha256(m.encode()).hexdigest()[:16], "stratum": data.stratum[m], "delta": v[0], "new_rr": v[1], "base_rr": v[2], "acted": v[3], "tie": v[4], "new_rr_tie_split": v[5]}
                        for m, v in oof_ev.items()])
    oof.to_parquet(a.out / "oof.parquet", index=False)
    cv = {"utc": datetime.now(timezone.utc).isoformat(timespec="seconds"), "seed": SEED, "weights": W, "models": MODELS, "n_configs": len(MODELS) * len(USES),
          "molecules": {s: sum(1 for m in mols if data.stratum[m] == s) for s in ("NPX", "CAT2", "ABS", "NIT")}, "features": fl["features"],
          "folds_split_identities": len(split_ids), "outer_chosen": chosen, "selection_log": log, "full_data_choice": cfg_all, "reading": reading,
          "shipped_sha256": shipped["sha256"] if shipped else None, "seconds": round(time.time() - t0, 1),
          "inner_tables_top": {str(k): sorted(t, key=lambda r: -r["C"])[:10] for k, t in inner_tables.items()},
          "full_table_top": sorted(table_all, key=lambda r: -r["C"])[:15]}
    (a.manifests / "cv_report.json").write_text(json.dumps(cv, indent=1, default=float) + "\n")
    print(json.dumps({"reading": reading, "outer_chosen": chosen, "full": cfg_all, "split_ids": len(split_ids), "seconds": cv["seconds"]}, indent=1, default=float))


if __name__ == "__main__":
    main()
