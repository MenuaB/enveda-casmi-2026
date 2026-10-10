#!/bin/bash
#SBATCH --job-name=exp016-corr-prior
#SBATCH --partition=research_cpu
#SBATCH --cpus-per-task=16
#SBATCH --mem=180G
#SBATCH --time=04:00:00
#SBATCH --output=/mnt/weka/mbedrosian/data/enveda-casmi-2026/CASMI_Experiment_016/logs/corr-prior-%j.log
set -euo pipefail
export OMP_NUM_THREADS=16 MKL_NUM_THREADS=16
export PYTHONPATH=/mnt/weka/mbedrosian/code/enveda-casmi-2026/wt-exp016
export EXP016_ART=/mnt/weka/mbedrosian/data/enveda-casmi-2026/CASMI_Experiment_016
export CASMI_HARNESS=$EXP016_ART/harness_v1.2
export PRIOR_MODEL_NAME=prior_v1_corrected PRIOR_MANIFEST=arm_c_corrected.json PRIOR_TAG=exp016_correction_v12
$EXP016_ART/venv/bin/python experiments/exp016/arm_c/train_eval.py
