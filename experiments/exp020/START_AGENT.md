# Execute EXP020 — Mirror-first retrieval

Read in order:

1. root `AGENTS.md`
2. this directory's `PLAN.md`
3. on branch `exp/019-robust-bench-20261012` (worktree `../wt-exp019`):
   `experiments/exp019/reports/SHORT_REPORT.md`, `BENCH_V1.md`, `PREREG.md`,
   the replay tool, the R and R+U2 packages and the U2 code
4. `docs/FINAL_CANDIDATES.md`
5. `casmi_harness/README.md` (universe and official identity)

## Workspace

```
cd /mnt/weka/mbedrosian/code/enveda-casmi-2026/CASMI_Experiment_001
git worktree add ../wt-exp020 -b exp/020-mirror-first-20261013 exp/019-robust-bench-20261012
```

Copy `experiments/exp020/` from the main checkout into it as your first
commit. Large files go under
`/mnt/weka/mbedrosian/data/enveda-casmi-2026/CASMI_Experiment_020/`. Reuse
EXP017–019 environments, runners, the Mirror package and fast-path
packaging.

## Order

1. **Part A:** formula hypotheses and recall@k on half T. Fix the formula
   score and k.
2. **Part B:** candidate sets, `N_max` trials, Mirror/GLACIER scoring, the
   combination weights, per-stratum T results. Commit the frozen settings
   (`manifests/frozen_T.json`) before any half-C read.
3. **Part C:** generate the Mirror-first stage dump on BENCH, test I1–I4 by
   replay on T, and freeze the chosen integration.
4. **Part D:** runtime measurement, the hidden-run limit, the stage budget
   and the fail-open receipt.
5. **Acceptance on half C,** once per candidate, logged.
6. **Part E:** package with the fast path and submit as described. Use up
   to 5 submissions per day for accepted candidates and labelled
   informative variants. Record every submission's description, score and
   hidden-run duration.
7. Write `reports/SHORT_REPORT.md` and `manifests/result.json`, update
   `docs/FINAL_CANDIDATES.md` and the top of `docs/STATUS.md`, and commit.
   This may take several days; keep `experiments/exp020/STATUS.md` current
   throughout.

## Rules

- Report every number per stratum with n and paired CIs. Treat
  Mirror-seen molecules separately.
- Half T for all choices; half C only for the final acceptance read.
- BENCH labels never enter the pipeline. Never use the visible test IDs or
  structures as predictions.
- Shared cluster: at most 4 H100s at once, release them when idle,
  ~30–40 GPU-hours, ≤ 150 GB disk.
- No submission cap beyond Kaggle's 5 per day. The public score is a guard
  (reject if < R − .02) and extra evidence. It never selects the base on its
  own.
- If nothing passes, say so plainly and keep R.
