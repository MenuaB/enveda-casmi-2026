#!/bin/bash
# EXP022: fast-path proof (fixture -> fast, re-encoded -> fast, altered -> full, rerun env -> full) for each final probe kernel, one CPU job each.
#   run_probe_proofs.sh submit      builds the final input root + proof roots and submits five CPU jobs
#   run_probe_proofs.sh validate    asserts all five and writes manifests/fastpath_proof_p<n>.json
set -euo pipefail
repo=/mnt/weka/mbedrosian/code/enveda-casmi-2026/wt-exp022
d22=/mnt/weka/mbedrosian/data/enveda-casmi-2026/CASMI_Experiment_022
pkg=$d22/package/probes_final
venv=/mnt/weka/mbedrosian/data/enveda-casmi-2026/CASMI_Experiment_015/venv/bin/python
cd "$repo"
case "${1:?submit|validate}" in
submit)
  $venv experiments/exp022/scripts/make_inputs.py --competition visible --assets $pkg/assets/exp022-probe-assets --out $d22/inputs/final_visible >/dev/null
  $venv experiments/exp022/scripts/make_proof_inputs.py --out $d22/proof_inputs/final --base $d22/inputs/final_visible >/dev/null
  for n in 1 2 3 4 5; do
    echo -n "D$n job "; sbatch --parsable --job-name=exp022-proof-d$n experiments/exp022/scripts/fastpath_proof_cpu.slurm $pkg/kaggle/d$n/exp022_d$n.ipynb finald$n $d22/inputs/final_visible $d22/proof_inputs/final
  done ;;
validate)
  for n in 1 2 3 4 5; do
    $venv experiments/exp022/scripts/validate_fastpath_proof.py --tag finald$n --arm R-D$n --fixture-file $pkg/assets/exp022-probe-assets/probe_D$n.csv \
      --notebook $pkg/kaggle/d$n/exp022_d$n.ipynb --out experiments/exp022/manifests/fastpath_proof_d$n.json | python3 -c "import json,sys; d=json.load(sys.stdin); print('D$n', 'all_ok', d['all_ok'], {k:(v['path'],v['ok']) for k,v in d['scenarios'].items()})"
  done ;;
esac
