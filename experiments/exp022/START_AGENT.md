# Execute EXP022 — deep probes to split the zero-credit molecules

Read in order:

1. root `AGENTS.md`
2. this directory's `PLAN.md`
3. on branch `exp/021-hidden-profile-20261015` (worktree `../wt-exp021`):
   `experiments/exp021/reports/SHORT_REPORT.md` and `HIDDEN_PROFILE.md`,
   the probe module `exp021_probe.py` and its tests, the probe packaging
   scripts, `scripts/kaggle_ops.py`, and the `manifests/` repair notes
   (ghost-kernel 409, two-session limit)
4. on branch `exp/019-robust-bench-20261012`: the R package, BENCH v1 and
   the replay tool

## Workspace

```
cd /mnt/weka/mbedrosian/code/enveda-casmi-2026/CASMI_Experiment_001
git worktree add ../wt-exp022 -b exp/022-deep-probes-20261020 exp/021-hidden-profile-20261015
```

Copy `experiments/exp022/` from the main checkout into it as your first
commit. Large files go under
`/mnt/weka/mbedrosian/data/enveda-casmi-2026/CASMI_Experiment_022/`. Reuse
EXP019–021 environments and runners. Use Kaggle slugs equal to the title
slug.

## Order

1. **Part A:** implement the observation stage (deep CAT, GEN and PC
   orders). Prove R's final lists byte-identical with it on the visible
   fixture and a 48-molecule BENCH slice. Measure RAM and the added runtime.
   Commit.
2. **Part B:** run R + observation on BENCH v1 (one GPU run). Write the
   per-stratum and weak-band deep-position tables, and the probe-score →
   molecule-count conversion. Commit before any hidden score is read.
3. **Part C:** build the five probe kernels (they differ only in the probe
   constant). Unit-test with the official scorer on synthetic labels:
   - deep lists exclude R's final 25;
   - placeholders never match;
   - D5 equals D1 restricted to the weak band.
   Fast-path proofs, push in pairs, submit all five on one day.
4. **Part D:** apply the fixed rules and write `reports/DEEP_PROFILE.md`
   with the EXP023 recommendation and its gate. Then write
   `reports/SHORT_REPORT.md` and `manifests/result.json`, update
   `docs/FINAL_CANDIDATES.md` (unchanged base), the top of
   `docs/STATUS.md` and `docs/COMMUNITY_INSIGHTS.md` (dated entry), and
   commit.

## Rules

- The observation stage must not change R's submitted lists. Byte-identity
  is a hard gate.
- Probes only submit deep candidates or placeholders. No other scientific
  change.
- Never use the visible test IDs or structures as predictions.
- Read the live quota before every push. On refusal, record it and wait.
- Caps: ~8 local H100-hours, at most 2 GPUs at once, ~20 GB disk;
  5 versions and 5 submissions; one implementation repair per failure mode.
- Report deep scores with their resolution (rounding ±.0005, about
  .001–.004 per molecule) and the Part B count conversion.
