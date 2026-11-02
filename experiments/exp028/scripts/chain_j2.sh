#!/bin/bash
#SBATCH --job-name=exp028-j2
#SBATCH --partition=research
#SBATCH --gres=gpu:h100:1
#SBATCH --cpus-per-task=28
#SBATCH --mem=120G
#SBATCH --time=3-00:00:00
#SBATCH --output=/mnt/weka/mbedrosian/data/enveda-casmi-2026/CASMI_Experiment_028/logs/slurm-%x-%j.out
# EXP028 J2 (one H100): G-B continuation (steps from a measured throughput, <= 36 H100-h) -> wait (<= 4 h) for J1's MIST-ours + G-A G-HOLD result -> G-B on G-HOLD ->
# decoder selection on G-HOLD (code, decide_g1.py) -> the ONE read of G-ABS / G-NPX / G-MSG with the chosen decoder -> G1 (manifests/decision.json).
set -uo pipefail
repo=/mnt/weka/mbedrosian/code/enveda-casmi-2026/wt-exp028
D=/mnt/weka/mbedrosian/data/enveda-casmi-2026/CASMI_Experiment_028
F=/mnt/weka/mbedrosian/data/enveda-casmi-2026/external_v2/code/FRIGID
cd "$repo"
export PYTHONPATH="$repo:$repo/experiments/exp028:$repo/experiments/exp028/prep:$repo/experiments/exp028/gen:$F/src" LD_LIBRARY_PATH="$D/venv/extra_lib:${LD_LIBRARY_PATH:-}" HF_HOME="$D/hf_home" HF_HUB_CACHE="$D/hf_home/hub" TOKENIZERS_PARALLELISM=false OMP_NUM_THREADS=4
PY=$D/venv/bin/python
log() { echo "[j2 $(date -u +%FT%TZ)] $*" | tee -a $D/logs/j2_progress.log; }
nvidia-smi --query-gpu=name,memory.total --format=csv,noheader; log "start node $(hostname) job $SLURM_JOB_ID code $(git rev-parse --short HEAD)"
BUDGET_S=$((36*3600))

# ---- 1. G-B: throughput probe, then the run
if [ ! -f $D/dlm/gb1/checkpoints/DONE ]; then
  if [ ! -f $D/dlm/gb_probe/speed.json ]; then
    rm -rf $D/dlm/gb_probe
    $PY $repo/experiments/exp028/gen/train_dlm.py --out $D/dlm/gb_probe --steps 14 --devices 1 --micro-batch 128 --workers 24 --save-every 100000 > $D/logs/gb_probe.log 2>&1
    log "G-B probe rc=$?"
  fi
  SPS=$($PY -c "import json;print(json.load(open('$D/dlm/gb_probe/speed.json'))['sec_per_step_median'])" 2>/dev/null || echo 0)
  STEPS=$($PY -c "s=float('$SPS');print(0 if s<=0 else min(30000,int($BUDGET_S/s/500)*500))")
  log "G-B sec/step $SPS -> steps $STEPS (30,000 if it fits in 36 H100-h)"
  echo "{\"sec_per_step\": $SPS, \"steps\": $STEPS, \"budget_h\": 36}" > $D/dlm/gb_steps.json
  if [ "$STEPS" -ge 8000 ]; then
    MB=128
    $PY $repo/experiments/exp028/gen/train_dlm.py --out $D/dlm/gb1 --steps $STEPS --devices 1 --micro-batch $MB --workers 24 > $D/logs/gb1.log 2>&1
    rc=$?; log "G-B training rc=$rc (micro-batch $MB, global 2048)"
    if [ $rc -ne 0 ] && grep -qi "out of memory" $D/logs/gb1.log; then
      # one repair for one failure mode (DECISIONS 23): same global batch, half the micro-batch
      mv $D/dlm/gb1 $D/dlm/gb1_oom_mb$MB; MB=64
      $PY $repo/experiments/exp028/gen/train_dlm.py --out $D/dlm/gb1 --steps $STEPS --devices 1 --micro-batch $MB --workers 24 > $D/logs/gb1.log 2>&1
      rc=$?; log "G-B training retry rc=$rc (micro-batch $MB)"
    fi
    if [ $rc -eq 0 ]; then touch $D/dlm/gb1/checkpoints/DONE; else log "G-B failed twice: stop"; exit 1; fi
  else
    log "G-B would get fewer than 8,000 steps in the budget: G-B skipped (G-A only)"
  fi
