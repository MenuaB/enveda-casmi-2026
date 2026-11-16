"""EXP030 Part C: the R1 stage logic shared by training (train_reranker.py) and the R1 notebook cell (build_r1.py embeds this text verbatim).

A shipped model is a JSON dict:
  {"kind": "logit"|"lgbm", "features": [...], "prep": {...} (logit: medians, means, sds, indicator columns), "coef"/"intercept" (logit) or "trees" (lgbm, from
   Booster.dump_model(), evaluated here in numpy so no LightGBM version enters the hidden run), "use": {"alpha": float|null (null = the score alone), "gate": float|null
   (act where library_max < gate; null = everywhere), "scope": "25"|"25+out"}}
order(): new order = z(-log position) + alpha * z(score) within the molecule's rows in scope (outsiders at position 26), or the score alone; stable sort, so ties keep the
incoming order (inside rows by position, then outsiders by source rank). The list is the first 25. The extlib overlay acts afterwards in the notebook (and is emulated
exactly in training).
"""
from __future__ import annotations

import numpy as np


def prep_fit(X: np.ndarray, names: list) -> dict:
    med = np.nanmedian(X, axis=0)
    med = np.where(np.isfinite(med), med, 0.0)
    ind = [i for i in range(X.shape[1]) if np.isnan(X[:, i]).any()]
    Z = prep_apply_raw(X, med, ind)
    mu, sd = Z.mean(0), Z.std(0)
    sd = np.where(sd > 1e-12, sd, 1.0)
    return {"medians": med.tolist(), "indicators": ind, "means": mu.tolist(), "sds": sd.tolist(), "names": list(names) + [f"isnan_{names[i]}" for i in ind]}


def prep_apply_raw(X, med, ind):
    Xi = np.where(np.isnan(X), np.asarray(med)[None, :], X)
    if ind:
        Xi = np.concatenate([Xi, np.isnan(X[:, ind]).astype(float)], axis=1)
    return Xi


def prep_apply(X: np.ndarray, prep: dict) -> np.ndarray:
    Z = prep_apply_raw(X, np.asarray(prep["medians"], float), list(prep["indicators"]))
    return (Z - np.asarray(prep["means"], float)[None, :]) / np.asarray(prep["sds"], float)[None, :]


def _tree_eval(node: dict, X: np.ndarray, idx: np.ndarray, out: np.ndarray) -> None:
    if "leaf_value" in node:
        out[idx] += float(node["leaf_value"])
        return
    f = int(node["split_feature"])
    thr = float(node["threshold"])
    x = X[idx, f]
    mt = node.get("missing_type", "None")
    dl = bool(node.get("default_left", True))
    if node.get("decision_type", "<=") != "<=":
        raise ValueError("only numerical <= splits are supported")
    nan = np.isnan(x)
    if mt == "NaN":
        go_left = np.where(nan, dl, x <= thr)
    elif mt == "Zero":
        miss = nan | (x == 0.0)
        go_left = np.where(miss, dl, x <= thr)
    else:                                   # 'None': NaN is treated as 0
        go_left = np.where(nan, 0.0 <= thr, x <= thr)
    _tree_eval(node["left_child"], X, idx[go_left], out)
    _tree_eval(node["right_child"], X, idx[~go_left], out)


def score(model: dict, X: np.ndarray) -> np.ndarray:
    X = np.asarray(X, dtype=np.float64)
    if model["kind"] == "logit":
        Z = prep_apply(X, model["prep"])
        return Z @ np.asarray(model["coef"], float) + float(model["intercept"])
    out = np.zeros(len(X), dtype=np.float64)
    idx = np.arange(len(X))
    for t in model["trees"]:
        _tree_eval(t["tree_structure"], X, idx, out)
    return out


def _z(v: np.ndarray) -> np.ndarray:
    sd = v.std()
    return (v - v.mean()) / sd if sd > 1e-12 else np.zeros_like(v)


def order(log_pos: np.ndarray, s: np.ndarray, alpha) -> np.ndarray:
    comb = s.astype(np.float64) if alpha is None else _z(-np.asarray(log_pos, np.float64)) + float(alpha) * _z(s.astype(np.float64))
    return np.argsort(-comb, kind="stable"), comb


def molecule_list(rows_smiles: np.ndarray, inside: np.ndarray, log_pos: np.ndarray, s: np.ndarray, library_max: float, incoming: list, use: dict):
    """the stage's list for one molecule (rows in table order: inside by position, then outsiders); returns (list, acted, comb or None)"""
    g = use.get("gate")
    lm = library_max if np.isfinite(library_max) else 0.0
    if g is not None and lm >= g:
        return list(incoming), False, None
    sel = np.ones(len(rows_smiles), bool) if use["scope"] == "25+out" else inside.astype(bool)
    if sel.sum() < 2:
        return list(incoming), False, None
    o, comb = order(log_pos[sel], s[sel], use.get("alpha"))
    new = [str(x) for x in rows_smiles[sel][o][:25]]
    return new, new != list(incoming[:25]), comb
