"""EXP027 Part M (M4/M5): score the proxy sets with a trained matcher: G-R (reorder A0's 25) and G-X (retrieval over the CAT set). Labels are used for scoring only.

    eval_proxy.py --ckpt best.pt --proxy cat2abs|npx --run Q4_RUN --catsets DIR (from run_catsets.py) --out result.json [--device cuda]

G-R : F(w) = reciprocal-rank fusion  1/(60 + rank_A0) + w/(60 + rank_matcher)  over A0's 25 (same set, reorder only), w in {.5, 1, 2}; delta vs A0 with an identity-cluster bootstrap
      (1,000 resamples, seed 27); the weight is chosen once (larger CAT2 mean, ties to the smaller w) and recorded; per adduct group with >= 20 queries the paired interval is reported.
G-X : on the queries that have a Mirror-trained adduct spectrum: MRR@25 of the matcher order over the CAT set alone, of the Mirror order (EXP026 scorer, nc_lists.json) over the same set, and of the matcher
      order over CAT set + A0's 25; read on the queries whose truth is in the CAT set (DECISIONS 17) and, for context, on all of them.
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
from score import Scorer  # noqa: E402

WS = (0.5, 1.0, 2.0)


def spectra_of(test: pd.DataFrame) -> dict:
    out = {}
    for r in test.itertuples(index=False):
        ce = np.asarray(r.collision_energy_ev, float)
        out.setdefault(str(r.molecule_id), []).append(dict(mz=np.asarray(r.ms2_mzs, float), it=np.asarray(r.ms2_normalized_intensities, float), prec=float(r.precursor_mz), adduct=r.adduct,
                                                              positive=(r.ionization_mode == "positive"), instrument=r.instrument_type, ce_ev=float(ce.mean()) if len(ce) else None))
    return out


def fuse(a0_rows: list, scores: np.ndarray, w: float) -> list:
    order = np.argsort(-scores, kind="stable")
    rm = np.empty(len(a0_rows), int)
    rm[order] = np.arange(1, len(a0_rows) + 1)
    f = [1.0 / (60 + i + 1) + w / (60 + rm[i]) for i in range(len(a0_rows))]
    return [a0_rows[i] for i in sorted(range(len(a0_rows)), key=lambda i: (-f[i], i))]


def ranked(smiles: list, scores: np.ndarray) -> list:
    return [smiles[i] for i in np.argsort(-scores, kind="stable") if np.isfinite(scores[i])]


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--ckpt", type=Path, required=True)
    ap.add_argument("--proxy", required=True, choices=["cat2abs", "npx"])
    ap.add_argument("--run", type=Path, required=True)
    ap.add_argument("--catsets", type=Path)
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("--device", default="cuda")
    ap.add_argument("--limit", type=int, default=0)
    ap.add_argument("--head-mode", default="bf16", choices=["bf16", "fp32_last", "fp32_all"], help="DECISIONS 30/31: fp32_last resolves the bf16 output ties")
    a = ap.parse_args()
    P = PL.load_proxy(a.proxy)
    st = P["strata"]
    rows = PL.read_submission(a.run / "submission.csv")
    mids = list(P["truth_key"])[: a.limit or None]
    sp = spectra_of(P["test"])
    sc = Scorer(a.ckpt, a.device, head_mode=a.head_mode)
    res: dict = {"ckpt": str(a.ckpt), "ckpt_step": sc.step, "head_mode": a.head_mode, "proxy": a.proxy, "queries": len(mids)}
    # ---- G-R ---------------------------------------------------------------------------------------------------------------------------
    a0 = PL.rr_of(rows, P["truth_key"], mids)
    mscore = {m: sc.score(sp[m], rows[m][:25]) for m in mids}
    m_only = PL.rr_of({m: ranked(rows[m][:25], mscore[m]) for m in mids}, P["truth_key"], mids)
    fused = {w: PL.rr_of({m: fuse(rows[m][:25], np.where(np.isfinite(mscore[m]), mscore[m], -1e9), w) for m in mids}, P["truth_key"], mids) for w in WS}
    groups = {"ALL": pd.Index(mids)}
    if a.proxy == "cat2abs":
        s = st.reindex(mids)
        groups = {"CAT2": s.index[s.set == "CAT2"], "CAT2_SHADOW": s.index[(s.set == "CAT2") & (s.origin == "SHADOW")], "CAT2_BENCH": s.index[(s.set == "CAT2") & (s.origin == "BENCH")], "ABS": s.index[s.set == "ABS"]}
    else:
        groups = {"NPX": pd.Index(mids)}
    gr = {}
    for g, idx in groups.items():
        base = a0.reindex(idx)
        gr[g] = {"a0_mrr": float(base.mean()), "matcher_only_mrr": float(m_only.reindex(idx).mean()),
                 "fusion": {str(w): dict(zip(("delta", "lo", "hi"), PL.paired_cluster_bootstrap(base, fused[w].reindex(idx), st.cluster))) | {"mrr": float(fused[w].reindex(idx).mean())} for w in WS}}
    res["G_R"] = gr
    key = "CAT2" if a.proxy == "cat2abs" else "NPX"
    means = {w: gr[key]["fusion"][str(w)]["delta"] for w in WS}
    w_star = max(WS, key=lambda w: (round(means[w], 6), -w))
    res["w_star_chosen_on"] = key
    res["w_star"] = w_star
    if a.proxy == "cat2abs":
        ag = st.reindex(mids).adduct_group
        res["G_R_by_adduct_group_at_w_star"] = {}
        c2 = groups["CAT2"]
        for grp in sorted(ag.loc[c2].dropna().unique()):
            idx = c2[ag.loc[c2] == grp]
            if len(idx) >= 20:
                d, lo, hi = PL.paired_cluster_bootstrap(a0.reindex(idx), fused[w_star].reindex(idx), st.cluster)
                res["G_R_by_adduct_group_at_w_star"][grp] = {"queries": int(len(idx)), "delta": d, "lo": lo, "hi": hi, "significantly_worse": bool(hi < 0)}
    # ---- G-X ---------------------------------------------------------------------------------------------------------------------------
    if a.catsets is not None and (a.catsets / "catsets").exists():
        nc = json.loads((a.catsets / "nc_lists.json").read_text()) if (a.catsets / "nc_lists.json").exists() else {}
        cs = {m: json.loads((a.catsets / "catsets" / f"{m}.json").read_text()) for m in mids if (a.catsets / "catsets" / f"{m}.json").exists()}
        gx_mids = [m for m in mids if m in cs]
        cat_rank, mir_rank, union_rank, in_cat = {}, {}, {}, {}
        for m in gx_mids:
            cands = cs[m]["smiles"]
            ms = sc.score(sp[m], cands)
            cat_rank[m] = ranked(cands, ms)[:25]
            mir_rank[m] = list(nc.get(m, {}).get("smiles", []))[:25]
            u = list(dict.fromkeys(cands + rows[m][:25]))
            union_rank[m] = ranked(u, sc.score(sp[m], u))[:25]
            in_cat[m] = P["truth_key"][m] in set(k for k in PL.keys_of(cands) if k)
        r_cat = PL.rr_of(cat_rank, P["truth_key"], gx_mids)
        r_mir = PL.rr_of(mir_rank, P["truth_key"], gx_mids)
        r_uni = PL.rr_of(union_rank, P["truth_key"], gx_mids)
        ic = pd.Series(in_cat)
        res["G_X"] = {"queries_with_catset": len(gx_mids), "truth_in_cat_set": int(ic.sum()), "mirror_entries": sum(1 for m in gx_mids if m in nc)}
        for name, idx in {"truth_in_cat": ic.index[ic], "all_with_catset": pd.Index(gx_mids)}.items():
            if len(idx) == 0:
                continue
            d, lo, hi = PL.paired_cluster_bootstrap(r_mir.reindex(idx), r_cat.reindex(idx), st.cluster)
            res["G_X"][name] = {"queries": int(len(idx)), "matcher_cat_mrr": float(r_cat.reindex(idx).mean()), "mirror_cat_mrr": float(r_mir.reindex(idx).mean()), "matcher_union_mrr": float(r_uni.reindex(idx).mean()),
                                "matcher_minus_mirror": {"delta": d, "lo": lo, "hi": hi}}
    a.out.parent.mkdir(parents=True, exist_ok=True)
    a.out.write_text(json.dumps(res, indent=1, default=float))
    print(json.dumps(res, indent=1, default=float))


if __name__ == "__main__":
    main()
