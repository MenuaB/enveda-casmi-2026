# Autonomous research execution instructions

## Current experiment organization and authorization

- 2026-10-06: EXP013 is complete: E .393 / P-control .393; retain EXP012
  P .393. Start independent reviews with
  `docs/RESEARCH_HANDOFF_THROUGH_EXP013.md`, which covers problem/data,
  EXP001–013 outcomes, community evidence and limitations. EXP007 never ran.
  EXP004 confirmation stays sealed. The current request is a documentation
  handoff for another agent; it starts no experiment, job or submission.
  Earlier EXP013 design/reopening instructions below are historical.

- 2026-10-04 user correction: use our local GPUs/CPUs for development, testing,
  profiling, full rehearsals and repairs. No routine Kaggle GPU rehearsals.
  Reserve Kaggle for the required code-submission lifecycle and hidden inference;
  minimize duplicate execution. Notebook quota exhaustion does not stop local
  work or establish that hidden scoring is blocked. Verify new-version/GPU
  eligibility instead of assuming a wait until October 10. This supersedes
  earlier full-Kaggle-rehearsal requirements; see EXP013 protocol 1.1.

- 2026-10-04: EXP012 completed at .393 (56813229, v4), replacing G .357
  as working champion. Read `reports/PROJECT_SUMMARY_THROUGH_EXP012.md`.
  EXP013 is designed in `experiments/exp013/PLAN.md`; execution handoff is
  `START_AGENT.md` there. This design launches no experiment. On invocation,
  execute the bounded exhaustive-retrieval P/E comparison; respect live quota.
  EXP001–012 stay closed and EXP004 confirmation stays sealed. Earlier
  champion/next-experiment notes below are historical.

- 2026-10-03: EXP012 is designed at `experiments/exp012/PLAN.md`, with
  `config.json` and `START_AGENT.md`. This design starts no run. On execution
  invocation, reproduce one pinned stronger complete public pipeline through
  its bounded private scored workflow. G .357 remains champion; EXP010/011
  are closed. The .409 source is an engineering fallback before score selection,
  not an automatic second trial. EXP004 confirmation remains sealed.

- 2026-10-02: EXP011 completed. Frozen MIST challenger M scored .297
  (submission 56778180), below EXP009 G .357. Retain G and close the MIST
  formula-rank integration; see `experiments/exp011/reports/SHORT_REPORT.md`.
  No EXP011 job, monitor or pending submission remains.

- 2026-10-02: EXP011 is designed in `experiments/exp011/PLAN.md`, with
  `config.json` and `START_AGENT.md`. This design launches no experiment. On
  execution invocation, run its single frozen MSG MIST challenger and bounded
  private scored workflow. EXP010 correction finished at .294; close that
  scorer recipe. EXP009 G .357 remains champion. Earlier next-cycle pointers
  below are historical. EXP004 confirmation remains sealed.

- 2026-09-29: EXP010 is designed in `experiments/exp010/PLAN.md` with matching
  `config.json` and execution prompt `START_AGENT.md`. This design task starts
  no runs. On user invocation, execute one frozen-GLACIER candidate scorer and
  the bounded private submission workflow in that plan. EXP009 G .357 remains
  champion; EXP001–009 stay closed and EXP004 confirmation stays sealed.

- 2026-09-29: EXP001--EXP009 are closed. The authoritative state is
  `reports/PROJECT_SUMMARY_THROUGH_EXP009.md`. EXP009 G is champion at .357
  (submission 56675553, notebook version 4); EXP008 .341 and EXP009 T .353 are
  comparison artifacts. EXP007 was never executed and is superseded as the next
  priority. Keep failed selections closed, EXP004 confirmation sealed, and do
  not resume historical notebook reconstruction. The planning-only next-cycle
  handoff is `experiments/exp010/START_AGENT.md`; it does not itself launch work.
  Dated continuation notes below are historical.

- 2026-09-26: EXP009 is designed at `experiments/exp009/PLAN.md`; start/resume
  instructions are `experiments/exp009/START_AGENT.md`. Design preparation starts
  no jobs or submissions. When invoked for execution, follow its bounded G/T
  comparison and the user's standing autonomous submission preference; do not
  reinstate historical reconstruction or all-cohort-superiority gates. EXP008's
  pinned .341 artifact remains champion until a measured improvement. EXP007
  remains paused; EXP004 confirmation remains sealed.

- EXP008 completed on 2026-09-26: current working deployment baseline is the
  public reproduction at .341 (submission 56576504, private notebook v1). See
  `experiments/exp008/reports/SHORT_REPORT.md` and
  `experiments/exp008/manifests/champion.json`. A reproduced .278; the EXP006 adapter scored .293.
  EXP007 stays paused. No new experiment is authorized by this completion note.

