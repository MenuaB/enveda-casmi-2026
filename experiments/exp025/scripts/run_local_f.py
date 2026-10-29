"""Execute an exact packaged EXP017 notebook against a Kaggle-like input root."""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import signal
import subprocess
import sys
import time
from pathlib import Path


def digest(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def save(path: Path, value: object) -> None:
    temporary = path.with_suffix(".tmp")
    temporary.write_text(json.dumps(value, indent=2, sort_keys=True, default=str) + "\n")
    temporary.replace(path)


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--input-root", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--notebook", type=Path, required=True)
    parser.add_argument("--force-full", action="store_true")
    parser.add_argument(
        "--rerun-env-only", action="store_true",
        help="set only KAGGLE_IS_COMPETITION_RERUN=1 (no EXP014_FORCE_FULL), as Kaggle does on a rerun",
    )
    parser.add_argument(
        "--stop-when-exists", default=None,
        help="proof mode: stop the notebook once this path under --output exists (heavy path started)",
    )
    parser.add_argument("--max-seconds", type=float, default=None, help="proof mode: hard wall limit")
    args = parser.parse_args()
    input_root, output, notebook_path = args.input_root.resolve(), args.output.resolve(), args.notebook.resolve()
    if not ((input_root / "competition/test.parquet").is_file() or (input_root / "competitions/enveda-CASMI26-molecule-id-mass-spectra/test.parquet").is_file()) or not notebook_path.is_file():
        raise RuntimeError("input root or notebook is invalid")
    output.mkdir(parents=True, exist_ok=True)
    if (output / "exp017_receipt.json").exists():
        print(f"verified run already complete: {output}")
        return
    unexpected = [path for path in output.iterdir() if path.name != "run_state.json"]
    if unexpected:
        raise RuntimeError(f"refusing nonempty incomplete output: {unexpected[:5]}")
    notebook = json.loads(notebook_path.read_text())
    blocks = []
    for index, cell in enumerate(notebook["cells"]):
        if cell["cell_type"] != "code":
            continue
        source = "".join(cell.get("source", []))
        source = source.replace("/kaggle/input", str(input_root)).replace("/kaggle/working", str(output))
        blocks.append(f"\n# ===== NOTEBOOK CELL {index} =====\n{source}\n")
    script = output / "exp017_local_notebook.py"
    script.write_text("".join(blocks))
    state = {
        "status": "running", "started_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        "notebook": str(notebook_path), "notebook_sha256": digest(notebook_path),
        "input_root": str(input_root), "script_sha256": digest(script), "python": sys.version,
        "pid": os.getpid(), "force_full": args.force_full,
    }
    save(output / "run_state.json", state)
    env = os.environ.copy()
    env.update({
        "EXP012_INPUT_ROOT": str(input_root), "OMP_NUM_THREADS": "8", "MKL_NUM_THREADS": "8",
        "OPENBLAS_NUM_THREADS": "8", "NUMEXPR_NUM_THREADS": "8", "HF_HUB_OFFLINE": "1",
        "PYTHONDONTWRITEBYTECODE": "1", "PYTHONUNBUFFERED": "1",
    })
    env.pop("KAGGLE_IS_COMPETITION_RERUN", None)
    env.pop("EXP014_FORCE_FULL", None)
    if args.force_full:
        env["KAGGLE_IS_COMPETITION_RERUN"] = "1"
        env["EXP014_FORCE_FULL"] = "1"
    elif args.rerun_env_only:
        env["KAGGLE_IS_COMPETITION_RERUN"] = "1"
    started = time.monotonic()
    stopped_by_harness = None
    with (output / "notebook.log").open("w") as log:
        process = subprocess.Popen(
            [sys.executable, str(script)], cwd=output, env=env, stdout=log, stderr=subprocess.STDOUT,
            text=True, start_new_session=True,
        )
        while process.poll() is None:
            time.sleep(2)
            if args.stop_when_exists and (output / args.stop_when_exists).exists():
                stopped_by_harness = f"{args.stop_when_exists} exists"
            elif args.max_seconds and time.monotonic() - started > args.max_seconds:
                stopped_by_harness = f"max_seconds {args.max_seconds}"
            if stopped_by_harness:
                os.killpg(process.pid, signal.SIGTERM)
                try:
                    process.wait(timeout=30)
                except subprocess.TimeoutExpired:
                    os.killpg(process.pid, signal.SIGKILL)
                    process.wait()
                break
    status = "complete" if process.returncode == 0 else "failed"
    if stopped_by_harness:
        status = "stopped_by_harness"
    state.update(status=status, returncode=process.returncode, stopped_by_harness=stopped_by_harness,
                 finished_utc=time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()), wall_s=round(time.monotonic() - started, 3))
    receipt = output / "exp017_receipt.json"
    if receipt.exists():
        state["receipt_sha256"] = digest(receipt)
        state["receipt"] = json.loads(receipt.read_text())
    save(output / "run_state.json", state)
    if process.returncode and not stopped_by_harness:
        tail = (output / "notebook.log").read_text(errors="replace")[-12000:]
        raise RuntimeError(f"local notebook failed ({process.returncode}):\n{tail}")
    print(json.dumps(state, indent=2, default=str))


if __name__ == "__main__":
    main()
