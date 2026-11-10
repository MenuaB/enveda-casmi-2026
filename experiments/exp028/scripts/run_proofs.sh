#!/bin/bash
# EXP028: fast-path proof for the P-GEN notebook (fixture -> fast, re-encoded -> fast, altered -> full, rerun env -> full), one CPU job (EXP027's pattern, same checks).
#   run_proofs.sh submit [PKG]    builds the final input root + proof roots from package/<PKG> (default p_gen_v1) and submits the CPU job
#   run_proofs.sh validate [PKG]  asserts them and writes manifests/fastpath_proof_gen.json
set -euo pipefail
repo=/mnt/weka/mbedrosian/code/enveda-casmi-2026/wt-exp028
D=/mnt/weka/mbedrosian/data/enveda-casmi-2026
d28=$D/CASMI_Experiment_028
venv=$D/CASMI_Experiment_015/venv/bin/python
visible=$D/CASMI_Experiment_017/kaggle_served_competition
cmd=${1:?submit|validate}; pkgname=${2:-p_gen_v1}
cd "$repo"
pkg=$d28/package/$pkgname; nb=$(ls $pkg/kaggle/*.ipynb); fx=$pkg/fixture_gen
case "$cmd" in
submit)
  $venv experiments/exp025/scripts/make_inputs.py --out $d28/inputs/final_gen --competition $visible --fixture-dir $fx --fixture-name exp028-fixture-gen \
    --extra exp020-universe-v1=$D/CASMI_Experiment_020/kaggle/exp020-universe-v1 --extra exp023-gen-assets=$D/CASMI_Experiment_023/kaggle/exp023-gen-assets \
    --extra exp028-gen-assets=$d28/kaggle_assets/exp028-gen-assets-v3 >/dev/null
  $venv experiments/exp025/scripts/make_proof_inputs.py --out $d28/proof_inputs/final_gen --base $d28/inputs/final_gen >/dev/null
  echo -n "GEN job "; sbatch --parsable --job-name=exp028-proof-gen experiments/exp028/scripts/fastpath_proof_cpu.slurm $nb gen_${pkgname} $d28/inputs/final_gen $d28/proof_inputs/final_gen ;;
validate)
  mkdir -p experiments/exp028/manifests
  $venv experiments/exp028/scripts/validate_fastpath_proof.py --tag gen_${pkgname} --arm GEN --fixture-file $fx/fixture_GEN.csv --notebook $nb --out experiments/exp028/manifests/fastpath_proof_gen.json \
    | python3 -c "import json,sys; d=json.load(sys.stdin); print('GEN', 'all_ok', d['all_ok'], {k:(v['path'],v['ok']) for k,v in d['scenarios'].items()})" ;;
esac
