"""EXP027 Part Q (Q5): profile of A0 on the proxy sets and the fixed acceptance reading.

    proxy_profile.py --cat2abs-run RUN --npx-run RUN [--cat-sets cat_sets_cat2abs.json]    -> manifests/proxy_profile.json, reports/PROXY_PROFILE.md

Per group (CAT2, CAT2 SHADOW half, CAT2 BENCH half, ABS, NPX): MRR@25 with an identity-cluster bootstrap, rank-1 share of credit, credit by lib_max band (hi >= .9, mid .7-.9, weak < .7),
by adduct group, in-list headroom (MRR@25 - share of queries answered at rank 1), truth-in-A0-25 rate, truth-in-CAT-set rate (when the cat sets file is given).
Acceptance (PLAN Q5, fixed before any proxy number): on CAT2, rank-1 share in [.75, .97], weak-band share of credit >= .50, headroom >= .02.
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import proxy_lib as PL  # noqa: E402

REPO = PL.REPO


def group_stats(rr: pd.Series, mids, lm: pd.Series, strata: pd.DataFrame, truth_in25: pd.Series, in_cat: pd.Series | None) -> dict:
    mids = list(mids)
    r = rr.reindex(mids)
    mrr, lo, hi = PL.cluster_bootstrap(r, strata.cluster)
    credit = float(r.sum())
    rank1 = float((r == 1.0).sum())
    out = {"queries": len(mids), "identities": int(strata.cluster.reindex(mids).nunique()), "mrr": mrr, "mrr_ci95": [lo, hi], "rank1_queries": int(rank1),
           "rank1_share_of_credit": rank1 / credit if credit else None, "headroom_in_list": mrr - rank1 / len(mids), "truth_in_a0_25": float(truth_in25.reindex(mids).mean())}
    bands = lm.reindex(mids).map(PL.band)
    out["credit_by_band"] = {b: {"queries": int((bands == b).sum()), "credit_share": float(r[bands == b].sum() / credit) if credit else None,
                                 "mrr": float(r[bands == b].mean()) if (bands == b).any() else None} for b in ("hi", "mid", "weak", "nan")}
    out["weak_band_share_of_credit"] = out["credit_by_band"]["weak"]["credit_share"]
    ag = strata.adduct_group.reindex(mids)
    out["by_adduct_group"] = {g: {"queries": int((ag == g).sum()), "mrr": float(r[ag == g].mean()), "credit_share": float(r[ag == g].sum() / credit) if credit else None}
                              for g in sorted(ag.dropna().unique())}
    if in_cat is not None:
        out["truth_in_cat_set"] = float(in_cat.reindex(mids).mean())
    return out


def run_set(name: str, run: Path, cat_sets: dict | None) -> dict:
    P = PL.load_proxy(name)
    rows = PL.read_submission(run / "submission.csv")
    dump = PL.read_dump(run)
    mids = list(P["truth_key"])
    missing = [m for m in mids if m not in rows]
    rr = PL.rr_of(rows, P["truth_key"], mids)
    lm = pd.Series({m: PL.lib_max(dump, m) for m in mids})
    keys25 = {m: set(k for k in PL.keys_of(rows.get(m, [])[:25]) if k) for m in mids}
    truth_in25 = pd.Series({m: P["truth_key"][m] in keys25[m] for m in mids})
    in_cat = None
    if cat_sets is not None:
        in_cat = pd.Series({m: (m in cat_sets and P["truth_key"][m] in set(k for k in PL.keys_of(cat_sets[m]["smiles"]) if k)) for m in mids})
    st = P["strata"]
    st = st.assign(cluster=st.cluster)
    res = {"missing_rows": len(missing), "sets": {}}
    # parity of the key-based reciprocal rank with the official scorer (pinned notebook code) on the whole run
    from casmi_harness.scoring import official_mrr
    off = official_mrr(P["truth_smiles"], rows)
    res["official_mrr_whole_run"], res["key_based_mrr_whole_run"] = float(off), float(rr.mean())
    groups = {}
    if name == "cat2abs":
        s = st.reindex(mids)
        groups = {"CAT2": s.index[s.set == "CAT2"], "CAT2_SHADOW": s.index[(s.set == "CAT2") & (s.origin == "SHADOW")], "CAT2_BENCH": s.index[(s.set == "CAT2") & (s.origin == "BENCH")],
                  "ABS": s.index[s.set == "ABS"]}
    else:
        groups = {"NPX": pd.Index(mids)}
    for g, idx in groups.items():
        res["sets"][g] = group_stats(rr, idx, lm, st, truth_in25, in_cat)
    return res


def acceptance(cat2: dict) -> dict:
    r1, wk, hr = cat2["rank1_share_of_credit"], cat2["weak_band_share_of_credit"], cat2["headroom_in_list"]
    ok = {"rank1_share_in_[.75,.97]": r1 is not None and 0.75 <= r1 <= 0.97, "weak_band_share_>=.50": wk is not None and wk >= 0.50, "headroom_>=.02": hr >= 0.02}
    return {"values": {"rank1_share": r1, "weak_band_share": wk, "headroom": hr}, "checks": ok, "accepted": all(ok.values())}


def md(res: dict) -> str:
    L = ["# EXP027 proxy profile (A0 on the proxy sets)", "", "Public hidden profile (EXP021 / EXP026): rank 1 = 91% of credit, weak band = 67%, no-core adducts .007 of .477.", ""]
    L += ["| set | queries | identities | MRR@25 [95% identity-cluster CI] | rank-1 share | weak-band share | in-list headroom | truth in A0 25 | truth in CAT set |", "|---|---|---|---|---|---|---|---|---|"]
    for run, d in res["runs"].items():
        for g, s in d["sets"].items():
            f = lambda x: "n/a" if x is None else f"{x:.3f}"
            L.append(f"| {g} | {s['queries']} | {s['identities']} | {s['mrr']:.3f} [{s['mrr_ci95'][0]:.3f}, {s['mrr_ci95'][1]:.3f}] | {f(s['rank1_share_of_credit'])} | {f(s['weak_band_share_of_credit'])} | "
                     f"{s['headroom_in_list']:.3f} | {s['truth_in_a0_25']:.3f} | {f(s.get('truth_in_cat_set'))} |")
    a = res["acceptance_CAT2"]
    L += ["", "## Acceptance on CAT2 (fixed in PLAN Q5)", "", "| check | value | pass |", "|---|---|---|"]
    for (k, ok), v in zip(a["checks"].items(), a["values"].values()):
        L.append(f"| {k} | {v:.3f} | {'yes' if ok else 'NO'} |")
    L += ["", f"**Proxy accepted as hidden-like: {a['accepted']}.**", ""]
    return "\n".join(L)


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--cat2abs-run", type=Path, required=True)
    ap.add_argument("--npx-run", type=Path, required=True)
    ap.add_argument("--cat-sets-cat2abs", type=Path)
    ap.add_argument("--cat-sets-npx", type=Path)
    ap.add_argument("--out", type=Path, default=REPO / "experiments/exp027")
    a = ap.parse_args()
    cs = lambda p: json.loads(p.read_text()) if p else None
    res = {"runs": {"cat2abs": run_set("cat2abs", a.cat2abs_run, cs(a.cat_sets_cat2abs)), "npx": run_set("npx", a.npx_run, cs(a.cat_sets_npx))}}
    res["acceptance_CAT2"] = acceptance(res["runs"]["cat2abs"]["sets"]["CAT2"])
    (a.out / "manifests").mkdir(parents=True, exist_ok=True)
    (a.out / "reports").mkdir(parents=True, exist_ok=True)
    (a.out / "manifests/proxy_profile.json").write_text(json.dumps(res, indent=1))
    (a.out / "reports/PROXY_PROFILE.md").write_text(md(res))
    print(md(res))


if __name__ == "__main__":
    main()
