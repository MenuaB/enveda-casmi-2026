"""EXP021 Part A: the EXP020 control = the FP1 notebook with the third-engine stage switched off (MF_W3 = 0).

Everything is FP1's, byte for byte, except
  cell 0   one header line naming the control,
  cell 18  SETTINGS_MF_W3 1.0 -> 0.0 and one guard line at the top of the M1 `try:` that, when MF_W3 is 0, fails open before anything runs:
           no dump, no subprocess, no dataset hash walk -> MF_LISTS = MF_THIRD = {} -> R's lists exactly (the fusion/ICE patches are inert on empty third lists).
The same fixture dataset (exp020-fixture-fp1: R's visible output, fixture_FP1.csv) and the same dataset mounts as FP1 are used, so the guard cell 5, the
kernel's dataset_sources and the environment are identical to FP1's.

    build_control.py --out DIR
"""

from __future__ import annotations

import argparse
import ast
import difflib
import hashlib
import json
from pathlib import Path

D20 = Path("/mnt/weka/mbedrosian/data/enveda-casmi-2026/CASMI_Experiment_020")
FP1_DIR = D20 / "package/fp1_final/kaggle"
FP1_NB = FP1_DIR / "exp020_fp1.ipynb"
FP1_NB_SHA = "f985455f374e030e12dcfaf75542755c5e92cf307663dd5875bd6d16c55a7bab"

GUARD_OLD = "        import gc, hashlib, subprocess, pickle as _mfpk\n        _mf_t0 = time.time()\n"
GUARD_NEW = ("        if not MF_W3:       # EXP021 control: stage off -> no dump, no subprocess; MF_LISTS = MF_THIRD = {} so the lists are R's exactly\n"
             "            raise RuntimeError('EXP021 control: MF_W3 = 0, third-engine stage switched off')\n") + GUARD_OLD
W3_OLD = "    SETTINGS_MF_W3 = 1.0\n"
W3_NEW = "    SETTINGS_MF_W3 = 0.0\n"
HEADER = "# EXP021 CONTROL: the EXP020 FP1 notebook with the third-engine stage switched off (MF_W3 = 0). Expected: R's public score (.439).\n\n"


def digest(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def once(text: str, old: str, new: str, what: str) -> str:
    if text.count(old) != 1:
        raise RuntimeError(f"{what}: expected exactly one match, found {text.count(old)}")
    return text.replace(old, new)


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    if digest(FP1_NB) != FP1_NB_SHA:
        raise RuntimeError("FP1 notebook changed")
    nb = json.loads(FP1_NB.read_text())
    cells = nb["cells"]
    text = "".join(cells[18]["source"])
    text = once(text, W3_OLD, W3_NEW, "cell 18 MF_W3")
    text = once(text, GUARD_OLD, GUARD_NEW, "cell 18 guard")
    # the M1 block sits inside `if not EXP017_FAST_COMMIT:`; parse the unwrapped source to prove it is valid python
    ast.parse(text)
    cells[18]["source"] = text
    cells[0]["source"] = HEADER + "".join(cells[0]["source"])
    folder = args.out / "kaggle"
    folder.mkdir(parents=True, exist_ok=True)
    nb_path = folder / "exp021_ctrl.ipynb"
    nb_path.write_text(json.dumps(nb, indent=1) + "\n")
    meta = json.loads((FP1_DIR / "kernel-metadata.json").read_text())
    meta.update({"id": "menoobedrosian/exp021-ctrl", "title": "EXP021 CTRL", "code_file": nb_path.name})
    (folder / "kernel-metadata.json").write_text(json.dumps(meta, indent=2) + "\n")

    base = json.loads(FP1_NB.read_text())
    changed = [i for i, (x, y) in enumerate(zip(base["cells"], nb["cells"])) if "".join(x["source"]) != "".join(y["source"])]
    if changed != [0, 18] or len(base["cells"]) != len(nb["cells"]):
        raise RuntimeError(f"unexpected changed cells: {changed}")
    diff = [ln for ln in difflib.unified_diff("".join(base["cells"][18]["source"]).splitlines(), text.splitlines(), lineterm="", n=0) if not ln.startswith(("---", "+++", "@@"))]
    record = {"arm": "CTRL", "kernel": meta["id"], "notebook": str(nb_path), "notebook_sha256": digest(nb_path), "kernel_metadata_sha256": digest(folder / "kernel-metadata.json"),
              "base_notebook": str(FP1_NB), "base_notebook_sha256": FP1_NB_SHA, "changed_cells_vs_fp1": changed, "cell18_diff": diff,
              "dataset_sources_equal_fp1": meta["dataset_sources"] == json.loads((FP1_DIR / "kernel-metadata.json").read_text())["dataset_sources"],
              "fixture_dataset": "menoobedrosian/exp020-fixture-fp1", "note": "fixture = R's visible output (the lib_max<.7 gate excludes all 400 visible molecules), identical to R's fixture bytes"}
    (args.out / "package_record.json").write_text(json.dumps(record, indent=2, sort_keys=True) + "\n")
    print(json.dumps(record, indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
