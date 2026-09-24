# Execute EXP005 through its final gated outcome

Read root/scoped `AGENTS.md`, `STATUS.md`, `PROTOCOL.md`, `configs/exp005.yaml`,
`reports/EXP004_REVIEW.md`, then `docs/COMMUNITY_INSIGHTS.md` once. Paths are
relative to Git root unless scoped explicitly. The user requested autonomous
execution, gated submissions, monitoring and minimal routine chat; those standing
instructions apply to this handoff. This file is an execution task, not a request
to write another plan. The design task itself has launched no EXP005 jobs.

## Work location and implementation

Git root: `/mnt/weka/mbedrosian/code/enveda-casmi-2026/CASMI_Experiment_001`.
Keep all new source, thin launchers, tests, manifests, tables, reports and private
notebook source under `experiments/exp005/`. Large artifacts go to the dedicated
`CASMI_Experiment_005` data root in the config. Reuse shared code and environments;
do not copy datasets, move legacy files or create nested Git repositories.

Inspect branch/status and owned jobs first. Resume a compatible EXP005 branch or
create a unique execution branch. Preserve unrelated `slurm-271403.out` and
`slurm-271452.out`. Commit protocol/config/resolved inputs before router outcomes;
commit implementation and integrity tests before fresh predictions. Do not edit
EXP004 results, models, config, status, or its sealed confirmation artifacts.

Relevant implementation references:

- `casmi_exp003/{shared,provider,reference}.py`: shared candidate/view/features.
- `casmi_exp003/run.py`: pinned model/pool loading, reference exclusions,
  dynamic encoder, hidden-deployment source sentinel and packaging.
- `casmi_exp002/v2_features.py`: raw direct score is column 0; 25-column schema.
- `experiments/exp004/casmi_exp004/{core,run,compute,wrapup}.py`: exposure union,
  source-balanced sampling, cached records, scoring, bootstrap and diagnostics.
- `experiments/exp004/manifests/{preflight,cohorts,core_results}.json`,
  `manifests/wrapup/{input_snapshot,np_results}.json`: historical cache evidence.
- `docs/EXP003_DEPLOYMENT_LESSONS.md`: dynamic-input and exact parity gates.

EXP004's adapter has mutable runtime paths and file-existence cache shortcuts.
Do not invoke it in a way that writes EXP004 assets. Build a small EXP005 adapter
around shared helpers with explicit output paths and verified dependency hashes.
Pin environment/source/model/scorer/pool/reference hashes in a resolved manifest.
Verify runtime paths resolve against Git root even when launched elsewhere.

Implement a resumable `casmi_exp005.run` with stages and compact status output.
The following is the **intended interface, not an existing runnable command**:

```bash
PYTHONPATH="$PWD/experiments/exp005:$PWD" .uv-analogue/bin/python -m casmi_exp005.run --stage preflight --config experiments/exp005/configs/exp005.yaml
```

## Stages

| Stage | Work | Advance condition |
| --- | --- | --- |
| S0 preflight | Inputs/exposures/scorer; route and leakage tests; freeze manifest | All pins and semantic checks pass |
| S1 retrospective | Cached A/H2 reproduction, two routers, NP veto, routing/source diagnostics | At least one router passes the exact retrospective gates |
| S2 fresh preparation | 64-query profile; freeze new 512/512 assignments and draws | Full core fits budgets; exclusions and split integrity pass |
| S3 development | All-view plus five draws, both regimes, controls and surviving routers; runtime | Freeze exactly one eligible router and deployment contract |
| S4 confirmation | Selected/A/H2 only, once; all configured tests | Every confirmation/integrity gate passes |
| S5 deployment | Private all-view A/selected packaging, dynamic parity, matched submissions | Terminal receipts and actual numeric scores or verified failures |
| S6 report | Tables, limitations, resources, community memory, integrity and commit | No unaccounted owned jobs/submissions |

If an accuracy gate fails, finish useful diagnostics and S6; do not seek a new
threshold, another model, or user approval to bypass the gate. Preserve failed
results. Do not run new-model predictions during preflight to pick definitions.
Routine implementation fixes, exact cache reuse, sharding, batching with parity,
and infrastructure retries are authorized. Changes to a scientific definition
after outcomes require a future experiment, not an amended winning EXP005.

