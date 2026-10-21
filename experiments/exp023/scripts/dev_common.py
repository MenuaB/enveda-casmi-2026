"""EXP023 shared paths and helpers for the local dev runs (no heavy imports)."""
from __future__ import annotations

import json
from pathlib import Path

REPO = Path(__file__).resolve().parents[3]
D23 = Path("/mnt/weka/mbedrosian/data/enveda-casmi-2026/CASMI_Experiment_023")
D22 = D23.parent / "CASMI_Experiment_022"
D20 = D23.parent / "CASMI_Experiment_020"
D19 = D23.parent / "CASMI_Experiment_019"
D15 = D23.parent / "CASMI_Experiment_015"
D14 = D23.parent / "CASMI_Experiment_014/inputs/full"
D12 = D23.parent / "CASMI_Experiment_012/assets"
ASSETS = D23 / "assets"
UNIVERSE = D20 / "kaggle/exp020-universe-v1"
UIDX = D20 / "universe_idx"
GPU_PY = "/home/mbedrosian/code/enveda-casmi-2026/CASMI_Experiment_001/.uv-analogue/bin/python"
CPU_PY = str(D15 / "venv/bin/python")
DEV = D23 / "dev"
STAGE_DIR = REPO / "experiments/exp023/stage"


def base_cfg(out: str, **over) -> dict:
    """Local stage config shared by all dev runs (paths only; per-run keys are set by the caller)."""
    cfg = dict(
        universe=str(UNIVERSE), keys_sorted=str(ASSETS / "keys_sorted.npy"), np_model=str(ASSETS / "np_model"), edit_prior=str(REPO / "experiments/exp023/manifests/edit_prior.json"),
        formula_model=str(REPO / "experiments/exp020/manifests/formula_score_T.json"), fp_bits=str(D12 / "casmi26-v2-pool/fp_bits.npy"), v3code=str(D12 / "casmi26-v3-models/code"),
        v3models=str(D12 / "casmi26-v3-models"), probe_core=str(D19 / "runs/bench_g1i/probe_core2.py"), runner_pkg=str(D20 / "mirror_pkg/exp020-mirror-v2"),
        site=str(D19 / "runs/bench_g1i/ice_site"), wheels=str(D14 / "casmi26-iceberg/wheels"), glacier_ckpt=str(D14 / "casmi26-glacier/ckpt/glacier.pt"), out=out, device="cuda",
        budget_s=36000, workers=8)
    cfg.update(over)
    return cfg
