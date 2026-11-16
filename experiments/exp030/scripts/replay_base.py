"""EXP030 Part C 3.1: replay of every stage of the base after the frozen pipeline, for real, starting from a run directory that holds the frozen pipeline's outputs.

    replay_base.py --notebook F0.ipynb --frozen-dir RUN --input-root ROOT --out DIR [--device cpu]

A0 and F0 share the frozen pipeline byte for byte (sha256 28133fd2), so the EXP027 proxy run directories (A0's runs) hold the base's frozen outputs. What runs, as F0's own
cell texts (local path substitution as in EXP029's replay): configuration, session, D1 integrity, definitions, the guard (full path), then cell 15 with ONE line replaced:
`PIPELINE_DONE = run_public_pipeline()` -> `PIPELINE_DONE = True` (the frozen outputs below were copied in). Everything after it is real: the public-bundle and v80 neural passes
and their z-average, the outside candidates (collected again by outsiders.py from e004_candidate_inputs.json) and their neural pass, the consensus, choose-and-submit, the D9
receipt, the fragment check, provenance (off), the v8 mass prior, the final layer, the v8 rank-1 rule, the extlib overlay and its receipt, the final receipt. The neural device is
passed as `--device` (the replay's only other text change: 'cuda' -> 'cpu' in the two scorer calls when run on a CPU node). N-1c is not in F0: it is applied afterwards, inside
each twin-free half, by the audited copy (n1c_audited.py), exactly as the N1 notebook's cell would act on the same list.

--record-overlay adds, replay only, one line inside the overlay that stores (match SMILES, cosine, peaks) per molecule it acts on, and a dump of that dict after the cell, so
the overlay can be applied exactly to another list (it moves its match to rank 1, inserting it and truncating to 25 when absent). The outputs are unchanged (checked).

Copied from the frozen run (inputs of the post-pipeline stages; nothing post-pipeline is copied): effective_query_spectra.parquet, frozen_candidate_evidence.parquet,
e004_candidate_inputs.json, execution_receipt.json, exp025_stage_receipt.json, baseline_submission.csv, submission_baseline0465.csv.
"""
from __future__ import annotations

import argparse
import json
import os
import shutil
import subprocess
import time
from pathlib import Path

PY = "/home/mbedrosian/code/enveda-casmi-2026/CASMI_Experiment_001/.uv-analogue/bin/python"
D25 = Path("/mnt/weka/mbedrosian/data/enveda-casmi-2026/CASMI_Experiment_025")
STATE = ["effective_query_spectra.parquet", "frozen_candidate_evidence.parquet", "e004_candidate_inputs.json", "execution_receipt.json", "exp025_stage_receipt.json",
         "baseline_submission.csv", "submission_baseline0465.csv"]
PIPE_LINE = "PIPELINE_DONE = run_public_pipeline()"
OV_ANCHOR = "                if match_smi is not None and best_cos >= TAU:\n                    hits_count += 1\n"
OV_RECORD = OV_ANCHOR + "                    EXP030_OV_HITS[mid] = [match_smi, float(best_cos), int(best_k)]   # REPLAY ONLY: record the overlay's match (no behaviour change)\n"
OV_HEAD = "EXP030_OV_HITS = {}   # REPLAY ONLY (replay_base.py --record-overlay)\n"
OV_DUMP = "\nimport json as _j30\n_j30.dump(EXP030_OV_HITS, open(ROOT / 'exp030_overlay_hits.json', 'w'), indent=1)\nprint('REPLAY overlay hits recorded', len(EXP030_OV_HITS), flush=True)\n"
STUB = "PIPELINE_DONE = True   # REPLAY (replay_base.py): the frozen pipeline's outputs were copied from {frozen}; every later line of this cell runs for real"


def code(c: dict) -> str:
    return "".join(c["source"]) if isinstance(c["source"], list) else c["source"]


NUMPY_SHIM = """
# ---- REPLAY ONLY (DECISIONS 9): Kaggle's NumPy converts a one-element array with float(); NumPy 2.5 (this node) raises TypeError. The fragment check's finite()
# reads each spectrum's collision energy (a one-element array) that way, so without this shim every spectrum falls back to 30 eV here and the spectrum selection differs
# from the hidden run. The shim gives finite() Kaggle's behaviour; nothing else changes. ----
import numpy as _np30, parallax_physical as _pp30
def _finite30(x, default=_np30.nan):
    try:
        if isinstance(x, _np30.ndarray) and x.size == 1:
            x = x.reshape(-1)[0]
        t = float(x)
        return t if _np30.isfinite(t) else default
    except (ValueError, TypeError):
        return default
_pp30.finite = _finite30
"""

NEURAL_FROM = """
# ---- REPLAY DIAGNOSTIC ONLY (--neural-from): the two neural passes and the outside candidates are not recomputed; the files of {src} (a real T4 run) are used instead ----
import shutil as _rs30
def score_final_lists():
    _rs30.copyfile('{src}/' + ('neural_public.parquet' if str(BUNDLE) == str(PUB_BUNDLE) else 'neural_ours.parquet'), ROOT / 'neural_candidate_features.parquet')
    return True
def score_outside_candidates(needed):
    for _n in ('outsider_evidence.parquet', 'outsider_neural_features.parquet'):
        _rs30.copyfile('{src}/' + _n, ROOT / _n)
    return True
"""


