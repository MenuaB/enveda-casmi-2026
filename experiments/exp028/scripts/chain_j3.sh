#!/bin/bash
#SBATCH --job-name=exp028-j3
#SBATCH --partition=research
#SBATCH --gres=gpu:h100:1
#SBATCH --cpus-per-task=12
#SBATCH --mem=64G
#SBATCH --time=24:00:00
#SBATCH --output=/mnt/weka/mbedrosian/data/enveda-casmi-2026/CASMI_Experiment_028/logs/slurm-%x-%j.out
# EXP028 J3 (one H100): the variant selections of DECISIONS 27 / 29 / 31 on G-HOLD / G-HOLD-M, then the ONE read of G-ABS / G-NPX / G-MSG.
#   STAGES=enc+dec+fus+mir (default)  selections only: nothing here reads G-ABS / G-NPX / G-MSG
#   STAGES=read                       the one read, only after enc, dec, fus and mir are done, or on / after 2026-11-14 with READ_DEFAULTS=1 (missing choices fall back to the stated defaults)
#   DRY=1                             print every command, run none (state files are still read and written under $EXP28_DATA)
# Every stage is resumable (evaluate.py resumes per molecule; a stage's JSON is written last). Submit through scripts/submit_gpu.sh, e.g.
#   scripts/submit_gpu.sh 1 --job-name=exp028-j3a --export=ALL,STAGES=enc+dec scripts/chain_j3.sh
# Variant rules are code: fp_metrics.py (encoder), decide_g1.py (decoder), decide_variants.py (fusion, Mirror weight). No score is read by hand.
set -uo pipefail
repo=${EXP28_REPO:-/mnt/weka/mbedrosian/code/enveda-casmi-2026/wt-exp028}
D=${EXP28_DATA:-/mnt/weka/mbedrosian/data/enveda-casmi-2026/CASMI_Experiment_028}
F=/mnt/weka/mbedrosian/data/enveda-casmi-2026/external_v2/code/FRIGID
HARNESS=/mnt/weka/mbedrosian/data/enveda-casmi-2026/CASMI_Experiment_015/venv/bin/python
STAGES=${STAGES:-enc+dec+fus+mir}
DRY=${DRY:-0}
cd "$repo"
export PYTHONPATH="$repo:$repo/experiments/exp028:$repo/experiments/exp028/prep:$repo/experiments/exp028/gen:$F/src" LD_LIBRARY_PATH="$D/venv/extra_lib:${LD_LIBRARY_PATH:-}" HF_HOME="$D/hf_home" HF_HUB_CACHE="$D/hf_home/hub" TOKENIZERS_PARALLELISM=false OMP_NUM_THREADS=4
PY=$D/venv/bin/python
G=$repo/experiments/exp028/gen
EV=$repo/experiments/exp028/scripts/run_eval.sh
# DEVICE=cpu runs the decoder / Mirror on the CPUs of a research_cpu job (no H100 needed; same code, same seeds, CPU random stream): NSH shards x OMPT threads each (DECISIONS 33)
DEVICE=${DEVICE:-cuda}; NSH=${NSH:-4}; OMPT=${OMPT:-2}
DEVF=""; [ "$DEVICE" = cpu ] && DEVF="--device cpu"
ev() { NS=$NSH OMPT=$OMPT run $EV "$@" $DEVF; }
VAR=$D/variants
mkdir -p "$VAR" "$D/logs"
log() { echo "[j3 $(date -u +%FT%TZ)] $*" | tee -a "$D/logs/j3_progress.log"; }
die() { log "STOP: $*"; exit 1; }
run() { if [ "$DRY" = 1 ]; then echo "DRY: $*" | tee -a "$D/logs/j3_dry.log"; else "$@"; fi; }       # a dry command is also kept in logs/j3_dry.log, since some calls redirect stdout to their own log
jget() { "$PY" -c "import json,sys;d=json.load(open(sys.argv[1]));print(eval(sys.argv[2]))" "$1" "$2"; }       # jget FILE 'd["a"]["b"]'
has_stage() { [[ "+$STAGES+" == *"+$1+"* ]]; }
[ "$DRY" = 1 ] || [ "$DEVICE" = cpu ] || { nvidia-smi --query-gpu=name,memory.total --format=csv,noheader; }
log "start stages=$STAGES dry=$DRY node $(hostname) job ${SLURM_JOB_ID:-none} code $(git rev-parse --short HEAD)"

