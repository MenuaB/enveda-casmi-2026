#!/bin/bash
# EXP031: push up to two variants (Kaggle allows two GPU sessions), wait for both fast commits, then gate and submit each.
#   push_pair.sh NAME [NAME]        run from the repo root; every step is logged to CASMI_Experiment_031/logs/push_<name>.log
# Steps per variant: gate.py push -> kaggle_ops.py push -> kaggle_ops.py wait -> fetch_output.py -> gate.py submit -> kaggle_ops.py submit.
# A variant whose push gate, commit or submit gate fails is skipped (the reason is in its log and in manifests/gate_*.json); nothing is retried here.
# The wait for a fast commit is 4 hours (X31_WAIT_H): on 2026-12-05 Kaggle kept a commit QUEUED for more than 90 minutes and the 1.5-hour wait gave up before it ran.
set -uo pipefail
repo=/mnt/weka/mbedrosian/code/enveda-casmi-2026/wt-exp030
d31=/mnt/weka/mbedrosian/data/enveda-casmi-2026/CASMI_Experiment_031
py=/mnt/weka/mbedrosian/code/enveda-casmi-2026/.venv/bin/python3
s=experiments/exp031/scripts
cd "$repo"
sha=$(git rev-parse --short HEAD)
pushed=()
for n in "$@"; do
  log=$d31/logs/push_$n.log
  {
    echo "== $(date -u +%FT%TZ) $n push gate (code $sha)"
    $py $s/gate.py push --name "$n" 2>&1 | grep -v "outdated" && \
    $py $s/kaggle_ops.py push "$d31/package/$n/kaggle" --label "$n-v1" 2>&1 | grep -v "outdated"
  } > "$log" 2>&1
  if grep -q '"event": "push_response"' "$log" && grep -q '"versionNumber": 1' "$log"; then pushed+=("$n"); echo "$n pushed"; else echo "$n NOT pushed (see $log)"; tail -n 6 "$log" | cut -c1-400; fi
done
for n in "${pushed[@]}"; do
  ( $py $s/kaggle_ops.py wait "menoobedrosian/exp031-$n" --label "$n-v1" --timeout-hours "${X31_WAIT_H:-4}" >> "$d31/logs/push_$n.log" 2>&1 ) &
done
wait
for n in "${pushed[@]}"; do
  log=$d31/logs/push_$n.log
  out=$d31/kaggle_out/${n}_v1
  mkdir -p "$out"
  note=$($py -I -c "import json,sys; print(json.load(open('$d31/package/$n/package_record.json'))['note'][:150])")
  {
    echo "== $(date -u +%FT%TZ) $n fetch + submit gate"
    $py $s/fetch_output.py "menoobedrosian/exp031-$n" "$out" 2>&1 | grep -v "outdated"
    $py $s/gate.py submit --name "$n" --version 1 --commit-out "$out" 2>&1 | grep -v "outdated" && \
    $py $s/kaggle_ops.py submit "menoobedrosian/exp031-$n" 1 --message "EXP031 ${n^^}: N1b + $note; code $sha" --label "${n^^}" --receipt experiments/exp031/manifests/presubmit_submit.json 2>&1 | grep -v "outdated"
  } >> "$log" 2>&1
  if grep -q '"event": "submitted"' "$log"; then echo "$n SUBMITTED $(grep -o '"ref": [0-9]*' "$log" | tail -n 1)"; else echo "$n NOT submitted (see $log)"; tail -n 8 "$log" | cut -c1-500; fi
done
