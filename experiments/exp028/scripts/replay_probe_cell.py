"""EXP028 (from EXP027's replay_probe_cell.py): replay the probe cell of a built notebook on a finished local run directory (the A0 pipeline already ran; the driver's globals are rebuilt from the run).

    python replay_probe_cell.py RUN_DIR INPUT_ROOT NOTEBOOK [NOTEBOOK ...]
The cell source is taken verbatim from the notebook (the `if not EXP017_FAST_COMMIT:` wrapper removed), with the local runner's path substitution ('/kaggle/input' -> INPUT_ROOT, '/kaggle/working' -> RUN_DIR).
Writes RUN_DIR/submission_probe_replay_<notebook stem>.csv and RUN_DIR/replay_receipt_<stem>.json (the cell's EXP027_P receipt) and leaves submission.csv as A0 produced it. Notebooks run one after the other.
"""
import json
import os
import shutil
import sys
import textwrap
import time
from pathlib import Path

for _p in os.environ.get("EXP028_REPLAY_SITE", "").split(":"):      # rehearsal only: the vendored cp313 wheels (rdkit) appended AFTER the venv's own packages, so they cannot shadow numpy / pandas
    if _p:
        sys.path.append(_p)
import rdkit  # noqa: F401  the probe's merge step needs it (run under CASMI_Experiment_028/kaggle_like_cn, not the harness python): fail now, not after the 37-minute stage

import pandas as pd

run, root = Path(sys.argv[1]).resolve(), Path(sys.argv[2]).resolve()
a0_copy = run / "submission_a0_before_probe.csv"
if not a0_copy.exists():
    shutil.copyfile(run / "submission.csv", a0_copy)
for nb_arg in sys.argv[3:]:
    nb_path = Path(nb_arg)
    nb = json.loads(nb_path.read_text())
    cells = ["".join(c["source"]) for c in nb["cells"] if c["cell_type"] == "code"]
    cell = next(c for c in cells if c.startswith("if not EXP017_FAST_COMMIT:\n    # ---- EXP028 P-GEN"))
    body = textwrap.dedent(cell.split("\n", 1)[1]).replace("/kaggle/input", str(root)).replace("/kaggle/working", str(run))
    # rehearsal-only overrides (declared in the receipt): EXP028_REPLAY_DEVICE (default: as the cell, cuda), EXP028_REPLAY_MAXMOL (default 0 = all molecules)
    dev, mx = os.environ.get("EXP028_REPLAY_DEVICE"), os.environ.get("EXP028_REPLAY_MAXMOL")
    if dev:
        assert body.count("device='cuda'") == 1
        body = body.replace("device='cuda'", f"device='{dev}'")
    if mx:
        assert body.count("max_molecules=0") == 1
        body = body.replace("max_molecules=0", f"max_molecules={int(mx)}")
    shutil.copyfile(a0_copy, run / "submission.csv")
    g = {"os": os, "sys": sys, "json": json, "time": time, "pd": pd, "Path": Path, "ROOT": run, "INPUT": root, "COMP": run / "canonical_comp", "NB_T0": time.time(), "EXP017_FAST_COMMIT": False}
    os.chdir(run)
    exec(compile(body, "probe_cell", "exec"), g)
    # the merge cell that follows the probe cell in the notebook (a NameError in it ended the first full local run, after the stage): run it too, on the replay's receipt
    merge = next(c for c in cells if c.startswith("if not EXP017_FAST_COMMIT:\n    # EXP028: merge the probe receipt"))
    mbody = textwrap.dedent(merge.split("\n", 1)[1]).replace("/kaggle/input", str(root)).replace("/kaggle/working", str(run))
    import hashlib
    g["hashlib"] = hashlib
    exec(compile(mbody, "merge_cell", "exec"), g)
    assert json.loads((run / "exp017_receipt.json").read_text())["exp027_probe"]["probe"] == "GEN"
    shutil.copyfile(run / "submission.csv", run / f"submission_probe_replay_{nb_path.stem}.csv")
    (run / f"replay_receipt_{nb_path.stem}.json").write_text(json.dumps(g["EXP027_P"], indent=1, default=str))
    shutil.copyfile(a0_copy, run / "submission.csv")
    print("replay done", nb_path.stem, json.dumps({k: v for k, v in g["EXP027_P"].items() if k not in ("per_molecule", "errors_sample", "rows")}, default=str)[:1200], flush=True)
