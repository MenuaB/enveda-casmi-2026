# EXP004 status

Updated 2026-09-24. **S0/S1 complete; scheduled S2--S4 core is pending.**

- User authorization: implement/run autonomously, make the planned gated
  submissions, monitor jobs/scoring, and keep chat limited to major updates.
  Current task prepared the handoff only; the executing agent starts the work.
- Canonical experiment directory: `experiments/exp004/` in the existing Git
  project. Read `START_AGENT.md`, `EXECUTION_HANDOFF.md`, `PROTOCOL.md`, and
  `configs/exp004.yaml` in this directory.
- Execution branch: `exp/004-execution-20260924`; handoff is preserved at
  `305263e`, and the committed S0/S1 freeze is `c503639`.
  Inference/evidence source revision: `e4ba5fa3a58397b3e1205df8b4fb554616c2c55a`.
  Get the subsequent execution-handoff revision with
  `git log -1 --format=%H -- experiments/exp004/EXECUTION_HANDOFF.md`.
- Configuration version: `0.2-execution-handoff`, status `execution_frozen`.
  The scoped runner, core factorial controller, tests and persistent watcher
  exist. The official scorer is pinned privately at SHA-256
  `3ae26d3b9664679ac4c93d356b353a90499ceb0af8162923cb5c9cee75318a25`.
- Tracks: D1 failure taxonomy; D2 paired view-count sensitivity; M matched
  four-arm same-formula-mining/channel-agreement comparison. Scientific gates
  and cohorts are unchanged from the design.
- S0 result: host metric synthetic parity passed (including empty entries,
  duplicate IDs, NaNs and max-rank rejection); RDKit scorer identity agrees with
  the project normalizer on the frozen fixture. S1 froze 2,048 reused training,
  256 fresh development and 512 sealed fresh confirmation identities without
  candidate/outcome access. The complete prior-exposure union is 4,602 identities.
- Profile: the indexed 64-query exact control projects 1.619 serial CPU-hours
  before confirmation, within the 32 job-wall-hour cap.
- Current owned job: Slurm `283777` (`casmi-exp004-core`), submitted 2026-09-24
  10:43Z, `PENDING (Resources)` at last watcher event. It regenerates fresh
  all-view training features, five three-view development draws, and fits the
  four matched arms. Watcher state:
  `/mnt/weka/mbedrosian/data/enveda-casmi-2026/CASMI_Experiment_004/watch/core_283777.json`.
  Resume/reconcile: `sacct -n -X -j 283777 --format=JobIDRaw,State,ExitCode,Elapsed,AllocTRES`.
- Limitations: no untouched test-like NP cohort established; prior NP data are
  diagnostic only; public encoder exposure unknown. Scorer source is linked but
  version/hash and executable parity are unresolved prerequisites.
- Public comparison: already authorized and required when local gates pass;
  locked A plus selected arm. Maximum two scored arms/four accepted attempts
  (two per arm), four non-submitting notebook runs, six aggregate Kaggle GPU-hours.
  No eligible arm means finish local diagnostics without submission.
- No non-fit source-metadata NP identity remained after the complete exposure
  union, so the predeclared NP non-regression gate will be reported as untested.
  Actual local allocation use is zero until `283777` starts; no Kaggle runs or
  submissions have been made.
- Execution caps available: eight local H100 GPU-hours, 32 summed job-wall-hours,
  eight aggregate CPU workers, 48 GiB/job, 25 GiB disk, 2 GiB downloads. These do
  not assert historical or account-wide quota availability; check before launch.
- Validation of handoff: YAML parse, scientific-config invariance, relative
  links, artifact paths/ignore rules and diff whitespace. No runtime code changed;
  no new scientific or test-suite result is claimed.
- Preserved unrelated files: `slurm-271403.out`, `slurm-271452.out`.
- No configured Git remote; commits are local-only.
- Exact next command from Git root:
  `sacct -n -X -j 283777 --format=JobIDRaw,State,ExitCode,Elapsed,AllocTRES`.

During execution replace this compact current-state section as needed and append
full events to the manifest ledger. Record the actual watcher/session, last
event cursor, owned job/submission IDs, used/reserved budget and resume command.
Routine progress belongs here rather than in repeated user-facing messages.
