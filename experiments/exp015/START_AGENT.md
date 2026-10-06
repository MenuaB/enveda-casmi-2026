# Execute EXP015 — data foundation, harness, baselines, reachability

Read in order:

1. root `AGENTS.md`
2. `docs/CHAPTER2_STRATEGY.md`
3. `docs/CHAPTER2_ROADMAP.md`
4. `docs/DOWNLOADS_CHAPTER2.md`
5. `docs/COMMUNITY_INSIGHTS.md` CI-026–036
6. this directory's `PLAN.md` and `config.json`

The plan is the contract. Where it leaves a choice to you, decide, record
it in `experiments/exp015/DECISIONS.md`, and keep moving.

## Workspace (important)

Another agent may be working in the main checkout on
`exp/014-attribution-probes-20261006`. Don't switch branches there and don't
edit `experiments/exp014/`. Instead:

```
cd /mnt/weka/mbedrosian/code/enveda-casmi-2026/CASMI_Experiment_001
git worktree add ../wt-exp015 -b exp/015-foundation-harness-20261007 HEAD
```

Then work in `../wt-exp015`. The chapter-2 docs and the updated
`docs/COMMUNITY_INSIGHTS.md` may exist only as uncommitted or untracked files
in the main checkout. If they're missing in your worktree, copy them across
and make them your first commit:

- `docs/CHAPTER2_STRATEGY.md`, `docs/CHAPTER2_ROADMAP.md`,
  `docs/DOWNLOADS_CHAPTER2.md`
- `docs/LITERATURE_SURVEY_20261006.md`, `docs/NOTEBOOK_SURVEY_20261006.md`
- `docs/COMMUNITY_INSIGHTS.md`
- `experiments/exp015/`

## Order of work

1. **Start downloads first.** They're the long pole. Run Tier 1 and the
   Tier-2 code repos as resumable background or Slurm jobs, writing
   `SOURCE.json` and ledger entries as each finishes.
2. While they run, write the `casmi_harness` skeleton:
   - identity function plus tests against the official scorer;
   - fold/regime interfaces;
   - the scorer wrapper;
   - the leakage tests with a deliberate-overlap fixture.
3. Spectra store and structure universe (PLAN B, C). PubChem
   canonicalisation goes on CPU partitions, sharded and resumable.
4. Harness v1 with C1/C2, the HOST/EXT panels and the B0/B1 baselines.
   **Target: day 3.** Tag `casmi_harness-v0.9`, then write a short
   `HARNESS_READY.md` note: API, paths, the B0/B1 numbers. EXP017 and EXP018
   agents start from it.
5. C3-time regime, the ISO panel, and B2–B4 (B2 per fold on GPUs, at most 8
   at once).
6. Reachability study (PLAN F).
7. Tag `casmi_harness-v1.0`. Write `reports/SHORT_REPORT.md` and
   `manifests/result.json`:
   - every baseline by regime, panel and count setting, with intervals;
   - candidate-window statistics;
   - C3-del overstatement vs C3-time;
   - reachability fractions;
   - licence ledger summary, disk and compute used.

## Rules

- No Kaggle submissions, versions or uploads.
- Use the official canonicalisation (stereo-strip → tautomer canonicalise →
  InChIKey[:14]) everywhere.
- Never use the visible `test.parquet` molecule IDs or their structures.
- Licence ledger before use. Anything uncertain goes in `quarantine/`.
- Commit at each milestone. Record job IDs, logs, and monitoring commands
  for anything still running.
- If something blocks (a download unavailable, or canonicalisation too
  slow), downscale transparently and record it. Don't stall the day-3
  milestone waiting on Tier-1 extras: C1/C2 only need train, PubChem and
  COCONUT.
- Report outcomes plainly, including baselines that look wrong.
