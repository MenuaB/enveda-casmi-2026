#!/bin/bash
#SBATCH --job-name=exp028-j1
#SBATCH --partition=research
#SBATCH --gres=gpu:h100:1
#SBATCH --cpus-per-task=24
#SBATCH --mem=110G
#SBATCH --time=30:00:00
#SBATCH --output=/mnt/weka/mbedrosian/data/enveda-casmi-2026/CASMI_Experiment_028/logs/slurm-%x-%j.out
# EXP028 J1 (one H100, one allocation, so that one queue wait covers the whole chain): A6a gate -> MIST-ours -> threshold on G-HOLD -> G-A on G-HOLD.
# Every gate is numeric and fixed in DECISIONS: A6a top-1 within 3 points of 16.09 % (else nothing proceeds, gate.json says why).
set -uo pipefail
repo=/mnt/weka/mbedrosian/code/enveda-casmi-2026/wt-exp028
D=/mnt/weka/mbedrosian/data/enveda-casmi-2026/CASMI_Experiment_028
F=/mnt/weka/mbedrosian/data/enveda-casmi-2026/external_v2/code/FRIGID
cd "$repo"
export PYTHONPATH="$repo:$repo/experiments/exp028:$repo/experiments/exp028/prep:$repo/experiments/exp028/gen:$F/src" LD_LIBRARY_PATH="$D/venv/extra_lib:${LD_LIBRARY_PATH:-}" HF_HOME="$D/hf_home" HF_HUB_CACHE="$D/hf_home/hub" TOKENIZERS_PARALLELISM=false OMP_NUM_THREADS=4
PY=$D/venv/bin/python
log() { echo "[j1 $(date -u +%FT%TZ)] $*" | tee -a $D/logs/j1_progress.log; }
nvidia-smi --query-gpu=name,memory.total --format=csv,noheader; log "start node $(hostname) job $SLURM_JOB_ID code $(git rev-parse --short HEAD)"

# ---- 1. A6a
if [ ! -f $D/a6a/results_released/aggregate_statistics.json ]; then
  $PY $F/scripts/benchmark_spec2mol.py --config $D/a6a/config_msg.yaml --token-model $D/token_models/ngb_msgtrain.joblib --sigma-lambda 3.0 > $D/a6a/benchmark.log 2>&1
  log "A6a benchmark rc=$?"
fi
verdict=$($PY $repo/experiments/exp028/gen/a6a_gate.py $D/a6a/results_released | head -1)
log "A6a gate: $verdict"
case "$verdict" in PASS*) ;; *) log "A6a did not pass: nothing proceeds (PLAN A6a)"; exit 0;; esac

# ---- 2. MIST-ours
if [ ! -f $D/mist/run1/result.json ]; then
  $PY $repo/experiments/exp028/gen/train_mist.py --out $D/mist/run1 --epochs 24 --batch 128 --lr 3e-4 --workers 14 --max-hours 20 --seed 28 > $D/logs/mist_run1.log 2>&1
  rc=$?; log "MIST-ours rc=$rc (batch 128, lr 3e-4)"
  if [ ! -f $D/mist/run1/result.json ] && grep -qi "out of memory" $D/logs/mist_run1.log; then
    # one documented repair for one failure mode (DECISIONS 21): the pairwise features of 61-peak spectra are the memory peak
    mv $D/mist/run1 $D/mist/run1_oom_b128; $PY $repo/experiments/exp028/gen/train_mist.py --out $D/mist/run1 --epochs 24 --batch 64 --lr 2e-4 --workers 14 --max-hours 20 --seed 28 > $D/logs/mist_run1.log 2>&1
    log "MIST-ours retry rc=$? (batch 64, lr 2e-4)"
  fi
fi
[ -f $D/mist/run1/result.json ] || { log "MIST-ours produced no result"; exit 1; }
$PY $repo/experiments/exp028/gen/pick_threshold.py $D/mist/run1 | tee -a $D/logs/j1_progress.log
TH=$($PY -c "import json;print(json.load(open('$D/mist/run1/threshold.json'))['threshold'])")

# ---- 3. G-A on G-HOLD (oracle formula, deployed settings: attempts 50, 1 hypothesis, <= 2 spectra)
NS=3 $repo/experiments/exp028/scripts/run_eval.sh g_hold oracle $D/mist/run1/best.pt ours $D/assets/dlm_inference.ckpt $D/token_models/ngb_corpus.joblib $TH $D/b4/gA_hold --max-attempts 50 --max-spectra 2 --max-hyps 1
log "G-A on G-HOLD done"
cp $D/b4/gA_hold/score_main.json $repo/experiments/exp028/manifests/gA_hold_score.json 2>/dev/null
log "J1 finished"
