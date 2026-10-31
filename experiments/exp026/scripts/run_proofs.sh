#!/bin/bash
# EXP026: fast-path proof (fixture -> fast, re-encoded -> fast, altered -> full, rerun env -> full) for an NC arm notebook, one CPU job per arm.
#   run_proofs.sh submit NCP0 ...     builds the final input root + proof roots and submits one CPU job per arm
#   run_proofs.sh validate NCP0 ...   asserts them and writes manifests/fastpath_proof_<arm>.json
set -euo pipefail
repo=/mnt/weka/mbedrosian/code/enveda-casmi-2026/wt-exp026
d26=/mnt/weka/mbedrosian/data/enveda-casmi-2026/CASMI_Experiment_026
d20=/mnt/weka/mbedrosian/data/enveda-casmi-2026/CASMI_Experiment_020
venv=/mnt/weka/mbedrosian/data/enveda-casmi-2026/CASMI_Experiment_015/venv/bin/python
visible=/mnt/weka/mbedrosian/data/enveda-casmi-2026/CASMI_Experiment_017/kaggle_served_competition
cmd=${1:?submit|validate}; shift
cd "$repo"
for A in "$@"; do
  l=$(echo "$A" | tr 'A-Z' 'a-z'); pkg=$d26/package/${l}_final; nb=$(ls $pkg/kaggle/*.ipynb); fx=$pkg/fixture_${l}
  case "$cmd" in
  submit)
    extra="--extra exp020-universe-v1=$d20/kaggle/exp020-universe-v1 --extra exp020-mirror-v2=$d20/mirror_pkg/exp020-mirror-v2 --extra exp026-nc-assets=$d26/assets_pkg/exp026-nc-assets"
    $venv experiments/exp025/scripts/make_inputs.py --out $d26/inputs/final_$l --competition $visible --fixture-dir $fx --fixture-name exp026-fixture-$l $extra >/dev/null
    $venv experiments/exp025/scripts/make_proof_inputs.py --out $d26/proof_inputs/final_$l --base $d26/inputs/final_$l >/dev/null
    echo -n "$A job "; sbatch --parsable --job-name=exp026-proof-$l experiments/exp026/scripts/fastpath_proof_cpu.slurm $nb final$l $d26/inputs/final_$l $d26/proof_inputs/final_$l ;;
  validate)
    $venv experiments/exp026/scripts/validate_fastpath_proof.py --tag final$l --arm $A --fixture-file $fx/fixture_$A.csv \
      --notebook $nb --out experiments/exp026/manifests/fastpath_proof_$l.json | python3 -c "import json,sys; d=json.load(sys.stdin); print('$A', 'all_ok', d['all_ok'], {k:(v['path'],v['ok']) for k,v in d['scenarios'].items()})" ;;
  esac
done
