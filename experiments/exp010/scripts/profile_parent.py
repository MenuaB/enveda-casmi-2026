"""Run the frozen EXP009 G notebook on a metadata-selected local profile input.

This is a runtime-only harness.  It never reads answer identities while building
the input and it does not produce a scientific local score.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import sys
import glob
import subprocess
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
PRIVATE = Path("/mnt/weka/mbedrosian/data/enveda-casmi-2026/CASMI_Experiment_010")
NOTEBOOK = Path("/mnt/weka/mbedrosian/data/enveda-casmi-2026/CASMI_Experiment_009/notebooks/g/exp009_g.ipynb")


def digest(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--test", type=Path, required=True)
    parser.add_argument("--sample", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    output = args.output.resolve(); output.mkdir(parents=True, exist_ok=False); os.chdir(output)
    notebook = json.loads(NOTEBOOK.read_text())
    lookup: dict[str, str] = {"test.parquet": str(args.test.resolve()), "sample_submission.csv": str(args.sample.resolve())}
    # Exact archived EXP008 B inputs take precedence over legacy public copies
    # with the same basename.  In particular, B needs the 31-column rank_train.
    b_assets = Path("/mnt/weka/mbedrosian/data/enveda-casmi-2026/CASMI_Experiment_009/adaptation/b_assets")
    for name in ("rank_train.npz", "sim_rank_rows_nofp.npz", "fp_single_s2.pt", "fp_merged_m1.pt"):
        path = b_assets / name
        if not path.is_file():
            raise RuntimeError(f"missing frozen B asset: {path}")
        lookup[name] = str(path)
    roots = [
        Path("/mnt/weka/mbedrosian/data/enveda-casmi-2026/CASMI_Experiment_003/kaggle_private_deployment_assets"),
        ROOT / "data/external/public_analogue/2026-09-17", ROOT / "data/raw",
        Path("/mnt/weka/mbedrosian/data/enveda-casmi-2026/CASMI_Experiment_009"),
    ]
    for root in roots:
        if root.is_dir():
            for path in root.rglob("*"):
                if path.is_file(): lookup.setdefault(path.name, str(path.resolve()))
    sys.path.insert(0, str(output)); sys.path.insert(0, str(ROOT))
    # Cell 4 is Kaggle-only installation/setup.  Its local replacement supplies
    # precisely the names used by later frozen cells and the private-asset lookup.
    namespace = {"__name__": "__main__", "os": os, "sys": sys, "glob": glob,
                 "subprocess": subprocess, "time": time, "T_START": time.time(),
                 "find": lambda name: lookup[name], "COMP": str(args.test.parent.resolve())}
    for index, cell in enumerate(notebook["cells"]):
        if cell["cell_type"] != "code" or index == 4:
            continue
        code = "".join(cell["source"])
        if code.startswith("%%writefile "):
            target, body = code.split("\n", 1)
            name = Path(target.split(maxsplit=1)[1]).name
            # The frozen module's Kaggle-only finder is replaced only at its
            # local boundary; its B/G ranking implementation remains verbatim.
            if name == "casmi_engine.py":
                body += "\n_EXP010_LOOKUP = " + repr(lookup) + "\ndef find(name):\n    return _EXP010_LOOKUP[name]\n"
            (output / name).write_text(body)
            continue
        if "def find(name):" in code:
            marker = "def find(name):"
            code = code[:code.index(marker)] + "def find(name):\n    return " + repr(lookup) + "[name]\n"
            code += "TRAIN=find('train.parquet'); TEST=find('test.parquet'); SAMPLE=find('sample_submission.csv')\n"
        if "fp_models = sorted(glob.glob('/kaggle/input/**/fp_*.pt', recursive=True))" in code:
            code = code.replace("fp_models = sorted(glob.glob('/kaggle/input/**/fp_*.pt', recursive=True))",
                                "fp_models = [find('fp_single_s2.pt'), find('fp_merged_m1.pt')]")
        path = output / f"cell_{index}.py"; path.write_text(code)
        print(f"running cell {index}", flush=True)
        exec(compile(code, str(path), "exec"), namespace)
    receipt = output / "exp009_receipt.json"
    if not receipt.is_file():
        raise RuntimeError("frozen notebook did not produce its receipt")
    payload = json.loads(receipt.read_text())
    payload.update(profile_only=True, notebook_sha256=digest(NOTEBOOK), input_test_sha256=digest(args.test), input_sample_sha256=digest(args.sample))
    receipt.write_text(json.dumps(payload, indent=2) + "\n")


if __name__ == "__main__":
    main()
