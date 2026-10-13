"""EXP020 Part A: a label-free formula score fixed on half T, and truth-formula recall@k per stratum.

Features come from a1_features.py (no labels). The score is a conditional-logit (softmax over a molecule's formula hypotheses) with a handful of features; labels
(the truth formula) are used ONLY to fit the weights on half T and to count recall. Half-T numbers are 5-fold cross-validated by scaffold cluster. Half C is not read
here (--read-c is refused unless a ledger purpose is given by the caller of the final acceptance, see evaluate_exp020).

    python a2_formula_rank.py            -> manifests/formula_score_T.json (weights, CV recall@k per stratum, cost), $D20/cand/hyp_scored.parquet (all molecules scored with the T-fit weights)
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.optimize import minimize

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import common as C  # noqa: E402

KS = (1, 2, 3, 5, 10, 20)
FEATURE_SETS = {
    "prior": ["log_ncand"],
    "votes": ["v_R", "v_PC", "v_ENG", "v_BASE"],
    "explain": ["expl_int5", "expl_cnt5", "expl_int10", "expl_miss", "n_imp"],
    "prior+votes": ["log_ncand", "has_train", "has_np", "log_pop_max", "v_R", "v_PC", "v_ENG", "v_BASE"],
    "prior+explain": ["log_ncand", "has_train", "has_np", "log_pop_max", "expl_int5", "expl_cnt5", "expl_int10", "expl_miss", "n_imp", "abs_err", "abs_err2"],
    "full_noR": ["log_ncand", "has_train", "has_np", "log_pop_max", "v_PC", "v_ENG", "v_BASE", "expl_int5", "expl_cnt5", "expl_int10", "expl_miss", "n_imp", "abs_err", "abs_err2"],
    "full": ["log_ncand", "has_train", "has_np", "log_pop_max", "v_R", "v_PC", "v_ENG", "v_BASE", "expl_int5", "expl_cnt5", "expl_int10", "expl_miss", "n_imp", "abs_err", "abs_err2"],
}


def build(h: pd.DataFrame) -> pd.DataFrame:
    h = h.copy()
    h["log_ncand"] = np.log(h.n_cand.clip(lower=1))
    h["has_train"] = (h.n_train > 0).astype(float)
    h["has_np"] = ((h.n_np + h.n_coco + (h.n_pool - h.n_train)) > 0).astype(float)
    h["log_pop_max"] = h.pop_max.fillna(0.0)
    h["expl_miss"] = h.expl_int5.isna().astype(float)
    # relative-to-molecule explained fractions: the best hypothesis of the molecule has the highest value; use raw (hypotheses share the same spectra) and z within molecule
    for c in ("expl_int5", "expl_cnt5", "expl_int10"):
        fill = h.groupby("molecule_id")[c].transform("min")
        h[c] = h[c].fillna(fill).fillna(0.0)
    h["n_imp"] = (h.n_adduct_impossible.fillna(0) > 0).astype(float)
    h["abs_err"] = h.err_ppm.abs().clip(upper=30.0) / 10.0
    h["abs_err2"] = h.abs_err ** 2
    for c in ("v_R", "v_PC", "v_ENG", "v_BASE"):
        h[c] = h[c] * 10.0
    return h


def fit(X: np.ndarray, grp: np.ndarray, y: np.ndarray, l2: float = 1.0) -> np.ndarray:
    """Conditional logit. grp: molecule index per row (rows grouped contiguously); y: 1 for the truth formula row (at most one per molecule)."""
    d = X.shape[1]
    starts = np.r_[0, np.flatnonzero(np.diff(grp)) + 1]
    ends = np.r_[starts[1:], len(grp)]
    has = np.add.reduceat(y, starts) > 0

    def f(w):
        s = X @ w
        smax = np.maximum.reduceat(s, starts)
        e = np.exp(s - np.repeat(smax, ends - starts))
        den = np.add.reduceat(e, starts)
        p = e / np.repeat(den, ends - starts)
        ll = (s[y > 0] - smax[has] - np.log(den[has])).sum()
        # gradient: sum over molecules with truth of (x_truth - sum_i p_i x_i)
        ex = np.add.reduceat(X * p[:, None], starts, axis=0)
        grad = X[y > 0].sum(0) - ex[has].sum(0)
        return -(ll - 0.5 * l2 * (w @ w)), -(grad - l2 * w)

    r = minimize(f, np.zeros(d), jac=True, method="L-BFGS-B", options=dict(maxiter=500))
    return r.x


def ranks(h: pd.DataFrame, score: np.ndarray) -> pd.DataFrame:
    """per molecule: rank of the truth formula (1-based; 10**6 if not among hypotheses), cumulative candidates of the top-k formulas."""
    h = h.assign(score=score)
    out = []
    for mid, g in h.groupby("molecule_id", sort=False):
        g = g.sort_values("score", ascending=False)
        t = np.flatnonzero(g.is_truth.values)
        rec = dict(molecule_id=mid, rank=int(t[0]) + 1 if len(t) else 10 ** 6)
        cs = np.cumsum(g.n_cand.values)
        for k in KS:
            rec[f"cost_k{k}"] = int(cs[min(k, len(cs)) - 1])
        out.append(rec)
    return pd.DataFrame(out)


def recall_table(r: pd.DataFrame, lab: pd.DataFrame) -> pd.DataFrame:
    m = lab[["molecule_id", "stratum", "half"]].merge(r, on="molecule_id")
    rows = []
    for s in ["LIB", "POOL", "PUBCHEM", "ABSENT", "ALL"]:
        g = m if s == "ALL" else m[m.stratum == s]
        rec = dict(stratum=s, n=len(g))
        for k in KS:
            rec[f"recall@{k}"] = float((g["rank"] <= k).mean())
        for k in (1, 2, 3, 5):
            rec[f"cost_k{k}_med"] = float(g[f"cost_k{k}"].median())
            rec[f"cost_k{k}_p90"] = float(g[f"cost_k{k}"].quantile(0.9))
        rows.append(rec)
    return pd.DataFrame(rows)


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--l2", type=float, default=1.0)
    ap.add_argument("--folds", type=int, default=5)
    ap.add_argument("--final", default="full", help="feature set of the model fitted on all of T and written to hyp_scored.parquet")
    a = ap.parse_args()
    h = pd.read_parquet(C.D20 / "cand/hyp_features.parquet")
    lab = pd.read_parquet(C.BENCH / "labels.parquet").merge(pd.read_parquet(C.BENCH / "strata.parquet"), on="molecule_id")
    h = h.merge(lab[["molecule_id", "formula", "half", "stratum", "scaffold"]].rename(columns={"formula": "truth_f"}), on="molecule_id")
    h["is_truth"] = (h.formula == h.truth_f)
    h = build(h).sort_values(["molecule_id"], kind="stable").reset_index(drop=True)
    scaf = lab.set_index("molecule_id").scaffold.fillna("")
    scaf = scaf.where(scaf != "", "acyc:" + scaf.index.to_series())
    T = h[h.half == "T"]
    mids_T = sorted(T.molecule_id.unique())
    rng = np.random.default_rng(20)
    clusters = sorted(set(scaf[mids_T]))
    fold_of_cluster = dict(zip(clusters, rng.permutation(len(clusters)) % a.folds))
    fold = pd.Series({m: fold_of_cluster[scaf[m]] for m in mids_T})
    res = {}
    labT = lab[lab.half == "T"]
    for name, cols in FEATURE_SETS.items():
        X_all = T[cols].to_numpy(float)
        mu, sd = X_all.mean(0), X_all.std(0) + 1e-9
        pred = np.zeros(len(T))
        for k in range(a.folds):
            tr = T.molecule_id.map(fold).ne(k).to_numpy()
            te = ~tr
            Xtr = (X_all[tr] - mu) / sd
            gtr = pd.factorize(T.molecule_id[tr])[0]
            w = fit(Xtr, gtr, T.is_truth[tr].to_numpy(float), a.l2)
            pred[te] = ((X_all[te] - mu) / sd) @ w
        if name == a.final:
            cv_pred = pred.copy()
        r = ranks(T, pred)
        tab = recall_table(r, labT)
        res[name] = {"cv_recall": tab.to_dict("records")}
        print(f"== {name}")
        print(tab[["stratum", "n"] + [f"recall@{k}" for k in KS] + ["cost_k3_med", "cost_k3_p90"]].round(3).to_string(index=False))
    # final fit of the chosen full model on all of T
    best = a.final
    cols = FEATURE_SETS[best]
    X_all = T[cols].to_numpy(float)
    mu, sd = X_all.mean(0), X_all.std(0) + 1e-9
    w = fit((X_all - mu) / sd, pd.factorize(T.molecule_id)[0], T.is_truth.to_numpy(float), a.l2)
    out = {"model": best, "features": cols, "mu": mu.tolist(), "sd": sd.tolist(), "w": w.tolist(), "l2": a.l2, "folds": a.folds, "fit_on": "half T", "cv": res}
    (C.MAN / "formula_score_T.json").write_text(json.dumps(out, indent=1))
    h["fscore"] = ((h[cols].to_numpy(float) - mu) / sd) @ w
    h["fscore_cv"] = np.nan
    h.loc[h.half == "T", "fscore_cv"] = cv_pred
    h.to_parquet(C.D20 / "cand/hyp_scored.parquet")
    print("weights", dict(zip(cols, np.round(w, 3))))


if __name__ == "__main__":
    main()
