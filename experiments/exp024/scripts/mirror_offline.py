"""EXP024: run the notebook's OWN Mirror stage cell offline on a finished BX run directory.

Used when a local evidence run reached the Mirror stage but skipped it (the stage's 7.5 h run cap is meant for Kaggle). The candidate sets are the ICE input of that run
(`ice_work/ice_in.json`: the same candidates ICEBERG / GLACIER / N1 scored), the spectra are the run's canonical test.parquet, the stage code is the BX notebook's stage cell
with only the run cap lifted and the paths pointed at this run. Writes `mirror_scores.pkl` (MIRROR_SCORES, MIRROR_MIDS, MIRROR_STATS) next to the stage dump.

    mirror_offline.py RUN_DIR [--input-root ROOT]
"""
import argparse
import glob
import json
import os
import pickle
import sys
import textwrap
import time
from pathlib import Path

ap = argparse.ArgumentParser()
ap.add_argument("run_dir", type=Path)
ap.add_argument("--input-root", type=Path, default=None)
a = ap.parse_args()
run = a.run_dir.resolve()
state = json.loads((run / "run_state.json").read_text())
input_root = (a.input_root or Path(state["input_root"])).resolve()
nb = json.loads(Path(state["notebook"]).read_text())
cells = ["".join(c["source"]) for c in nb["cells"] if c["cell_type"] == "code"]
stage = next(c for c in cells if "EXP024 Part B: the Mirror on the NATIVE spectra" in c)
lines = stage.splitlines()
if lines[0].strip() == "if not EXP017_FAST_COMMIT:":
    stage = textwrap.dedent("\n".join(lines[1:]))
assert "MIRROR_RUN_CAP_S = 27000.0" in stage
stage = stage.replace("MIRROR_RUN_CAP_S = 27000.0", "MIRROR_RUN_CAP_S = 1.0e9")
work = run / "mirror_offline_work"
work.mkdir(exist_ok=True)
stage = stage.replace("/kaggle/working/mirror_work", str(work / "mirror_work")).replace("/kaggle/working/ice_site", str(run / "ice_site"))
os.chdir(work)

import pandas as pd  # noqa: E402
import torch  # noqa: E402

g = {"__name__": "mirror_offline", "os": os, "sys": sys, "json": json, "time": time, "pd": pd, "torch": torch, "T0": time.time(), "EXP012_STAGE_RECEIPTS": {}}


def find(pattern):
    hits = sorted(glob.glob(f"{input_root}/**/{pattern}", recursive=True), key=len)
    if not hits:
        raise FileNotFoundError(pattern)
    return hits[0]


g["find"] = find
g["MIRROR_ROOT"] = input_root / "exp020-mirror-v2"
ice_pkg = os.path.dirname(find("casmi26-iceberg/**/ice_runner.py"))
gl_pkg = os.path.dirname(find("casmi26-glacier/**/gl_runner.py"))
sys.path.append(ice_pkg)
sys.path.append(gl_pkg)
import fuse as ice_fuse  # noqa: E402
import gl_fuse  # noqa: E402

g["ice_fuse"], g["gl_fuse"] = ice_fuse, gl_fuse
g["te"] = pd.read_parquet(run / "exp012_competition" / "test.parquet")
items = json.load(open(run / "ice_work" / "ice_in.json"))
g["cands"] = {str(it["mid"]): list(it["cands"]) for it in items}
print("MIRROR OFFLINE: molecules", len(g["cands"]), flush=True)
exec(compile(stage, "mirror_stage_cell", "exec"), g)
out = {k: g[k] for k in ("MIRROR_SCORES", "MIRROR_MIDS", "MIRROR_STATS", "MIRROR_HEALTH", "MIRROR_LAM", "MIRROR_TRAINED")}
pickle.dump(out, open(run / "mirror_scores.pkl", "wb"))
print("MIRROR OFFLINE done:", g["MIRROR_HEALTH"], json.dumps(g["MIRROR_STATS"], default=str)[:400], flush=True)
