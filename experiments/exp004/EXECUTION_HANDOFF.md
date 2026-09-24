# EXP004 autonomous execution handoff

The task is to **implement, execute, monitor and finish** the experiment in
[PROTOCOL.md](PROTOCOL.md), using [configs/exp004.yaml](configs/exp004.yaml).
The previous design-only instruction is superseded for the executing agent.
The handoff author has not started any jobs, fit, notebook run, or submission.

## 1. Authority and completion

The user's September 24 instruction explicitly asks for autonomous execution,
submissions, job monitoring, low token use and only major progress updates.
Proceed without further routine permission for:

- Local implementation, meaningful tests, isolated environments, pinned downloads
  within budget, scheduler allocations, training/inference and analysis.
- Fixes to execution failures, checkpoint/resume, and cancellation of only your
  own failed/obsolete jobs after checking their identity.
- Private account-owned Kaggle code/model assets and notebooks necessary for the
  two frozen submissions, non-submitting parity runs, actual submission and score
  verification. Competition source files use the official competition attachment.
- Local commits and concise file-backed reports.

This authorization supersedes the old EXP001 no-training/submission boundary
for EXP004. Existing valid credentials do not require a new login or approval.
No extra model search, weakened gates, paid resources, new terms/accounts,
public sharing of private artifacts, messages to others, or unrelated changes
are authorized. A genuine credential/terms/budget dependency should be raised
once with the precise required action, after independent work is complete.

Finish at S7: either gated A/challenger public comparisons with verified terminal
outcomes, or a useful complete local report documenting the failed scientific
gate. Unresolved infrastructure dependencies are explicitly blocked, not success.
No eligible challenger is a legitimate scientific outcome; do not manufacture
one. Scored model comparisons must not be tuned after seeing public results.

## 2. Work location and minimum reading

Git root: `/mnt/weka/mbedrosian/code/enveda-casmi-2026/CASMI_Experiment_001`.
New files belong in `experiments/exp004/` as mapped in [README.md](README.md).
Large/private artifacts belong under
`/mnt/weka/mbedrosian/data/enveda-casmi-2026/CASMI_Experiment_004`.
Do not move the root repository or old assets; `../../EXPERIMENTS.md` explains
the historical layout. No nested Git repository.

Read the scoped instructions, protocol, config, and current status once. Then
use these references as needed, not the entire historical documentation tree:

| Reference from Git root | Purpose |
| --- | --- |
| `reports/EXP003_SHORT_REPORT.md`, `manifests/exp003/confirmation.json` | Baseline evidence and limits |
| `manifests/exp003/inventory_and_split.json` | Zero fresh test-like NP identities; exposure starting point |
| `docs/COMMUNITY_INSIGHTS.md` | Cross-experiment hypotheses, not established results |
| `casmi_exp003/shared.py`, `provider.py`, `reference.py` | Reusable label-free inference/index contracts |
| `casmi_exp003/run.py` | Asset/exclusion/cache/ledger implementation to reuse selectively |
| `casmi_exp002/run.py` `_fit`, `configs/exp002.yaml` | Original hard-negative rows/weights and HGB settings |
| `casmi_exp001/normalization.py` | Existing canonical identity logic |
| `configs/exp003.yaml`, `manifests/exp003/` | Frozen assets, model and code provenance |
| `scripts/slurm_exp003.sh` | Existing scheduler/account/environment conventions |
| `scripts/build_exp003_kaggle_package.py` | Dynamic, hash-checked deployment reference |
| `scripts/verify_exp003_submission_parity.py` | Previous parity interface |
| `docs/EXP003_DEPLOYMENT_LESSONS.md` | Mandatory hidden-input safeguards |
| `docs/KAGGLE_SUBMISSION_RUNBOOK.md` | CLI route; superseding EXP003 lessons take priority |

Do not copy old scientific selection code and silently change its semantics.
Implement a scoped `casmi_exp004` package inside this experiment directory;
import shared packages from the repository root. Keep shell launchers thin.
Use project environments (`.venv` for existing tests/CLI and `.uv-analogue` for
compatible scientific work) after verifying dependencies, not a global install.

