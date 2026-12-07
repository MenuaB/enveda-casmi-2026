#!/bin/bash
# EXP031: submit an already pushed variant whose commit finished after its push script stopped waiting (Kaggle's queue held commits for 8+ hours on 2026-12-07).
#   late_submit.sh NAME [HOURS] [AFTER_PID]
# Waits for AFTER_PID to end first (the push script that may still submit the variant itself), then does nothing if the variant's log already holds a submission;
# otherwise waits up to HOURS (default 8) for the commit of version 1, then fetch -> submit gate -> submit, exactly as push_pair.sh does (same gates, same message
# form, the code hash of the push). Every step goes to CASMI_Experiment_031/logs/push_<name>.log.
set -uo pipefail
repo=/mnt/weka/mbedrosian/code/enveda-casmi-2026/wt-exp030
d31=/mnt/weka/mbedrosian/data/enveda-casmi-2026/CASMI_Experiment_031
py=/mnt/weka/mbedrosian/code/enveda-casmi-2026/.venv/bin/python3
s=experiments/exp031/scripts
cd "$repo" || exit 2
n=${1:?variant name}; h=${2:-8}; after=${3:-}
log=$d31/logs/push_$n.log
[ -f "$log" ] && grep -q '"event": "push_response"' "$log" || { echo "$n was not pushed (no push response in $log)"; exit 2; }
[ -n "$after" ] && tail --pid="$after" -f /dev/null
if grep -q '"event": "submitted"' "$log"; then echo "$n already submitted $(grep -o '"ref": [0-9]*' "$log" | tail -n 1)"; exit 0; fi
sha=$(grep -o 'push gate (code [0-9a-f]*' "$log" | tail -n 1 | awk '{print $NF}')
[ -n "$sha" ] || { echo "$n: no code hash in $log"; exit 2; }
echo "== $(date -u +%FT%TZ) $n late wait for the commit (up to $h h)" >> "$log"
$py $s/kaggle_ops.py wait "menoobedrosian/exp031-$n" --label "$n-v1" --timeout-hours "$h" >> "$log" 2>&1
out=$d31/kaggle_out/${n}_v1
mkdir -p "$out"
note=$($py -I -c "import json,sys; print(json.load(open('$d31/package/$n/package_record.json'))['note'][:150])")
{
  echo "== $(date -u +%FT%TZ) $n late fetch + submit gate"
  $py $s/fetch_output.py "menoobedrosian/exp031-$n" "$out" 2>&1 | grep -v "outdated"
  $py $s/gate.py submit --name "$n" --version 1 --commit-out "$out" 2>&1 | grep -v "outdated" && \
  $py $s/kaggle_ops.py submit "menoobedrosian/exp031-$n" 1 --message "EXP031 ${n^^}: N1b + $note; code $sha" --label "${n^^}" --receipt experiments/exp031/manifests/presubmit_submit.json 2>&1 | grep -v "outdated"
} >> "$log" 2>&1
if grep -q '"event": "submitted"' "$log"; then echo "$n SUBMITTED $(grep -o '"ref": [0-9]*' "$log" | tail -n 1)"; else echo "$n NOT submitted (see $log)"; tail -n 8 "$log" | cut -c1-500; fi
