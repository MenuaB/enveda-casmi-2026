"""EXP020 D2: stage time model for the hidden run on a Kaggle T4 (4 vCPU), from the measured T4 benchmark and the BENCH candidate-count distribution.

Inputs (measured): T4 GPU rate at bs 32 (predictions/s), T4 CPU featurisation cost per candidate (s per core), fingerprint cost per candidate (s per core), hidden-set size and spectra/molecule.
Outputs: expected / p90 stage seconds for N_max in a grid, the whole-run total with R's 4.0 h (and 4.5 h worst case), against the 9 h limit minus the 1 h margin.
    python d2_runtime_model.py [--gpu-rate 230] [--feat-ms 28] [--fp-ms 4.5]
"""
import argparse
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import common as C  # noqa: E402

ap = argparse.ArgumentParser()
ap.add_argument("--gpu-rate", type=float, default=230.0, help="T4 predictions/s at bs 32 (GPU-bound steady state)")
ap.add_argument("--feat-ms", type=float, default=28.0, help="Mirror featurisation ms per candidate per core on the Kaggle CPU")
ap.add_argument("--fp-ms", type=float, default=4.5, help="full fingerprint (fz) ms per candidate per core on the Kaggle CPU")
ap.add_argument("--cores", type=float, default=3.5)
ap.add_argument("--two-step-x", type=int, default=4000, help="full fingerprints are computed for the top X of the ECFP4 pre-ranking only (0 = all candidates)")
ap.add_argument("--ecfp-ms", type=float, default=0.3)
ap.add_argument("--molecules", type=int, default=400)
ap.add_argument("--spectra", type=float, default=3.5, help="Mirror-supported spectra scored per molecule (after the cap)")
ap.add_argument("--r-hours", type=float, default=4.0)
ap.add_argument("--r-hours-worst", type=float, default=4.5)
a = ap.parse_args()
fs = pd.read_parquet(C.D20 / "cand/form_sel.parquet")
ncand = fs.groupby("molecule_id").n_cand.sum()
st = pd.read_parquet(C.BENCH / "strata.parquet").set_index("molecule_id")
pub = ncand[st.loc[ncand.index].stratum.isin(["PUBCHEM"])]   # hidden-like (timsTOF, PubChem-only): the BENCH PUBCHEM stratum
rows = []
for N in (250, 500, 750, 1000, 1500, 2000):
    eff = np.minimum(pub.values, N)
    jobs = eff.mean() * a.molecules * a.spectra
    gpu_s = jobs / a.gpu_rate
    nfull = np.minimum(pub.values, a.two_step_x).mean() if a.two_step_x else pub.values.mean()
    cpu_core_s = a.molecules * (nfull * a.fp_ms / 1000 + pub.values.mean() * a.ecfp_ms / 1000 + eff.mean() * a.feat_ms / 1000 * 1.0)
    cpu_s = cpu_core_s / a.cores
    p90_jobs = np.percentile(eff, 90) * a.molecules * a.spectra
    stage = max(gpu_s, cpu_s) * 1.15 + 120     # overlap imperfect: +15%, plus start-up (logits, index load)
    rows.append(dict(N_max=N, mean_candidates_scored=float(eff.mean()), jobs_M=jobs / 1e6, gpu_h=gpu_s / 3600, cpu_h=cpu_s / 3600, stage_h=stage / 3600,
                     total_h_with_R4=a.r_hours + stage / 3600, total_h_with_R45=a.r_hours_worst + stage / 3600, p90_jobs_M=p90_jobs / 1e6,
                     under_limit_by_1h=bool(a.r_hours_worst + stage / 3600 <= 8.0)))
tab = pd.DataFrame(rows)
print(tab.round(2).to_string(index=False))
(C.MAN / "runtime_model_T4.json").write_text(json.dumps({"assumptions": vars(a), "rows": tab.to_dict("records"), "limit_h": 9.0, "margin_h": 1.0,
                                                         "note": "GPU rate from the T4 benchmark (manifests/t4_bench.json); CPU costs extrapolated from local H100-host measurements x2.5 for the Kaggle vCPUs; to be replaced by the rehearsal measurement"}, indent=1))