## Required validation

Test consequences, not boilerplate: raw direct-column use; G_any/G_top on no
support, support only for a non-top candidate, supported A winner, ties and empty
lists; identical membership/unchanged expert output; forbidden label/regime
independence; content/identity/source exclusions including deliberate overlap;
zero-credit absent/unsupported queries; five-draw identity aggregation; source
filter before tight/fallback; cache invalidation; immutable gates; new-ID dynamic
deployment; portable/native expert parity and exact final CSV parity.

Run the repository's required `pytest` suite and affected EXP004/EXP005 scientific
tests with correct import paths/environments. Run scoped tests while developing,
then the combined suite before accuracy claims; record skipped dependencies
honestly. Example after the package exists:

```bash
PYTHONPATH="$PWD/experiments/exp005:$PWD/experiments/exp004:$PWD" .venv/bin/python -m pytest -q tests experiments/exp004/tests experiments/exp005/tests
```

## Scheduling and low-token monitoring

Use scheduler allocations for feature inference and substantial cache evaluation.
Inspect actual partitions/accounts; one H100 maximum, no A6000, eight aggregate
CPU workers with bounded BLAS threads. Profile full work including all six view
policies and both regimes. Record used and reserved resources; failed runs count.
No new checkpoint/download is expected. Respect every YAML ceiling.

Reuse or implement a lightweight Python watcher with a single-controller lock,
persisted launch intent, job/run UUID, receipts, expected output hashes, resource
state, last progress time and monotonic event cursor. Reconcile `squeue`/`sacct`
and existing receipts before resubmitting after a disconnect. Missing queue
entries do not imply success: check terminal exit and valid outputs.

Poll queued/local-running/Kaggle states at 300/120/300 seconds in the watcher,
not by repeatedly feeding logs to the model. Read <=1,000-token snapshots at
meaningful transitions; inspect the last 80 log lines on failure. Twenty minutes
without progress triggers inspection against the profile, not blind cancellation.
Retry transient reads at most three times with 30/120/300-second backoff. Keep
normal progress in files and update status hourly or on state changes. Use
bounded tool waits consistent with the host's communication requirements.

Continue through queued jobs and pending scoring. If the host interrupts work,
persist exact resume/status commands, watcher/session identifiers, current
cursor, budget and owned jobs. Do not claim an automatic future wakeup unless
one actually exists, or mark completion while a required job remains running.

## Authorized submission procedure

After all gates, prepare both private A/selected bundles under this experiment,
freeze their hashes together before reading a score, and run non-submitting
private notebooks first. Read actual supplied rows, variable IDs/counts and
content; never depend on fixture-only logits. Validate notebook completion,
exact-version CSV IDs/schema/order and byte-exact local parity.

Use the installed Kaggle CLI/API's confirmed syntax (`--help` if necessary),
the server-issued owner/slug, exact notebook version and output filename. Do
not submit a local file as if this were a file-only competition. Write intent
before each submission and its ID immediately afterward. Reconcile ambiguous
API responses against server records; never duplicate an accepted attempt.

Submit both locked arms without changing the second after the first score.
Monitor actual submission IDs through terminal status **and nonblank numeric
score**; zero is a score, blank is not. After 12 hours pending, inspect server
details without automatically resubmitting. Retry only verified unscored
infrastructure failures within the configured counts/GPU budget and re-pass
parity after repairs. Do not stop to ask whether to submit a passing comparison.

## Completion

Write `reports/REPORT.md`, `reports/SHORT_REPORT.md`, aggregate tables, run and
submission receipts, status and decisions. Keep full predictions outside Git.
Append local results to shared community memory, including negative/deferred
findings; browsing unrelated topics while jobs run is unnecessary. Review and
commit only owned changes. No remote is configured; state local-only backup.

Final response: decisive comparisons, gate/submission outcomes, actual resources,
report link and commit. Quiet routine operation is requested; communicate major
results, material blockers/budget risks, essential user actions and completion,
subject to higher-priority host instructions. Never ask for routine approvals
already supplied by the standing user instructions.
