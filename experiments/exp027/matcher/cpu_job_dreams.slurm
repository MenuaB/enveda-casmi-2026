#!/bin/bash
#SBATCH --job-name=exp027-cpu-dreams
#SBATCH --partition=research_cpu
#SBATCH --cpus-per-task=8
#SBATCH --mem=48G
#SBATCH --time=00:40:00
#SBATCH --output=/mnt/weka/mbedrosian/data/enveda-casmi-2026/CASMI_Experiment_027/logs/slurm-%x-%j.out
# CPU job in the EXP016 venv (torch + pytorch_lightning for the DreaMS backbone): sbatch cpu_job_dreams.slurm <script.py> [args]
set -euo pipefail
repo=/mnt/weka/mbedrosian/code/enveda-casmi-2026/wt-exp027
cd "$repo"
export PYTHONPATH="$repo:/mnt/weka/mbedrosian/data/enveda-casmi-2026/external_v2/code/DreaMS" OMP_NUM_THREADS=8
/mnt/weka/mbedrosian/data/enveda-casmi-2026/CASMI_Experiment_016/venv/bin/python "$@"