E1=$D/mist/run1/best.pt; E2=$D/e2/run1/best.pt
TOKC=$D/token_models/ngb_corpus.joblib
DLM_A=$D/assets/dlm_inference.ckpt; DLM_B=$D/assets/dlm_gb1_inference.ckpt
DEP="--max-attempts 50 --max-spectra 2 --max-hyps 1"; FULL="--max-attempts 100 --max-spectra 4 --max-hyps 2"

# encoder flags for run_eval.sh from the selected encoder (E1 / E2 / EE): sets ENCF (extra evaluate.py args) and TH (threshold)
enc_flags() {
  local w; w=$(jget $VAR/encoder.json 'd["winner"]'); TH=$(jget $VAR/encoder.json 'd["threshold"]')
  case "$w" in E1) ENCF="";; E2) ENCF="--encoder e2 --e2 $E2";; EE) ENCF="--encoder ee --e2 $E2";; *) die "encoder.json: unknown winner $w";; esac
}
dlm_path() { if [ "$(jget $VAR/decoder.json 'd["chosen_decoder"]')" = gB ]; then echo $DLM_B; else echo $DLM_A; fi; }

# ------------------------------------------------------------------------------------------------------------------------------------------ enc
if has_stage enc && [ ! -f $VAR/encoder.json ]; then
  [ -f $E2 ] || die "E2 checkpoint missing: $E2"
  if [ -f $E1 ] && [ -f $D/mist/run1/threshold.json ]; then
    run $PY $G/fp_metrics.py --e1 $E1 --e1-kind ours --e2 $E2 --out $D/e2/fp_metrics.json >> $D/logs/j3_fpmetrics.log 2>&1 || die "fp_metrics failed"
    [ "$DRY" = 1 ] && [ ! -f $D/e2/fp_metrics.json ] && die "dry run: no fp_metrics.json to read"
    "$PY" - "$D" <<'EOF' || die "encoder selection could not be written"
import json, sys
D = sys.argv[1]
fm = json.load(open(f"{D}/e2/fp_metrics.json"))
sel = fm["selection"]
w = sel["winner"]
if w is None:
    sys.exit("no winner in fp_metrics.json")
# E1 keeps the threshold the G-A / G-B comparison on G-HOLD was run with (pick_threshold.py's rule at the best-cosine step); E2 / EE use their own threshold from fp_metrics.py
th = json.load(open(f"{D}/mist/run1/threshold.json"))["threshold"] if w == "E1" else sel["threshold"][w]
json.dump({"winner": w, "threshold": th, "rule": sel.get("rule"), "tanimoto": sel.get("tanimoto"), "thresholds_all": sel.get("threshold"), "source": "fp_metrics.json"}, open(f"{D}/variants/encoder.json", "w"), indent=1)
print("encoder", w, th)
EOF
  else
    die "E1 is not trained (no $E1 / threshold.json): the encoder choice waits for it (rule 27b), run enc again after J1b"
  fi
  log "encoder: $(tr '\n' ' ' < $VAR/encoder.json | head -c 300)"
fi

