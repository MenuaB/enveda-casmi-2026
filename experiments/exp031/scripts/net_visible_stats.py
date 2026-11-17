"""EXP031: does a network-cell variant differ from N1b at all? Runs each notebook's own network cell on the 400 visible molecules and prints its counters
(molecules with spectra, with neighbours, edges, changed lists, rank-1 changes). No labels are read; it answers "is this variant a no-op", which protects a
submission slot. It does not judge the idea.

The input lists are N1b's fixture (its final visible lists), so the counts of spectra, neighbours and edges are exact and the "changed" counts are approximate.

    python net_visible_stats.py n1b nt5 nl5 nta
"""
from __future__ import annotations

import json
import shutil
import sys
import tempfile
from pathlib import Path

D30 = Path("/mnt/weka/mbedrosian/data/enveda-casmi-2026/CASMI_Experiment_030")
D31 = Path("/mnt/weka/mbedrosian/data/enveda-casmi-2026/CASMI_Experiment_031")
INP = D30 / "inputs/n1b_visible"
FIX = D30 / "package/n1b/fixture_n1b/fixture_N1B.csv"
MARK = "def _n1c(work='/kaggle/working', inp='/kaggle/input'"


def main() -> None:
    for name in sys.argv[1:]:
        nb = D30 / "package/n1b/kaggle/exp030_n1b.ipynb" if name == "n1b" else D31 / f"package/{name}/kaggle/exp031_{name}.ipynb"
        cells = [c for c in json.loads(nb.read_text())["cells"] if c["cell_type"] == "code" and MARK in "".join(c["source"])]
        assert len(cells) == 1, name
        with tempfile.TemporaryDirectory(dir=D31 / "runs") as work:
            shutil.copy(FIX, Path(work) / "submission.csv")
            src = "".join(cells[0]["source"]).replace("/kaggle/working", work).replace("/kaggle/input", str(INP))
            env = {"EXP017_FAST_COMMIT": False}
            exec(compile(src, f"<{name} network cell>", "exec"), env)
            r = env["EXP030_N1C"]
            a = [x.split(";")[0] for x in open(FIX).read().splitlines()[1:]]
            b = [x.split(";")[0] for x in (Path(work) / "submission.csv").read_text().splitlines()[1:]]
        print(json.dumps({"name": name} | {k: r.get(k) for k in ("status", "LAM", "TAU", "molecules", "with_spectra", "with_neighbors", "edges", "changed_lists", "top1_changed",
                                                                 "seconds")} | {"rows_with_other_first_field": sum(x != y for x, y in zip(a, b))}), flush=True)


if __name__ == "__main__":
    main()
