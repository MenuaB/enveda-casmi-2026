#!/bin/bash
#SBATCH --job-name=exp029-run
#SBATCH --cpus-per-task=8
#SBATCH --mem=64G
#SBATCH --time=03:00:00
#SBATCH --output=/mnt/weka/mbedrosian/data/enveda-casmi-2026/CASMI_Experiment_029/logs/slurm-%x-%j.out
# EXP029 (from EXP028's run_local.slurm, without the P-GEN stage interpreter): one full local run of a packaged notebook on an input root (full path forced), with a PSS sampler.
# Submit through submit_gpu.sh (research partition, explicit --gres=gpu:h100:N, EXP029 cap 2):
#   submit_gpu.sh 1 --job-name=exp029-run-<name> run_local.slurm <run_name> <notebook.ipynb> <input_root>
set -euo pipefail
repo=/mnt/weka/mbedrosian/code/enveda-casmi-2026/wt-exp029
d25=/mnt/weka/mbedrosian/data/enveda-casmi-2026/CASMI_Experiment_025
d29=/mnt/weka/mbedrosian/data/enveda-casmi-2026/CASMI_Experiment_029
run_name=${1:?run name}; notebook=${2:?notebook path}; input_root=${3:?input root}
shift 3
cd "$repo"
mkdir -p "$d29/runs"
export OMP_NUM_THREADS=8 MKL_NUM_THREADS=8 OPENBLAS_NUM_THREADS=8 NUMEXPR_NUM_THREADS=8 EXP025_DUMP=1
export PYTHONPATH="$d25/pylib${PYTHONPATH:+:$PYTHONPATH}"
report_mem() {
  cg=/sys/fs/cgroup$(cut -d: -f3 /proc/self/cgroup)
  echo "cgroup $cg memory.peak=$(cat $cg/memory.peak 2>/dev/null) memory.max=$(cat $cg/memory.max 2>/dev/null) oom_events=$(grep -E '^(oom|oom_kill) ' $cg/memory.events 2>/dev/null | tr '\n' ' ')"
}
trap report_mem EXIT
nvidia-smi --query-gpu=index,name,memory.total,memory.used --format=csv,noheader
echo "node $(hostname) job $SLURM_JOB_ID start $(date -u +%FT%TZ)"
py=/home/mbedrosian/code/enveda-casmi-2026/CASMI_Experiment_001/.uv-analogue/bin/python
$py -c "import torch; assert torch.cuda.is_available(), 'runner python has no CUDA'; print('runner', torch.__version__, torch.cuda.get_device_name(0))"
$py experiments/exp024/scripts/rss_tree.py --match "run_local_f.py.*--output .*/runs/$run_name" --out "$d29/runs/${run_name}_rss.csv" > "$d29/runs/${run_name}_rss.log" 2>&1 &
/usr/bin/time -v $py experiments/exp025/scripts/run_local_f.py --input-root "$input_root" --notebook "$notebook" --output "$d29/runs/$run_name" --force-full "$@"
echo "end $(date -u +%FT%TZ)"
