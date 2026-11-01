"""EXP026: replay the NC cell of a built notebook on a finished local run directory (the A0 pipeline already ran; the driver's globals are rebuilt from the run).

    python replay_nc_cell.py RUN_DIR INPUT_ROOT NOTEBOOK [NOTEBOOK ...]
The cell source is taken verbatim from the notebook (the `if not EXP017_FAST_COMMIT:` wrapper removed), with the local runner's path substitution ('/kaggle/input' -> INPUT_ROOT, '/kaggle/working' -> RUN_DIR).
Writes RUN_DIR/submission_nc_replay_<notebook stem>.csv (the cell's output) and leaves submission.csv as A0 produced it. Notebooks run one after the other.
"""
import json
import os
import shutil
import sys
import textwrap
import time
from pathlib import Path

import pandas as pd

run, root = Path(sys.argv[1]).resolve(), Path(sys.argv[2]).resolve()
shutil.copyfile(run / "submission.csv", run / "submission_a0_before_nc.csv")
for nb_arg in sys.argv[3:]:
    nb_path = Path(nb_arg)
    nb = json.loads(nb_path.read_text())
    cells = ["".join(c["source"]) for c in nb["cells"] if c["cell_type"] == "code"]
    cell = next(c for c in cells if c.startswith("if not EXP017_FAST_COMMIT:\n    # ---- EXP026 NC stage + row writer"))
    body = textwrap.dedent(cell.split("\n", 1)[1]).replace("/kaggle/input", str(root)).replace("/kaggle/working", str(run))
    shutil.copyfile(run / "submission_a0_before_nc.csv", run / "submission.csv")
    g = {"os": os, "sys": sys, "json": json, "time": time, "pd": pd, "Path": Path, "ROOT": run, "INPUT": root, "COMP": run / "canonical_comp", "NB_T0": time.time(), "EXP017_FAST_COMMIT": False}
    os.chdir(run)
    exec(compile(body, "nc_cell", "exec"), g)
    shutil.copyfile(run / "submission.csv", run / f"submission_nc_replay_{nb_path.stem}.csv")
    shutil.copyfile(run / "submission_a0_before_nc.csv", run / "submission.csv")
    print("replay done", nb_path.stem, json.dumps({k: v for k, v in g["EXP026_NC"].items() if k not in ("per_molecule", "errors_sample", "rows")}, default=str)[:900], flush=True)
