#!/bin/bash
# EXP024: fast-path proof (fixture -> fast, re-encoded -> fast, altered -> full, rerun env -> full) for each FINAL arm kernel, one CPU job each.
#   run_proofs.sh submit ARM [ARM ...]    builds the final input root + proof roots and submits one CPU job per arm (ARM in B0 B1 B2 B1W05 B1W20)
#   run_proofs.sh validate ARM [ARM ...]  asserts them and writes manifests/fastpath_proof_<arm>.json
set -euo pipefail
repo=/mnt/weka/mbedrosian/code/enveda-casmi-2026/wt-exp024
d24=/mnt/weka/mbedrosian/data/enveda-casmi-2026/CASMI_Experiment_024
venv=/mnt/weka/mbedrosian/data/enveda-casmi-2026/CASMI_Experiment_015/venv/bin/python
mirror=/mnt/weka/mbedrosian/data/enveda-casmi-2026/CASMI_Experiment_020/mirror_pkg/exp020-mirror-v2
cmd=${1:?submit|validate}; shift
cd "$repo"
for A in "$@"; do
  l=$(echo $A | tr 'A-Z' 'a-z')
  nb=$d24/package/$l/final/kaggle/exp024_$l.ipynb
  case "$cmd" in
  submit)
    extra=""; [ "$A" != "B0" ] && extra="--extra exp020-mirror-v2=$mirror"
    python3 experiments/exp024/scripts/make_inputs.py --arm $l --out $d24/inputs/final_$l --competition $d24/../CASMI_Experiment_017/kaggle_served_competition --fixture-dir $d24/package/$l/final/fixture_$l $extra >/dev/null
    $venv experiments/exp024/scripts/make_proof_inputs.py --out $d24/proof_inputs/final_$l --base $d24/inputs/final_$l >/dev/null
    echo -n "$A job "; sbatch --parsable --job-name=exp024-proof-$l experiments/exp024/scripts/fastpath_proof_cpu.slurm $nb final$l $d24/inputs/final_$l $d24/proof_inputs/final_$l ;;
  validate)
    $venv experiments/exp024/scripts/validate_fastpath_proof.py --tag final$l --arm $A --fixtures $d24/package/$l/final/fixture_$l \
      --notebook $nb --out experiments/exp024/manifests/fastpath_proof_$l.json | python3 -c "import json,sys; d=json.load(sys.stdin); print('$A', 'all_ok', d['all_ok'], {k:(v['path'],v['ok']) for k,v in d['scenarios'].items()})" ;;
  esac
done
