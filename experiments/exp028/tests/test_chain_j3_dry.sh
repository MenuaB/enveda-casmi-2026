#!/bin/bash
# EXP028: dry-run tests of scripts/chain_j3.sh (DRY=1: commands are printed, none run) on a FAKE data tree under CASMI_Experiment_028/tests_chain (never the real state files).
# Checks: encoder flags per winner (E1 / E2 / EE), decoder and fusion stages build the right evaluate.py arguments, the read is refused without all four choices, the read lock is not written in a
# dry run, and READ_DEFAULTS is refused before 2026-11-14. Usage: bash experiments/exp028/tests/test_chain_j3_dry.sh   (seconds, no GPU)
set -uo pipefail
REAL=/mnt/weka/mbedrosian/data/enveda-casmi-2026/CASMI_Experiment_028
T=$REAL/tests_chain
repo=/mnt/weka/mbedrosian/code/enveda-casmi-2026/wt-exp028
CH=$repo/experiments/exp028/scripts/chain_j3.sh
fail=0
check() { if [ "$2" = 0 ]; then echo "ok   $1"; else echo "FAIL $1"; fail=1; fi; }
rm -rf $T; mkdir -p $T/mist/run1 $T/e2/run1 $T/assets $T/token_models $T/logs $T/variants
ln -s $REAL/venv $T/venv; touch $T/mist/run1/best.pt $T/e2/run1/best.pt $T/assets/dlm_inference.ckpt $T/assets/dlm_gb1_inference.ckpt $T/token_models/ngb_corpus.joblib
echo '{"threshold": 0.25}' > $T/mist/run1/threshold.json
fm() { echo "{\"selection\": {\"winner\": \"$1\", \"threshold\": {\"E1\": 0.2, \"E2\": 0.3, \"EE\": 0.35}, \"rule\": \"fake\"}}" > $T/e2/fp_metrics.json; }
run() { rm -f $T/logs/j3_dry.log; EXP28_DATA=$T DRY=1 STAGES=$1 bash $CH 2>&1; cat $T/logs/j3_dry.log 2>/dev/null; }      # stdout plus the dry log (calls that redirect to their own log)