# ------------------------------------------------------------------------------------------------------------------------------------------ dec
if has_stage dec && [ ! -f $VAR/decoder.json ]; then
  [ -f $VAR/encoder.json ] || die "dec needs encoder.json (run enc first)"
  enc_flags; W=$(jget $VAR/encoder.json 'd["winner"]')
  if [ "$W" = E1 ]; then B4=$D/b4; else B4=$D/b4_$(echo $W | tr 'A-Z' 'a-z'); mkdir -p $B4; fi
  # G-HOLD, oracle formula, deployed settings, all 2,000 identities (DECISIONS 31 amends 27c: the queued chains evaluate the full set, no subset)
  [ -f $B4/gA_hold/score_main.json ] || ev g_hold oracle $E1 ours $DLM_A $TOKC $TH $B4/gA_hold $DEP $ENCF
  # decide_g1.py reads "no G-B result" as G-A, so the choice must not be made while G-B is still on its way: J2 trains it (dlm/gb_steps.json holds the plan, >= 8,000 steps) and, for E1, scores it on G-HOLD itself
  # (b4/selection.json marks J2 done). GB_WAIT=0 drops the wait (G-B failed, decided by hand, with a DECISIONS entry).
  gb_wait=""
  if [ "${GB_WAIT:-1}" = 1 ] && [ -f $D/dlm/gb_steps.json ] && [ "$(jget $D/dlm/gb_steps.json 'd["steps"]')" -ge 8000 ]; then
    if [ ! -f $DLM_B ]; then gb_wait="G-B is not trained yet"
    elif [ "$W" = E1 ] && [ ! -f $D/b4/selection.json ]; then gb_wait="J2 has not finished scoring G-B on G-HOLD"; fi
  fi
  if [ -z "$gb_wait" ] && [ -f $DLM_B ] && [ ! -f $B4/gB_hold/score_main.json ]; then ev g_hold oracle $E1 ours $DLM_B $TOKC $TH $B4/gB_hold $DEP $ENCF; fi
  [ -n "$gb_wait" ] && { log "decoder choice waits: $gb_wait (G-A on G-HOLD is done for encoder $W; run dec again after J2)"; exit 0; }
  [ "$DRY" = 1 ] && { log "dry run: stopping before decide_g1"; exit 0; }
  $PY $G/decide_g1.py --b4 $B4 > $VAR/decoder_raw.json || die "decide_g1 failed"
  $PY - "$VAR" "$B4" <<'EOF' || die "decoder selection could not be written"
import json, sys
var, b4 = sys.argv[1:3]
g1 = json.load(open(f"{var}/decoder_raw.json"))
json.dump({"chosen_decoder": g1["chosen_decoder"], "selection": g1["selection"], "hold_top25_identities": g1["hold_top25_identities"], "b4": b4, "source": "decide_g1.py"}, open(f"{var}/decoder.json", "w"), indent=1)
EOF
  log "decoder: $(tr '\n' ' ' < $VAR/decoder.json | head -c 300)"
fi

# ------------------------------------------------------------------------------------------------------------------------------------------ fus
if has_stage fus && [ ! -f $VAR/fusion.json ]; then
  [ -f $VAR/decoder.json ] || die "fus needs decoder.json (run dec first)"
  enc_flags; DLM=$(dlm_path); B4M=$D/b4m
  for mode in pool mean; do
    [ -f $B4M/$mode/score_main.json ] || ev g_hold_m oracle $E1 ours $DLM $TOKC $TH $B4M/$mode $DEP $ENCF --fusion $mode
  done
  [ "$DRY" = 1 ] && { log "dry run: stopping before decide_variants fusion"; exit 0; }
  $HARNESS -I $G/decide_variants.py fusion --pool $B4M/pool --mean $B4M/mean --out $VAR/fusion.json || die "fusion decision failed"
  log "fusion: $(tr '\n' ' ' < $VAR/fusion.json | head -c 300)"
fi

# ------------------------------------------------------------------------------------------------------------------------------------------ mir
if has_stage mir && [ ! -f $VAR/mirror_w.json ]; then
  [ -f $VAR/fusion.json ] || die "mir needs fusion.json (run fus first)"
  FUS=$(jget $VAR/fusion.json 'd["chosen_fusion"]'); C=$D/b4m/$FUS
  ok=1
  # the Mirror runs in the reference Python 3.12 environment only (DECISIONS 29); rerank_mirror.py fails closed without it
  run $HARNESS -I $G/rerank_mirror.py --cands $C --set g_hold_m --out $C/mirror --max-spectra 2 --device $DEVICE >> $D/logs/j3_mirror.log 2>&1 || ok=0
  [ $ok = 1 ] && { run $HARNESS -I $G/rerank_mirror.py --combine 0 0.5 1 2 --mirror-in $C/mirror --out $C/rerank >> $D/logs/j3_mirror.log 2>&1 || ok=0; }
  if [ $ok = 1 ]; then
    for w in 0 0.5 1 2; do
      [ "$DRY" = 1 ] && { echo "DRY: score.py --set g_hold_m --cands $C/rerank/w$w --name main"; continue; }
      PYTHONPATH="$repo" $HARNESS -I $G/score.py --set g_hold_m --cands $C/rerank/w$w --name main > $C/rerank/w$w/score_stdout.json 2> $C/rerank/w$w/score_stderr.log || ok=0
    done
  fi
  [ "$DRY" = 1 ] && { log "dry run: stopping before decide_variants mirror-w"; exit 0; }
  if [ $ok = 1 ] && $HARNESS -I $G/decide_variants.py mirror-w --rerank $C/rerank --flags $D/mirror/g_hold_m_mirror_flags.parquet --out $VAR/mirror_w.json; then
    log "mirror weight: $(tr '\n' ' ' < $VAR/mirror_w.json | head -c 400)"
  else
    # DECISIONS 27e: if the Mirror path does not work it is dropped and that is said (w = 0)
    echo '{"chosen_w": 0.0, "dropped": true, "reason": "the Mirror scoring or the weight scoring failed (see logs/j3_mirror.log); re-rank dropped, DECISIONS 27e", "source": "fallback"}' > $VAR/mirror_w.json
    log "mirror path failed: re-rank dropped, w = 0"
  fi
