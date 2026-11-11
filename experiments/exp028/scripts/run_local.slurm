#!/bin/bash
#SBATCH --job-name=exp028-run
#SBATCH --partition=research
#SBATCH --gres=gpu:h100:1
#SBATCH --cpus-per-task=8
#SBATCH --mem=192G
#SBATCH --time=08:00:00
#SBATCH --output=/mnt/weka/mbedrosian/data/enveda-casmi-2026/CASMI_Experiment_028/logs/slurm-%x-%j.out
# One full local H100 pipeline run of a notebook on an input root (full path forced).
# usage: sbatch --job-name=exp028-<name> [--mem=29G] run_local.slurm <run_name> <notebook.ipynb> <input_root> [extra run_local_f.py args]
set -euo pipefail
repo=/mnt/weka/mbedrosian/code/enveda-casmi-2026/wt-exp028
d25=/mnt/weka/mbedrosian/data/enveda-casmi-2026/CASMI_Experiment_025
d28=/mnt/weka/mbedrosian/data/enveda-casmi-2026/CASMI_Experiment_028
run_name=${1:?run name}
notebook=${2:?notebook path}
input_root=${3:?input root}
shift 3
cd "$repo"
mkdir -p "$d28/runs"
export OMP_NUM_THREADS=8 MKL_NUM_THREADS=8 OPENBLAS_NUM_THREADS=8 NUMEXPR_NUM_THREADS=8
# EXP025_DUMP=none leaves the variable unset (P-TOP1 on Kaggle has no dump; the P-CAT-FWD notebook sets it itself in its own cell)
if [ "${EXP025_DUMP:-1}" = "none" ]; then unset EXP025_DUMP; else export EXP025_DUMP=${EXP025_DUMP:-1}; fi
# local-only overlay with the notebook image's plotting / display packages (IPython, matplotlib, seaborn, jinja2; copied from a conda env, venv packages keep precedence for everything else)
export PYTHONPATH="$d25/pylib${PYTHONPATH:+:$PYTHONPATH}"
# the P-GEN stage runs under the 3.13 Kaggle-like interpreter, without the overlay above (stage_py.sh)
# kaggle_like_gpu = the kaggle_like_cn package set (Python 3.13.12) with torch 2.11.0+cu128; kaggle_like_cn has torch +cpu, on which the stage's device='cuda' asserts (381971)
export EXP028_STAGE_REAL_PY=${EXP028_STAGE_REAL_PY:-$d28/kaggle_like_gpu/bin/python}
export EXP028_STAGE_PY=${EXP028_STAGE_PY:-$repo/experiments/exp028/scripts/stage_py.sh}
report_mem() {  # the job cgroup's peak memory (all processes of the tree) and its cap
  cg=/sys/fs/cgroup$(cut -d: -f3 /proc/self/cgroup)
  echo "cgroup $cg memory.peak=$(cat $cg/memory.peak 2>/dev/null) memory.max=$(cat $cg/memory.max 2>/dev/null) oom_events=$(grep -E '^(oom|oom_kill) ' $cg/memory.events 2>/dev/null | tr '\n' ' ')"
}
trap report_mem EXIT
nvidia-smi --query-gpu=index,name,memory.total,memory.used --format=csv,noheader
echo "node $(hostname) job $SLURM_JOB_ID start $(date -u +%FT%TZ)"
# fail in seconds, not after the 40-minute A0 part: the stage interpreter must see the GPU
"$EXP028_STAGE_REAL_PY" -c "import sys, torch; assert torch.cuda.is_available(), ('stage interpreter has no CUDA', torch.__version__); print('stage interpreter', sys.version.split()[0], torch.__version__, torch.cuda.get_device_name(0))"
if [ "${EXP025_RSS:-0}" = "1" ]; then
  /home/mbedrosian/code/enveda-casmi-2026/CASMI_Experiment_001/.uv-analogue/bin/python experiments/exp024/scripts/rss_tree.py \
    --match "run_local_f.py.*--output .*/runs/$run_name" --out "$d28/runs/${run_name}_rss.csv" > "$d28/runs/${run_name}_rss.log" 2>&1 &
fi
/usr/bin/time -v /home/mbedrosian/code/enveda-casmi-2026/CASMI_Experiment_001/.uv-analogue/bin/python \
  experiments/exp025/scripts/run_local_f.py \
  --input-root "$input_root" --notebook "$notebook" --output "$d28/runs/$run_name" --force-full "$@"
echo "end $(date -u +%FT%TZ)"
