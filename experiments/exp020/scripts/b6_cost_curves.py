"""EXP020 B6: what the Mirror evidence is worth per unit of GPU time, on half T (labels used for counting only).

For the Mirror-clean half-T molecules scored at N = 10k (b4), per spectrum scores allow exact simulations of cheaper deployments:
  spectra   : score with only the first s spectra (priority [M+H]+ > [M+NH4]+ > [M-H]- > others), s = 1, 2, all
  N         : the first N candidates of the preselection order (nested), N = 500 ... 10k
  cascade   : N1 candidates with s1 spectra, the top M of them (by the combined score) re-scored with all spectra
Metrics per stratum: MRR of the top-25 list, recall@25, truth in the scored set.
    python b6_cost_curves.py --tag mirror_T10k --a 1 --b 1
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import common as C  # noqa: E402
import b5_combine as B5  # noqa: E402

PRIORITY = {"[M+H]+": 0, "[M+NH4]+": 1, "[M-H]-": 2, "[M+Na]+": 3, "[M-H2O+H]+": 4, "[M+K]+": 5, "[M+Cl]-": 6, "[M]+": 7}


def load(mid: str, tag: str):
    f = C.D20 / "scores" / tag / f"{mid}.npz"
    if not f.exists():
        return None
    s = np.load(f, allow_pickle=False)
    d = pd.read_parquet(C.D20 / f"cand/mol/{mid}.parquet", columns=["key", "in_pool", "fz", "pop"]).iloc[s["pos"]].reset_index(drop=True)
    return d, s["S"], [str(x) for x in s["spectrum_ids"]]


def rr(order_keys, truth):
    for i, k in enumerate(order_keys[:25], 1):
        if k == truth:
            return 1.0 / i
    return 0.0


def score(d, S, cols, n, a, b, agg="mean"):
    d = d.iloc[:n]
    S = S[:n][:, cols] if S.size else S[:n]
    if S.shape[1] == 0 or np.isnan(S).all():
        fwd = np.zeros(len(d))
    else:
        with np.errstate(all="ignore"):
            f = np.nanmean(S, axis=1) if agg == "mean" else np.nanmax(S, axis=1)
        fwd = B5.z(f)
    return fwd + a * B5.z(d["pop"].to_numpy(float)) + b * B5.z(d["fz"].to_numpy(float))


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--tag", default="mirror_T10k")
    ap.add_argument("--a", type=float, default=1.0)
    ap.add_argument("--b", type=float, default=1.0)
    a = ap.parse_args()
    lab = pd.read_parquet(C.BENCH / "labels.parquet").merge(pd.read_parquet(C.BENCH / "strata.parquet"), on="molecule_id")
    lab = lab[(lab.half == "T")]
    te = pd.read_parquet(C.BENCH / "test.parquet", columns=["molecule_id", "spectrum_id", "adduct"])
    ad = {(str(r.molecule_id), str(r.spectrum_id)): r.adduct for r in te.itertuples()}
    rows = []
    for r in lab.itertuples():
        got = load(r.molecule_id, a.tag)
        if got is None:
            continue
        d, S, sids = got
        order_sp = sorted(range(len(sids)), key=lambda j: (PRIORITY.get(ad[(r.molecule_id, sids[j])], 9), j))
        for N in (500, 1000, 2000, 3000, 5000, 10000):
            n = min(N, len(d))
            for s_name, cols in (("s1", order_sp[:1]), ("s2", order_sp[:2]), ("all", order_sp)):
                sc = score(d, S, cols, n, a.a, a.b)
                o = np.argsort(-sc, kind="stable")
                keys = d.key.to_numpy()[:n][o].tolist()
                rows.append(dict(stratum=r.stratum, mid=r.molecule_id, kind=f"N{N}_{s_name}", rr=rr(keys, r.truth_key), r25=float(r.truth_key in keys[:25]), in_set=float(r.truth_key in d.key.to_numpy()[:n]),
                                 n_sp=len(sids)))
        # cascade: N1 with 1 spectrum, top M re-scored with all
        for N1, M in ((3000, 300), (10000, 500), (10000, 1000)):
            n = min(N1, len(d))
            s1 = score(d, S, order_sp[:1], n, a.a, a.b)
            o1 = np.argsort(-s1, kind="stable")[:M]
            dd, SS = d.iloc[o1].reset_index(drop=True), S[o1]
            s2 = score(dd, SS, order_sp, len(dd), a.a, a.b)
            keys = dd.key.to_numpy()[np.argsort(-s2, kind="stable")].tolist()
            rows.append(dict(stratum=r.stratum, mid=r.molecule_id, kind=f"cascade_N{N1}_s1_top{M}_all", rr=rr(keys, r.truth_key), r25=float(r.truth_key in keys[:25]),
                             in_set=float(r.truth_key in d.key.to_numpy()[:n]), n_sp=len(sids)))
    df = pd.DataFrame(rows)
    tab = df.groupby(["stratum", "kind"]).agg(n=("rr", "size"), mrr=("rr", "mean"), r25=("r25", "mean"), in_set=("in_set", "mean")).reset_index()
    pd.set_option("display.width", 200); pd.set_option("display.max_rows", 500)
    print(tab[tab.stratum == "PUBCHEM"].round(4).to_string(index=False))
    tab.to_csv(C.D20 / f"eval/cost_curves_{a.tag}.csv", index=False)


if __name__ == "__main__":
    main()
