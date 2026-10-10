# Execute EXP016 — local model sprint (Mirror, Judge, prior)

Read in order:

1. root `AGENTS.md`
2. `docs/CHAPTER2_STRATEGY.md`
3. `experiments/exp015/reports/SHORT_REPORT.md`, `experiments/exp015/HARNESS_READY.md`
   and `casmi_harness/README.md` (all on branch
   `exp/015-foundation-harness-20261007`, worktree `../wt-exp015`)
4. this directory's `PLAN.md`

## Workspace

Branch from the finished harness:

```
cd /mnt/weka/mbedrosian/code/enveda-casmi-2026/CASMI_Experiment_001
git worktree add ../wt-exp016 -b exp/016-model-sprint-20261007 casmi_harness-v1.0
```

Copy `experiments/exp016/` from the main checkout into it, plus
`docs/BACKLOG_KAGGLE_AFTER_OCT10.md`, and make that your first commit. Don't
edit `experiments/exp014/` or the main checkout.

- Large files: `/mnt/weka/mbedrosian/data/enveda-casmi-2026/CASMI_Experiment_016/`.
- Environment: the EXP015 venv, or a clone if you need extra packages.

## How to run it

- Run Arms A and B **in parallel** as separate Slurm job streams, each with
  at most 4 H100s. The cluster is shared, so release GPUs as soon as a run
  ends and never queue idle allocations. Arm-specific code goes in
  `experiments/exp016/arm_a/`, `arm_b/` and `arm_c/`.
- Harness changes: Arm A adds ISO v1.1; the fusion step adds the
  pool-universe option. Tag `casmi_harness-v1.1` once both are in, and change nothing else.
- Fold-disjoint training is mandatory: train only on
  `H.view("C2", 0).train_spectra_mask()`, and `view.audit()` must pass.
- Fusion runs once Arms A, B and C have results.
- Keep `experiments/exp016/STATUS.md` current. It's the one file the user
  reads. Include:
  - per arm: stage, running job IDs, best result so far;
  - GPU-hours and disk used against the caps.

## Rules

- No Kaggle versions, uploads or submissions.
- No NIST data or weights; never the DreaMS NIST20 heads.
- Caps: 150 GPU-hours in total, at most 8 H100s at once, 250 GB of disk.
  Stop and report if any is approaching. No extra arms beyond PLAN.md.
- Persistent logs, resumable jobs. Commit at each milestone.
- Record decisions in `experiments/exp016/DECISIONS.md`.
- By Oct 10 00:00 UTC, write `reports/SHORT_REPORT.md` and
  `manifests/result.json` containing:
  - the four answers PLAN.md asks for;
  - every arm and the fusion against B1/B3/B4, by panel, with intervals;
  - the three gate verdicts;
  - actual GPU-hours and disk;
  - paths and hashes of the best models.
- Report weak results plainly.
