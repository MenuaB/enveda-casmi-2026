"""EXP030 Part B preflight (a), copied from EXP029 replay_f0_post.py (unchanged logic): CPU replay of N1 / N1b driver cells around the frozen pipeline, on the outputs of A0's own 48-molecule H100 rehearsal (CASMI_Experiment_025/runs/a0_mini).

    replay_f0_post.py --notebook PKG/kaggle/exp029_f0.ipynb --input-root INPUTS/f0_mini --out RUNS/replay48_cpu

What runs, as the notebook's own cell texts (with the local runner's /kaggle path substitution): the configuration and session cells, the D1 integrity layer over all nine mounts,
the definition cells (pinned sources, stage machinery, fragment-check module), the guard (full path on this slice), cell 15 up to the pipeline call (materialise_sources: D7,
the source's bundle finder and its fallback, `_swap_to_ours` on our mounts), then a stub that stands for the frozen pipeline + the two neural passes + the consensus (A0's files;
neural_public / neural_ours are copies of A0's public scores, so the z-average itself is not exercised), and every later cell for real: the D9 neural receipt, the fragment check,
the provenance cells, the v8 mass prior, the final layer, the v8 rank-1 rule, the extlib overlay with its D9 receipt (the pinned libraries, expected counts), the layer audit and
the final receipt. It proves the code paths and measures the overlay on 48 molecules; the numbers are A0's lists, not F0's.
"""
from __future__ import annotations

import argparse
import json
import os
import shutil
import subprocess
import time
from pathlib import Path

A0RUN = Path("/mnt/weka/mbedrosian/data/enveda-casmi-2026/CASMI_Experiment_025/runs/a0_mini")
PY = "/home/mbedrosian/code/enveda-casmi-2026/CASMI_Experiment_001/.uv-analogue/bin/python"
D25 = Path("/mnt/weka/mbedrosian/data/enveda-casmi-2026/CASMI_Experiment_025")
STATE = ["effective_query_spectra.parquet", "frozen_candidate_evidence.parquet", "neural_candidate_features.parquet", "outsider_evidence.parquet", "outsider_neural_features.parquet",
         "submission_control_V2.csv", "submission_baseline0465.csv", "execution_receipt.json", "exp025_stage_receipt.json", "baseline_submission.csv", "submission_public0466.csv",
         "e004_candidate_inputs.json"]   # e004_candidate_inputs.json: read by the fragment check (missing in the first replay, 384131)
STUB = """# ---- REPLAY STUB (not in the notebook): stands for the frozen pipeline, the two neural passes and the consensus; A0's own files of its 48-molecule H100 run ----
import shutil as _rs
PIPELINE_DONE = True
_rs.copyfile(ROOT / 'neural_candidate_features.parquet', ROOT / 'neural_public.parquet')
_rs.copyfile(ROOT / 'neural_candidate_features.parquet', ROOT / 'neural_ours.parquet')
BUNDLE = OURS_BUNDLE
NEURAL_OK, OUTSIDERS_OK, CONSENSUS_OK, SUBMITTED = True, True, True, 'CUSTOM'
_rs.copyfile(ROOT / 'submission_control_V2.csv', ROOT / 'submission.csv')
STAGES.append(('REPLAY stub for the frozen pipeline + neural + consensus (A0 a0_mini files)', 0.0, 'stub'))
print('REPLAY stub ready', PUB_BUNDLE, OURS_BUNDLE, flush=True)
"""


def code(c: dict) -> str:
    return "".join(c["source"]) if isinstance(c["source"], list) else c["source"]


def build_script(notebook: Path, input_root: Path, out: Path) -> tuple[str, list]:
    """The replay script for this notebook (also called by presubmit_f0.py to prove a replay ran THIS notebook, DECISIONS 8)."""
    nb = json.loads(notebook.read_text())
    blocks, used = [], []
    for i, c in enumerate(nb["cells"]):
        if c["cell_type"] != "code":
            continue
        s = code(c)
        if "OURS_BUNDLE = _swap_to_ours(PUB_BUNDLE)" in s:
            if "exp025_cell" in s:                                                  # exec fallback of wrap_cell: the body is a string constant
                import ast
                body = next(n.value for n in ast.walk(ast.parse(s)) if isinstance(n, ast.Constant) and isinstance(n.value, str) and "_swap_to_ours" in n.value)
            elif s.startswith("if not "):                                           # `if not FLAG:` + the body indented by 4
                body = "\n".join(l[4:] if l.startswith("    ") else l for l in s.split("\n", 1)[1].splitlines())
            else:
                body = s
            prefix = body.split("PIPELINE_DONE = run_public_pipeline()")[0]
            blocks.append(f"\n# ===== NOTEBOOK CELL {i} (prefix up to the pipeline call) =====\n{prefix}\n{STUB}\n")
            used.append((i, "prefix+stub"))
            continue
        blocks.append(f"\n# ===== NOTEBOOK CELL {i} =====\n{s}\n")
        used.append((i, "as is"))
    return "".join(blocks).replace("/kaggle/input", str(input_root.resolve())).replace("/kaggle/working", str(out)), used


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--notebook", type=Path, required=True)
    ap.add_argument("--input-root", type=Path, required=True)
    ap.add_argument("--out", type=Path, required=True)
    a = ap.parse_args()
    out = a.out.resolve()
    if out.exists():
        raise SystemExit(f"refusing existing output {out}")
    out.mkdir(parents=True)
    for n in STATE:
        shutil.copy2(A0RUN / n, out / n)
    shutil.copytree(A0RUN / "variants", out / "variants")
    script, used = build_script(a.notebook, a.input_root, out)
    (out / "replay_script.py").write_text(script)
    env = {**os.environ, "EXP012_INPUT_ROOT": str(a.input_root.resolve()), "EXP025_ALLOW_CPU": "1", "OMP_NUM_THREADS": "8", "MKL_NUM_THREADS": "8",
           "PYTHONPATH": str(D25 / "pylib"), "PYTHONDONTWRITEBYTECODE": "1", "PYTHONUNBUFFERED": "1", "KAGGLE_IS_COMPETITION_RERUN": "1"}
    t0 = time.time()
    with open(out / "replay.log", "w") as lf:
        r = subprocess.run([PY, str(out / "replay_script.py")], cwd=out, env=env, stdout=lf, stderr=subprocess.STDOUT)
    rec = json.loads((out / "exp017_receipt.json").read_text()) if (out / "exp017_receipt.json").is_file() else {}
    summary = {"rc": r.returncode, "seconds": round(time.time() - t0, 1), "cells": used, "receipt_status": rec.get("status"), "overlay": rec.get("overlay"),
               "neural_bundles": rec.get("neural_bundles"), "merge": rec.get("merge"), "v8": rec.get("v8"), "fragment_check": rec.get("fragment_check"), "assets": rec.get("assets")}
    (out / "replay_summary.json").write_text(json.dumps(summary, indent=1, default=str) + "\n")
    print(json.dumps(summary, indent=1, default=str)[:6000])
    if r.returncode:
        print((out / "replay.log").read_text(errors="replace")[-6000:])
        raise SystemExit(r.returncode)


if __name__ == "__main__":
    main()
