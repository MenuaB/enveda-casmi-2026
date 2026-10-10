#!/bin/bash
#SBATCH --job-name=exp016-corr-b3
#SBATCH --partition=research
#SBATCH --gres=gpu:h100:1
#SBATCH --cpus-per-task=8
#SBATCH --mem=160G
#SBATCH --time=02:00:00
#SBATCH --output=/mnt/weka/mbedrosian/data/enveda-casmi-2026/CASMI_Experiment_016/logs/corr-b3-%j.log
set -euo pipefail
export OMP_NUM_THREADS=8 MKL_NUM_THREADS=8
export PYTHONPATH=/mnt/weka/mbedrosian/code/enveda-casmi-2026/wt-exp016
export EXP016_ART=/mnt/weka/mbedrosian/data/enveda-casmi-2026/CASMI_Experiment_016
export CASMI_HARNESS=$EXP016_ART/harness_v1.2
export B3_MANIFEST=b3_fold0_corrected.json B3_TAG=exp016_correction_v12
$EXP016_ART/venv/bin/python experiments/exp016/eval_c2_b3.py
