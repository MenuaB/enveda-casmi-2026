# Experiment 003 status

Status: **protocol frozen; preflight and shared-semantics implementation active**.

- Started: 2026-09-21 (Asia/Yerevan); predictive outcomes unopened.
- Branch: `exp/003-shared-inference-20260921` from handoff commit `b19a550`.
- Resource use: 0 local GPU-hours; 0 Kaggle GPU-hours; no EXP003 Slurm jobs yet.
- Preflight: no running user jobs; all five historical submissions complete;
  24 TiB Weka free; pinned encoder and A/H2/U2 model hashes verified.
- Repository: no remote is configured, so local commits are not remotely backed up.
- Preserved unrelated files: `slurm-271403.out`, `slurm-271452.out`.
- Current stage: finalize and test shared semantics, then commit the protocol.
- Next command: `.venv/bin/python -m pytest -q tests/test_exp003_shared.py`.

