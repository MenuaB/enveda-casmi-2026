#!/bin/bash
#SBATCH --job-name=exp019-acceptC
#SBATCH --partition=research_cpu
#SBATCH --cpus-per-task=8
#SBATCH --mem=96G
#SBATCH --time=01:00:00
#SBATCH --output=/mnt/weka/mbedrosian/data/enveda-casmi-2026/CASMI_Experiment_019/logs/slurm-%x-%j.out
# EXP019: the half-C acceptance reads (ledgered, once per candidate) and the single Part-B audit table on half C.
set -euo pipefail
repo=/mnt/weka/mbedrosian/code/enveda-casmi-2026/wt-exp019
cd "$repo"
export PYTHONPATH="$repo" OMP_NUM_THREADS=8 MKL_NUM_THREADS=8
PY=/mnt/weka/mbedrosian/data/enveda-casmi-2026/CASMI_Experiment_015/venv/bin/python
for cand in "R" "R+U2"; do
  echo "######## accept $cand"
  $PY experiments/exp019/replay/run_audit.py accept "$cand"
done
echo "######## audit-C"
$PY experiments/exp019/replay/run_audit.py audit-C
