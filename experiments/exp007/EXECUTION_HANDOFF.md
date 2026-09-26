# Execute EXP007 autonomously

Read root/scoped `AGENTS.md`, `STATUS.md`, `PROTOCOL.md`, `configs/exp007.yaml`,
`reports/EXP006_REVIEW.md` and project `docs/COMMUNITY_INSIGHTS.md` once. Work in
`/mnt/weka/mbedrosian/code/enveda-casmi-2026/CASMI_Experiment_001`. The plan is
authoritative; implement and execute it, not another planning document.

The user's standing instructions authorize bounded implementation, allocated
jobs, private packaging, gated submissions and monitoring without repeat routine
approvals. Keep new work under `experiments/exp007/` and the dedicated private
EXP007 data root. Preserve all historical artifacts, unrelated Slurm logs and
EXP004's sealed confirmation. No new models, public publishing or remote push.

Inspect Git and owned jobs before starting; resume a compatible execution branch
or create a unique one. Commit resolved inputs and scientific settings before
new outcomes, then implementation/tests before scored runs. Source references:

- `casmi_exp003/{shared,provider,reference}.py`: physical-state filtering,
  candidate construction and existing retrieval semantics.
- `casmi_exp003/run.py::stage_encoder_logits`: shared per-group encoder recipe.
- `casmi_exp002/v2_features.py`: fixed 25-feature schema.
- `experiments/exp006/casmi_exp006/run.py`: historical differences and exposed
  cohort hydration, not a safe generic runner for new experiments.
- `experiments/exp006/casmi_exp006/core.py`: inspect the first-draw auxiliary
  metric defect described in the review; do not import that aggregation unchanged.
- EXP004/005 cohort/split helpers and watchers; EXP003 deployment lessons.

Implement a small resumable `casmi_exp007.run`, with stages `preflight`,
`retrospective`, `freeze_fresh`, `development`, `confirmation`, `package`,
`submit`, `status`, `report`. It does not exist at planning time. Keep launchers
thin and pin input/code/model/exclusion/grouping hashes in every cache key.
Never call a legacy adapter that writes another experiment's mutable paths.

Preflight must settle the input contract: cap every arm at 16 raw views, identify
the one historical NP >16 case, refreeze affected draws, reproduce E00 elsewhere,
and save the cap-only change separately. Metadata-only group/count audits may
identify whether supplemental views exist; do not condition cohorts on benefit.
Implement and test corrected mean-draw Hit@1/25, survival and conditional metrics.

Execute the four fixed factor arms and D_CE25 on exposed data. Retain results for
every arm, including failures and no-extra-group invariance checks. Only the
preregistered retrospective survivors advance. If none survives, finish reports
without fresh prediction. Otherwise freeze new 256/512 cohorts and exclusions,
run fresh development, select once by the exact configured rule, and open only
the selected/E00 fresh confirmation comparison. Never use fresh confirmation
for debugging or change a threshold after outcomes.

Run meaningful tests for single-group parity, group metadata alignment, no
cross-group merged spectra, extra-view 10-ppm boundaries, unchanged baseline
mass/candidates/order, channel-specific feature changes, global analogue top-80,
per-view fragment polarity, empty/invalid input, no-extra-view exact fallback,
source/content/identity overlap rejection, cache invalidation, paired draw
aggregation and immutable stage gates. Add a deliberate draw-varying rank and
survival fixture to catch the EXP006 reporting defect. Use unique test basenames
or pytest importlib mode to avoid the known duplicate `test_core.py` collection
collision. Run required project/affected-experiment suites in pinned environments;
keep optional external dependencies out of the claimed passing scope and report
any required skipped test honestly.

Profile the complete conditional workload on 64 exposed queries, including
groups, channels, regimes, six view sets and fresh confirmation. Reuse encoder/
spectral variants across factor combinations rather than repeating whole jobs.
Respect the 8-H100-hour/32-job-wall-hour caps, one H100, eight aggregate CPU
workers and 48 GiB/job. Use actual scheduler allocations and bounded BLAS threads.
Failed attempts count. No A6000, budget extension or score-driven downsizing.

Use a persistent lightweight watcher with a single-controller lock, launch
intent/UUID, immediate job or submission receipt, dependency validation,
budget reservations and an event cursor. Reconcile existing work before retrying
after disconnects. Queued/running/Kaggle polls: 300/120/300 seconds outside the
model. Read <=1,000-token state snapshots on transitions, not unchanged full logs.
Start with the last 80 log lines on failure; inspect a 20-minute lack of progress
against the profile rather than blindly cancelling. Transient read retries are
bounded at three with 30/120/300-second backoff. Respect host wait limits.

Only after all gates pass: create private E00 and selected bundles in EXP007,
freeze both before any public score, test genuinely new IDs/row counts/content,
then run non-submitting notebooks and require exact local/output parity. Use
verified current CLI syntax and server-issued slug/version/output references.
Write intent before submission, receipt immediately after, and reconcile an
ambiguous response before repeating any write. Monitor actual submission IDs to
terminal outcome and nonblank numeric score; a notebook completion is insufficient.
Submit both frozen arms without editing the second after the first score. Retry
only verified unscored execution failures within the attempt/GPU limits. Review
>12-hour pending scoring without automatic resubmission.

Do not stop at a queued job or pending score. If the host interrupts, save exact
resume/status commands, watcher/session identifiers, cursor, owned jobs and next
gate; never promise a future wakeup that was not actually configured. Update
STATUS on transitions/failures and hourly active checkpoints. Routine progress
belongs in files; user notifications are for major findings, material failures,
budget risks, essential actions and completion, subject to host requirements.

Finish full/short reports, factorial/paired/stratum/count tables, input/group/
selection receipts, actual resource/submission outcomes and shared community
updates. State that exposed NP selection plus broad confirmation does not prove
independent NP efficacy. Reconcile owned jobs, validate numbers, scan staged
files, commit only owned work locally and report the short-report link, decisive
results, gate/public outcomes, resource use and commit. No remote is configured.
