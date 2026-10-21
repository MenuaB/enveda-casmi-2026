#!/bin/bash
# EXP023: fast-path proof (fixture -> fast, re-encoded -> fast, altered -> full, rerun env -> full) for each final probe kernel, one CPU job each.
#   run_proofs.sh submit [PKG] [V ...]    builds the final input root + proof roots and submits one CPU job per variant (default V1..V5, PKG = package/probes_final)
#   run_proofs.sh validate [PKG] [V ...]  asserts them and writes manifests/fastpath_proof_<v>.json
set -euo pipefail
repo=/mnt/weka/mbedrosian/code/enveda-casmi-2026/wt-exp023
d23=/mnt/weka/mbedrosian/data/enveda-casmi-2026/CASMI_Experiment_023
venv=/mnt/weka/mbedrosian/data/enveda-casmi-2026/CASMI_Experiment_015/venv/bin/python
cmd=${1:?submit|validate}; shift || true
pkg=${1:-$d23/package/probes_final}; [ $# -gt 0 ] && shift || true
variants=${@:-V1 V2 V3 V4 V5}
cd "$repo"
case "$cmd" in
submit)
  $venv experiments/exp023/scripts/make_inputs.py --competition visible --assets $pkg/assets/exp023-probe-assets --out $d23/inputs/final_visible >/dev/null
  $venv experiments/exp023/scripts/make_proof_inputs.py --out $d23/proof_inputs/final --base $d23/inputs/final_visible >/dev/null
  for v in $variants; do
    l=$(echo $v | tr 'A-Z' 'a-z')
    echo -n "$v job "; sbatch --parsable --job-name=exp023-proof-$l experiments/exp023/scripts/fastpath_proof_cpu.slurm $pkg/kaggle/$l/exp023_$l.ipynb final$l $d23/inputs/final_visible $d23/proof_inputs/final
  done ;;
validate)
  for v in $variants; do
    l=$(echo $v | tr 'A-Z' 'a-z')
    $venv experiments/exp023/scripts/validate_fastpath_proof.py --tag final$l --arm R-$v --fixture-file $pkg/assets/exp023-probe-assets/probe_$v.csv \
      --notebook $pkg/kaggle/$l/exp023_$l.ipynb --out experiments/exp023/manifests/fastpath_proof_$l.json | python3 -c "import json,sys; d=json.load(sys.stdin); print('$v', 'all_ok', d['all_ok'], {k:(v['path'],v['ok']) for k,v in d['scenarios'].items()})"
  done ;;
esac
