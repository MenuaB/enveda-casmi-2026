# Execute EXP021 — control + attribution probes on R

Read in order:

1. root `AGENTS.md`
2. this directory's `PLAN.md`
3. `experiments/exp014/` (PLAN, probe code `exp014_probe.py`, `fastpath.py`,
   tests, `reports/SHORT_REPORT.md`) on branch
   `exp/014-attribution-probes-20261006`
4. on branch `exp/020-mirror-first-20261013` (worktree `../wt-exp020`):
   `experiments/exp020/reports/SHORT_REPORT.md`, the FP1 package and its
   `MF_W3` switch
5. on branch `exp/019-robust-bench-20261012`: the R package, the
   R visible-fixture output and the replay tool
6. `docs/FINAL_CANDIDATES.md`

## Workspace

```
cd /mnt/weka/mbedrosian/code/enveda-casmi-2026/CASMI_Experiment_001
git worktree add ../wt-exp021 -b exp/021-hidden-profile-20261015 exp/020-mirror-first-20261013
git -C ../wt-exp021 merge exp/014-attribution-probes-20261006
```

Keep both sides of any doc conflict. Copy `experiments/exp021/` into the
worktree as an early commit. Large files go under
`/mnt/weka/mbedrosian/data/enveda-casmi-2026/CASMI_Experiment_021/`.

## Order

1. **Part A:** build the control (FP1 with `MF_W3 = 0`). Byte-diff it
   against FP1, prove the fast path, push, and submit first on day 1.
2. **Part B:** port the probe cell to R with provenance capture. Run the
   pre-push tests in PLAN.md and one local full rehearsal of R plus the
   probe cell (measure peak RAM). Build the eight probe kernels; they
   differ only in the probe constant.
3. **Day 1:** control, P2, P3, P1, P5. **Day 2:** P4, P6, P7, P8. Check
   closure as soon as P1–P3 land (P4 is expected to be near zero); if it
   fails, stop and diagnose.
4. **Part C:** write `reports/HIDDEN_PROFILE.md` with the decomposition,
   implied composition ranges, BENCH v2 weights, the pre-written decision
   table applied, and the recommended next experiment.
5. Write `reports/SHORT_REPORT.md` and `manifests/result.json`. Update
   `docs/FINAL_CANDIDATES.md`, the top of `docs/STATUS.md` and
   `docs/COMMUNITY_INSIGHTS.md` (a dated entry with the hidden-profile
   numbers). Commit.

## Rules

- Probes only mask R's lists. No scientific change to R.
- Never use the visible test IDs or structures as predictions.
- Read the live quota before every push. On refusal, record the exact
  error and wait for the refresh.
- One implementation repair per failure mode; no score-based retries.
- Report every number with its rounding (±.0005 per score) and the
  one-public-molecule resolution (~.0077).
