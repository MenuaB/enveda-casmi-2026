#!/bin/bash
# EXP027 Part F: fast-path proof (fixture -> fast, re-encoded -> fast, altered -> full, rerun env -> full) for a Part F notebook, one CPU job per arm.
#   run_proofs_f.sh submit MW2 [MW20]     builds the final input root + proof roots from package/<arm>_final and submits one CPU job per arm
#   run_proofs_f.sh validate MW2 [MW20]   asserts them and writes experiments/exp027/partF/fastpath_proof_<arm>.json
# Same scenarios as experiments/exp027/scripts/run_proofs.sh, with this worktree's code and the Mirror mount in the input roots.
set -euo pipefail
repo=/mnt/weka/mbedrosian/code/enveda-casmi-2026/CASMI_Experiment_001/.claude/worktrees/agent-a165d0b6dfa8a09d7
d27=/mnt/weka/mbedrosian/data/enveda-casmi-2026/CASMI_Experiment_027
d20=/mnt/weka/mbedrosian/data/enveda-casmi-2026/CASMI_Experiment_020
venv=/mnt/weka/mbedrosian/data/enveda-casmi-2026/CASMI_Experiment_015/venv/bin/python
visible=/mnt/weka/mbedrosian/data/enveda-casmi-2026/CASMI_Experiment_017/kaggle_served_competition
cmd=${1:?submit|validate}; shift
cd "$repo"
for A in "$@"; do
  l=$(echo "$A" | tr 'A-Z' 'a-z'); pkg=$d27/package/${l}_final; nb=$(ls $pkg/kaggle/*.ipynb); fx=$pkg/fixture_${l}
  case "$cmd" in
  submit)
    $venv experiments/exp025/scripts/make_inputs.py --out $d27/inputs/final_$l --competition $visible --fixture-dir $fx --fixture-name exp027-fixture-$l \
      --extra exp020-mirror-v2=$d20/mirror_pkg/exp020-mirror-v2 >/dev/null
    $venv experiments/exp025/scripts/make_proof_inputs.py --out $d27/proof_inputs/final_$l --base $d27/inputs/final_$l >/dev/null
    echo -n "$A job "; sbatch --parsable --job-name=exp027f-proof-$l experiments/exp027/partF/fastpath_proof_f.slurm $nb final$l $d27/inputs/final_$l $d27/proof_inputs/final_$l ;;
  validate)
    $venv experiments/exp027/scripts/validate_fastpath_proof.py --tag final$l --arm $A --fixture-file $fx/fixture_$A.csv \
      --notebook $nb --out experiments/exp027/partF/fastpath_proof_$l.json | python3 -c "import json,sys; d=json.load(sys.stdin); print('$A', 'all_ok', d['all_ok'], {k:(v['path'],v['ok']) for k,v in d['scenarios'].items()})" ;;
  esac
done
