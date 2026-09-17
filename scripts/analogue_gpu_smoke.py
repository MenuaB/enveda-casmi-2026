"""GPU/checkpoint smoke test for the pinned public analogue baseline assets.

This intentionally does not generate predictions, fit a ranker, or submit.
It validates the allocated CUDA device and safely loads the downloaded public
fingerprint checkpoint, recording JSON evidence in the Slurm run directory.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path
import time


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--root", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    root = args.root.resolve()
    checkpoint = root / "data/external/public_analogue/2026-09-17/fp_model/fp_model_s2.pt"
    if not checkpoint.is_file():
        raise SystemExit(f"Missing pinned checkpoint: {checkpoint}")
    import torch

    if not torch.cuda.is_available():
        raise SystemExit("CUDA is unavailable inside the allocated Slurm job")
    started = time.perf_counter()
    device = torch.device("cuda:0")
    properties = torch.cuda.get_device_properties(device)
    loaded = torch.load(checkpoint, map_location="cpu", weights_only=False)
    if not isinstance(loaded, dict):
        raise SystemExit("Fingerprint checkpoint is not a mapping")
    required = {"model", "nbits", "d", "layers"}
    missing = required - set(loaded)
    if missing:
        raise SystemExit(f"Fingerprint checkpoint misses required fields: {sorted(missing)}")
    # A real allocation/device transfer check, but no model inference claim.
    value = torch.ones((1024, 1024), device=device, dtype=torch.float32).sum().item()
    args.output.parent.mkdir(parents=True, exist_ok=True)
    payload = {
        "status": "completed_gpu_checkpoint_smoke",
        "checkpoint": str(checkpoint),
        "torch_version": torch.__version__,
        "cuda_version": torch.version.cuda,
        "device_name": properties.name,
        "device_total_memory_bytes": properties.total_memory,
        "checkpoint_nbits": int(loaded["nbits"]),
        "checkpoint_d": int(loaded["d"]),
        "checkpoint_layers": int(loaded["layers"]),
        "cuda_tensor_sum": value,
        "elapsed_seconds": time.perf_counter() - started,
        "scope": "allocation/checkpoint compatibility only; no ranker fit, prediction, or submission",
    }
    args.output.write_text(json.dumps(payload, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    print(json.dumps(payload, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
