# EXP006 status

2026-09-25: **plan and execution handoff ready; not executed**.

- Branch: `exp/006-baseline-audit-plan-20260925`.
- Objective: explain and reproduce historical EXP001 .296 versus shared A .278.
- Actual legacy checkpoint membership, ranker identity and full runtime asset
  differences remain unresolved. Source-level glob behavior is only a lead.
- No predictive outcomes, fitting, jobs, downloads or submissions in this task.
- EXP004's confirmation stays sealed. No fresh cohort is planned.
- Budgets unspent: 8 local H100-hours, 32 summed scheduled job-wall-hours,
  6 Kaggle GPU-hours; complete caps in config.
- Runner and scientific tests are not implemented yet; do not feed this config
  to a historical experiment runner.
- Planning validation passed: config bounds, local document links, historical
  full-v2 notebook hash against its recorded evidence, and whitespace checks.
  No runtime code changed, so no predictive jobs or pytest run was needed here.
- Next action: execute [START_AGENT.md](START_AGENT.md), beginning with Git/job
  reconciliation and provenance recovery. First command: `git status --short`.
- No implementation blocker; exact historical reproduction may depend on
  recovering immutable assets/receipts. Report unresolved evidence honestly.
- Latest planning commit: `git log -1 --format='%h %s' -- experiments/exp006`.
- No Git remote backup configured; local commits only.
