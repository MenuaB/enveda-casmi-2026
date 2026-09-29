# EXP010 status

2026-09-29 — **DESIGNED; EXECUTION NOT STARTED.**

- Parent: EXP009 G .357, submission 56675553, v4.
- Scope: one learned candidate scorer; fixed B candidates and GLACIER weights.
- Entry: [START_AGENT.md](START_AGENT.md), [PLAN.md](PLAN.md),
  [config.json](config.json), [SOURCES.md](SOURCES.md).
- Source revision for design: `45415f5`. The subsequent design commit is shown
  by `git log -1 -- experiments/exp010`.
- Jobs, fits, new predictions, submissions, installed dependencies: none.
- Design validation: JSON/schema invariants, all local documentation links,
  referenced manifest paths and exact parent notebook/checkpoint hashes passed.
  No executable code changed; pytest and predictive runs were not needed here.
- Budget used: zero. Execution ceilings are in config.json.
- Execution prerequisites: isolated XGBoost environment, reference-safe B feature
  extraction, frozen cohorts and measured cost. Configuration is a specification,
  not an implemented runner.
- No design blocker. Fresh NP250 confirmation is unavailable by prior audit;
  use it as exposed diagnostics, not as a reason to halt the fresh broad split.
- Exact next inspection command at Git root:
  `cat experiments/exp010/START_AGENT.md`. Record actual stage/resume commands
  after implementation. User invocation activates execution within scope.
- EXP001–009 stay closed; EXP004 confirmation stays sealed.
- Local Git only; no remote backup configured. Unrelated Slurm logs preserved.
