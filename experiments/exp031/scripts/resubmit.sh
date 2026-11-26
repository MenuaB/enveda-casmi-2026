#!/bin/bash
# EXP031: a repeat reading of a variant whose kernel version 1 already ran and was scored: the SAME kernel version is submitted again
# (no new commit, no GPU quota; it uses one of the day's five submissions). It tells how far one notebook's hidden score moves from run to run.
#   resubmit.sh [--not-before 2026-11-27T00:00:30Z] NAME      run from anywhere; logged to CASMI_Experiment_031/logs/resubmit_<name>.log
# Through the unchanged submit gate (push receipt < 72 h old for this notebook, kernel COMPLETE, commit-run receipt, slots) and kaggle_ops.py submit.
set -uo pipefail
repo=/mnt/weka/mbedrosian/code/enveda-casmi-2026/wt-exp030
d31=/mnt/weka/mbedrosian/data/enveda-casmi-2026/CASMI_Experiment_031
py=/mnt/weka/mbedrosian/code/enveda-casmi-2026/.venv/bin/python3
s=experiments/exp031/scripts
nb=""
if [ "${1:-}" = "--not-before" ]; then nb=$2; shift 2; fi
if [ -n "$nb" ]; then
  t=$(date -u -d "$nb" +%s) || exit 2
  while [ "$(date -u +%s)" -lt "$t" ]; do sleep 30; done
fi
cd "$repo" || exit 2
n=$1
log=$d31/logs/resubmit_$n.log
out=$d31/kaggle_out/${n}_v1
note=$($py -I -c "import json,sys; print(json.load(open('$d31/package/$n/package_record.json'))['note'][:120])")
code=$($py -I -c "import json,sys; print(json.load(open('$d31/package/$n/package_record.json'))['code_commit'])")
{
  echo "== $(date -u +%FT%TZ) $n repeat: submit gate (kernel version 1, built from code $code)"
  $py $s/gate.py submit --name "$n" --version 1 --commit-out "$out" 2>&1 | grep -v "outdated" && \
  $py $s/kaggle_ops.py submit "menoobedrosian/exp031-$n" 1 --message "EXP031 ${n^^}R: repeat reading of ${n^^} (the same kernel version 1, submitted again): N1b + $note; code $code" --label "${n^^}R" --receipt experiments/exp031/manifests/presubmit_submit.json 2>&1 | grep -v "outdated"
} > "$log" 2>&1
if grep -q '"event": "submitted"' "$log"; then echo "$n REPEAT SUBMITTED $(grep -o '"ref": [0-9]*' "$log" | tail -n 1)"; else echo "$n repeat NOT submitted (see $log)"; tail -n 8 "$log" | cut -c1-500; fi