- 2026-09-26 latest user instruction authorizes EXP008 submission sprint; see
  `experiments/exp008/README.md`. EXP007 is paused. Submit the new EXP006 adapter
  against shared A and reproduce an accessible competitive public implementation.
  This supersedes earlier scientific/reconstruction submission gates for EXP008;
  retain deployment integrity checks, resource limits and privacy protections.
  The earlier continuation entries below are historical.

- EXP006 is complete and its historical replay was gated out. Current plan:
  EXP007 additional-spectrum evidence with fixed candidates; start with
  `experiments/exp007/START_AGENT.md` and its protocol/handoff. Standing user
  authorization covers bounded autonomous execution and gated paired submissions.
  The planning task launches no jobs. Earlier failed selections stay closed,
  and EXP004 confirmation remains sealed.
- EXP005 is complete: neither router passed its retrospective gate. See
  `reports/PROJECT_SUMMARY_THROUGH_EXP005.md` and experiment status before
  using historical execution handoffs; do not restart the failed selection.
  The user's standing autonomous-execution and gated-submission instructions apply within
  that protocol's scope and budgets; they supersede the legacy EXP001-only
  mission/submission restriction for EXP005. The summary does not launch a new
  experiment. Preserve EXP004 and keep its confirmation sealed.
- Use `EXPERIMENTS.md` to locate the active experiment. New experiments keep
  their own plan, config, source, scripts, tests, status, decisions, manifests
  and reports in `experiments/expNNN/`; shared code/community memory stays at
  project scope. Do not relocate historical assets or initialize nested Git.
- For EXP004, read `experiments/exp004/START_AGENT.md` and its execution handoff.
  The user's September 24 instruction authorizes autonomous implementation,
  scheduled execution, private Kaggle packaging, gated submissions and monitoring.
  It supersedes the EXP001-only mission and submission prohibition below for
  EXP004, while preserving resource limits, scientific gates and privacy rules.
- Detailed EXP004 progress and routine decisions belong in its own directory;
  root status needs only pointers/major milestones. Keep user-facing updates
  to major events as requested, subject to higher-priority platform instructions.

## Mission and precedence

Complete the narrow experiment in `EXPERIMENT_001.md` and produce decision evidence. Follow user instructions and applicable higher-level repository policies. Never replace existing `AGENTS.md` content to evade its requirements. When integrating this pack into an existing repo, preserve existing instructions and place these project-specific rules at the appropriate scope.

Treat context documents as hypotheses and background, not authoritative observations of the downloaded data. Current official competition definitions and executable checks take precedence over stale descriptions; document discrepancies. This pack does not authorize the entire 15-day pilot.

## Autonomy

- Proceed through reversible implementation, isolated dependency installation, authorized downloads, local experiments, documentation, and local Git commits without requesting routine approvals.
- Choose sensible engineering defaults; record the choice, rationale, and consequences in `docs/DECISIONS.md`. A resource shortfall is usually a reason to downscale transparently.
- Use available credentials only for the intended data/code/model sources. Never print credential values, dump environment variables, capture signed URLs in tracked logs, or commit credential files.
- Account enrollment, accepting new legal terms, purchasing resources, public uploads, competition submissions, messages to others, deleting unrelated files, and changing machine-wide settings are outside this run. If such an action becomes essential, finish independent work and state the exact dependency. Existing valid account access needs no repeat confirmation.
- Local commits are required. A remote push is not required and should occur only if the user has supplied an authorized destination/workflow. Local Git is not a backup against server loss; state whether a remote backup exists.
- Do not create additional agent workers merely because the server has spare GPUs. Any orchestration must follow the active agent platform's permissions. One agent can complete this handoff.

## Git workflow

1. Inspect current directory, `git status`, branch, and applicable instructions. If no repo exists in this project or a parent, initialize locally. If the directory belongs to a larger repo, use an isolated subdirectory or worktree as appropriate; do not initialize a nested repo accidentally.
2. Create a unique branch such as `exp/001-data-baseline-YYYYMMDD`. Do not reset, stash, overwrite, or commit another person's changes automatically. Stage your files explicitly.
3. Use existing Git identity. If absent, set a clearly identified local automation identity (for example `CASMI research agent <casmi-agent@localhost>`), never a forged user identity; note this choice. Do not modify global Git configuration.
4. Commit the protocol/configuration before examining predictive outcomes. Commit preprocessing and scoring fixes before scored runs. Run from clean committed code whenever practical; otherwise save the exact diff and its hash.
5. Suggested milestones: `exp001: pin protocol and environment`; `data: record release and schema`; `eval: validate identity and split exclusions`; `baseline: add retrieval and analogue diagnostics`; `analysis: measure multiview and candidate bottlenecks`; `report: record decision and reproduction commands`.
6. Each result references the code commit used to produce it. The commit adding a result is generally later than the execution commit; store both roles correctly. Do not edit a historical run's code SHA to match the latest HEAD.
7. Review staged file names/sizes and scan for credentials before committing. Track scripts, dependency locks, configuration, hashes/manifests, compact aggregate tables, selected aggregate figures, and documentation. Ignore raw data, data-derived row-level caches, full predictions, credentials, large model files, and downloaded third-party repositories. Record these artifacts by hash and stable local path instead.
8. Keep third-party code and licenses identifiable. Prefer isolated pinned clones plus a patch file and adapter code over silently copying a notebook into an original module. Record all intentional deviations from a published baseline.

