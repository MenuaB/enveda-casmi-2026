#!/usr/bin/env bash
set -euo pipefail
ROOT=/mnt/weka/mbedrosian/code/enveda-casmi-2026/CASMI_Experiment_001
cd "$ROOT"
export OMP_NUM_THREADS=8 OPENBLAS_NUM_THREADS=8 MKL_NUM_THREADS=8 NUMEXPR_NUM_THREADS=8
PYTHONPATH="$ROOT/experiments/exp004:$ROOT" .venv/bin/python -m casmi_exp004.run --stage "$1" --config experiments/exp004/configs/exp004.yaml
