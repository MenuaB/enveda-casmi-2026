#!/usr/bin/env bash
#SBATCH --job-name=exp015-py
#SBATCH --partition=research_cpu
#SBATCH --cpus-per-task=4
#SBATCH --mem=96G
#SBATCH --time=06:00:00
#SBATCH --output=/mnt/weka/mbedrosian/data/enveda-casmi-2026/CASMI_Experiment_015/logs/py-%j.out
# usage: sbatch [opts] run_py.sh script.py [args]  (script path relative to this dir or absolute)
set -euo pipefail
export OMP_NUM_THREADS=${OMP_NUM_THREADS:-4}
A=/mnt/weka/mbedrosian/data/enveda-casmi-2026/CASMI_Experiment_015
S=$1; shift; [ -f "$S" ] && S=$(realpath $S) || S=/mnt/weka/mbedrosian/code/enveda-casmi-2026/wt-exp015/experiments/exp015/scripts/$S
cd /mnt/weka/mbedrosian/code/enveda-casmi-2026/wt-exp015
exec $A/venv/bin/python $S "$@"
