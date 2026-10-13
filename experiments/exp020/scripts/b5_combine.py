"""EXP020 B5: combine forward scores, prior and fingerprint into the Mirror-first ranking and evaluate it on half T (labels used for counting only).

final = z(forward) + a z(prior) + b z(fingerprint), z over the molecule's scored candidates (the first N of the preselection order). forward = mean (or max) over the molecule's
spectra of the per-spectrum Mirror/GLACIER similarity (NaN spectra skipped; a molecule no spectrum of which the model covers gets z(forward) = 0, i.e. the list falls back to prior +
fingerprint). Reports per stratum (n, Mirror-clean and Mirror-seen separately): truth in the scored set, recall@25/100, MRR of the top-25 list, next to the PubChem channel's list
(G1i) and R's final list on the same molecules.

    python b5_combine.py --tag mirror_T10k [--half T] [--grid]    ->  manifests/bt_<tag>.json
"""
from __future__ import annotations

import argparse
import itertools
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import common as C  # noqa: E402

A_GRID = (-0.5, 0.0, 0.25, 0.5, 1.0)
B_GRID = (0.5, 1.0, 2.0, 3.0, 4.0, 6.0)
N_GRID = (1000, 3000, 10000)


def z(x: np.ndarray) -> np.ndarray:
    x = np.where(np.isfinite(x), x, np.nan)
    if np.isnan(x).all():
        return np.zeros(len(x))
    out = (x - np.nanmean(x)) / (np.nanstd(x) + 1e-9)
    return np.nan_to_num(out, nan=-10.0)


def z_nan(x: np.ndarray) -> np.ndarray:
    """z over the non-NaN entries; NaN stays NaN."""
    ok = np.isfinite(x)
    out = np.full(len(x), np.nan)
    if ok.sum() > 1 and np.nanstd(x[ok]) > 0:
        out[ok] = (x[ok] - np.nanmean(x[ok])) / np.nanstd(x[ok])
    return out


def two_step_order(d_all: pd.DataFrame, x: int, a0: float = 1.0) -> np.ndarray:
    """deployed preselection: step 1 = ECFP4-only score + prior over ALL formula candidates -> top x; step 2 = full fingerprint score + prior within those x. -> candidate positions, best first."""
    s1 = z(d_all["fp1"].to_numpy(float)) + a0 * z(d_all["pop"].to_numpy(float))
    top = np.argsort(-s1, kind="stable")[:x]
    s2 = z(d_all["fz"].to_numpy(float)[top]) + a0 * z(d_all["pop"].to_numpy(float)[top])
    return top[np.argsort(-s2, kind="stable")]


ADDUCT_PRIORITY = {"[M+H]+": 0, "[M+NH4]+": 1, "[M-H]-": 2, "[M+Na]+": 3, "[M-H2O+H]+": 4, "[M+K]+": 5, "[M+Cl]-": 6, "[M]+": 7}
_ADD = {}


def spectrum_adducts() -> dict:
    if not _ADD:
        te = pd.read_parquet(C.BENCH / "test.parquet", columns=["molecule_id", "spectrum_id", "adduct"])
        _ADD.update({(str(r.molecule_id), str(r.spectrum_id)): r.adduct for r in te.itertuples()})
    return _ADD


def load_molecule(mid: str, tag: str, two_step_x: int = 0, max_spectra: int = 0) -> pd.DataFrame | None:
    f = C.D20 / "scores" / tag / f"{mid}.npz"
    if not f.exists():
        return None
    s = np.load(f, allow_pickle=False)
    d_all = pd.read_parquet(C.D20 / f"cand/mol/{mid}.parquet", columns=["key", "smiles", "in_pool", "fz", "fp1", "pop", "in_train"])
    pos = s["pos"]
    S = s["S"]
    if max_spectra and S.ndim == 2 and S.shape[1] > max_spectra:
        # the deployed stage scores at most `max_spectra` spectra per molecule, chosen by adduct priority then spectrum order (stage/mf_stage.py::spectrum_items)
        add = spectrum_adducts()
        sids = [str(x) for x in s["spectrum_ids"]]
        order = sorted(range(len(sids)), key=lambda j: (ADDUCT_PRIORITY.get(add[(mid, sids[j])], 9), j))[:max_spectra]
        S = S[:, sorted(order)]
    if two_step_x:
        # emulate the deployed two-step preselection on the scored set: keep the candidates of the two-step order that carry scores (pos = full-fingerprint order, top 10k)
        order = two_step_order(d_all, two_step_x)
        where = {int(p): j for j, p in enumerate(pos)}
        keep = [(i, where[int(c)]) for i, c in enumerate(order) if int(c) in where]
        pos = np.array([int(order[i]) for i, _ in keep], dtype=int)
        S = S[[j for _, j in keep]] if S.size else S
    d = d_all.iloc[pos].reset_index(drop=True)
    d["fwd_mean"] = np.nanmean(S, axis=1) if S.size else np.nan
    d["fwd_max"] = np.nanmax(S, axis=1) if S.size else np.nan
    if S.size:
        Zs = np.stack([z_nan(S[:, j]) for j in range(S.shape[1])], axis=1)   # per-spectrum z over the scored candidates, then the mean over spectra
        d["fwd_zmean"] = np.where(np.isnan(Zs).all(axis=1), np.nan, np.nanmean(Zs, axis=1))
    else:
        d["fwd_zmean"] = np.nan
    d["n_sp"] = int(S.shape[1]) if S.ndim == 2 else 0
    d["pre_rank"] = np.arange(len(d))
    return d


