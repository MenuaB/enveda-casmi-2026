"""EXP030 Part B 2.3: the twin-free reading of the N-1c network stage on A0's labelled proxy lists (evaluation only; nothing is fitted; LAM is read, not tuned).

    measure_network.py --out manifests/network_reading.json

Sets (every identity once per set; the network is built inside each set only):
  NPX            250 molecules (q4_npx)
  CAT2-BENCH     112 CAT2 + 59 ABS bystanders (q4_cat2abs, origin BENCH)
  CAT2-SHADOW    112 CAT2 + 38 ABS bystanders (q4_cat2abs, origin SHADOW)
Our audited copy of the cell (n1c_audited.py: spectra / edges / rerank, proven identical to the verbatim cell by parity()) applied to A0's final lists at
LAM .15 / .25 / .35 / .50 (TAU .6). Delta MRR@25 per molecule against A0's list; paired bootstrap over identities (2,000 draws, seed 30); the pooled CAT2 delta averages each
identity's BENCH and SHADOW deltas. C_net(LAM) = .16 * dNPX + .31 * dCAT2 (PLAN 3.3 weights). Also: edges, share of edges whose two truths have Tanimoto >= .5
(labels used for this description only), lists changed, rank-1 changes. A control run on the whole CAT2 + ABS set (twins linked) must reproduce the planning reading.
Labels are read from the data tree only and never leave it.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

import numpy as np
import pandas as pd

REPO = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(REPO))
sys.path.insert(0, str(Path(__file__).resolve().parent))
import n1c_audited as NA  # noqa: E402
from casmi_harness.identity import official_key  # noqa: E402

D27 = Path("/mnt/weka/mbedrosian/data/enveda-casmi-2026/CASMI_Experiment_027")
LAMS = (0.15, 0.25, 0.35, 0.50)
W_NPX, W_CAT2 = 0.16, 0.31
RUNS = {"npx": ("q4_npx", "npx"), "cat2abs": ("q4_cat2abs", "cat2abs")}


class Keys:
    """official InChIKey14 per SMILES: the chain's own metric_key where its feature files carry one (as the planning run), else official_key"""
    def __init__(self, feats: pd.DataFrame):
        self.m = {s: k for s, k in zip(feats.smiles, feats.metric_key) if isinstance(k, str) and len(k) == 14}

    def __call__(self, s):
        if s not in self.m:
            try:
                self.m[s] = official_key(s, 5)
            except Exception:
                self.m[s] = None
        return self.m[s]


def rr(lst, t, key):
    for i, s in enumerate(lst[:25]):
        if key(s) == t:
            return 1.0 / (i + 1)
    return 0.0


def boot(groups: dict, rng, n=2000):
    """groups: identity -> mean delta of that identity; returns mean and 95% interval over identities"""
    v = np.array(list(groups.values()), float)
    if not len(v):
        return float("nan"), [float("nan"), float("nan")]
    b = rng.integers(0, len(v), (n, len(v)))
    m = v[b].mean(1)
    return float(v.mean()), [float(np.quantile(m, .025)), float(np.quantile(m, .975))]


def load(which: str):
    run, px = RUNS[which]
    sub = pd.read_csv(D27 / "runs" / run / "submission.csv", dtype=str, keep_default_na=False)
    te = pd.read_parquet(D27 / "proxy" / px / "test.parquet")
    lab = pd.read_parquet(D27 / "proxy" / px / "labels.parquet")
    st = pd.read_parquet(D27 / "proxy" / px / "strata.parquet")
    fi = pd.read_parquet(D27 / "runs" / run / "neural_candidate_features.parquet", columns=["smiles", "metric_key"])
    fo = pd.read_parquet(D27 / "runs" / run / "outsider_neural_features.parquet", columns=["smiles", "metric_key"])
    return sub, te, lab, st, Keys(pd.concat([fi, fo], ignore_index=True))


