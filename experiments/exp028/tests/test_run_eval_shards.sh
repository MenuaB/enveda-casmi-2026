#!/bin/bash
# EXP028: run_eval.sh refuses to resume a directory with another shard count than it was started with (evaluate.py resumes per shard file, a different N would redo and duplicate molecules).
# Fake output directories under CASMI_Experiment_028/tests_chain; the refusals happen before any process is launched. Usage: bash experiments/exp028/tests/test_run_eval_shards.sh (seconds, no GPU)
set -uo pipefail
T=/mnt/weka/mbedrosian/data/enveda-casmi-2026/CASMI_Experiment_028/tests_chain/shards
repo=/mnt/weka/mbedrosian/code/enveda-casmi-2026/wt-exp028
RE=$repo/experiments/exp028/scripts/run_eval.sh
fail=0
check() { if [ "$2" = 0 ]; then echo "ok   $1"; else echo "FAIL $1"; fail=1; fi; }
rm -rf $T; mkdir -p $T/four $T/four_marked $T/three
for i in 0 1 2 3; do echo '{"mid": "m'$i'"}' > $T/four/cands_$i.jsonl; done
for i in 0 1 2 3; do echo '{"mid": "m'$i'"}' > $T/four_marked/cands_$i.jsonl; done; echo 4 > $T/four_marked/NSHARDS
for i in 0 1 2; do echo '{"mid": "m'$i'"}' > $T/three/cands_$i.jsonl; done
out=$(NS=6 bash $RE g_hold_m oracle x ours x x 0.3 $T/four 2>&1); rc=$?
[ $rc = 4 ]; check "4 shard files, NS=6: refused (exit 4)" $?
echo "$out" | grep -q "started with 4 shards, not 6"; check "refusal names the shard count to use" $?
out=$(NS=3 bash $RE g_hold_m oracle x ours x x 0.3 $T/four_marked 2>&1); rc=$?
[ $rc = 4 ]; check "NSHARDS marker 4, NS=3: refused" $?
out=$(NS=4 bash $RE g_hold_m oracle x ours x x 0.3 $T/three 2>&1); rc=$?
[ $rc = 4 ]; check "3 shard files, NS=4: refused" $?
[ ! -f $T/four/NSHARDS ] && [ ! -f $T/three/NSHARDS ]; check "a refusal writes no marker" $?
exit $fail
