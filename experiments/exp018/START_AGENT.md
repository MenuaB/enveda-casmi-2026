# Execute EXP018 — shadow test + close the public gap

Read in order:

1. root `AGENTS.md`
2. this directory's `PLAN.md`
3. on branch `exp/017-kaggle-integration-20261010` (worktree `../wt-exp017`):
   `experiments/exp017/reports/SHORT_REPORT.md`, `manifests/result.json`,
   and the F1/F3 build scripts and fast-path code
4. on branch `exp/015-foundation-harness-20261007`: `casmi_harness/README.md`
   (spectra store, official identity, universe flags)

## Workspace

```
cd /mnt/weka/mbedrosian/code/enveda-casmi-2026/CASMI_Experiment_001
git worktree add ../wt-exp018 -b exp/018-shadow-and-port-20261011 exp/017-kaggle-integration-20261010
```

Copy `experiments/exp018/` from the main checkout into the worktree as your
first commit. Don't edit other experiments' directories.

- Large files: `/mnt/weka/mbedrosian/data/enveda-casmi-2026/CASMI_Experiment_018/`.
- Reuse the EXP017 local runner and environments; don't rebuild them.

## Order

1. **A1:** build SHADOW v1 with its leakage tests, strata and S1/S2 halves.
   Commit before running any pipeline on it.
2. **A2:** run P-control, F1 and F3 locally on SHADOW, saving stage dumps,
   up to 4 H100s in parallel. Report the calibration verdict and the
   per-stratum F3 − F1 (what Mirror adds).
3. **A3:** build the fusion replay tool and prove it exactly reproduces the
   three SHADOW outputs.
4. **B1:** pull and hash the three public sources, write the diff list, and
   build G1 and G2 on F3.
5. **B2/B3:** screen on S1, confirm on S2, then package (fast path) and
   submit at most two arms. Apply the fixed rule.
6. Write `reports/SHORT_REPORT.md` and `manifests/result.json`, update the
   top of `docs/STATUS.md`, and commit.

## Rules

- SHADOW labels never enter the pipeline. Tuning uses S1 only; S2 is looked
  at once per candidate.
- Never use the visible test molecule IDs or structures as predictions.
- Read the live quota before every push. If a GPU version is refused, record
  the exact error and stop. No CPU commits, purchases or other accounts.
- Caps:
  - ~30 local H100-hours, at most 4 GPUs at once, ~60 GB disk;
  - at most 3 new Kaggle versions and 2 submissions;
  - 1 implementation repair.
- Report plainly. If SHADOW fails calibration, say so and don't use it to
  justify a submission.