for w in E1 E2 EE; do
  rm -f $T/variants/*; fm $w
  out=$(run enc); echo "$out" | grep -q "DRY:.*fp_metrics.py --e1 .*mist/run1/best.pt .*--e2 .*e2/run1/best.pt"; check "enc ($w) calls fp_metrics with both checkpoints" $?
  th=$(python3 -c "import json;print(json.load(open('$T/variants/encoder.json'))['threshold'])"); exp=$([ $w = E1 ] && echo 0.25 || ([ $w = E2 ] && echo 0.3 || echo 0.35))
  [ "$th" = "$exp" ]; check "enc ($w) threshold $th = $exp (E1 keeps the pick_threshold value)" $?
  out=$(run dec); echo "$out" | grep -q "DRY:.*run_eval.sh g_hold oracle .*dlm_inference.ckpt .* $th .*gA_hold --max-attempts 50 --max-spectra 2 --max-hyps 1"; check "dec ($w) G-A on g_hold with the threshold" $?
  echo "$out" | grep -q "dlm_gb1_inference.ckpt .*gB_hold"; check "dec ($w) G-B on g_hold" $?
  case $w in E1) echo "$out" | grep "gA_hold" | grep -q -- "--encoder"; r=$([ $? = 0 ] && echo 1 || echo 0);; E2) echo "$out" | grep "gA_hold" | grep -q -- "--encoder e2 --e2 .*e2/run1/best.pt"; r=$?;; EE) echo "$out" | grep "gA_hold" | grep -q -- "--encoder ee --e2 .*e2/run1/best.pt"; r=$?;; esac
  check "dec ($w) encoder flags" $r
  echo "$out" | grep "gA_hold" | grep -q "b4$([ $w = E1 ] || echo "_$(echo $w | tr 'A-Z' 'a-z')")/gA_hold"; check "dec ($w) output directory" $?
done

# the decoder choice waits for G-B (decide_g1.py reads a missing G-B as "G-A"): planned G-B (gb_steps.json) not trained -> no choice; E1 with G-B trained but J2 not done -> no choice
echo '{"steps": 22000}' > $T/dlm_plan.json; mkdir -p $T/dlm; cp $T/dlm_plan.json $T/dlm/gb_steps.json
rm -f $T/variants/*; fm E2; run enc > /dev/null; mv $T/assets/dlm_gb1_inference.ckpt $T/assets/gb.hold
out=$(run dec); echo "$out" | grep -q "decoder choice waits: G-B is not trained yet"; check "dec waits while the planned G-B is untrained" $?
echo "$out" | grep -q "gA_hold"; check "dec still runs G-A meanwhile (E2)" $?
echo "$out" | grep -q "gB_hold"; r=$?; [ $r != 0 ]; check "dec does not run G-B before it exists" $?
mv $T/assets/gb.hold $T/assets/dlm_gb1_inference.ckpt
rm -f $T/variants/*; fm E1; run enc > /dev/null
out=$(run dec); echo "$out" | grep -q "decoder choice waits: J2 has not finished scoring G-B on G-HOLD"; check "dec (E1) waits for J2's own G-B scoring" $?
echo "$out" | grep -q "gB_hold"; r=$?; [ $r != 0 ]; check "dec (E1) does not start a second G-B scoring next to J2" $?
mkdir -p $T/b4; echo '{}' > $T/b4/selection.json
out=$(run dec); echo "$out" | grep -q "gB_hold"; check "dec (E1) scores G-B once J2 is done" $?
out=$(GB_WAIT=0 run dec); echo "$out" | grep -q "decoder choice waits"; r=$?; [ $r != 0 ]; check "GB_WAIT=0 drops the wait" $?
rm -rf $T/dlm $T/b4 $T/dlm_plan.json

# fusion stage on a chosen decoder
rm -f $T/variants/*; fm E2; run enc > /dev/null; echo '{"chosen_decoder": "gB", "b4": "x"}' > $T/variants/decoder.json
out=$(run fus)
echo "$out" | grep -q "run_eval.sh g_hold_m oracle .*dlm_gb1_inference.ckpt .*b4m/pool .*--encoder e2 .*--fusion pool"; check "fus: pool run on g_hold_m with G-B and E2" $?
echo "$out" | grep -q "b4m/mean .*--fusion mean"; check "fus: mean run" $?

# DEVICE=cpu (research_cpu job, DECISIONS 33): the decoder runs and the Mirror scoring get --device cpu; the default stays cuda
out=$(DEVICE=cpu run fus); echo "$out" | grep -q "run_eval.sh g_hold_m oracle .*b4m/pool .*--fusion pool --device cpu"; check "DEVICE=cpu: fusion decoder runs with --device cpu" $?
out=$(run fus); echo "$out" | grep -q -- "--device cpu"; r=$?; [ $r != 0 ]; check "default device: no --device cpu argument" $?
echo '{"chosen_fusion": "mean"}' > $T/variants/fusion.json
out=$(DEVICE=cpu run mir); echo "$out" | grep -q "rerank_mirror.py --cands .*b4m/mean .*--device cpu"; check "DEVICE=cpu: Mirror scoring with --device cpu" $?
out=$(run mir); echo "$out" | grep -q "rerank_mirror.py --cands .*--device cuda"; check "default device: Mirror scoring with --device cuda" $?

# read: refused without all choices; the lock is not written in a dry run; defaults refused before 2026-11-14
rm -f $T/variants/READ_LOCK $T/variants/fusion.json $T/variants/mirror_w.json
out=$(run read); echo "$out" | grep -q "read refused"; check "read refused with choices missing" $?
out=$(EXP28_DATA=$T DRY=1 STAGES=read READ_DEFAULTS=1 bash $CH 2>&1); if [[ ! "$(date -u +%F)" < "2026-11-14" ]]; then echo "(today is on / after 2026-11-14: the early-refusal check is skipped)"; else echo "$out" | grep -q "read refused"; check "READ_DEFAULTS refused before 2026-11-14" $?; fi
echo '{"chosen_fusion": "mean"}' > $T/variants/fusion.json; echo '{"chosen_w": 1.0}' > $T/variants/mirror_w.json
out=$(run read)
echo "$out" | grep -q "THE ONE READ"; check "read starts with all four choices" $?
echo "$out" | grep -q "run_eval.sh g_abs stage .*gB_g_abs_stage_dep .*--encoder e2 .*--fusion mean"; check "read: g_abs stage deployed with the selected variants" $?
echo "$out" | grep -q "run_eval.sh g_msg oracle .*gB_g_msg_oracle_full"; check "read: g_msg released-style" $?
echo "$out" | grep -q "rerank_mirror.py .*--allow-hidden-sets"; check "read: Mirror re-rank at w=1 with the hidden-set flag" $?
[ ! -f $T/variants/READ_LOCK ]; check "dry run did not write READ_LOCK" $?
# READ_STEPS selects steps (parallel CPU parts, DECISIONS 33): only the named steps run, in the fixed order; the default runs all of them; scored steps are skipped
out=$(READ_STEPS=abs_stage DEVICE=cpu run read); echo "$out" | grep -q "run_eval.sh g_abs stage .*gB_g_abs_stage_dep .*--device cpu"; check "READ_STEPS=abs_stage runs g_abs stage deployed on cpu" $?
echo "$out" | grep -q "g_npx"; r=$?; [ $r != 0 ]; check "READ_STEPS=abs_stage does not run g_npx or later steps" $?
out=$(READ_STEPS=npx_stage+g1 run read); echo "$out" | grep -q "run_eval.sh g_npx stage .*gB_g_npx_stage_dep"; check "READ_STEPS=npx_stage+g1 runs g_npx stage" $?
echo "$out" | grep -q "decide_g1.py --b4 .* --chosen gB"; check "READ_STEPS with g1 runs decide_g1" $?
echo "$out" | grep -q "run_eval.sh g_abs"; r=$?; [ $r != 0 ]; check "READ_STEPS=npx_stage+g1 does not run g_abs" $?

exit $fail
