#!/bin/bash
# EXP031: push an unchanged copy of a public notebook (make_verbatim.py), wait for its commit, gate and submit it. One line of result on stdout.
#   push_verbatim.sh SLUG LABEL SOURCE_REF        e.g. push_verbatim.sh exp031-v505 V505 kozykappa/casmi26-lb-0-505
# Steps: presubmit_verbatim.py push -> kaggle_ops.py push -> kaggle_ops.py wait -> presubmit_verbatim.py submit -> kaggle_ops.py submit. Nothing is retried.
set -uo pipefail
repo=/mnt/weka/mbedrosian/code/enveda-casmi-2026/wt-exp030
d31=/mnt/weka/mbedrosian/data/enveda-casmi-2026/CASMI_Experiment_031
py=/mnt/weka/mbedrosian/code/enveda-casmi-2026/.venv/bin/python3
s=experiments/exp031/scripts
slug=${1:?slug}; label=${2:?label}; ref=${3:?source ref}
cd "$repo"
sha=$(git rev-parse --short HEAD)
log=$d31/logs/push_$slug.log
stage=${4:-all}          # push = gate + push only (prints "pushed"); finish = wait + gate + submit; all = both
if [ "$stage" != "finish" ]; then
  {
    echo "== $(date -u +%FT%TZ) $slug push gate (code $sha)"
    $py $s/presubmit_verbatim.py push --slug "$slug" 2>&1 | grep -v "outdated" && \
    $py $s/kaggle_ops.py push "$d31/verbatim/$slug/kaggle" --label "$label-v1" 2>&1 | grep -v "outdated"
  } > "$log" 2>&1
  if grep -q '"event": "push_response"' "$log" && grep -q '"versionNumber": 1' "$log"; then echo "$slug pushed"; else echo "$slug NOT pushed (see $log)"; tail -n 6 "$log" | cut -c1-400; exit 1; fi
fi
if [ "$stage" != "push" ]; then
  $py $s/kaggle_ops.py wait "menoobedrosian/$slug" --label "$label-v1" --timeout-hours 1.5 >> "$log" 2>&1
  {
    echo "== $(date -u +%FT%TZ) $slug submit gate"
    $py $s/presubmit_verbatim.py submit --slug "$slug" --version 1 2>&1 | grep -v "outdated" && \
    $py $s/kaggle_ops.py submit "menoobedrosian/$slug" 1 --message "EXP031 $label: public notebook $ref unchanged on our account (a measurement of the public claim, not a candidate); code $sha" --label "$label" --receipt experiments/exp031/manifests/presubmit_submit.json 2>&1 | grep -v "outdated"
  } >> "$log" 2>&1
  if grep -q '"event": "submitted"' "$log"; then echo "$slug SUBMITTED $(grep -o '"ref": [0-9]*' "$log" | tail -n 1)"; else echo "$slug NOT submitted (see $log)"; tail -n 8 "$log" | cut -c1-500; fi
fi
