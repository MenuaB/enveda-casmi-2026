#!/bin/bash
#SBATCH --job-name=exp017-tests
#SBATCH --partition=research_cpu
#SBATCH --cpus-per-task=8
#SBATCH --mem=32G
#SBATCH --time=01:00:00
#SBATCH --output=/mnt/weka/mbedrosian/data/enveda-casmi-2026/CASMI_Experiment_017/logs/slurm-tests-%j.out
set -euo pipefail
cd /mnt/weka/mbedrosian/code/enveda-casmi-2026/wt-exp017
export OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 NUMEXPR_NUM_THREADS=1
py=/home/mbedrosian/code/enveda-casmi-2026/CASMI_Experiment_001/.uv-analogue/bin/python
PYTHONPATH=. $py experiments/exp014/tests/run_tests.py
PYTHONPATH=. $py experiments/exp017/tests/run_tests.py
