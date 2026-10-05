"""Execute the exact packaged EXP013 notebook against a Kaggle-like input root."""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import subprocess
import sys
import time
from pathlib import Path


PRIVATE = Path("/mnt/weka/mbedrosian/data/enveda-casmi-2026/CASMI_Experiment_013")
NOTEBOOK = PRIVATE / "deployment/exhaustive/exp013_exhaustive_pubchem.ipynb"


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
    parser.add_argument("--notebook", type=Path, default=NOTEBOOK)
    args = parser.parse_args()
    input_root, output = args.input_root.resolve(), args.output.resolve()
    notebook_path = args.notebook.resolve()
    if not (input_root / "competition/test.parquet").is_file():
        raise RuntimeError(f"invalid private input root: {input_root}")
    if not notebook_path.is_file():
        raise RuntimeError(f"notebook does not exist: {notebook_path}")
    output.mkdir(parents=True, exist_ok=True)
    if (output / "exp013_receipt.json").exists():
        print(f"verified run already complete: {output}")
        return
    unexpected = [p for p in output.iterdir() if p.name not in {"run_state.json"}]
    if unexpected:
        raise RuntimeError(f"refusing nonempty incomplete output: {unexpected[:5]}")
    notebook = json.loads(notebook_path.read_text())
    blocks = []
    for index, cell in enumerate(notebook["cells"]):
        if cell["cell_type"] != "code":
            continue
        value = cell.get("source", "")
        code = "".join(value) if isinstance(value, list) else value
        code = code.replace("/kaggle/input", str(input_root)).replace(
            "/kaggle/working", str(output)
        )
        blocks.append(f"\n# ===== NOTEBOOK CELL {index} =====\n{code}\n")
    script = output / "exp013_local_notebook.py"
    script.write_text("".join(blocks))
    state = {
        "status": "running",
        "started_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        "notebook": str(notebook_path),
        "notebook_sha256": digest(notebook_path),
        "input_root": str(input_root),
        "script_sha256": digest(script),
        "python": sys.version,
        "pid": os.getpid(),
    }
    save(output / "run_state.json", state)
    env = os.environ.copy()
    env.update(
        {
            "EXP012_INPUT_ROOT": str(input_root),
            "OMP_NUM_THREADS": "8",
            "MKL_NUM_THREADS": "8",
            "OPENBLAS_NUM_THREADS": "8",
            "NUMEXPR_NUM_THREADS": "8",
            "HF_HUB_OFFLINE": "1",
            "PYTHONDONTWRITEBYTECODE": "1",
            "PYTHONUNBUFFERED": "1",
        }
    )
    started = time.monotonic()
    with (output / "notebook.log").open("w") as log:
        process = subprocess.run(
            [sys.executable, str(script)],
            cwd=output,
            env=env,
            stdout=log,
            stderr=subprocess.STDOUT,
            text=True,
        )
    state.update(
        status="complete" if process.returncode == 0 else "failed",
        returncode=process.returncode,
        finished_utc=time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        wall_s=round(time.monotonic() - started, 3),
    )
    receipt = output / "exp013_receipt.json"
    if receipt.exists():
        state["receipt_sha256"] = digest(receipt)
        state["receipt"] = json.loads(receipt.read_text())
    save(output / "run_state.json", state)
    if process.returncode:
        tail = (output / "notebook.log").read_text(errors="replace")[-10000:]
        raise RuntimeError(f"local notebook failed ({process.returncode}):\n{tail}")
    print(json.dumps(state, indent=2, default=str))


if __name__ == "__main__":
    main()
