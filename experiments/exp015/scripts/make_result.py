#!/usr/bin/env python3
"""Assemble manifests/result.json from grids, reach, ISO, ledger, usage."""
import glob, json, os, subprocess, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", ".."))
import numpy as np, pandas as pd
from casmi_harness import paths
M = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "manifests")
H = paths.HARNESS
# baselines
rows = {}
for f in sorted(glob.glob(H + "/grids/*.json")):
    for r in json.load(open(f)):
        if r.get("error") is None and "n_queries" in r and r["n_queries"]: rows[(r["ranker"], r["regime"], str(r["panel"]), r["counts_target"])] = r
base = [dict(baseline=k[0], regime=k[1], panel=k[2], counts_target=k[3], n_queries=r["n_queries"], mrr_official=r.get("mrr_official"), mrr_ci95=r["mrr_ci95"], hit1=r["hit1"], hit1_ci95=r.get("hit1_ci95"),
             hit5=r["hit5"], hit25=r["hit25"], candidate_recall=r["candidate_recall"], realised_mean_spectra=r.get("realised_mean_spectra"), draws=r["draws"],
             window=dict(median=r["window_median"], p90=r["window_p90"], mean=r["window_mean"]), run_dir=r.get("run_dir"), git_sha=r.get("git_sha")) for k, r in sorted(rows.items())]
# windows
win = {}
for b in base:
    win.setdefault(f"{b['regime']}/{b['panel']}", b["window"] | dict(candidate_recall=b["candidate_recall"]))
# reach
reach = {}
for m in ("c3time", "c3del", "c3abs"):
    d = pd.concat([pd.read_parquet(f) for f in sorted(glob.glob(H + f"/reach/{m}_*.parquet"))])
    mc = pd.read_parquet(H + f"/reach/mces_{m}.parquet")
    spec = d.edits1.fillna("").map(lambda s: any(e in s for e in ("hexosylation", "pentosylation", "deoxyhexosylation", "acetylation", "malonylation", "coumaroylation", "galloylation", "prenylation", "sulfation", "lactonisation")))
    reach[m] = dict(n=int(len(d)), reach1_universe=float(d.reach1.mean()), reach2_universe=float(d.reach2.mean()), reach1_np_seeds=float(d.reach1_np.mean()), reach2_np_seeds=float(d.reach2_np.mean()),
                    reach1_specific_edit_only=float(spec.mean()), median_parents_1step=float(d.n_parents1.median()),
                    mcs_bound=dict(median=float(mc.min_bound.median()), **{f"le_{k}": float((mc.min_bound <= k).mean()) for k in (2, 4, 8, 12)}))
bd = pd.concat([pd.read_parquet(f) for f in sorted(glob.glob(H + "/reach/burden_c3time_*.parquet"))])
reach["c3time"]["search_burden_1step_np_seeds"] = dict(median=float(bd.burden.median()), mean=float(bd.burden.mean()), p90=float(bd.burden.quantile(.9)), zero_fraction=float((bd.burden == 0).mean()), truth_in_forward_set=float(bd.truth_in.mean()))
reach["c3del_over_c3time"] = {k: reach["c3del"][k] / reach["c3time"][k] for k in ("reach1_universe", "reach2_universe", "reach1_np_seeds", "reach2_np_seeds")}
out = dict(experiment="exp015", baselines=base, candidate_windows=win, c3_time=json.load(open(H + "/c3_time_cutoff.json")), reachability=reach,
           design=json.load(open(H + "/design_stats.json")),
           iso={"b123": json.load(open(H + "/iso_results.json")) if os.path.exists(H + "/iso_results.json") else None, "b4": json.load(open(H + "/iso_b4_results.json")) if os.path.exists(H + "/iso_b4_results.json") else None},
           licence_ledger_summary=json.load(open(M + "/licence_ledger.json"))["summary_by_status"], usage=json.load(open(M + "/usage.json")),
           git_sha=subprocess.check_output(["git", "rev-parse", "HEAD"], text=True).strip(), harness_version="1.0")
json.dump(out, open(M + "/result.json", "w"), indent=1, default=float); print("wrote", M + "/result.json", len(base), "baseline rows")
