"""EXP030 Part C 3.1: per-stratum training data for R1 from the base replays (labels joined here, under the data tree only).

    assemble_strata.py --lam none|0.25|0.35 --out DIR [--sets npx cat2abs nit]

Per set (replay directory recorded with --record-overlay):
  L0     = submission_pre_apex_extlib.csv: the list after the v8 rank-1 rule (what N-1c reads; F0 has no N-1c)
  L1     = N-1c(L0) at the base's LAM (Rule N), network built inside each twin-free half (CAT2 + ABS: BENCH and SHADOW separately; NPX and NIT whole), with the audited
           refactor (n1c_audited.py); L1 = L0 when Rule N kept F0
  base   = overlay(L1): the extlib overlay applied exactly from the recorded matches (move the match to rank 1, or insert it and truncate to 25); overlay(L0) must
           reproduce the replay's own submission.csv (checked, fail closed)
  table  = r1_features.build_table(L1, ...) with the N-1c neighbour score for every row when the stage is in the base
Outputs (data tree): tables.parquet (features + molecule, stratum, cluster, half, target), lists.json (L0, L1, base, overlay hits), truth.parquet, and a label-free
summary manifests/strata_summary.json (counts, base MRR per stratum, truth coverage).
"""
from __future__ import annotations

import argparse
import json
import sys
import time
from pathlib import Path

import numpy as np
import pandas as pd

REPO = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(Path(__file__).resolve().parent))
import n1c_audited as NA  # noqa: E402
import r1_features as RF  # noqa: E402
from r1_network import n1c_half, nbr_for  # noqa: E402

D27 = Path("/mnt/weka/mbedrosian/data/enveda-casmi-2026/CASMI_Experiment_027")
D30 = Path("/mnt/weka/mbedrosian/data/enveda-casmi-2026/CASMI_Experiment_030")
SETS = {
    "npx": dict(replay=D30 / "runs/replay_base_ov_npx", test=D27 / "proxy/npx/test.parquet", labels=D27 / "proxy/npx/labels.parquet", strata=D27 / "proxy/npx/strata.parquet",
                pop=D30 / "inputs/f0_npx/casmi26-pubchem-popularity-prior/pool_popularity.csv"),
    "cat2abs": dict(replay=D30 / "runs/replay_base_ov_cat2abs", test=D27 / "proxy/cat2abs/test.parquet", labels=D27 / "proxy/cat2abs/labels.parquet",
                    strata=D27 / "proxy/cat2abs/strata.parquet", pop=D30 / "inputs/f0_cat2abs/casmi26-pubchem-popularity-prior/pool_popularity.csv"),
    "nit": dict(replay=D30 / "runs/replay_base_ov_nit", test=D30 / "nit/v1/test.parquet", labels=D30 / "nit/v1/labels.parquet", strata=D30 / "nit/v1/strata.parquet",
                pop=D30 / "inputs/f0_nit/casmi26-pubchem-popularity-prior/pool_popularity.csv"),
}


def read_lists(p: Path) -> dict:
    s = pd.read_csv(p, dtype=str, keep_default_na=False)
    return {str(m): [x for x in v.split(";") if x] for m, v in zip(s.molecule_id, s.smiles)}


def overlay(lst: list, hit) -> list:
    """the extlib overlay's action on one list (F0 cell 24): its match goes to rank 1; inserted and truncated to 25 when absent"""
    if not hit:
        return list(lst)
    ms = hit[0]
    if ms in lst:
        return [ms] + [s for s in lst if s != ms]
    return ([ms] + list(lst))[:25]