fi
if [ -f $D/dlm/gb1/checkpoints/DONE ] && [ ! -f $D/assets/dlm_gb1_inference.ckpt ]; then
  $PY $repo/experiments/exp028/gen/strip_dlm.py $D/dlm/gb1/checkpoints/last.ckpt $D/assets/dlm_gb1_inference.ckpt >> $D/logs/j2_progress.log 2>&1
fi

# ---- 2. wait for J1 (MIST-ours threshold and G-A on G-HOLD), at most 4 h
for i in $(seq 1 480); do
  [ -f $D/mist/run1/threshold.json ] && [ -f $D/b4/gA_hold/score_main.json ] && break
  sleep 30
done
if [ ! -f $D/b4/gA_hold/score_main.json ]; then log "J1 artifacts missing after 4 h: stop here; resume with chain_j3.sh"; exit 2; fi
TH=$($PY -c "import json;print(json.load(open('$D/mist/run1/threshold.json'))['threshold'])")
MIST=$D/mist/run1/best.pt; TOKC=$D/token_models/ngb_corpus.joblib
DEP="--max-attempts 50 --max-spectra 2 --max-hyps 1"; FULL="--max-attempts 100 --max-spectra 4 --max-hyps 2"
EV=$repo/experiments/exp028/scripts/run_eval.sh

# ---- 3. G-B on G-HOLD, selection
if [ -f $D/assets/dlm_gb1_inference.ckpt ]; then
  NS=4 $EV g_hold oracle $MIST ours $D/assets/dlm_gb1_inference.ckpt $TOKC $TH $D/b4/gB_hold $DEP; log "G-B on G-HOLD done"
fi
$PY $repo/experiments/exp028/gen/decide_g1.py --b4 $D/b4 > $D/b4/selection.json
CH=$($PY -c "import json;print(json.load(open('$D/b4/selection.json'))['chosen_decoder'])")
log "selection: $(head -c 300 $D/b4/selection.json | tr '\n' ' ')"
if [ "$CH" = "gB" ]; then DLM=$D/assets/dlm_gb1_inference.ckpt; else DLM=$D/assets/dlm_inference.ckpt; fi

# ---- 4. the one read of G-ABS / G-NPX / G-MSG (decisive reads first)
NS=4 $EV g_abs stage $MIST ours $DLM $TOKC $TH $D/b4/${CH}_g_abs_stage_dep $DEP;  log "g_abs stage deployed"
NS=4 $EV g_npx stage $MIST ours $DLM $TOKC $TH $D/b4/${CH}_g_npx_stage_dep $DEP;  log "g_npx stage deployed"
$PY $repo/experiments/exp028/gen/decide_g1.py --b4 $D/b4 --chosen $CH > $D/b4/g1_provisional.json; log "G1 provisional: $(tr '\n' ' ' < $D/b4/g1_provisional.json | head -c 500)"
NS=4 $EV g_abs oracle $MIST ours $DLM $TOKC $TH $D/b4/${CH}_g_abs_oracle_dep $DEP; log "g_abs oracle deployed"
NS=4 $EV g_npx oracle $MIST ours $DLM $TOKC $TH $D/b4/${CH}_g_npx_oracle_dep $DEP; log "g_npx oracle deployed"
NS=4 $EV g_msg oracle $MIST ours $DLM $TOKC $TH $D/b4/${CH}_g_msg_oracle_dep $DEP; log "g_msg oracle deployed"
NS=4 $EV g_abs stage $MIST ours $DLM $TOKC $TH $D/b4/${CH}_g_abs_stage_full $FULL; log "g_abs stage full (ceiling)"
NS=4 $EV g_npx stage $MIST ours $DLM $TOKC $TH $D/b4/${CH}_g_npx_stage_full $FULL; log "g_npx stage full (ceiling)"
NS=4 $EV g_msg oracle $MIST ours $DLM $TOKC $TH $D/b4/${CH}_g_msg_oracle_full --max-attempts 100 --max-spectra 1 --max-hyps 1; log "g_msg oracle released-style"
$PY $repo/experiments/exp028/gen/decide_g1.py --b4 $D/b4 --chosen $CH | tee -a $D/logs/j2_progress.log
log "J2 finished"