def run_set(name, mids, sub, te, lab, st, key, rng, fp_truth):
    sub = sub[sub.molecule_id.astype(str).isin(set(mids))]
    order = list(sub.molecule_id.astype(str))
    sm = dict(zip(order, sub.smiles))
    L = {m: [x for x in s.split(";") if x] for m, s in sm.items()}
    te = te[te.molecule_id.astype(str).isin(set(order))]
    truth = dict(zip(lab.molecule_id.astype(str), lab.truth_key))
    tsmi = dict(zip(lab.molecule_id.astype(str), lab.truth_smiles))
    sset = dict(zip(st.molecule_id.astype(str), st["set"]))
    t0 = time.time()
    SP = NA.spectra(te, L)
    K, E = NA.edges(SP, 0.6)
    t_net = time.time() - t0
    edges = [(a, b) for a, nb in E.items() for b, _ in nb if a < b]
    from rdkit import DataStructs
    sim5 = sum(1 for a, b in edges if fp_truth(tsmi[a]) is not None and fp_truth(tsmi[b]) is not None and DataStructs.TanimotoSimilarity(fp_truth(tsmi[a]), fp_truth(tsmi[b])) >= .5)
    base = {m: rr(L[m], truth[m], key) for m in order}
    fp = NA.FP()
    Nc = {}
    out = {"set": name, "molecules": len(order), "by_class": pd.Series([sset[m] for m in order]).value_counts().to_dict(), "with_spectra": len(K), "with_neighbors": len(E),
           "edges": len(edges), "edges_truth_tanimoto_ge_.5": sim5, "share_edges_truth_tanimoto_ge_.5": (sim5 / len(edges)) if edges else None, "network_seconds": round(t_net, 1),
           "A0_mrr": {c: float(np.mean([base[m] for m in order if sset[m] == c])) for c in sorted(set(sset[m] for m in order))}, "lam": {}}
    per = {}
    for LAM in LAMS:
        new, nch, nt1 = NA.rerank(order, sm, L, E, LAM, fp, Nc)
        nl = {m: [x for x in s.split(";") if x] for m, s in zip(order, new)}
        d = {m: rr(nl[m], truth[m], key) - base[m] for m in order}
        per[LAM] = d
        row = {"changed_lists": nch, "top1_changed": nt1}
        for c in sorted(set(sset[m] for m in order)):
            ms = [m for m in order if sset[m] == c]
            g = {}
            for m in ms:
                g.setdefault(truth[m], []).append(d[m])
            mean, ci = boot({k: float(np.mean(v)) for k, v in g.items()}, rng)
            row[c] = {"n": len(ms), "identities": len(g), "delta": mean, "ci95": ci, "gained": sum(d[m] > 1e-12 for m in ms), "lost": sum(d[m] < -1e-12 for m in ms),
                      "rank1_gained": sum(base[m] < 1 and base[m] + d[m] == 1 for m in ms), "rank1_lost": sum(base[m] == 1 and base[m] + d[m] < 1 for m in ms)}
        out["lam"][f"{LAM:.2f}"] = row
    return out, per, {m: truth[m] for m in order}, {m: sset[m] for m in order}


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", type=Path, required=True)
    a = ap.parse_args()
    rng = np.random.default_rng(30)
    t0 = time.time()
    fpt = NA.FP()
    res = {"utc": datetime.now(timezone.utc).isoformat(timespec="seconds"), "lams": LAMS, "weights": {"NPX": W_NPX, "CAT2": W_CAT2}, "sets": {}}
    sub, te, lab, st, key = load("npx")
    o, per_npx, tr_npx, _ = run_set("NPX", list(st.molecule_id.astype(str)), sub, te, lab, st, key, rng, fpt)
    res["sets"]["NPX"] = o
    sub, te, lab, st, key = load("cat2abs")
    halves = {}
    for origin in ("BENCH", "SHADOW"):
        mids = list(st.molecule_id[st.origin == origin].astype(str))
        o, per, tr, ss = run_set(f"CAT2-{origin}", mids, sub, te, lab, st, key, rng, fpt)
        res["sets"][f"CAT2-{origin}"] = o
        halves[origin] = (per, tr, ss)
    o, per_ctl, tr_ctl, ss_ctl = run_set("CONTROL CAT2+ABS with twins (planning set)", list(st.molecule_id.astype(str)), sub, te, lab, st, key, rng, fpt)
    res["control_with_twins"] = o
    plan = json.loads((REPO / "experiments/exp030/manifests/plan_measurement_cat2abs.json").read_text())["sets"]["CAT2"]["variants"]
    plan_npx = json.loads((REPO / "experiments/exp030/manifests/plan_measurement_npx.json").read_text())["sets"]["NPX"]["variants"]
    res["control_reproduces_planning"] = {f"{L:.2f}": {"cat2_with_twins_ours": o["lam"][f"{L:.2f}"]["CAT2"]["delta"], "cat2_plan": plan[f"n1c_LAM{L:.2f}"]["delta"],
                                                        "npx_ours": res["sets"]["NPX"]["lam"][f"{L:.2f}"]["NPX"]["delta"], "npx_plan": plan_npx[f"n1c_LAM{L:.2f}"]["delta"]} for L in LAMS}
    # pooled CAT2: each identity's BENCH and SHADOW deltas averaged
    pooled = {}
    for L in LAMS:
        g = {}
        for origin, (per, tr, ss) in halves.items():
            for m, dv in per[L].items():
                if ss[m] == "CAT2":
                    g.setdefault(tr[m], []).append(dv)
        assert all(len(v) == 2 for v in g.values()) and len(g) == 112, {len(v) for v in g.values()}
        mean, ci = boot({k: float(np.mean(v)) for k, v in g.items()}, rng)
        npx_d = res["sets"]["NPX"]["lam"][f"{L:.2f}"]["NPX"]["delta"]
        npx_ci = res["sets"]["NPX"]["lam"][f"{L:.2f}"]["NPX"]["ci95"]
        pooled[f"{L:.2f}"] = {"dNPX": npx_d, "dNPX_ci95": npx_ci, "dCAT2_pooled": mean, "dCAT2_ci95": ci, "C_net": W_NPX * npx_d + W_CAT2 * mean,
                              "eligible_rule_N": bool(W_NPX * npx_d + W_CAT2 * mean >= 0 and npx_d >= -0.005)}
    res["reading"] = pooled
    res["wall_s"] = round(time.time() - t0, 1)
    res["inputs"] = {k: hashlib.sha256((D27 / "runs" / r / "submission.csv").read_bytes()).hexdigest() for k, (r, _) in RUNS.items()}
    a.out.write_text(json.dumps(res, indent=1, default=float) + "\n")
    print(json.dumps({"reading": pooled, "control": res["control_reproduces_planning"],
                      "sets": {k: {kk: v[kk] for kk in ("molecules", "with_spectra", "with_neighbors", "edges", "share_edges_truth_tanimoto_ge_.5")} for k, v in res["sets"].items()}}, indent=1, default=float))


if __name__ == "__main__":
    main()
