#!/bin/bash
#SBATCH --job-name=x31-sc
#SBATCH --partition=research
#SBATCH --gres=gpu:h100:1
#SBATCH --cpus-per-task=8
#SBATCH --mem=32G
#SBATCH --time=01:00:00
#SBATCH --output=/mnt/weka/mbedrosian/data/enveda-casmi-2026/CASMI_Experiment_031/scorer/logs/slurm-%x-%j.out
# EXP031 scorer: one training piece on ONE H100 (partition research, H100 requested explicitly; never research8). Resumable: when the run is not DONE at the end of
# the piece and pieces are left, the script submits the next piece itself; it stops when a piece made no progress.
#   sbatch --job-name=x31-sc-<run> --time=HH:MM:SS gpu_train.slurm <run> <piece_seconds> <pieces_left> [next,runs]   (the list runs one after another)
set -euo pipefail
repo=/mnt/weka/mbedrosian/code/enveda-casmi-2026/wt-exp030
D=/mnt/weka/mbedrosian/data/enveda-casmi-2026/CASMI_Experiment_031/scorer
py=/home/mbedrosian/code/enveda-casmi-2026/CASMI_Experiment_001/.uv-analogue/bin/python
run=$1; piece_s=${2:-3600}; left=${3:-0}; next=${4:-}
cd "$repo"
n=${SLURM_CPUS_PER_TASK:-8}
export OMP_NUM_THREADS=$n MKL_NUM_THREADS=$n OPENBLAS_NUM_THREADS=$n NUMEXPR_NUM_THREADS=$n
nvidia-smi --query-gpu=index,name,memory.total,memory.used --format=csv,noheader
step() { $py -c "import json,sys; print(json.load(open(sys.argv[1]))['step'])" "$D/runs/$run/progress.json" 2>/dev/null || echo 0; }
before=$(step)
mkdir -p "$D/runs/$run"
echo "node $(hostname) job $SLURM_JOB_ID run $run piece_s $piece_s left $left step $before code $(git rev-parse --short HEAD) start $(date -u +%FT%TZ)" | tee -a "$D/runs/$run/pieces.log"
$py experiments/exp031/scorer/train_x.py --config experiments/exp031/scorer/configs/$run.json --cache "$D/cache/full" --out "$D/runs/$run" --time-limit-s $((piece_s - 420))
after=$(step)
echo "job $SLURM_JOB_ID end $(date -u +%FT%TZ) step $before -> $after" | tee -a "$D/runs/$run/pieces.log"
if [ -f "$D/runs/$run/DONE" ]; then
  echo "RUN_DONE $run" | tee -a "$D/runs/$run/pieces.log"
  if [ -n "$next" ]; then   # one GPU at a time: the next run of the list starts only now
    t=$(printf '%02d:%02d:%02d' $((piece_s/3600)) $((piece_s%3600/60)) $((piece_s%60)))
    sbatch --job-name="x31-sc-${next%%,*}" --time="$t" "$repo/experiments/exp031/scorer/gpu_train.slurm" "${next%%,*}" "$piece_s" 12 "$( [ "$next" = "${next#*,}" ] && echo "" || echo "${next#*,}" )" | tee -a "$D/runs/$run/pieces.log"
  fi
  exit 0
fi
if [ "$left" -gt 0 ] && [ "$after" -gt "$before" ]; then
  t=$(printf '%02d:%02d:%02d' $((piece_s/3600)) $((piece_s%3600/60)) $((piece_s%60)))
  sbatch --job-name="$SLURM_JOB_NAME" --time="$t" "$repo/experiments/exp031/scorer/gpu_train.slurm" "$run" "$piece_s" $((left-1)) "$next" | tee -a "$D/runs/$run/pieces.log"
else
  echo "NOT_RESUBMITTED left $left step $before -> $after" | tee -a "$D/runs/$run/pieces.log"
fi
