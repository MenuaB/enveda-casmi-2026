#!/usr/bin/env python3
"""Merge harness_v1/grids/*.json into one table (markdown + json). usage: summarize_grids.py OUT.md [prefix...]"""
import glob, json, os, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", ".."))
from casmi_harness import paths
rows = []
for f in sorted(glob.glob(paths.HARNESS + "/grids/*.json")):
    if len(sys.argv) > 2 and not any(os.path.basename(f).startswith(p) for p in sys.argv[2:]): continue
    rows += [r for r in json.load(open(f)) if "error" not in r or r.get("error") is None]
seen = {}
for r in rows: seen[(r["ranker"], r["regime"], r["panel"], r["counts_target"])] = r
order = ["B0_library_entropy", "B1_prior", "B2_fp", "B3_fp_plus_prior"]
rows = sorted(seen.values(), key=lambda r: (order.index(r["ranker"]) if r["ranker"] in order else 9, r["regime"], str(r["panel"]), r["counts_target"]))
f2 = lambda x: "-" if x is None else f"{x:.3f}"
md = ["| baseline | regime | panel | counts | n | MRR@25 (official) [95% CI] | hit@1 | hit@25 | cand. recall | window med / p90 | realised spectra |", "|---|---|---|---|---|---|---|---|---|---|---|"]
for r in rows:
    ci = r["mrr_ci95"]
    md.append(f"| {r['ranker']} | {r['regime']} | {r['panel']} | {r['counts_target']:g} | {r['n_queries']} | {f2(r.get('mrr_official'))} [{f2(ci[0])}, {f2(ci[1])}] | {f2(r['hit1'])} | {f2(r['hit25'])} | {f2(r['candidate_recall'])} | {r['window_median']:.0f} / {r['window_p90']:.0f} | {f2(r.get('realised_mean_spectra'))} |")
open(sys.argv[1], "w").write("\n".join(md) + "\n"); json.dump(rows, open(os.path.splitext(sys.argv[1])[0] + ".json", "w"), indent=1, default=float); print("\n".join(md))