## Reproducible execution

- Use a project-local environment; record Python, package versions, OS, GPU/driver, allocated CPU/RAM, and external commit/checkpoint versions. No `sudo` installs.
- Treat the supplied requirements as a bootstrap, not a reproducibility lock. Resolve once, record a platform-specific lock or freeze, and use it for subsequent runs. Keep model-specific environments separate when requirements conflict.
- Implement an executable stage runner, e.g. `python -m casmi_exp001.run --stage audit --config configs/exp001.yaml`, with `acquire`, `audit`, `split`, `baseline`, `multiview`, `compatibility`, and `report` stages. This interface is a requested implementation, not included working code.
- Each stage accepts existing verified outputs, validates their manifest/config/code dependencies, and resumes only compatible work. Never silently reuse a cache built against an earlier training release or normalization convention.
- Every run gets a unique directory under `runs/`, structured configuration, start/end timestamps, status, logs, seed, input hashes, output hashes, predictions where relevant, wall time and resource measurements. Write atomically and preserve partial outputs separately.
- Reserve compute using the server's existing scheduler when present. Use allocated CPUs and GPUs only. Avoid all-pairs spectrum matching; profile indexed search on 64 queries, estimate scale-up, then increase the cohort.
- Start with at most 8 CPU workers, cap numerical-library threads, and respect `configs/exp001.yaml`. If less hardware is allocated, lower limits. Do not kill other jobs or reserve all visible H100s.
- Retry transient failures at most three times with bounded backoff. Timebox scientific-package installation failures to two hours per model. Save the error, attempted fixes and fallback; proceed with independent work.
- Long jobs must have persisted logs and checkpoint/resume support. Use the server scheduler or an existing persistent session facility. Record job IDs. Before ending a turn with a job still running, record its monitoring command and expected outputs; do not call the experiment complete while it is running.

## Documentation and scientific discipline

- Keep cross-experiment community findings in `docs/COMMUNITY_INSIGHTS.md`.
  Before designing a new experiment, review that register. When reading useful
  public discussions, add dated, linked entries with evidence type, limitations,
  verification status, and a possible future check, even when off-track for the
  current experiment. Preserve deferred and negative findings; append local
  validation results rather than silently rewriting the original claim.
- Update `docs/STATUS.md` after every stage, major failure, scope change, and at least every 60 minutes of active work. It must contain the current stage, latest commit, running jobs, budget remaining, blockers, and the exact next command.
- Append decisions and run records; never erase a negative result to present a cleaner story. Mark superseded or invalidated outputs and explain why.
- Never use labels, answer formulas, structures, source-derived answer flags, or held-out candidate memberships to choose deployable predictions. Label access is allowed only for splitting, training where authorized, post-hoc scoring, and explicitly labelled oracle diagnostics.
- Keep development and confirmation outputs separate. Debug examples used for manual inspection belong to development, not the untouched confirmation cohort.
- Report molecule counts, spectra counts, eligibility/exclusion denominators, missing results and unsupported cases. Do not report only the supported subset as overall performance.
- Report uncertain or limited results honestly. Without data, produce a blocked audit and tested scaffolding, not a synthetic scientific conclusion. Synthetic fixtures may test arithmetic or interfaces but are never scientific evidence.

## Required tests before accuracy claims

Focus tests on consequential scientific risks: official-compatible normalization/scoring; adduct conversion and round trips; exclusion of all held-out identities from every relevant spectral asset; deterministic group sampling; candidate deduplication; zero-credit missing predictions; reproducible metric aggregation; candidate-absent regime invariants. Include a deliberate overlap fixture to prove the leakage checks fail when they should. Do not expand testing merely to chase coverage.

## Completion and handoff

Complete the protocol's required core or state exactly which essential stage is blocked. Optional generator failure does not block an otherwise useful baseline audit. A final decision can legitimately be “insufficient evidence; acquire X or resolve Y first.”

Before final response: rerun required integrity checks, verify report values against saved aggregate tables, finish/cancel your own jobs appropriately, update status and the run ledger, review staged content, and commit. Provide local paths, commit hash, resource totals, and commands for reproducing or resuming the results. Do not claim a checkpoint was executed when you only located its URL.
