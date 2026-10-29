#!/bin/bash
# EXP025: fast-path proof (fixture -> fast, re-encoded -> fast, altered -> full, rerun env -> full) for a FINAL kernel, one CPU job each.
#   run_proofs.sh submit NOHP|A0 ...     builds the final input root + proof roots and submits one CPU job per arm
#   run_proofs.sh validate NOHP|A0 ...   asserts them and writes manifests/fastpath_proof_<arm>.json
# NOHP is the B0-based probe (EXP024 input layout); A0 uses the EXP025 layout (competitions/<slug>/).
set -euo pipefail
repo=/mnt/weka/mbedrosian/code/enveda-casmi-2026/wt-exp025
d25=/mnt/weka/mbedrosian/data/enveda-casmi-2026/CASMI_Experiment_025
d24=/mnt/weka/mbedrosian/data/enveda-casmi-2026/CASMI_Experiment_024
venv=/mnt/weka/mbedrosian/data/enveda-casmi-2026/CASMI_Experiment_015/venv/bin/python
visible=/mnt/weka/mbedrosian/data/enveda-casmi-2026/CASMI_Experiment_017/kaggle_served_competition
cmd=${1:?submit|validate}; shift
cd "$repo"
for A in "$@"; do
  case "$A" in
  NOHP) l=nohp; pkg=$d25/package/noh_probe; nb=$pkg/kaggle/exp025_nohp.ipynb; fx=$pkg/fixture_nohp ;;
  A0)   l=a0;   pkg=$d25/package/a0_final;  nb=$pkg/kaggle/exp025_a0.ipynb;   fx=$pkg/fixture_a0 ;;
  A0N|A0M|A0V1|A0V2) l=$(echo $A | tr 'A-Z' 'a-z'); pkg=$d25/package/${l}_final; nb=$pkg/kaggle/exp025_${l}.ipynb; fx=$pkg/fixture_${l} ;;
  *) echo "unknown arm $A"; exit 2 ;;
  esac
  case "$cmd" in
  submit)
    if [ "$A" = NOHP ]; then
      python3 experiments/exp024/scripts/make_inputs.py --arm b0 --out $d25/inputs/final_$l --competition $visible --extra exp025-fixture-nohp=$fx >/dev/null
      $venv experiments/exp024/scripts/make_proof_inputs.py --out $d25/proof_inputs/final_$l --base $d25/inputs/final_$l >/dev/null
      echo -n "$A job "; sbatch --parsable --job-name=exp025-proof-$l experiments/exp025/scripts/fastpath_proof_cpu.slurm $nb final$l $d25/inputs/final_$l $d25/proof_inputs/final_$l exp017
    else
      extra=""; case "$A" in A0N|A0V1|A0V2) extra="--extra exp020-universe-v1=/mnt/weka/mbedrosian/data/enveda-casmi-2026/CASMI_Experiment_020/kaggle/exp020-universe-v1" ;; A0M) extra="--extra exp020-universe-v1=/mnt/weka/mbedrosian/data/enveda-casmi-2026/CASMI_Experiment_020/kaggle/exp020-universe-v1 --extra exp020-mirror-v2=/mnt/weka/mbedrosian/data/enveda-casmi-2026/CASMI_Experiment_020/mirror_pkg/exp020-mirror-v2" ;; esac
      $venv experiments/exp025/scripts/make_inputs.py --out $d25/inputs/final_$l --competition $visible --fixture-dir $fx --fixture-name exp025-fixture-$l $extra >/dev/null
      $venv experiments/exp025/scripts/make_proof_inputs.py --out $d25/proof_inputs/final_$l --base $d25/inputs/final_$l >/dev/null
      echo -n "$A job "; sbatch --parsable --job-name=exp025-proof-$l experiments/exp025/scripts/fastpath_proof_cpu.slurm $nb final$l $d25/inputs/final_$l $d25/proof_inputs/final_$l exp025
    fi ;;
  validate)
    $venv experiments/exp025/scripts/validate_fastpath_proof.py --tag final$l --arm $A --fixture-file $fx/fixture_$A.csv \
      --notebook $nb --out experiments/exp025/manifests/fastpath_proof_$l.json | python3 -c "import json,sys; d=json.load(sys.stdin); print('$A', 'all_ok', d['all_ok'], {k:(v['path'],v['ok']) for k,v in d['scenarios'].items()})" ;;
  esac
done
