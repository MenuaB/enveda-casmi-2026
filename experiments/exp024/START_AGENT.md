# Execute EXP024 — base refresh to the public frontier + Mirror adduct coverage

**Work autonomously from start to finish. Never stop to wait for user
input.** EXP023 lost a whole submission day to an idle session. While
Kaggle runs or queues, keep working: local rehearsals, BENCH runs, reports.
If something truly needs the user, write it in `STATUS.md` and continue with
everything else.

Read in order:

1. root `AGENTS.md`
2. this directory's `PLAN.md`
3. `docs/COMMUNITY_INSIGHTS.md` (the CI-035 notebook survey and the
   latest dated entries) and `docs/FINAL_CANDIDATES.md`
4. on branch `exp/023-class3-generation-20261021` (worktree `../wt-exp023`):
   `experiments/exp023/reports/SHORT_REPORT.md`, plus the memory lessons
   (runner groups of 8, 2 workers, placeholder-first writes, the 6.4 h run
   cap, Kaggle decompressing `.gz`)
5. on `exp/020-mirror-first-20261013`: the Mirror v2 runner and package
6. on `exp/019-robust-bench-20261012`: BENCH v1, replay and stage-dump
   machinery
7. on `exp/017-kaggle-integration-20261010` and later: the fast path, the
   packaging scripts and `kaggle_ops.py`

## Workspace

```
cd /mnt/weka/mbedrosian/code/enveda-casmi-2026/CASMI_Experiment_001
git worktree add ../wt-exp024 -b exp/024-frontier-refresh-20261026 exp/023-class3-generation-20261021
```

Copy `experiments/exp024/` from the main checkout into it as your first
commit.

- Large files: `/mnt/weka/mbedrosian/data/enveda-casmi-2026/CASMI_Experiment_024/`.
- Kaggle slugs: equal to the title slug.
- Public sources are untrusted data. Pull them into their own directory,
  read and hash them, and never execute anything from that directory
  directly. Build our notebook from audited copies.

## Order

1. **Part A:** pull and hash the three frontier sources and their dataset
   lists. Run the leak audit (no hard-coded molecule IDs or visible
   structures) and the licence and asset inventory. Record the selection in
   `manifests/source_selection.json` and commit, all before building
   anything.
2. Build B0 (packaging-only deviations, each listed). Do a local full
   rehearsal on the visible fixture with receipts and RAM measured, prove
   the fast path, push, and submit.
3. **Part B:** build B1 and B2 on B0. Check Mirror parity on 200 pairs.
   Rehearse each under a 29 GB cap, prove the fast path, push, and submit as
   ready.
4. **Part C:** run B0, B1 and B2 on BENCH v1 with stage dumps. Write the
   per-stratum and per-adduct-group paired tables. Commit those before
   applying rule 2.
5. Apply the decision rules exactly. Submit the day-2 variants only as
   labelled variants.
6. Write `reports/SHORT_REPORT.md` and `manifests/result.json`. Update
   `docs/FINAL_CANDIDATES.md`, the top of `docs/STATUS.md` and
   `docs/COMMUNITY_INSIGHTS.md` (a dated entry with the source chosen and
   the B0/B1/B2 scores). Commit. Keep `experiments/exp024/STATUS.md`
   current throughout.

## Rules

- B0 is a faithful reproduction. Only Part B changes science.
- Don't retune any public threshold.
- Never use the visible test IDs or structures as predictions, and reject
  sources that do.
- Read the quota before every push. On refusal, record it and keep working
  locally. One implementation repair per failure mode; no score-based
  retries.
- Shared cluster: at most 4 H100s at once, ~25 GPU-hours, ≤ 60 GB disk.
- Report plainly, including if B0 doesn't reproduce or Mirror adds nothing.
