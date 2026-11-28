#!/bin/bash
# EXP031: the local checks of a built variant (variants.py --name NAME), as two steps. CPU only (research_cpu), nothing is pushed.
#   prep_build.sh queue NAME [n2|n2m] [--no-proof]   queue the 48-molecule replay (root = the package record's replay_input_root) and the fast-path proof
#                                                    (visible root and proof inputs of the N2 chain; n2m = the Mirror builds'); prints the job ids
#   prep_build.sh check NAME                         validate the proof, run the push gate (it reads Kaggle: quota, slots, sessions), print the tier receipt
# A replay refuses an existing output directory: move a failed one aside first. A replay root must hold no __pycache__ (the notebook checks the mounted file set).
set -uo pipefail
repo=/mnt/weka/mbedrosian/code/enveda-casmi-2026/wt-exp030
d30=/mnt/weka/mbedrosian/data/enveda-casmi-2026/CASMI_Experiment_030
d31=/mnt/weka/mbedrosian/data/enveda-casmi-2026/CASMI_Experiment_031
py=/home/mbedrosian/code/enveda-casmi-2026/CASMI_Experiment_001/.uv-analogue/bin/python
kp=/mnt/weka/mbedrosian/code/enveda-casmi-2026/.venv/bin/python3
cd "$repo" || exit 2
cmd=${1:?queue|check}; n=${2:?variant name}
rec=$d31/package/$n/package_record.json
nb=$($py -I -c "import json,sys; print(json.load(open(sys.argv[1]))['notebook'])" "$rec") || exit 2
root=$($py -I -c "import json,sys; print(json.load(open(sys.argv[1]))['replay_input_root'])" "$rec") || exit 2
if [ "$cmd" = queue ]; then
  vis=${3:-n2}
  [ -d "$root" ] || { echo "replay root missing: $root"; exit 2; }
  if [ -n "$(find "$root" -name __pycache__ -print -quit)" ]; then echo "__pycache__ under $root: remove it first"; exit 2; fi
  [ -e "$d31/runs/replay48_$n" ] && { echo "replay output exists: $d31/runs/replay48_$n"; exit 2; }
  j1=$(sbatch --parsable --job-name=x31-replay-$n --output=$d31/logs/slurm-%x-%j.out experiments/exp030/scripts/cpu_job.slurm \
       experiments/exp031/scripts/replay_var.py --notebook "$nb" --input-root "$root" --out "$d31/runs/replay48_$n")
  j2=-
  if [ "${4:-}" != "--no-proof" ]; then
    j2=$(sbatch --parsable --job-name=x31-proof-$n --output=$d31/logs/slurm-%x-%j.out experiments/exp030/scripts/proof_cpu.slurm \
         "$nb" "x31_$n" "$d31/inputs/${vis}_visible" "$d31/proof_inputs/$vis")
  fi
  echo "$n replay=$j1 proof=$j2"
elif [ "$cmd" = check ]; then
  $py experiments/exp030/scripts/validate_fastpath_proof.py --tag "x31_$n" --arm N1B --fixtures $d30/package/n1b/fixture_n1b --notebook "$nb" \
      --out experiments/exp031/manifests/fastpath_proof_$n.json >/dev/null 2>&1; echo "validate $n rc $?"
  echo "=== tier receipt $n"; tr -d '\n' < "$d31/runs/replay48_$n/exp031_vt_receipt.json" 2>/dev/null | sed 's/"assets": {[^}]*}, //' | cut -c1-700; echo
  echo "=== gate $n"; $kp experiments/exp031/scripts/gate.py push --name "$n" 2>&1 | grep -v outdated | grep -E "^(ok|FAIL)|all_ok" | cut -c1-170
else
  echo "queue|check"; exit 2
fi
