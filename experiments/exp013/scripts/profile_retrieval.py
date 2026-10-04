"""Two-stage profile: GPU parent cache, then CPU-only exhaustive enumeration."""

from __future__ import annotations

import argparse
import ast
import hashlib
import json
import os
import resource
import subprocess
import sys
import time
from pathlib import Path

import pandas as pd


PRIVATE12 = Path("/mnt/weka/mbedrosian/data/enveda-casmi-2026/CASMI_Experiment_012")
PRIVATE13 = Path("/mnt/weka/mbedrosian/data/enveda-casmi-2026/CASMI_Experiment_013")
NOTEBOOK = PRIVATE13 / "deployment/exhaustive/exp013_exhaustive_pubchem.ipynb"
INPUT = PRIVATE13 / "inputs/smoke_stress/competition/test.parquet"
WORK = PRIVATE13 / "runs/retrieval_profile"
ASSETS = PRIVATE12 / "assets"
V3CODE = ASSETS / "casmi26-v3-models/code"
V3MOD = ASSETS / "casmi26-v3-models"
POOL = ASSETS / "casmi26-v2-pool"
PUBCHEM = ASSETS / "casmi26-pubchem-tier"


def sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def strings() -> dict[str, str]:
    notebook = json.loads(NOTEBOOK.read_text())
    source = "".join(notebook["cells"][8]["source"])
    values = {}
    for node in ast.parse(source).body:
        if isinstance(node, ast.Assign) and len(node.targets) == 1:
            target = node.targets[0]
            if isinstance(target, ast.Name) and target.id in {
                "CORE", "V17_PATCH", "RUNNER", "EXHAUSTIVE_RUNNER", "EXP013_RETRIEVAL"
            }:
                values[target.id] = ast.literal_eval(node.value)
    return values


def materialize() -> None:
    WORK.mkdir(parents=True, exist_ok=True)
    values = strings()
    expected = {"CORE", "V17_PATCH", "RUNNER", "EXHAUSTIVE_RUNNER", "EXP013_RETRIEVAL"}
    if set(values) != expected:
        raise RuntimeError(f"missing embedded runtime values: {expected - set(values)}")
    (WORK / "probe_core2.py").write_text(values["CORE"] + values["V17_PATCH"])
    (WORK / "pc_runner.py").write_text(values["RUNNER"])
    (WORK / "pc_exhaustive_runner.py").write_text(values["EXHAUSTIVE_RUNNER"])
    (WORK / "exp013_retrieval.py").write_text(values["EXP013_RETRIEVAL"])


def run(command: list[str], log_name: str) -> tuple[float, int]:
    started = time.monotonic()
    before = resource.getrusage(resource.RUSAGE_CHILDREN)
    env = os.environ.copy()
    env.update(
        OMP_NUM_THREADS="8", MKL_NUM_THREADS="8", OPENBLAS_NUM_THREADS="8",
        NUMEXPR_NUM_THREADS="8", PYTHONUNBUFFERED="1", PYTHONDONTWRITEBYTECODE="1",
        CASMI_POP_DIR=str(ASSETS / "casmi26-pubchem-popularity-prior"),
        CASMI_POP_LAM="0.25", CASMI_POP_UNION="200",
    )
    with (WORK / log_name).open("w") as log:
        result = subprocess.run(command, cwd=WORK, env=env, stdout=log, stderr=subprocess.STDOUT)
    after = resource.getrusage(resource.RUSAGE_CHILDREN)
    if result.returncode:
        raise RuntimeError((WORK / log_name).read_text(errors="replace")[-8000:])
    cpu_seconds = int((after.ru_utime + after.ru_stime) - (before.ru_utime + before.ru_stime))
    return time.monotonic() - started, cpu_seconds


def cache_stage() -> None:
    materialize()
    if not __import__("torch").cuda.is_available():
        raise RuntimeError("cache profile must run inside a GPU allocation")
    command = [
        sys.executable, str(WORK / "pc_runner.py"), str(V3CODE), str(V3MOD), str(POOL),
        str(PUBCHEM), str(INPUT), str(WORK / "pc_lists_parent.json"),
        str(WORK / "s0_cache.npz"), str(WORK / "s0_cache.json"), "4",
    ]
    wall, cpu = run(command, "cache.log")
    receipt = {
        "stage": "cache", "status": "ok", "wall_s": wall, "child_cpu_s": cpu,
        "notebook_sha256": sha(NOTEBOOK), "test_sha256": sha(INPUT),
        "cache_sha256": sha(WORK / "s0_cache.npz"),
        "parent_lists_sha256": sha(WORK / "pc_lists_parent.json"),
    }
    (WORK / "cache_profile.json").write_text(json.dumps(receipt, indent=2, sort_keys=True) + "\n")
    print(json.dumps(receipt, indent=2))


def exhaustive_stage() -> None:
    materialize()
    if __import__("torch").cuda.is_available():
        raise RuntimeError("exhaustive profile must be CPU-only")
    ids = [str(value) for value in pd.read_parquet(INPUT, columns=["molecule_id"]).molecule_id.unique()]
    weak_path = WORK / "counterfactual_all_ids.json"
    weak_path.write_text(json.dumps(ids))
    command = [
        sys.executable, str(WORK / "pc_exhaustive_runner.py"), str(V3CODE), str(POOL),
        str(PUBCHEM), str(INPUT), str(WORK / "pc_lists_parent.json"),
        str(WORK / "s0_cache.npz"), str(WORK / "s0_cache.json"), str(weak_path),
        str(WORK / "pc_lists_exhaustive.json"), str(WORK / "enumeration_receipt.json"),
        str(WORK), "8",
    ]
    wall, cpu = run(command, "exhaustive.log")
    enum = json.loads((WORK / "enumeration_receipt.json").read_text())
    parent = json.loads((WORK / "pc_lists_parent.json").read_text())
    challenger = json.loads((WORK / "pc_lists_exhaustive.json").read_text())
    changed = sum(parent[mid]["pc_keys"] != challenger[mid]["pc_keys"] for mid in ids)
    additions = sum(
        len(set(challenger[mid]["pc_keys"]) - set(parent[mid]["pc_keys"])) for mid in ids
    )
    receipt = {
        "stage": "exhaustive", "status": "ok", "test_only_counterfactual_all_weak": True,
        "accuracy_claim": False, "wall_s": wall, "child_cpu_s": cpu,
        "changed_external_top25_lists": changed, "new_external_top25_identities": additions,
        "enumeration": enum, "output_sha256": sha(WORK / "pc_lists_exhaustive.json"),
    }
    (WORK / "exhaustive_profile.json").write_text(json.dumps(receipt, indent=2, sort_keys=True) + "\n")
    print(json.dumps(receipt, indent=2))


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("stage", choices=["cache", "exhaustive"])
    args = parser.parse_args()
    cache_stage() if args.stage == "cache" else exhaustive_stage()


if __name__ == "__main__":
    main()
