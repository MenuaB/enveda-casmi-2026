#!/bin/bash
#SBATCH --job-name=exp013-pcache
#SBATCH --partition=research
#SBATCH --gres=gpu:h100:1
#SBATCH --cpus-per-task=8
#SBATCH --mem=96G
#SBATCH --time=01:30:00
#SBATCH --output=/mnt/weka/mbedrosian/data/enveda-casmi-2026/CASMI_Experiment_013/logs/slurm-profile-cache-%j.out
set -euo pipefail
repo=/mnt/weka/mbedrosian/code/enveda-casmi-2026/CASMI_Experiment_001
private=/mnt/weka/mbedrosian/data/enveda-casmi-2026/CASMI_Experiment_013
cd "$repo"
mkdir -p "$private/logs" "$private/runs"
nvidia-smi --query-gpu=index,name,memory.total,memory.used --format=csv,noheader
/usr/bin/time -v .uv-analogue/bin/python experiments/exp013/scripts/profile_retrieval.py cache