## 3. First actions and implementation contract

1. Inspect Git status, applicable instructions, existing jobs and saved EXP004
   manifests. Preserve `slurm-271403.out` and `slurm-271452.out` if still present.
   Resume an existing EXP004 execution branch if appropriate; otherwise create a
   unique `exp/004-execution-YYYYMMDD` branch from this handoff. Do not stash or
   overwrite another worker's changes. Reconcile before launching duplicates.
2. Implement S0: pin/download the host-linked official scorer; run parity and
   identity/leakage tests; verify all pinned assets and union prior exposures.
   Scorer code availability is known; executable parity is not yet established.
3. Resolve all effective settings and environment hashes. Profile 64 already
   exposed queries using scheduled resources; project cost for all regimes,
   five draws, NP checks, four fits, confirmation and deployment. Reuse subsets
   when hashes coincide; do not accidentally budget a single draw as five.
4. Implement metadata-only splits/draws, artifact validation, runner stages and
   gates. Freeze the protocol/config/cohort manifests in Git before new outcomes.
   Set `implementation_status` only to what actually exists. Null scorer pins
   must block accuracy claims. Record scope decisions in this directory's
   `DECISIONS.md`, not scattered new root files.
5. Build and test a small resumable runner plus watcher before long runs. Each
   stage consumes validated manifests, writes atomic outputs and an append-only
   ledger, and exits with an explicit success/failure code. A completed file
   alone is not a valid cached stage. Never silently reuse changed exclusions.

Suggested future runner interface, **not implemented at handoff time**:

```bash
cd /mnt/weka/mbedrosian/code/enveda-casmi-2026/CASMI_Experiment_001
PYTHONPATH="$PWD/experiments/exp004:$PWD" .uv-analogue/bin/python -m casmi_exp004.run --stage preflight --config experiments/exp004/configs/exp004.yaml
```

Expose named stages mapping to S0–S7, a resume option, compact status command,
and a local watcher. Record the actual implemented commands in `STATUS.md`.
Do not invoke this example until implemented; do not feed EXP004 config into
the EXP003 runner. Resolve relative config paths against Git root regardless
of launch cwd. Unit tests belong in `experiments/exp004/tests/`; after that
directory exists, the intended combined suite is:

```bash
PYTHONPATH="$PWD/experiments/exp004:$PWD" .venv/bin/python -m pytest -q tests experiments/exp004/tests
```

Run meaningful changed-path tests while developing, then the required combined
suite before accuracy claims. If a scoped scientific test needs another pinned
environment, run it there and retain both outcomes; do not call skipped scientific
integrity tests passed. Avoid repeatedly running an unchanged passing suite.

## 4. Stage execution and budget decisions

The protocol, not community speculation, defines the comparison. Execute:

| Stage | Autonomous action | Advance only when |
| --- | --- | --- |
| S0 | Scorer/assets/exposure integrity and profile | Pins/tests and core budget feasible |
| S1 | Freeze source-balanced fresh cohorts and paired draw manifests | Commit and exclusion checks pass |
| S2 | D1 failure taxonomy; D2 exposed count diagnostics | Full denominators, no outcome-driven design change |
| S3 | Shared training/development caches; four matched HGB fits | Feature/row/weight audits and tests pass |
| S4 | Development matrix, interaction, NP safety; freeze one selection | Exact configured eligibility/tie rule |
| S5 | One-time confirmation of selected model and controls | Frozen selection; all confirmation gates evaluated |
| S6 | Dynamic A/challenger package, private parity runs, submit both | Local gates, exact parity and remaining budgets |
| S7 | Monitor scoring, verify evidence, reports, community updates, commit | Jobs and submission outcomes reconciled |

If no arm passes S4, leave confirmation unopened and finish diagnostics/report.
If S5 fails, keep the failed result and do not submit. Do not change four-arm
definitions, thresholds, view draws, split identities or runtime accounting to
get through a gate. S2 evidence may guide the *next* experiment, not alter S3.

