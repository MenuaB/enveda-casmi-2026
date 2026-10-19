#!/bin/bash
# EXP021: fast-path proof (fixture -> fast, re-encoded -> fast, altered -> full, rerun env -> full) for each final probe kernel, one CPU job each.
#   run_probe_proofs.sh submit      builds the final input root + proof roots and submits eight CPU jobs
#   run_probe_proofs.sh validate    asserts all eight and writes manifests/fastpath_proof_p<n>.json
set -euo pipefail
repo=/mnt/weka/mbedrosian/code/enveda-casmi-2026/wt-exp021
d21=/mnt/weka/mbedrosian/data/enveda-casmi-2026/CASMI_Experiment_021
pkg=$d21/package/probes_final
venv=/mnt/weka/mbedrosian/data/enveda-casmi-2026/CASMI_Experiment_015/venv/bin/python
cd "$repo"
case "${1:?submit|validate}" in
submit)
  $venv experiments/exp021/scripts/make_inputs.py --competition visible --assets $pkg/assets/exp021-probe-assets --out $d21/inputs/final_visible >/dev/null
  $venv experiments/exp021/scripts/make_proof_inputs.py --out $d21/proof_inputs/final --base $d21/inputs/final_visible >/dev/null
  for n in 1 2 3 4 5 6 7 8; do
    echo -n "P$n job "; sbatch --parsable --job-name=exp021-proof-p$n experiments/exp021/scripts/fastpath_proof_cpu.slurm $pkg/kaggle/p$n/exp021_p$n.ipynb finalp$n $d21/inputs/final_visible $d21/proof_inputs/final
  done ;;
validate)
  for n in 1 2 3 4 5 6 7 8; do
    $venv experiments/exp021/scripts/validate_fastpath_proof.py --tag finalp$n --arm R-P$n --fixture-file $pkg/assets/exp021-probe-assets/probe_P$n.csv \
      --notebook $pkg/kaggle/p$n/exp021_p$n.ipynb --out experiments/exp021/manifests/fastpath_proof_p$n.json | python3 -c "import json,sys; d=json.load(sys.stdin); print('P$n', 'all_ok', d['all_ok'], {k:(v['path'],v['ok']) for k,v in d['scenarios'].items()})"
  done ;;
esac
