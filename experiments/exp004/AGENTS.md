# EXP004 execution instructions

Current task: finish diagnostics under `START_WRAPUP.md` and
`WRAPUP_HANDOFF.md`. The completed development gate selected no arm; keep fresh
confirmation sealed and do not restart fitting/selection or submit. The scoped
wrap-up handoff supersedes the initial execution workflow for this task.

Read `START_AGENT.md`, `EXECUTION_HANDOFF.md`, `PROTOCOL.md`, and
`configs/exp004.yaml` in this directory. Project-wide instructions still apply;
the user's September 24 execution/submission authorization supersedes the old
EXP001-only mission and submission restrictions for this experiment.

- Implement and complete EXP004 autonomously through the applicable final stage.
  Do not stop after scaffolding, a successful fit, a submitted job, a completed
  notebook, or a pending competition submission.
- Proceed with bounded downloads/dependencies, scheduler jobs, routine fixes,
  private Kaggle packaging, gated submissions, and status checks without asking
  for routine confirmation. Do not weaken scientific gates to obtain a score.
- Keep EXP004-specific code, configs, scripts, tests, manifests and reports in
  this directory. Import existing shared packages. Do not migrate historical
  experiments or create a second Git repository.
- Keep operational decisions in `DECISIONS.md`, progress in `STATUS.md`, and
  detailed machine-readable ledgers in `manifests/`. The root status needs only
  a pointer/current major milestone, not repeated full logs.
- Monitor with a resumable lightweight watcher and compact state changes; avoid
  repeated full logs, full-source reads and unchanged polling through the model.
- The user wants quiet execution. Notify on major milestones/results, material
  failures/budget risk, an essential user action, and completion. Ordinary polls,
  shards, fixes and commits go to files. Obey higher-priority platform reporting
  requirements with the shortest useful update where required.
- Never consume confirmation to debug. No extra model search, post-score tuning,
  new scientific arms, public artifact publishing, or unbounded retries.
- Read the shared community register once and append useful new findings even
  when deferred. Do not keep browsing while jobs run without a concrete need.
