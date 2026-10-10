#!/bin/bash
#SBATCH --job-name=exp017-mirror-pr
#SBATCH --partition=research
#SBATCH --gres=gpu:h100:1
#SBATCH --cpus-per-task=8
#SBATCH --mem=64G
#SBATCH --time=01:00:00
#SBATCH --output=/mnt/weka/mbedrosian/data/enveda-casmi-2026/CASMI_Experiment_017/logs/mirror-parity-runtime-%j.log
# Mirror package: parity configurations (references already computed) + runtime test on the visible fixture. One H100.
set -euo pipefail
export OMP_NUM_THREADS=8 MKL_NUM_THREADS=8 OPENBLAS_NUM_THREADS=8
PY=/mnt/weka/mbedrosian/code/enveda-casmi-2026/CASMI_Experiment_001/.uv-analogue/bin/python
cd /mnt/weka/mbedrosian/code/enveda-casmi-2026/wt-exp017
nvidia-smi --query-gpu=name,memory.total --format=csv || true
$PY experiments/exp017/mirror/mirror_parity.py run --skip-refs
$PY experiments/exp017/mirror/runtime_test.py run --tag default --budget 3000
$PY experiments/exp017/mirror/runtime_test.py run --tag hplus_only --budget 3000 --extra "--adducts [M+H]+"
