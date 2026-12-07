#!/bin/bash
# EXP031: push a day's variants ONE BY ONE as Kaggle GPU sessions free up, each with its own push_pair.sh (push gate -> push -> wait -> fetch -> submit gate ->
# submit, unchanged). push_day.sh pushes two and waits for BOTH commits before the next pair; on 2026-12-07 Kaggle held one commit of each pair for 3.5 to 8+ hours,
# so the later builds reached the queue late. Here the next build is pushed as soon as the push gate passes (fewer than two sessions queued or running).
#   push_stream.sh [--dry] [--not-before 2026-12-08T00:00:30Z] [--until 2026-12-08T19:00:00Z] [--list FILE | NAME ...]
# --list FILE: the names are read from FILE (one or more per line) when the start time is reached, so the list can be changed until then.
# --until: no push is started after this time (a late commit would be submitted on the next UTC day); each push_pair.sh waits for its commit until 23:40 UTC.
# --dry: print the gate's verdict for each name once and push nothing.
# One line per decision on stdout; each variant's own steps go to CASMI_Experiment_031/logs/push_<name>.log (push_pair.sh).
set -uo pipefail
repo=/mnt/weka/mbedrosian/code/enveda-casmi-2026/wt-exp030
d31=/mnt/weka/mbedrosian/data/enveda-casmi-2026/CASMI_Experiment_031
py=/mnt/weka/mbedrosian/code/enveda-casmi-2026/.venv/bin/python3
dry=0; nb=""; until=""; list=""
while [ $# -gt 0 ]; do
  case "$1" in
    --dry) dry=1; shift;;
    --not-before) nb=$2; shift 2;;
    --until) until=$2; shift 2;;
    --list) list=$2; shift 2;;
    *) break;;
  esac
done
if [ -n "$nb" ]; then
  t=$(date -u -d "$nb" +%s) || exit 2
  while [ "$(date -u +%s)" -lt "$t" ]; do sleep 20; done
fi
cd "$repo" || exit 2
if [ -n "$list" ]; then names=($(cat "$list")); else names=("$@"); fi
[ ${#names[@]} -ge 1 ] || { echo "no names"; exit 2; }
day=$(date -u +%F)
end=$(date -u -d "${until:-$day 19:00:00}" +%s) || exit 2
stop=$(date -u -d "$day 23:40:00" +%s)
echo "== $(date -u +%FT%TZ) stream start: ${names[*]} (pushes until $(date -u -d @$end +%FT%TZ))"
for n in "${names[@]}"; do
  [ -f "$d31/package/$n/package_record.json" ] || { echo "$n: no package: NOT pushed"; continue; }
  while :; do
    out=$($py experiments/exp031/scripts/gate.py push --name "$n" 2>&1 | grep -v outdated)
    fails=$(echo "$out" | grep -c '^FAIL')
    if echo "$out" | grep -q '"all_ok": true' && [ "$fails" = 0 ]; then
      if [ $dry = 1 ]; then echo "$n: gate passes (dry: nothing pushed)"; break; fi
      left=$(( stop - $(date -u +%s) ))
      [ $left -gt 1800 ] || { echo "$n: less than 30 minutes to 23:40 UTC: NOT pushed"; break; }
      X31_WAIT_H=$(awk "BEGIN{printf \"%.2f\", $left/3600}") setsid nohup bash experiments/exp031/scripts/push_pair.sh "$n" >> "$d31/logs/push_stream_$day.log" 2>&1 < /dev/null &
      echo "== $(date -u +%FT%TZ) $n: gate passed, push_pair started (pid $!, waits for its commit up to $(awk "BEGIN{printf \"%.1f\", $left/3600}") h)"
      sleep 120
      break
    fi
    if [ "$fails" = 1 ] && echo "$out" | grep -q '^FAIL Kaggle GPU sessions'; then
      if [ $dry = 1 ]; then echo "$n: only the session count holds it ($(echo "$out" | grep -o 'queued ([0-9]*)' | head -n 1)) (dry)"; break; fi
      if [ "$(date -u +%s)" -ge "$end" ]; then echo "== $(date -u +%FT%TZ) $n: no free session before the push limit: NOT pushed"; break; fi
      sleep 180
    else
      echo "== $(date -u +%FT%TZ) $n: push gate fails for another reason: NOT pushed"; echo "$out" | grep '^FAIL' | cut -c1-300
      break
    fi
  done
done
echo "== $(date -u +%FT%TZ) stream done (each started push_pair.sh goes on by itself)"
