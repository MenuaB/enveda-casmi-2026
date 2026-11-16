"""EXP030 Part C 3.1: CPU rate of the two neural passes on 12 molecules (PLAN: a CPU node runs the replays if the measured rate projects <= 4 h per set).

    rate_neural.py --run RUNDIR --out DIR [--n 12]
Subsets RUNDIR's frozen_candidate_evidence.parquet / effective_query_spectra.parquet to the first N molecules (sorted ids), then runs the pinned neural_scores.py
(F0's T4 p2s_code copy) on CPU with the public bundle and the v80 bundle; prints seconds per molecule and the projection for 250 / 321 / 400 molecules.
"""
import argparse, json, os, subprocess, sys, time
from pathlib import Path
import pandas as pd
T4 = Path("/mnt/weka/mbedrosian/data/enveda-casmi-2026/CASMI_Experiment_029/kaggle_out/f0_t4")
PUB = Path("/mnt/weka/mbedrosian/data/enveda-casmi-2026/CASMI_Experiment_029/inputs/f0_visible/casmi-spectrum-model-v1")
PY = "/home/mbedrosian/code/enveda-casmi-2026/CASMI_Experiment_001/.uv-analogue/bin/python"
ap = argparse.ArgumentParser(); ap.add_argument("--run", type=Path, required=True); ap.add_argument("--out", type=Path, required=True); ap.add_argument("--n", type=int, default=12)
a = ap.parse_args(); a.out.mkdir(parents=True, exist_ok=True)
ev = pd.read_parquet(a.run / "frozen_candidate_evidence.parquet"); q = pd.read_parquet(a.run / "effective_query_spectra.parquet")
mids = sorted(ev.molecule_id.astype(str).unique())[: a.n]
ev[ev.molecule_id.astype(str).isin(mids)].to_parquet(a.out / "ev.parquet", index=False); q[q.molecule_id.astype(str).isin(mids)].to_parquet(a.out / "q.parquet", index=False)
res = {"molecules": len(mids), "candidates": int(ev.molecule_id.astype(str).isin(mids).sum()), "total_molecules_in_run": int(ev.molecule_id.nunique())}
for name, b in (("public", PUB), ("v80", T4 / "ours_bundle")):
    t0 = time.time()
    r = subprocess.run([PY, str(T4 / "p2s_code/neural_scores.py"), str(b), "final_model.pt", str(a.out / "ev.parquet"), str(a.out / "q.parquet"), str(a.out / f"nf_{name}.parquet"), "cpu"],
                       capture_output=True, text=True, env={**os.environ, "OMP_NUM_THREADS": "8", "MKL_NUM_THREADS": "8"})
    res[name] = {"rc": r.returncode, "seconds": round(time.time() - t0, 1), "tail": (r.stdout + r.stderr)[-400:]}
per = sum(res[k]["seconds"] for k in ("public", "v80")) / len(mids)
res["seconds_per_molecule_both_passes"] = per
res["projection_hours"] = {n: round(per * n * 1.5 / 3600, 2) for n in (250, 321, 400)}   # x1.5 for the outside-candidate pass (T4: 68 s vs 88 s per final pass)
(a.out / "rate.json").write_text(json.dumps(res, indent=1)); print(json.dumps(res, indent=1))