def final_list(d: pd.DataFrame, a: float, b: float, agg: str, n: int, nonpool: bool = False, k: int = 25):
    d = d[d.pre_rank < n]
    if nonpool:
        d = d[~d.in_pool]
    if not len(d):
        return d.iloc[:0], np.zeros(0)
    fwd = z(d["fwd_" + agg].to_numpy(float)) if d["fwd_" + agg].notna().any() else np.zeros(len(d))
    s = fwd + a * z(d["pop"].to_numpy(float)) + b * z(d["fz"].to_numpy(float))
    o = np.argsort(-s, kind="stable")[:k]
    return d.iloc[o], s[o]


def rr_of(keys: list, truth: str, k: int = 25) -> float:
    for i, x in enumerate(keys[:k], 1):
        if x == truth:
            return 1.0 / i
    return 0.0


def evaluate(mols: pd.DataFrame, data: dict, a: float, b: float, agg: str, n: int, nonpool: bool = False) -> pd.DataFrame:
    rows = []
    for r in mols.itertuples():
        d = data.get(r.molecule_id)
        if d is None:
            continue
        top, _ = final_list(d, a, b, agg, n, nonpool, k=100)
        keys = top.key.tolist()
        rows.append(dict(molecule_id=r.molecule_id, stratum=r.stratum, mirror_seen=r.mirror_seen, rr=rr_of(keys, r.truth_key), r25=float(r.truth_key in keys[:25]), r100=float(r.truth_key in keys[:100]),
                         in_set=float((d[d.pre_rank < n].key == r.truth_key).any())))
    return pd.DataFrame(rows)


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--tag", required=True)
    ap.add_argument("--half", default="T")
    ap.add_argument("--grid", action="store_true")
    ap.add_argument("--nonpool", action="store_true")
    a = ap.parse_args()
    if a.half != "T":
        sys.exit("half C is read only through the ledgered acceptance path")
    lab = pd.read_parquet(C.BENCH / "labels.parquet").merge(pd.read_parquet(C.BENCH / "strata.parquet"), on="molecule_id")
    mols = lab[lab.half == a.half]
    data = {}
    for r in mols.itertuples():
        d = load_molecule(r.molecule_id, a.tag)
        if d is not None:
            data[r.molecule_id] = d
    mols = mols[mols.molecule_id.isin(data)]
    print("molecules with scores:", len(mols), mols.groupby(["stratum", "mirror_seen"]).size().to_dict())
    pcl = json.loads((C.G1_RUN / "pc_lists.json").read_text())
    ch = pd.DataFrame([dict(molecule_id=r.molecule_id, rr_channel=rr_of(pcl.get(r.molecule_id, {}).get("pc_keys", []), r.truth_key),
                            r25_channel=float(r.truth_key in pcl.get(r.molecule_id, {}).get("pc_keys", [])[:25])) for r in mols.itertuples()])
    pd.set_option("display.width", 250)
    res = []
    grid = list(itertools.product(A_GRID, B_GRID, ("mean", "max", "zmean"), N_GRID)) if a.grid else [(1.0, 1.0, "mean", 10000), (0.0, 0.0, "mean", 10000)]
    for aa, bb, agg, n in grid:
        ev = evaluate(mols, data, aa, bb, agg, n, a.nonpool).merge(ch, on="molecule_id")
        for (s, seen), g in list(ev.groupby(["stratum", "mirror_seen"])) + [((s, "all"), g) for s, g in ev.groupby("stratum")]:
            res.append(dict(a=aa, b=bb, agg=agg, N=n, stratum=s, mirror_seen=seen, n=len(g), mrr=g.rr.mean(), r25=g.r25.mean(), r100=g.r100.mean(), in_set=g.in_set.mean(),
                            mrr_channel=g.rr_channel.mean(), r25_channel=g.r25_channel.mean()))
    out = pd.DataFrame(res)
    out.to_csv(C.D20 / f"eval/bt_{a.tag}.csv", index=False)
    sel = out[(out.stratum == "PUBCHEM") & (out.mirror_seen == False)].sort_values("mrr", ascending=False)  # noqa: E712
    print(sel.head(15).round(4).to_string(index=False))


if __name__ == "__main__":
    main()
