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
#   sbatch --job-name=x31-sc-<run> --time=HH:MM:SS [--exclude=NODES] gpu_train.slurm <run> <piece_seconds> <pieces_left> [next,runs] [excluded,nodes] [cuda_retries]
#   (the list of next runs runs one after another). A node whose GPU cannot be initialised (nvidia-smi lists it, CUDA fails: gpu02 on 2026-11-18) does not
#   cost a piece: the job adds the node to the excluded list and submits the same piece again, at most <cuda_retries> times (default 3).
set -euo pipefail
repo=/mnt/weka/mbedrosian/code/enveda-casmi-2026/wt-exp030
D=/mnt/weka/mbedrosian/data/enveda-casmi-2026/CASMI_Experiment_031/scorer
py=/home/mbedrosian/code/enveda-casmi-2026/CASMI_Experiment_001/.uv-analogue/bin/python
run=$1; piece_s=${2:-3600}; left=${3:-0}; next=${4:-}; excl=${5:-}; retries=${6:-3}
ex=(); [ -n "$excl" ] && ex=(--exclude="$excl")
cd "$repo"
n=${SLURM_CPUS_PER_TASK:-8}
export OMP_NUM_THREADS=$n MKL_NUM_THREADS=$n OPENBLAS_NUM_THREADS=$n NUMEXPR_NUM_THREADS=$n
nvidia-smi --query-gpu=index,name,memory.total,memory.used --format=csv,noheader
step() { $py -c "import json,sys; print(json.load(open(sys.argv[1]))['step'])" "$D/runs/$run/progress.json" 2>/dev/null || echo 0; }
before=$(step)
mkdir -p "$D/runs/$run"
echo "node $(hostname) job $SLURM_JOB_ID run $run piece_s $piece_s left $left step $before code $(git rev-parse --short HEAD) start $(date -u +%FT%TZ)" | tee -a "$D/runs/$run/pieces.log"
t=$(printf '%02d:%02d:%02d' $((piece_s/3600)) $((piece_s%3600/60)) $((piece_s%60)))
if ! $py -c "import torch; assert torch.cuda.is_available(); torch.zeros(8, device='cuda').sum().item(); print('cuda ok', torch.cuda.get_device_name(0))"; then
  node=$(hostname -s)
  echo "CUDA_FAIL node $node job $SLURM_JOB_ID (GPU listed, CUDA cannot be initialised) $(date -u +%FT%TZ)" | tee -a "$D/runs/$run/pieces.log"
  nvidia-smi || true
  echo "CUDA_VISIBLE_DEVICES=${CUDA_VISIBLE_DEVICES:-}"
  if [ "$retries" -gt 0 ]; then
    excl2=$( [ -n "$excl" ] && echo "$excl,$node" || echo "$node" )
    sbatch --job-name="$SLURM_JOB_NAME" --time="$t" --exclude="$excl2" "$repo/experiments/exp031/scorer/gpu_train.slurm" "$run" "$piece_s" "$left" "$next" "$excl2" $((retries-1)) | tee -a "$D/runs/$run/pieces.log"
  else
    echo "NOT_RESUBMITTED cuda retries used up" | tee -a "$D/runs/$run/pieces.log"
  fi
  exit 3
fi
$py experiments/exp031/scorer/train_x.py --config experiments/exp031/scorer/configs/$run.json --cache "$D/cache/full" --out "$D/runs/$run" --time-limit-s $((piece_s - 420))
after=$(step)
echo "job $SLURM_JOB_ID end $(date -u +%FT%TZ) step $before -> $after" | tee -a "$D/runs/$run/pieces.log"
if [ -f "$D/runs/$run/DONE" ]; then
  echo "RUN_DONE $run" | tee -a "$D/runs/$run/pieces.log"
  if [ -n "$next" ]; then   # one GPU at a time: the next run of the list starts only now
    sbatch --job-name="x31-sc-${next%%,*}" --time="$t" "${ex[@]}" "$repo/experiments/exp031/scorer/gpu_train.slurm" "${next%%,*}" "$piece_s" 12 "$( [ "$next" = "${next#*,}" ] && echo "" || echo "${next#*,}" )" "$excl" | tee -a "$D/runs/$run/pieces.log"
  fi
  exit 0
fi
if [ "$left" -gt 0 ] && [ "$after" -gt "$before" ]; then
  sbatch --job-name="$SLURM_JOB_NAME" --time="$t" "${ex[@]}" "$repo/experiments/exp031/scorer/gpu_train.slurm" "$run" "$piece_s" $((left-1)) "$next" "$excl" | tee -a "$D/runs/$run/pieces.log"
else
  echo "NOT_RESUBMITTED left $left step $before -> $after" | tee -a "$D/runs/$run/pieces.log"
fi