def assemble(name: str, cfg: dict, lam, out: Path) -> dict:
    t0 = time.time()
    R = cfg["replay"]
    L0 = read_lists(R / "submission_pre_apex_extlib.csv")
    final_replay = read_lists(R / "submission.csv")
    hits = json.loads((R / "exp030_overlay_hits.json").read_text())
    emu = {m: overlay(L0[m], hits.get(m)) for m in L0}
    bad = [m for m in L0 if emu[m] != final_replay[m]]
    if bad:
        raise RuntimeError(f"{name}: overlay emulation differs from the replay on {len(bad)} molecules, e.g. {bad[:3]}")
    te = pd.read_parquet(cfg["test"])
    st = pd.read_parquet(cfg["strata"])
    st["molecule_id"] = st.molecule_id.astype(str)
    lab = pd.read_parquet(cfg["labels"])
    truth = dict(zip(lab.molecule_id.astype(str), lab.truth_key))
    half = {m: (o if name == "cat2abs" else "ALL") for m, o in zip(st.molecule_id, st.get("origin", pd.Series(["ALL"] * len(st))))}
    stratum = dict(zip(st.molecule_id, st["set"]))
    cluster = dict(zip(st.molecule_id, st["cluster"] if "cluster" in st else st["truth_key"]))
    fp = NA.FP()
    net = {}
    if lam is None:
        L1, nbr = dict(L0), None
    else:
        L1, nbr = {}, {}
        nf = pd.read_parquet(R / "neural_candidate_features.parquet", columns=["molecule_id", "smiles"])
        of = pd.read_parquet(R / "outsider_neural_features.parquet", columns=["molecule_id", "smiles"])
        cands = pd.concat([nf, of]).assign(m=lambda d: d.molecule_id.astype(str)).groupby("m").smiles.agg(lambda x: list(dict.fromkeys(x))).to_dict()
        for h in sorted(set(half.values())):
            mols = sorted(m for m in L0 if half.get(m) == h)
            l1, E, stats = n1c_half(L0, te, mols, lam, fp)
            L1.update(l1)
            nbr.update(nbr_for({m: list(dict.fromkeys(cands.get(m, []) + L0[m])) for m in mols}, L0, E, fp))
            net[h] = stats
    base = {m: overlay(L1[m], hits.get(m)) for m in L1}
    nf = pd.read_parquet(R / "neural_candidate_features.parquet")
    of = pd.read_parquet(R / "outsider_neural_features.parquet")
    frag = pd.read_csv(R / "spectral_parallax_audit.csv") if (R / "spectral_parallax_audit.csv").is_file() else None
    T = RF.build_table(L1, nf, of, te, RF.load_priors(cfg["pop"]), frag, nbr)
    T["set"] = name
    T["stratum"] = T.molecule_id.map(stratum)
    T["cluster"] = T.molecule_id.map(cluster)
    T["half"] = T.molecule_id.map(half)
    T["target"] = (T.key14 == T.molecule_id.map(truth)).astype(int)
    out.mkdir(parents=True, exist_ok=True)
    T.to_parquet(out / f"table_{name}.parquet", index=False)
    (out / f"lists_{name}.json").write_text(json.dumps({"L0": L0, "L1": L1, "base": base, "hits": hits}))
    (out / f"truth_{name}.json").write_text(json.dumps({m: truth[m] for m in L0}))

    def rr(lst, tk):
        for i, s in enumerate(lst[:25]):
            k = T_key.get(s)
            if k is None:
                k = RF.k14(s)
            if k == tk:
                return 1.0 / (i + 1)
        return 0.0
    T_key = dict(zip(T.smiles, T.key14))
    summ = {"molecules": len(L0), "rows": int(len(T)), "lam": lam, "network": net, "overlay_hits": len(hits), "seconds": round(time.time() - t0, 1), "by_stratum": {}}
    for s in sorted(set(stratum.values())):
        ms = [m for m in L0 if stratum.get(m) == s]
        b0 = np.array([rr(emu[m], truth[m]) for m in ms])
        b1 = np.array([rr(base[m], truth[m]) for m in ms])
        tin = T[T.stratum == s].groupby("molecule_id").target.max()
        summ["by_stratum"][s] = {"n": len(ms), "mrr_F0_lists": float(b0.mean()), "mrr_base": float(b1.mean()), "rank1_base": float((b1 == 1).mean()),
                                 "truth_in_table": float(tin.mean()), "truth_in_25": float(T[(T.stratum == s) & (T.inside == 1)].groupby("molecule_id").target.max().reindex(ms).fillna(0).mean())}
    return summ


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--lam", required=True)
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("--sets", nargs="+", default=["npx", "cat2abs", "nit"])
    ap.add_argument("--summary", type=Path, default=None)
    a = ap.parse_args()
    lam = None if a.lam == "none" else float(a.lam)
    res = {"lam": lam, "sets": {}}
    for n in a.sets:
        res["sets"][n] = assemble(n, SETS[n], lam, a.out)
        print(n, json.dumps(res["sets"][n], default=float)[:1500], flush=True)
    if a.summary:
        a.summary.write_text(json.dumps(res, indent=1, default=float) + "\n")


if __name__ == "__main__":
    main()
