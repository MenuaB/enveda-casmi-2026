# Execute EXP017 — Kaggle integration week

Read in order:

1. root `AGENTS.md`
2. this directory's `PLAN.md`
3. `experiments/exp014/PLAN.md`, `experiments/exp014/START_AGENT.md`,
   `docs/STATUS.md` (top entry) and `experiments/exp014/manifests/`
4. on branch `exp/016-model-sprint-20261007` (worktree `../wt-exp016`):
   `experiments/exp016/reports/SHORT_REPORT.md`, `CORRECTION_REPORT.md`,
   and the Mirror scorer `experiments/exp016/arm_a/mirror_ranker.py` /
   `score_mirror.py`
5. `docs/COMMUNITY_INSIGHTS.md` CI-035, or `docs/BACKLOG_KAGGLE_AFTER_OCT10.md`
   for the V18 details

## Workspace

The EXP014 agent's work sits on `exp/014-attribution-probes-20261006` in the
main checkout. No other agent is active on it now; you own it for Step 1.

1. In the main checkout, finish EXP014's bookkeeping and commit on that
   branch.
2. Then create your worktree for Step 2:
   ```
   git worktree add ../wt-exp017 -b exp/017-kaggle-integration-20261010 exp/014-attribution-probes-20261006
   git -C ../wt-exp017 merge exp/016-model-sprint-20261007
   ```
   Resolve doc conflicts by keeping both sides' content.
3. Copy `experiments/exp017/` in as an early commit.

Large files go under `/mnt/weka/mbedrosian/data/enveda-casmi-2026/CASMI_Experiment_017/`.

## Order

1. **Step 0:** diagnose and fix the fast path. Prove it locally. Don't
   create any new Kaggle version until this is done.
2. **Step 1:** validate the completed B-PUBCHEM and C-GEN kernel outputs
   and submit them. Push D-TOP1 and E-LIBGATE only if the fast path is
   proven, and confirm on the first push that it took minutes. Record
   GPU-seconds before and after every push.
3. **Step 2:** build F1 and F3, rehearse each locally on one H100, check
   the Mirror parity sample, package, push, submit.
4. Apply PLAN.md's decision rules exactly. Write EXP014's final report, and
   EXP017's `reports/SHORT_REPORT.md` and `manifests/result.json`. Update
   the top of `docs/STATUS.md`. Commit.

## Rules

- Read the live quota before every push.
- If Kaggle refuses a GPU version, record the exact error and stop. Never
  use a CPU commit, buy quota or switch accounts.
- Private Kaggle notebooks and datasets only.
- Never use the visible test molecule IDs or structures as predictions.
  The fast path may only *detect* the fixture.
- Caps:
  - ~6 local H100-hours, at most 2 GPUs at once;
  - at most 4 new Kaggle versions this week (only 2, F1 and F3, if the
    fast path can't be made to work);
  - at most 6 submissions over two days;
  - 1 implementation repair, no score-based retries.
- Report plainly, including if F1 or F3 underperforms.
