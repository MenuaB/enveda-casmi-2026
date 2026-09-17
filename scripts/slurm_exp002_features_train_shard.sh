#!/usr/bin/env bash
# The submitter sets EXP002_FEATURE_SHARD_INDEX and ..._COUNT explicitly.
#SBATCH --job-name=exp002-feat-train-shard
#SBATCH --partition=research_cpu
#SBATCH --cpus-per-task=8
#SBATCH --mem=48G
#SBATCH --time=04:00:00
#SBATCH --output=/mnt/weka/mbedrosian/data/enveda-casmi-2026/CASMI_Experiment_002/logs/features-train-shard-%j.out
#SBATCH --error=/mnt/weka/mbedrosian/data/enveda-casmi-2026/CASMI_Experiment_002/logs/features-train-shard-%j.err
set -euo pipefail
cd /mnt/weka/mbedrosian/code/enveda-casmi-2026/CASMI_Experiment_001
: "${EXP002_FEATURE_SHARD_INDEX:?missing EXP002_FEATURE_SHARD_INDEX}"
: "${EXP002_FEATURE_SHARD_COUNT:?missing EXP002_FEATURE_SHARD_COUNT}"
export OMP_NUM_THREADS=8
export MKL_NUM_THREADS=8
# Numba otherwise discovers every hardware thread on shared CPU nodes, which
# can greatly oversubscribe this eight-core Slurm allocation.
export NUMBA_NUM_THREADS=8
mkdir -p /mnt/weka/mbedrosian/data/enveda-casmi-2026/CASMI_Experiment_002/logs
exec .uv-analogue/bin/python -m casmi_exp002.run --stage features_train_shard --config configs/exp002.yaml
