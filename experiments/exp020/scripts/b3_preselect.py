"""EXP020 B3: how much truth does the N_max preselection (fingerprint score + prior) lose, per stratum, on half T (labels used for counting only).

For every half-T molecule: the candidate set (a2/b2), the truth position under preselection score  z(fz) + a0 z(pop)  (or fp1, the channel's pass-1 ECFP4-only score),
recall of the truth at N in {25, 200, 1000, 3000, 10000}, and the PubChem channel's own recall (truth in its top 25 / 200, from the G1i and deep-list dumps).

    python b3_preselect.py [--half T]      ->  manifests/preselect_T.json
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import common as C  # noqa: E402

NS = (25, 200, 1000, 3000, 10000)
A0 = (0.0, 0.25, 0.5, 1.0, 2.0)
CF = (0.0, 0.5, 1.0)   # weight of the log posterior of the candidate's formula


def z(x: np.ndarray) -> np.ndarray:
    x = np.where(np.isfinite(x), x, np.nan)
    mu, sd = np.nanmean(x), np.nanstd(x)
    out = (x - mu) / (sd + 1e-9)
    return np.nan_to_num(out, nan=-10.0)


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--half", default="T")
    a = ap.parse_args()
    if a.half != "T":
        sys.exit("half C is read only through the ledgered acceptance path")
    lab = pd.read_parquet(C.BENCH / "labels.parquet").merge(pd.read_parquet(C.BENCH / "strata.parquet"), on="molecule_id")
    lab = lab[lab.half == a.half]
    rows = []
    for r in lab.itertuples():
        f = C.D20 / f"cand/mol/{r.molecule_id}.parquet"
        if not f.exists():
            continue
        d = pd.read_parquet(f)
        tpos = np.flatnonzero((d.key == r.truth_key).values)
        rec = dict(molecule_id=r.molecule_id, stratum=r.stratum, mirror_seen=bool(r.mirror_seen), n=len(d), n_nonpool=int((~d.in_pool).sum()), truth_in=bool(len(tpos)),
                   truth_nonpool=bool(len(tpos) and not d.in_pool.iat[tpos[0]]))
        if len(tpos):
            t = tpos[0]
            for kind in ("fz", "fp1"):
                base = z(d[kind].to_numpy(float))
                zp = z(d["pop"].to_numpy(float))
                lpf = d["lpf"].to_numpy(float)
                for a0 in A0:
                    for c in (CF if kind == "fz" else (0.0,)):
                        s = base + a0 * zp + c * lpf
                        rec[f"rank_{kind}_a{a0}_c{c}"] = int((s > s[t]).sum()) + 1
        rows.append(rec)
    df = pd.DataFrame(rows)
    out = {"n": len(df)}
    res = []
    for s in ("LIB", "POOL", "PUBCHEM", "ABSENT", "ALL"):
        g = df if s == "ALL" else df[df.stratum == s]
        rec = dict(stratum=s, n=len(g), truth_in_set=float(g.truth_in.mean()), cand_med=float(g.n.median()), cand_p90=float(g.n.quantile(0.9)))
        for kind in ("fz", "fp1"):
            for a0 in A0:
                for c in (CF if kind == "fz" else (0.0,)):
                    col = f"rank_{kind}_a{a0}_c{c}"
                    for n in NS:
                        rec[f"{kind}_a{a0}_c{c}@{n}"] = float((g[col] <= n).sum() / len(g)) if col in g else None   # fraction of ALL molecules of the stratum with truth in the top n
        res.append(rec)
    tab = pd.DataFrame(res)
    pd.set_option("display.width", 250); pd.set_option("display.max_columns", 60)
    for kind, cs in (("fz", CF), ("fp1", (0.0,))):
        for c in cs:
            cols = ["stratum", "n", "truth_in_set"] + [f"{kind}_a{a0}_c{c}@{n}" for a0 in (0.0, 0.5, 1.0) for n in (1000, 3000, 10000)]
            print(kind, "c", c); print(tab[cols].round(3).to_string(index=False))
    # clean molecules only
    cl = df[~df.mirror_seen]
    res_c = []
    for s in ("LIB", "POOL", "PUBCHEM", "ABSENT"):
        g = cl[cl.stratum == s]
        rec = dict(stratum=s, n=len(g))
        for a0 in A0:
            for c in CF:
                for n in NS:
                    rec[f"fz_a{a0}_c{c}@{n}"] = float((g[f"rank_fz_a{a0}_c{c}"] <= n).sum() / len(g))
        res_c.append(rec)
    print("Mirror-clean"); print(pd.DataFrame(res_c)[["stratum", "n"] + [f"fz_a{a0}_c{c}@{n}" for a0 in (0.5, 1.0) for c in CF for n in (1000, 3000)]].round(3).to_string(index=False))
    (C.MAN / "preselect_T.json").write_text(json.dumps({"all": tab.to_dict("records"), "clean": res_c}, indent=1))
    df.to_parquet(C.D20 / "cand/preselect_T_ranks.parquet")


if __name__ == "__main__":
    main()