Local caps: eight total CPU workers, 48 GiB per job, one allocated H100, eight
GPU-hours, 32 summed job-wall-hours, 25 GiB incremental storage, 2 GiB downloads.
A6000 remains excluded. CPU workers and BLAS/OpenMP threads must respect the
aggregate limit across simultaneous tasks; eight workers each with eight BLAS
threads is not eight workers' worth of resources. Query actual scheduler
partitions/accounts, building on `slurm_exp003.sh`; do not assume all visible
hardware is allocated. Track failed allocations against budget.

Routine execution decisions need no approval: sharding, exact cache reuse,
checkpoint cadence, batch size after numerical-parity checks, retry timing and
dropping optional fixed-list/one-view diagnostics if projected cost exceeds cap.
Before outcomes, document/commit such choices. If the fixed core cannot fit,
first improve exact reuse/scheduling; if still infeasible, finish independent
audits and report the specific constraint. Do not independently expand budgets
or reduce the core sample size. Unknown NP/encoder exposure is a documented
design limitation, not a reason to ask the user the same question repeatedly.

## 5. Monitoring with low token cost

Implement a small Python watcher/controller under `casmi_exp004/`, launched in
the existing persistent-session facility or a permitted lightweight scheduled
job. Its job is to collect state and validated receipts, not invent model or
gate decisions. Stage transitions may be automated only using explicit validated
gate artifacts and a lock preventing two controllers advancing the same stage.
Keep the agent available for exceptions; do not replace this with repeated
large tool outputs or a promise to check later.

- Record each launch intent before submission and its job/receipt immediately
  afterward. For Slurm use job IDs plus an EXP004 run UUID in the job name or
  comment. Reconcile with queue/accounting after a disconnect before reissuing.
- Batch `squeue`/`sacct` checks for owned IDs: poll queued jobs every 300 seconds,
  running jobs every 120 seconds, and Kaggle every 300 seconds. These are watcher
  intervals, not instructions to block the agent in long tool calls. Use host
  yielding/background execution and bounded waits; follow host timeout limits.
- Persist raw responses/logs in ignored `runs/<run_id>/`. Keep a compact JSON
  status with stage, owned job IDs/state, completed shards, last progress time,
  budget used/reserved, current block, next action and a monotonically increasing
  event cursor. Emit a short event only for meaningful transitions/failures.
- Agent reads at most about 1,000 tokens of a compact snapshot on a transition,
  when deciding next work, or on resume. Unchanged observations stay on disk;
  do not stream every heartbeat into the model. Read only the last 80 log lines
  plus specific matching errors on failure, enlarging the excerpt only if needed.
- A job disappearing from `squeue` is not success: inspect `sacct` terminal state,
  exit code, logs and required output manifests. Account for scheduler lag.
- A running job with no checkpoint/progress for 20 minutes triggers inspection,
  not automatic cancellation. Compare the profiled expected duration and logs.
  A pending allocation with unchanged state is not a scientific failure.
- After a recoverable infrastructure failure, fix it, commit if code changed,
  invalidate only affected caches, and resume. Network reads retry at most three
  times with 30/120/300-second backoff. Identical repeated failures need diagnosis;
  do not spin on them or rebuild environments repeatedly. Keep the two-hour
  per-model dependency-install troubleshooting limit from project instructions.
- Update file-backed `STATUS.md` at stage transitions, failures and hourly active
  checkpoints. Update root `docs/STATUS.md` only for major milestones/pointers.
  This does not require sending the user a message every hour.

Stay with the work while jobs execute. If the host forces interruption, persist
the watcher/session identifier, exact resume/status command, manifest cursor,
owned jobs and next gate. Do not claim a future scheduled wakeup unless one was
actually established; resuming must reconcile state rather than start over.

## 6. Kaggle deployment and submission procedure

This is already authorized, conditional on S4/S5 and integrity/parity gates.
Do not end by asking whether to submit a passing, fully prepared comparison.

1. Build fresh private account-owned packages in `experiments/exp004/kaggle/A/`
   and `selected/`; never overwrite EXP003's packages. Attach pinned shared
   source, per-arm frozen model, compatible runtime and immutable code/model
   assets. Read the actual supplied rows; no fixed IDs/counts or dummy-only
   encoder cache. Both deployments use the inherited all-view inference policy.
