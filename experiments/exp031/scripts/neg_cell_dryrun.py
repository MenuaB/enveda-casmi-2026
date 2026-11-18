"""EXP031: run a NEG notebook's own overlay cell on the 400 visible molecules with real lists (a visible output of an earlier chain; the N1b fixture is a
one-structure dummy) and print the NEG counters and the run time. No labels are read. A slot check at full scale (10,000 listed structures, the whole
training table); it does not judge the idea.

    python neg_cell_dryrun.py neg3 neg5
"""
from __future__ import annotations

import json
import shutil
import sys
import tempfile
import time
from pathlib import Path

D = Path("/mnt/weka/mbedrosian/data/enveda-casmi-2026")
D30, D31 = D / "CASMI_Experiment_030", D / "CASMI_Experiment_031"
LISTS = D / "CASMI_Experiment_025/package/b0n/fixture_b0n/fixture_B0N.csv"
MARK = "def _apex_extlib_overlay(work='/kaggle/working', inp='/kaggle/input'):"


def main() -> None:
    for name in sys.argv[1:]:
        nb = D31 / f"package/{name}/kaggle/exp031_{name}.ipynb"
        cells = [c for c in json.loads(nb.read_text())["cells"] if c["cell_type"] == "code" and MARK in "".join(c["source"])]
        assert len(cells) == 1, name
        src = "".join(cells[0]["source"])
        with tempfile.TemporaryDirectory(dir=D31 / "runs") as work:
            shutil.copy(LISTS, Path(work) / "submission.csv")
            before = (Path(work) / "submission.csv").read_text().splitlines()
            env = {"EXP017_FAST_COMMIT": False}
            t0 = time.time()
            exec(compile(src.replace("/kaggle/working", work).replace("/kaggle/input", str(D30 / "inputs/n1b_visible")), f"<{name} overlay cell>", "exec"), env)
            after = (Path(work) / "submission.csv").read_text().splitlines()
        c = env["EXP029_OVERLAY_COUNTS"]
        print(json.dumps({"name": name, "neg": c.get("neg"), "rows": len(after) - 1, "rows_changed_by_the_cell": sum(a != b for a, b in zip(before, after)),
                          "rank1_changed_by_the_cell": sum(a.split(",", 1)[1].split(";")[0] != b.split(",", 1)[1].split(";")[0] for a, b in zip(before[1:], after[1:])),
                          "cell_seconds": round(time.time() - t0, 1)}, indent=1), flush=True)


if __name__ == "__main__":
    main()
