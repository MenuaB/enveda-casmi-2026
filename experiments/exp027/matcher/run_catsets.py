"""EXP027 (local analysis only): CAT sets + Mirror order of a proxy set from a finished A0 run (EXP026 nc_stage via nc_catsets_driver.py).

    run_catsets.py --proxy cat2abs|npx --run RUN --out DIR [--budget S] [--limit N]
Molecules: every proxy molecule with >= 1 spectrum on a Mirror-trained adduct (the P-CAT-FWD filter, DECISIONS 3); outputs DIR/nc_lists.json (Mirror order), DIR/nc_receipt.json, DIR/catsets/<mid>.json.
"""
import argparse
import json
import os
import subprocess
import sys
from pathlib import Path

import pandas as pd

REPO = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(REPO / "experiments/exp026/scripts"))
sys.path.insert(0, str(REPO / "experiments/exp027/stage"))
import run_nc_stage as R  # noqa: E402
from probe_rows import MIRROR_ADDUCTS  # noqa: E402

ap = argparse.ArgumentParser()
ap.add_argument("--proxy", required=True, choices=["cat2abs", "npx"])
ap.add_argument("--run", required=True, type=Path)
ap.add_argument("--out", required=True, type=Path)
ap.add_argument("--budget", type=float, default=6000.0)
ap.add_argument("--limit", type=int, default=0)
a = ap.parse_args()
test = R.D / "CASMI_Experiment_027/proxy" / a.proxy / "test.parquet"
te = pd.read_parquet(test, columns=["molecule_id", "adduct"])
mids = sorted(m for m, g in te.groupby("molecule_id") if set(g.adduct) & MIRROR_ADDUCTS)
if a.limit:
    mids = mids[: a.limit]
a.out.mkdir(parents=True, exist_ok=True)
cfg = dict(R.BASE_CFG, mids=mids, test=str(test), dump=str(a.run / "exp025_stage_dump.pkl"), out=str(a.out), scorer="MIR", tier_mode="CAT", budget_s=a.budget, device="cuda")
(a.out / "cfg.json").write_text(json.dumps(cfg, indent=1))
print("molecules", len(mids), flush=True)
env = {"PYTHONHASHSEED": "0", "PATH": "/usr/bin:/bin"} | {k: v for k, v in os.environ.items() if k in ("HOME", "OMP_NUM_THREADS", "CUDA_VISIBLE_DEVICES")}
sys.exit(subprocess.run([R.UV, str(REPO / "experiments/exp027/matcher/nc_catsets_driver.py"), str(a.out / "cfg.json")], env=env).returncode)
