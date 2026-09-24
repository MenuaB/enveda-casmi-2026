# EXP005 status

2026-09-24: **design ready; no EXP005 execution started**.

- Evidence base: completed EXP004 revision `4875f19`, its frozen results and
  retrospective paired analysis saved in this directory. No router outcomes read.
- Design branch: `exp/005-reference-routing-design-20260924`.
- Current decision: test G_any/G_top between existing A/H2; all-view primary,
  NP safety veto, new 512 development and 512 confirmation only if justified.
- EXP004 confirmation remains sealed and is excluded from new cohorts.
- No jobs or submissions launched by the design task; no GPU time consumed.
- Execution budget remaining: 8 local H100-hours / 32 summed job-wall-hours;
  6 Kaggle GPU-hours / two scored arms. Other caps are in the config.
- Runner, watcher and EXP005 tests are **not implemented yet**. Config is a
  frozen design specification, not something the EXP003 runner can execute.
- Design validation passed: YAML bounds, local Markdown links, input hashes,
  NP aggregate/delta reconciliation, paired counts, failure-taxonomy total and
  Git whitespace checks. No scientific implementation changed; pytest was not
  run for this documentation/aggregate-analysis task.
- Blockers: none for implementation; scientific gates have not been tested.
- Next action: execute [START_AGENT.md](START_AGENT.md). First shell inspection:
  `git status --short`, then inspect existing job receipts before starting work.
- Record actual runnable commands and job IDs here once implemented.
- Latest design commit: resolve with `git log -1 --format='%h %s' -- experiments/exp005`.
- Remote backup: none configured; local commits only.
