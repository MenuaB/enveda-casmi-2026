---
name: cluster-and-env-notes
description: "How to run CASMI jobs on this cluster (which python, slurm quirks, GPU contention, PubChem-channel CUDA requirement)"
metadata:
  node_type: memory
  type: reference
  originSessionId: 8bf56e7e-edc9-46ff-b629-44935b800313
  modified: 2026-10-12T09:11:58.646Z
---

- Harness / CPU analysis: `/mnt/weka/mbedrosian/data/enveda-casmi-2026/CASMI_Experiment_015/venv/bin/python` (RDKit 2026.03.3), run via
  `sbatch experiments/expNNN/scripts/cpu_job.slurm <script.py>` (research_cpu, repo on PYTHONPATH). Bash `sleep` is blocked: use Monitor with an until-loop.
- Notebook / forward-model runs (torch, lightgbm, numba): `/home/mbedrosian/code/enveda-casmi-2026/CASMI_Experiment_001/.uv-analogue/bin/python`
  (a venv path; resolving the symlink to /usr/bin/python3.12 loses its site-packages). `/tmp` scratch is node-local: scripts for slurm jobs must live in the repo.
- Local full pipeline run: `experiments/exp017/scripts/run_local_f.py --force-full` (see exp019/scripts/run_bench.slurm). ~3.3 H100-h per 1,200 molecules.
- The H100 partition is often fully allocated by other users; GPU jobs may queue for hours. Other `mbedrosi` jobs on the account (evaluate.sh, focused-*) belong to other sessions: never cancel them.
- The PubChem-only channel (`pc_runner.py`) needs CUDA for FPNet logits (refuses CPU); EXP019 added an explicit CPU escape hatch in an analysis-only copy.
- Forward-model runners (ice_runner.py / gl_runner.py) score a candidate as the mean over covered spectra of entropy similarity; one item per spectrum gives per-spectrum scores.
  Frozen GLACIER and ICEBERG cover only positive [M+H]+/[M+Na]+; the Mirror covers 8 trained adducts incl. negative mode.
- Kaggle T4 vs local H100 on the same visible-fixture forward stages: ~1,890 s vs ~1,120 s (T4 ~1.7x slower; the stages are CPU-bound).
- Partition rule (user, 2026-10-29, supersedes the 2026-10-22 convention): GPU jobs go to `research` only, H100s requested explicitly (`--gres=gpu:h100:N`). **Never submit to `research8`**, and never request or land on RTX A6000 GPUs. CPU-only jobs: `research_cpu` (earlier convention; not restated by the user on 10-29).
  **Why:** the user shares the cluster and asked for this explicitly. **How to apply:** put it in every experiment handoff prompt and check every sbatch/srun line before submitting.
- Dead-GPU nodes (seen 2026-11-18 on gpu02, and from 19:53 UTC the same day on gpu01, GPU at bus 5D:00.0): a GPU job that starts far ahead of the scheduler's estimate and fails in seconds with torch "CUDA driver initialization failed" while `nvidia-smi` lists the H100 = the node has a dead GPU that keeps swallowing jobs. Check with `sacct -a -N <node> -S <today> -X` (many users' jobs FAILED in under 15 s), then resubmit with `--exclude=<node>`. `experiments/exp031/scorer/gpu_train.slurm` does this itself (CUDA check first, exclude, resubmit, at most 3 times). Whether gpu02 is still faulty later is unknown: re-check before excluding it again.
- Harness venv repair (2026-12-01): `/mnt/weka/mbedrosian/pretraining-v2-rehearsal` (the uv CPython 3.12.3 that the EXP015 venv linked to) disappeared from the shared disk at about 06:19 UTC on 2026-12-01 (not removed by the agent; /mnt/weka was at 100 %). Every `cpu_job.slurm` job then fails in 1 s with exit 127 "…/CASMI_Experiment_015/venv/bin/python: No such file or directory" on every node (it looks like a node fault; it is not). Repaired in place: `bin/python -> /usr/bin/python3.12` and `home = /usr/bin` in `pyvenv.cfg` (old values kept beside them as `python_link.before_1201.txt` and `pyvenv.cfg.before_1201`); the site-packages were untouched and import fine. If a job fails with exit 127 again, check `readlink -f` of the interpreter first.

2026-12-02: on this cluster `SBATCH_EXCLUDE` in the environment is NOT applied by sbatch (ExcNodeList stays null); pass `--exclude=NODES` on the sbatch command line. gpu09 was overloaded that day (a 48-molecule replay took 57 min against 22 and its network stage hit the 1,800 s cap). A replay root that has been used holds `__pycache__` and the queue script refuses it: move the root and the run folder aside (`.usedN` / `.slowN`) and rsync a fresh root with `--exclude '__pycache__'`.
