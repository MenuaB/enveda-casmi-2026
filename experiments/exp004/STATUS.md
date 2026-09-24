# EXP004 status

Updated 2026-09-24. **Execution handoff ready; implementation not started.**

- User authorization: implement/run autonomously, make the planned gated
  submissions, monitor jobs/scoring, and keep chat limited to major updates.
  Current task prepared the handoff only; the executing agent starts the work.
- Canonical experiment directory: `experiments/exp004/` in the existing Git
  project. Read `START_AGENT.md`, `EXECUTION_HANDOFF.md`, `PROTOCOL.md`, and
  `configs/exp004.yaml` in this directory.
- Branch at handoff: `exp/004-design-20260924`. Design commit: `c677734`.
  Inference/evidence source revision: `e4ba5fa3a58397b3e1205df8b4fb554616c2c55a`.
  Get the subsequent execution-handoff revision with
  `git log -1 --format=%H -- experiments/exp004/EXECUTION_HANDOFF.md`.
- Configuration version: `0.2-execution-handoff`, authorized but not implemented.
  No `casmi_exp004` runner, watcher, fit, experiment job or Kaggle package has
  been created. Do not invoke the suggested future CLI before implementation.
- Tracks: D1 failure taxonomy; D2 paired view-count sensitivity; M matched
  four-arm same-formula-mining/channel-agreement comparison. Scientific gates
  and cohorts are unchanged from the design.
- Next executor steps: reconcile jobs/Git/artifacts, implement S0 official scorer
  parity and exposure audit, profile on allocated resources, implement the
  scoped runner/watcher/tests, freeze resolved config/cohorts before new outcomes.
- Limitations: no untouched test-like NP cohort established; prior NP data are
  diagnostic only; public encoder exposure unknown. Scorer source is linked but
  version/hash and executable parity are unresolved prerequisites.
- Public comparison: already authorized and required when local gates pass;
  locked A plus selected arm. Maximum two scored arms/four accepted attempts
  (two per arm), four non-submitting notebook runs, six aggregate Kaggle GPU-hours.
  No eligible arm means finish local diagnostics without submission.
- No jobs, fits, predictions, submissions or data/model downloads launched by
  this handoff-writing task. Actual EXP004 allocation use: zero.
- Execution caps available: eight local H100 GPU-hours, 32 summed job-wall-hours,
  eight aggregate CPU workers, 48 GiB/job, 25 GiB disk, 2 GiB downloads. These do
  not assert historical or account-wide quota availability; check before launch.
- Validation of handoff: YAML parse, scientific-config invariance, relative
  links, artifact paths/ignore rules and diff whitespace. No runtime code changed;
  no new scientific or test-suite result is claimed.
- Preserved unrelated files: `slurm-271403.out`, `slurm-271452.out`.
- No configured Git remote; commits are local-only.
- Exact next command from Git root:
  `cat experiments/exp004/START_AGENT.md`.

During execution replace this compact current-state section as needed and append
full events to the manifest ledger. Record the actual watcher/session, last
event cursor, owned job/submission IDs, used/reserved budget and resume command.
Routine progress belongs here rather than in repeated user-facing messages.
