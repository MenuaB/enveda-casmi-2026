"""EXP031: how many visible molecules does an overlay threshold change touch? Runs a notebook's own overlay cell on the 400 visible molecules and counts the best
library match per molecule by cosine band and matched peaks. No labels are read; the lists are N1b's dummy fixture and the pipeline's library protection is absent,
so the counts are upper bounds. It answers "is this variant a no-op", which protects a submission slot. It does not judge the idea.

    python overlay_band_stats.py n1b ovg
"""
from __future__ import annotations

import json
import shutil
import sys
import tempfile
from collections import Counter
from pathlib import Path

D30 = Path("/mnt/weka/mbedrosian/data/enveda-casmi-2026/CASMI_Experiment_030")
D31 = Path("/mnt/weka/mbedrosian/data/enveda-casmi-2026/CASMI_Experiment_031")
FIX = D30 / "package/n1b/fixture_n1b/fixture_N1B.csv"
MARK = "def _apex_extlib_overlay(work='/kaggle/working', inp='/kaggle/input'):"
HOOK = "                best_cos, best_k, match_smi = best_match\n"
LOOP = "                        if n_matched >= K_PEAKS and cos > best_match[0]:\n"


def band(c: float) -> str:
    return "<.70" if c < 0.70 else ".70-.80" if c < 0.80 else ".80-.85" if c < 0.85 else ".85-.90" if c < 0.90 else ">=.90"


def main() -> None:
    for name in sys.argv[1:]:
        nb = D30 / "package/n1b/kaggle/exp030_n1b.ipynb" if name == "n1b" else D31 / f"package/{name}/kaggle/exp031_{name}.ipynb"
        inp = D31 / "inputs/ovg_visible" if (D31 / "inputs/ovg_visible").exists() and name != "n1b" else D30 / "inputs/n1b_visible"
        cells = [c for c in json.loads(nb.read_text())["cells"] if c["cell_type"] == "code" and MARK in "".join(c["source"])]
        assert len(cells) == 1, name
        src = "".join(cells[0]["source"])
        assert src.count(HOOK) == 1 and src.count(LOOP) == 1, name
        # record, per molecule, the best match with >= 4 peaks (the cell's own rule) and the best match with exactly 3 peaks
        src = src.replace(LOOP, "                        if n_matched == 3 and cos > _X31_K3.get(mid, 0.0): _X31_K3[mid] = cos\n" + LOOP)
        src = src.replace(HOOK, HOOK + "                _X31_BEST[mid] = (float(best_cos), int(best_k))\n")
        with tempfile.TemporaryDirectory(dir=D31 / "runs") as work:
            shutil.copy(FIX, Path(work) / "submission.csv")
            env = {"EXP017_FAST_COMMIT": False, "_X31_BEST": {}, "_X31_K3": {}}
            exec(compile(src.replace("/kaggle/working", work).replace("/kaggle/input", str(inp)), f"<{name} overlay cell>", "exec"), env)
        best, k3 = env["_X31_BEST"], env["_X31_K3"]
        c4 = Counter(band(c) for c, k in best.values() if k >= 4)
        only3 = Counter(band(k3[m]) for m in k3 if best.get(m, (0.0, 0))[0] < 0.80)
        print(json.dumps({"name": name, "molecules": len(best), "best_match_4plus_peaks_by_cosine": dict(sorted(c4.items())),
                          "three_peak_match_where_no_hit_now_by_cosine": dict(sorted(only3.items())),
                          "counts": {k: v for k, v in env["EXP029_OVERLAY_COUNTS"].items() if not isinstance(v, str)}}), flush=True)


if __name__ == "__main__":
    main()
