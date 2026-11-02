#!/bin/bash
#SBATCH --job-name=exp027f-run
#SBATCH --partition=research
#SBATCH --gres=gpu:h100:1
#SBATCH --cpus-per-task=8
#SBATCH --mem=29G
#SBATCH --time=08:00:00
#SBATCH --output=/mnt/weka/mbedrosian/data/enveda-casmi-2026/CASMI_Experiment_027/logs/slurm-%x-%j.out
# EXP027 Part F: one full local H100 pipeline run of a Part F notebook on an input root (full path forced). Same as experiments/exp027/scripts/run_local.slurm, but the code is THIS worktree's
# (that script points at wt-exp027) and the memory cap is the Kaggle one (29 GB).
# usage: sbatch --job-name=exp027f-<name> run_local_f.slurm <run_name> <notebook.ipynb> <input_root> [extra run_local_f.py args]
set -euo pipefail
repo=/mnt/weka/mbedrosian/code/enveda-casmi-2026/CASMI_Experiment_001/.claude/worktrees/agent-a165d0b6dfa8a09d7
d25=/mnt/weka/mbedrosian/data/enveda-casmi-2026/CASMI_Experiment_025
d27=/mnt/weka/mbedrosian/data/enveda-casmi-2026/CASMI_Experiment_027
run_name=${1:?run name}
notebook=${2:?notebook path}
input_root=${3:?input root}
shift 3
cd "$repo"
mkdir -p "$d27/runs"
export OMP_NUM_THREADS=8 MKL_NUM_THREADS=8 OPENBLAS_NUM_THREADS=8 NUMEXPR_NUM_THREADS=8
# the stage dump (A0's own observer-only EXP025_DUMP code) is for the local row analysis only; it is not part of the Kaggle notebook
export EXP025_DUMP=${EXP025_DUMP:-1}
# local-only overlay with the notebook image's plotting / display packages (IPython, matplotlib, seaborn, jinja2; copied from a conda env, venv packages keep precedence for everything else)
export PYTHONPATH="$d25/pylib${PYTHONPATH:+:$PYTHONPATH}"
report_mem() {  # the job cgroup's peak memory (all processes of the tree) and its cap
  cg=/sys/fs/cgroup$(cut -d: -f3 /proc/self/cgroup)
  echo "cgroup $cg memory.peak=$(cat $cg/memory.peak 2>/dev/null) memory.max=$(cat $cg/memory.max 2>/dev/null) oom_events=$(grep -E '^(oom|oom_kill) ' $cg/memory.events 2>/dev/null | tr '\n' ' ')"
}
trap report_mem EXIT
nvidia-smi --query-gpu=index,name,memory.total,memory.used --format=csv,noheader
echo "node $(hostname) job $SLURM_JOB_ID start $(date -u +%FT%TZ)"
/usr/bin/time -v /home/mbedrosian/code/enveda-casmi-2026/CASMI_Experiment_001/.uv-analogue/bin/python \
  experiments/exp025/scripts/run_local_f.py \
  --input-root "$input_root" --notebook "$notebook" --output "$d27/runs/$run_name" --force-full "$@"
echo "end $(date -u +%FT%TZ)"
