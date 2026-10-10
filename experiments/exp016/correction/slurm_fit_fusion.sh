#!/bin/bash
#SBATCH --job-name=exp016-corr-ffit
#SBATCH --partition=research_cpu
#SBATCH --cpus-per-task=16
#SBATCH --mem=180G
#SBATCH --time=02:00:00
#SBATCH --output=/mnt/weka/mbedrosian/data/enveda-casmi-2026/CASMI_Experiment_016/logs/corr-ffit-%j.log
set -euo pipefail
export OMP_NUM_THREADS=16 MKL_NUM_THREADS=16
export PYTHONPATH=/mnt/weka/mbedrosian/code/enveda-casmi-2026/wt-exp016
export EXP016_ART=/mnt/weka/mbedrosian/data/enveda-casmi-2026/CASMI_Experiment_016
export CASMI_HARNESS=$EXP016_ART/harness_v1.2 FUSION_DIR_NAME=fusion_corrected
export FUSION_MODEL_NAME=fusion_ltr_corrected.txt FUSION_MANIFEST=fusion_corrected.json
export FUSION_RANKER=Fusion_LTR_corrected FUSION_TAG=exp016_correction_v12_prior_top100
export GLACIER_SCORE_FILE=glacier_scores.parquet
$EXP016_ART/venv/bin/python experiments/exp016/fusion/fit_eval.py