def build_script(notebook: Path, input_root: Path, out: Path, frozen: Path, device: str, record_overlay: bool = False, neural_from: Path | None = None,
                 numpy_shim: bool = True) -> tuple[str, list]:
    nb = json.loads(notebook.read_text())
    blocks, used = [], []
    n_pipe = n_dev = 0
    for i, c in enumerate(nb["cells"]):
        if c["cell_type"] != "code":
            continue
        s = code(c)
        if PIPE_LINE in s:
            assert s.count(PIPE_LINE) == 1
            s = s.replace(PIPE_LINE, STUB.format(frozen=frozen))
            n_pipe += 1
            used.append((i, "pipeline call replaced"))
        elif "def score_final_lists" in s and device != "cuda":
            k = s.count("'cuda'],")
            assert k == 2, k
            s = s.replace("'cuda'],", f"'{device}'],")
            n_dev += k
            used.append((i, f"scorer device -> {device}"))
        elif numpy_shim and "from parallax_physical import apply" in s:
            blocks.append(NUMPY_SHIM.replace("import numpy as _np30, parallax_physical as _pp30", "import sys as _sys30\n_sys30.path.insert(0, str(ROOT)); _sys30.path.insert(0, str(CODE))\nimport numpy as _np30, parallax_physical as _pp30"))
            used.append((i, "Kaggle-NumPy shim for parallax_physical.finite inserted before this cell (replay only, DECISIONS 9)"))
        elif record_overlay and OV_ANCHOR in s:
            assert s.count(OV_ANCHOR) == 1 and s.startswith("if not EXP017_FAST_COMMIT:\n")
            s = OV_HEAD + s.replace(OV_ANCHOR, OV_RECORD) + OV_DUMP
            used.append((i, "overlay match recorded (replay only)"))
        else:
            used.append((i, "as is"))
        blocks.append(f"\n# ===== NOTEBOOK CELL {i} =====\n{s}\n")
        if neural_from is not None and "def score_final_lists" in s:
            blocks.append(NEURAL_FROM.replace("{src}", str(neural_from)))
            used.append((i, f"neural passes replaced by the files of {neural_from} (diagnostic)"))
    assert n_pipe == 1 and (device == "cuda" or n_dev == 2), (n_pipe, n_dev)
    return "".join(blocks).replace("/kaggle/input", str(input_root.resolve())).replace("/kaggle/working", str(out)), used


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--notebook", type=Path, required=True)
    ap.add_argument("--frozen-dir", type=Path, required=True)
    ap.add_argument("--input-root", type=Path, required=True)
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("--device", default="cpu")
    ap.add_argument("--threads", type=int, default=8)
    ap.add_argument("--no-numpy-shim", action="store_true", help="run without the Kaggle-NumPy shim (DECISIONS 9)")
    ap.add_argument("--neural-from", type=Path, default=None, help="diagnostic: use a real run's neural / outsider files instead of recomputing them")
    ap.add_argument("--record-overlay", action="store_true", help="record each overlay match in exp030_overlay_hits.json (replay only; outputs unchanged)")
    a = ap.parse_args()
    out = a.out.resolve()
    if out.exists():
        raise SystemExit(f"refusing existing output {out}")
    out.mkdir(parents=True)
    for n in STATE:
        shutil.copy2(a.frozen_dir / n, out / n)
    script, used = build_script(a.notebook, a.input_root, out, a.frozen_dir.resolve(), a.device, a.record_overlay, a.neural_from, not a.no_numpy_shim)
    (out / "replay_script.py").write_text(script)
    th = str(a.threads)
    env = {**os.environ, "EXP012_INPUT_ROOT": str(a.input_root.resolve()), "EXP025_ALLOW_CPU": "1", "OMP_NUM_THREADS": th, "MKL_NUM_THREADS": th, "OPENBLAS_NUM_THREADS": th,
           "PYTHONPATH": str(D25 / "pylib"), "PYTHONDONTWRITEBYTECODE": "1", "PYTHONUNBUFFERED": "1", "KAGGLE_IS_COMPETITION_RERUN": "1"}
    t0 = time.time()
    with open(out / "replay.log", "w") as lf:
        r = subprocess.run([PY, str(out / "replay_script.py")], cwd=out, env=env, stdout=lf, stderr=subprocess.STDOUT)
    rec = json.loads((out / "exp017_receipt.json").read_text()) if (out / "exp017_receipt.json").is_file() else {}
    summary = {"rc": r.returncode, "seconds": round(time.time() - t0, 1), "cells": used, "frozen_dir": str(a.frozen_dir), "input_root": str(a.input_root), "device": a.device,
               "receipt_status": rec.get("status"), "driver_stages": rec.get("driver_stages"), "overlay": rec.get("overlay"), "neural_bundles": rec.get("neural_bundles"),
               "merge": rec.get("merge"), "v8": rec.get("v8"), "fragment_check": rec.get("fragment_check"), "neural": rec.get("neural"), "input": rec.get("input")}
    (out / "replay_summary.json").write_text(json.dumps(summary, indent=1, default=str) + "\n")
    print(json.dumps(summary, indent=1, default=str)[:5000])
    if r.returncode:
        print((out / "replay.log").read_text(errors="replace")[-6000:])
        raise SystemExit(r.returncode)


if __name__ == "__main__":
    main()