fi

# ------------------------------------------------------------------------------------------------------------------------------------------ read
if has_stage read; then
  today=$(date -u +%F)
  if [ ! -f $VAR/encoder.json ] || [ ! -f $VAR/decoder.json ] || [ ! -f $VAR/fusion.json ] || [ ! -f $VAR/mirror_w.json ]; then
    if [ "${READ_DEFAULTS:-0}" = 1 ] && [[ ! "$today" < "2026-11-14" ]]; then
      log "READ_DEFAULTS on $today: filling the missing choices with the stated defaults (DECISIONS 27a)"
      [ -f $VAR/encoder.json ] || {
        if [ -f $E1 ] && [ -f $D/mist/run1/threshold.json ]; then echo "{\"winner\": \"E1\", \"threshold\": $(jget $D/mist/run1/threshold.json 'd["threshold"]'), \"source\": \"default (E1)\"}" > $VAR/encoder.json
        else $PY $G/pick_threshold.py $D/e2/run1 > /dev/null; echo "{\"winner\": \"E2\", \"threshold\": $(jget $D/e2/run1/threshold.json 'd["threshold"]'), \"source\": \"default (E2: E1 never trained)\"}" > $VAR/encoder.json; fi; }
      [ -f $VAR/decoder.json ] || echo "{\"chosen_decoder\": \"gA\", \"b4\": \"$D/b4\", \"source\": \"default (G-A)\"}" > $VAR/decoder.json
      [ -f $VAR/fusion.json ] || echo '{"chosen_fusion": "pool", "source": "default (pool)"}' > $VAR/fusion.json
      [ -f $VAR/mirror_w.json ] || echo '{"chosen_w": 0.0, "source": "default (w = 0)"}' > $VAR/mirror_w.json
    else
      die "read refused: choices missing (encoder / decoder / fusion / mirror_w) and READ_DEFAULTS is not 1 on or after 2026-11-14 (today $today)"
    fi
  fi
  enc_flags; DLM=$(dlm_path); CH=$(jget $VAR/decoder.json 'd["chosen_decoder"]'); B4=$(jget $VAR/decoder.json 'd["b4"]'); FUS=$(jget $VAR/fusion.json 'd["chosen_fusion"]'); WSEL=$(jget $VAR/mirror_w.json 'd["chosen_w"]')
  # the one read is made once, with one configuration: the lock holds the hash of the four choice files, a second start with other choices is refused
  H=$(cat $VAR/encoder.json $VAR/decoder.json $VAR/fusion.json $VAR/mirror_w.json | sha256sum | cut -c1-16)
  if [ -f $VAR/READ_LOCK ] && [ "$(cat $VAR/READ_LOCK)" != "$H" ]; then die "READ_LOCK holds another configuration ($(cat $VAR/READ_LOCK) vs $H): the one read is not repeated with other choices"; fi
  [ "$DRY" = 1 ] || echo $H > $VAR/READ_LOCK
  log "THE ONE READ: encoder $(jget $VAR/encoder.json 'd["winner"]') threshold $TH decoder $CH fusion $FUS mirror w $WSEL (choices hash $H)"
  FU="--fusion $FUS"
  # READ_STEPS (default: all, in this order) selects steps by name, '+'-separated, so the steps can run as parallel jobs on CPU nodes (DEVICE=cpu, DECISIONS 33); a step whose score_main.json exists is skipped.
  # Steps: abs_stage npx_stage g1 abs_oracle npx_oracle msg_oracle abs_full npx_full msg_full mirror. The choices and the lock are the same for every part.
  want() { [ -z "${READ_STEPS:-}" ] || [[ "+$READ_STEPS+" == *"+$1+"* ]]; }
  rd() { local step=$1 dir=$2; shift 2; want $step || return 0; if [ -f $dir/score_main.json ]; then log "read $step: already scored"; return 0; fi; ev "$@"; log "read $step done"; }
  # decisive reads first (stage hypotheses, deployed), then the oracle-formula reads and the released-style ceilings as in PLAN B4 (DECISIONS 27a)
  rd abs_stage $B4/${CH}_g_abs_stage_dep g_abs stage $E1 ours $DLM $TOKC $TH $B4/${CH}_g_abs_stage_dep $DEP $ENCF $FU
  rd npx_stage $B4/${CH}_g_npx_stage_dep g_npx stage $E1 ours $DLM $TOKC $TH $B4/${CH}_g_npx_stage_dep $DEP $ENCF $FU
  if want g1; then run $PY $G/decide_g1.py --b4 $B4 --chosen $CH > $VAR/g1_provisional.json; log "G1 provisional: $(tr '\n' ' ' < $VAR/g1_provisional.json | head -c 500)"; fi
  rd abs_oracle $B4/${CH}_g_abs_oracle_dep g_abs oracle $E1 ours $DLM $TOKC $TH $B4/${CH}_g_abs_oracle_dep $DEP $ENCF $FU
  rd npx_oracle $B4/${CH}_g_npx_oracle_dep g_npx oracle $E1 ours $DLM $TOKC $TH $B4/${CH}_g_npx_oracle_dep $DEP $ENCF $FU
  rd msg_oracle $B4/${CH}_g_msg_oracle_dep g_msg oracle $E1 ours $DLM $TOKC $TH $B4/${CH}_g_msg_oracle_dep $DEP $ENCF $FU
  rd abs_full $B4/${CH}_g_abs_stage_full g_abs stage $E1 ours $DLM $TOKC $TH $B4/${CH}_g_abs_stage_full $FULL $ENCF $FU
  rd npx_full $B4/${CH}_g_npx_stage_full g_npx stage $E1 ours $DLM $TOKC $TH $B4/${CH}_g_npx_stage_full $FULL $ENCF $FU
  rd msg_full $B4/${CH}_g_msg_oracle_full g_msg oracle $E1 ours $DLM $TOKC $TH $B4/${CH}_g_msg_oracle_full --max-attempts 100 --max-spectra 1 --max-hyps 1 $ENCF $FU
  # the Mirror re-rank at the pre-selected weight, on the two decisive reads (reported next to, never instead of, the G1 reading of the frequency ranking)
  if want mirror && [ "$WSEL" != "0.0" ] && [ "$WSEL" != "0" ]; then
    for s in g_abs g_npx; do
      C=$B4/${CH}_${s}_stage_dep
      run $HARNESS -I $G/rerank_mirror.py --cands $C --set $s --out $C/mirror --max-spectra 2 --device $DEVICE --allow-hidden-sets >> $D/logs/j3_mirror.log 2>&1 &&
      run $HARNESS -I $G/rerank_mirror.py --combine $WSEL --mirror-in $C/mirror --out $C/rerank >> $D/logs/j3_mirror.log 2>&1 &&
      { [ "$DRY" = 1 ] || PYTHONPATH="$repo" $HARNESS -I $G/score.py --set $s --cands $C/rerank/w$(printf '%g' $WSEL) --name main > /dev/null 2>&1; }
      log "$s mirror re-rank at w=$WSEL done"
    done
  fi
  if want g1; then run $PY $G/decide_g1.py --b4 $B4 --chosen $CH | tee -a $D/logs/j3_progress.log; fi
  log "J3 read part finished (steps: ${READ_STEPS:-all})"
fi
log "J3 finished stages=$STAGES"
