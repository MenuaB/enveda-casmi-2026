#!/usr/bin/env bash
#SBATCH --job-name=casmi-exp004-core
#SBATCH --account=research
#SBATCH --partition=research
#SBATCH --qos=researcher
#SBATCH --gres=gpu:h100:1
#SBATCH --cpus-per-task=8
#SBATCH --mem=48G
#SBATCH --time=04:00:00
#SBATCH --output=/mnt/weka/mbedrosian/data/enveda-casmi-2026/CASMI_Experiment_004/logs/%x-%j.out
set -euo pipefail
ROOT=/mnt/weka/mbedrosian/code/enveda-casmi-2026/CASMI_Experiment_001
cd "$ROOT"; mkdir -p /mnt/weka/mbedrosian/data/enveda-casmi-2026/CASMI_Experiment_004/logs
export OMP_NUM_THREADS=8 OPENBLAS_NUM_THREADS=8 MKL_NUM_THREADS=8 NUMEXPR_NUM_THREADS=8
export EXP004_DRAW=${1:-all}
PYTHONPATH="$ROOT/experiments/exp004:$ROOT" .uv-analogue/bin/python - <<'PY'
import os
from pathlib import Path
from casmi_exp004.run import load_config, ledger
from casmi_exp004.compute import run
config = load_config(Path('experiments/exp004/configs/exp004.yaml'))
try:
    draw = None if os.environ.get('EXP004_DRAW', 'all') == 'all' else int(os.environ['EXP004_DRAW'])
    run(config, only_draw=draw)
except Exception as exc:
    ledger(config, 'S2_S4_core', 'failed', error=repr(exc))
    raise
PY