2. Run new-ID/variable-count/changed-content smoke checks locally, then the exact
   400-row fixture parity check. Model dimension is 25 or 28 as appropriate;
   verify appended agreement features, stable tie order, encoder batching, and
   portable-versus-native model output. Use no label/oracle diagnostics in the
   deployed input path. Require verified CUDA where configured.
3. Commit/freeze both arm bundles and a comparison manifest before any public
   score is read. Run non-submitting private notebooks first, obtain clean
   completion, fetch their exact-version CSV/logs, and check ID/order/schema and
   byte-exact local CSV parity. Do not submit merely because a CSV exists.
4. Record a submission intent with arm, experiment UUID, bundle hashes,
   server-issued kernel slug/version and output filename. Submit the committed
   notebook output using the existing installed Kaggle CLI's confirmed syntax:

   ```bash
   .venv/bin/kaggle competitions submit enveda-CASMI26-molecule-id-mass-spectra -f submission.csv -k OWNER/SERVER_SLUG -v EXACT_VERSION -m 'EXP004 locked matched comparison'
   ```

   Replace owner/slug/version from verified server receipts, not guessed names;
   the placeholders above are not runnable as written. Do not submit a local
   filesystem path as if this were a file-only competition. On CLI differences,
   inspect installed `--help` once rather than probing submission endpoints.
5. Persist the returned submission ID immediately. Before retrying any ambiguous
   API response, reconcile recent submissions by kernel/version/intent. A client
   timeout can occur after acceptance. Never send duplicate submissions merely
   because a receipt was lost. If reconciliation is ambiguous, keep monitoring
   or flag the ambiguity instead of making another write.
6. Submit the other already-frozen arm without using the first score to alter
   it. Monitor the actual submission IDs, not just notebook statuses. Require
   terminal completion **and a nonblank score**. `0.000` is a numeric score;
   a blank field is not zero. Save final receipts and notebook versions.
7. If a status says complete but the score is blank, inspect available server
   details/UI and retain unscored failure/pending status. After 12 hours pending,
   do a diagnostic review rather than an automatic resubmission. Continue normal
   monitoring unless an essential external dependency or host interruption
   prevents it. Do not ask the user to watch the queue for you.

Limits: two scored scientific arms; at most four accepted attempts total, at
most two per arm, with a second attempt only after a verified unscored execution
failure. At most four private non-submitting notebook runs total. Six aggregate
Kaggle GPU-hours covers all allocations/reruns/failures. Check remaining quota
and projected run cost before each launch. Score differences never justify a
retry. Repairing packaging must preserve scientific semantics and re-pass parity;
if a proposed repair changes those semantics, it needs a separate future study.

## 7. Quiet communication and deliverables

Chat only for a major milestone/result (e.g. selection/confirmation decision),
a material failure or budget risk, an unavoidable user action, and final
completion. Do not narrate routine file edits, submissions moving through the
queue, individual shards, normal retries, or commits. Where higher-priority host
instructions require updates, keep them brief and avoid repeating unchanged state.
Detailed traceability belongs in files, not long conversation messages.

Write `reports/REPORT.md` with the protocol's required tables and artifact links,
and `reports/SHORT_REPORT.md` with what changed, learned, failed and comes next.
Write compact aggregate CSVs in `tables/`; keep row-level/private outputs outside
Git. Append experiment decisions, ledger and submission records, and update the
shared community register with local evidence without erasing original claims.

Before finishing: verify numbers from saved aggregates, complete required tests
and integrity checks, reconcile/cancel only your owned obsolete jobs, record
terminal submission outcomes or the exact unresolved dependency, review staged
paths/sizes/credentials and commit your work. Do not rerun unchanged tests just
to fill a checklist; record the relevant passing revision and any later changes.
Final response: short report link, key comparisons, submission refs/scores or
failed gate, actual compute totals, commit and remote-backup status. No remote
is configured at handoff; do not create/push one without an authorized destination.
