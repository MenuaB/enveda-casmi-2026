"""EXP026 Part D1: the DISTINCT collision rule on BENCH, reorder-only (PLAN.md Part D; rule details in DECISIONS.md items 10 and 11).

Lists = B0's BENCH final lists (CASMI_Experiment_024/runs/bx_bench_replay/submission_B0.csv); evidence = lib_max from the B0 BENCH stage dump; labels only score the result.

    python d1_distinct_bench.py        -> manifests/d1_distinct.json, reports/D1_DISTINCT.md
"""
from __future__ import annotations

import json
import pickle
import sys
from collections import defaultdict
from multiprocessing import Pool
from pathlib import Path

import numpy as np
import pandas as pd

REPO = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(REPO))
from casmi_harness.identity import official_key  # noqa: E402

D = Path("/mnt/weka/mbedrosian/data/enveda-casmi-2026")
BENCH = D / "CASMI_Experiment_019/bench_v1"
LISTS = D / "CASMI_Experiment_024/runs/bx_bench_replay/submission_B0.csv"
DUMP = D / "CASMI_Experiment_024/runs/bx_bench/exp024_stage_dump.pkl"
OUT = D / "CASMI_Experiment_026/distinct"
GAP = 0.10
rng = np.random.default_rng(26)


def key(s):
    return official_key(s, timeout_s=5)


def mrr(keys, truth):
    for r, k in enumerate(keys[:25], 1):
        if k == truth:
            return 1.0 / r
    return 0.0


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    s = pd.read_csv(LISTS)
    lists = {r.molecule_id: str(r.smiles).split(";")[:25] for r in s.itertuples()}
    labels = pd.read_parquet(BENCH / "labels.parquet").set_index("molecule_id")
    strata = pd.read_parquet(BENCH / "strata.parquet").set_index("molecule_id")
    lib = {m: float(v[2]) for m, v in pickle.load(open(DUMP, "rb"))["BASE"].items()}
    kf = OUT / "keys.pkl"
    if kf.exists():
        kmap = pickle.load(open(kf, "rb"))
    else:
        smis = sorted({x for l in lists.values() for x in l})
        with Pool(16) as p:
            kmap = dict(zip(smis, p.map(key, smis, chunksize=64)))
        pickle.dump(kmap, open(kf, "wb"))
    keys = {m: [kmap.get(x) for x in l] for m, l in lists.items()}
    groups = defaultdict(list)
    for m, k in keys.items():
        if k and k[0]:
            groups[k[0]].append(m)
    coll = {k: v for k, v in groups.items() if len(v) > 1}
    new = {m: list(l) for m, l in lists.items()}
    resolved = unresolved = changed = 0
    for k, mem in coll.items():
        o = sorted(mem, key=lambda m: -lib.get(m, 0.0))
        gap = lib.get(o[0], 0.0) - lib.get(o[1], 0.0)
        if gap < GAP:
            unresolved += 1
            continue
        resolved += 1
        for m in o[1:]:
            if len(new[m]) > 1:
                new[m][0], new[m][1] = new[m][1], new[m][0]
                changed += 1
    nkeys = {m: [kmap.get(x) for x in l] for m, l in new.items()}
    mids = sorted(lists)
    truth = {m: labels.loc[m, "truth_key"] for m in mids}
    base = np.array([mrr(keys[m], truth[m]) for m in mids])
    rule = np.array([mrr(nkeys[m], truth[m]) for m in mids])
    delta = rule - base
    res = dict(n_molecules=len(mids), collision_groups=len(coll), collision_molecules=int(sum(len(v) for v in coll.values())), groups_resolved=resolved, groups_unresolved=unresolved, rows_changed=changed,
               mrr25_base=float(base.mean()), mrr25_rule=float(rule.mean()), delta=float(delta.mean()), n_molecules_better=int((delta > 0).sum()), n_molecules_worse=int((delta < 0).sum()), gap=GAP, groups={})

    def ci(d):
        v = [d[rng.integers(0, len(d), len(d))].mean() for _ in range(1000)]
        return [float(np.percentile(v, 2.5)), float(np.percentile(v, 97.5))]

    res["overall_ci"] = ci(delta)
    bad = []
    for col in ("stratum", "adduct_group"):
        for g, idx in strata.loc[mids].groupby(col).indices.items():
            if len(idx) < 20:
                continue
            d = delta[idx]
            c = ci(d)
            res["groups"][f"{col}={g}"] = dict(n=int(len(idx)), delta=float(d.mean()), ci=c, rows_changed=int((d != 0).sum()))
            if c[1] < 0:
                bad.append(f"{col}={g}")
    res["significantly_worse"] = bad
    res["D1_pass"] = bool(res["delta"] >= 0 and not bad)
    (REPO / "experiments/exp026/manifests/d1_distinct.json").write_text(json.dumps(res, indent=1))
    L = ["# D1: DISTINCT collision rule on BENCH (B0 lists, reorder-only)", "",
         f"**D1 {'PASSES' if res['D1_pass'] else 'DOES NOT PASS'}**: ΔMRR@25 = {res['delta']:+.4f} (95% CI {res['overall_ci'][0]:+.4f} to {res['overall_ci'][1]:+.4f}) over {res['n_molecules']} molecules; "
         f"base {res['mrr25_base']:.4f}, rule {res['mrr25_rule']:.4f}; groups significantly worse: {bad or 'none'}.", "",
         f"Rank-1 collision groups {res['collision_groups']} ({res['collision_molecules']} molecules); resolved by lib_max gap ≥ {GAP}: {resolved}; unresolved (unchanged): {unresolved}; rows changed: {changed}; "
         f"molecules better {res['n_molecules_better']} / worse {res['n_molecules_worse']}. Evidence is `lib_max` only: A0's neural margin and fragment check have no BENCH run (DECISIONS.md item 10).", "",
         "| Group | n | ΔMRR@25 | 95% CI | rows changed |", "|---|---:|---:|---|---:|"]
    for g, v in res["groups"].items():
        L.append(f"| {g} | {v['n']} | {v['delta']:+.4f} | {v['ci'][0]:+.4f} to {v['ci'][1]:+.4f} | {v['rows_changed']} |")
    (REPO / "experiments/exp026/reports/D1_DISTINCT.md").write_text("\n".join(L) + "\n")
    print(json.dumps({k: res[k] for k in ("collision_groups", "groups_resolved", "groups_unresolved", "rows_changed", "mrr25_base", "mrr25_rule", "delta", "overall_ci", "significantly_worse", "D1_pass")}))


if __name__ == "__main__":
    main()
