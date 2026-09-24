#!/usr/bin/env bash
#SBATCH --job-name=casmi-exp004-retrospective
#SBATCH --account=research
#SBATCH --partition=research_cpu
#SBATCH --qos=researcher
#SBATCH --cpus-per-task=8
#SBATCH --mem=16G
#SBATCH --time=00:30:00
#SBATCH --output=/mnt/weka/mbedrosian/data/enveda-casmi-2026/CASMI_Experiment_004/logs/%x-%j.out
set -euo pipefail
ROOT=/mnt/weka/mbedrosian/code/enveda-casmi-2026/CASMI_Experiment_001
cd "$ROOT"
mkdir -p /mnt/weka/mbedrosian/data/enveda-casmi-2026/CASMI_Experiment_004/logs
export OMP_NUM_THREADS=8 OPENBLAS_NUM_THREADS=8 MKL_NUM_THREADS=8 NUMEXPR_NUM_THREADS=8
PYTHONPATH="$ROOT/experiments/exp004:$ROOT" .uv-analogue/bin/python - <<'PY'
from pathlib import Path
from casmi_exp004.compute import run_retrospective_d1
from casmi_exp004.run import load_config, ledger
config = load_config(Path("experiments/exp004/configs/exp004.yaml"))
try:
    run_retrospective_d1(config)
except Exception as exc:
    ledger(config, "S2_D1_retrospective", "failed", error=repr(exc))
    raise
PY
