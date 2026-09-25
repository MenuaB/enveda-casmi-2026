# EXP006 scientific protocol and autonomous execution handoff

Version 1.0, 2026-09-25. Configuration: [exp006.yaml](configs/exp006.yaml).
This task is baseline reconstruction and attribution, not another ranker search.
Implement and execute through the applicable final stage; a documented inability
to reconstruct a historical asset is an informative outcome, not permission to
substitute a newer model and call it the original.

## 1. Question, authorization and boundaries

Why did the historical full system score .296 while shared-path A scored .278?
Which differences change local predictions, and does a locked contemporary replay
reproduce the public ordering? Do not assume the same hidden split, scorer or
asset versions persisted across dates without evidence. Public score differences
alone cannot identify a mechanism or supply confidence intervals.

The user authorizes the bounded implementation, private artifact retrieval,
scheduled work, gated private notebook execution/submissions and monitoring
described here under the standing autonomous-experiment instructions. No routine
permission requests. No public publication, purchases, new accounts/terms or
remote push. Do not execute subsequent experiments or tune to a public score.

Preserve EXP001–005, including all frozen models, results, source snapshots and
EXP004's unopened 512 confirmation identities. Read their keys only for exclusion;
never hydrate them as queries. No fresh confirmation or new cohorts are needed
for this retrospective audit. No encoder training, new ranker learning, new
checkpoint ensemble, new catalog, threshold sweep or routing search is allowed.

## 2. Read and recover the actual systems

Git root: `/mnt/weka/mbedrosian/code/enveda-casmi-2026/CASMI_Experiment_001`.
Inspect root/scoped instructions, branch, working tree and existing owned jobs.
Resume a compatible EXP006 branch or create a unique execution branch. Preserve
unrelated `slurm-271403.out` and `slurm-271452.out`. Do not reset/stash others' work.

Read once:

- `reports/PROJECT_SUMMARY_THROUGH_EXP005.md` and `docs/COMMUNITY_INSIGHTS.md`.
- `manifests/exp001_evidence_review_20260917.json` and
  `docs/EXP001_EVIDENCE_REVIEW_20260917.md`.
- `configs/exp003.yaml`, `docs/EXP003_PROTOCOL.md`,
  `docs/EXP003_DEPLOYMENT_LESSONS.md`, `manifests/exp003/shared_semantics_audit.json`,
  `manifests/exp003/shared_pipeline.json`, `manifests/exp003/kaggle_submissions.jsonl`,
  `manifests/exp003/kaggle_a_parity_v4.json` and deployment receipts.
- EXP004/005 cohort/cache manifests and EXP005's completed report for the reused
  broad and NP diagnostics. Expand code reading only along relevant dependencies.

Recover these two **separate** pinned systems:

| Control | Historical evidence |
| --- | --- |
| L, legacy full system | EXP001 notebook v2, submission `56300153`, public .296; Git snapshot `ec8487169405a226242fd7a3b99eaa34fe92347c`; tag `exp001-full-baseline-v2-ec84871` |
| S, shared A | EXP003 A notebook v4, submission `56516531`, public .278; exact model/source/asset versions from its submission and parity manifests |

The current `kaggle_submission/` directory is not the historical full v2.
Extract immutable Git objects into an ignored EXP006 archive; do not checkout
old files over the working tree. Retrieve only needed private, exact-version
Kaggle logs/output/metadata using existing access. Record upstream receipts and
hashes; do not print credentials or signed URLs. Timebox provenance recovery
to four active hours within the total budgets, then report specific missing facts
and continue independent audit work. Do not replace missing versions with latest.

Create `manifests/baselines.json` containing code/notebook hashes, exact attached
dataset/model versions and file hashes, training release, candidate/reference
assets, environment, model bytes, preprocessing/view/fusion/tie/serialization
settings, original CSV/log receipts and verification status. Mark each fact
`verified_runtime`, `verified_source_only`, or `unresolved` with an evidence path.

The checkpoint lead is provisional: legacy code globs `fp_model_*.pt` and averages
loaded networks; S pins `fp_model_s2.pt`. A glob is not proof that multiple models
ran. Recover the actual loaded files/hashes from archived assets/runtime evidence.
If only s2 ran in both, close the ensemble explanation and do not invent s1.

Audit the legacy ranker too: it may have been built in-notebook from `rank_train.npz`.
Prefer its archived frozen artifact. If unavailable, at most one deterministic
reconstruction using the exact archived rows, recipe, seed and environment is
allowed solely to recover that historical model. Pin it before evaluation; no
new labels, hyperparameters or refits. Require original output/prediction parity
and explicit disclosure of reconstructed versus recovered bytes. If neither a
frozen artifact nor a verifiable reconstruction exists, L is not replay-qualified.

## 3. Separate deployment replay from local scientific controls

**Replay lane:** reproduce each system's own historical inference semantics on
the same visible fixture, and verify its original CSV byte hash when archived.
Pin exact checkpoint lists; remove dependence on nondeterministic file discovery
without changing which assets were actually used. Packaging/portable-runtime
repairs must preserve outputs. If original CSV bytes are unavailable, require
the archived output predictions or an exact-version reproducible execution as
the independent parity reference. Merely comparing two new ports is insufficient
to claim historical fidelity. Pin both replay bundles before any new public score.

**Local lane:** use the exposed EXP004 broad development (256) and non-project-fit
NP (250) cohorts. Evaluate S and an explicitly labelled L evaluation adapter
under the SAME source/content/canonical-identity exclusion contracts as their
validated EXP004 cohort caches. Apply exclusions before reference representative
selection and analogue retrieval. Preserve source eligibility for training-only
structure candidates; do not expose held-out answers to mimic deployment.
These adapters are controlled retrospective tests, not exact hidden-test replays.

Use all recorded raw views up to the inherited 16-view cap as primary input;
each arm's pinned processing decides which it supports. Also run S/L on the five
existing anchor-preserving up-to-three-view draw manifests, restoring their
recorded input order. All spectrum-dependent channels must be recomputed when
inputs/semantics change. Historical physical-state behavior can be examined as
an explicit difference; known label/reference leakage may not be reinstated.
Unsupported cases get zero credit; never change the cohort denominator by arm.

Verify S all-view and three-view A metrics against EXP005/EXP004 within 1e-10
before comparing changes. Cache reuse requires input, checkpoint, provider,
pool, reference-exclusion, view and schema provenance, not just file existence.
L replay and L evaluation-adapter outputs must never share ambiguous cache keys.

## 4. Freeze a bounded difference matrix before new accuracy results

Create `tables/implementation_differences.csv`: component, L setting, S setting,
supporting evidence, operational versus scientific difference, expected affected
outputs, safety/exclusion constraints and whether isolatable with fixed S ranker.
Inspect encoder checkpoint membership/averaging, per-spectrum encoding and
aggregation, peak/metadata/adduct handling, candidate mass/fallback behavior,
reference retrieval, feature order/scaling, ranker bytes and output handling.

Allow **at most three one-component restoration arms**, each starting from S and
restoring a verified L behavior while keeping S's A ranker bytes fixed. Never
chain changes cumulatively or claim independence because components have different
names. Predeclare eligibility and choose without new predictive scores:

1. Verified encoder checkpoint/fusion difference, if any.
2. Verified view/preprocessing difference, if safely isolatable.
3. Verified reference-retrieval or mass/fallback difference, if safely isolatable.

Use at most one arm per category. If a category contains several differences,
choose the smallest independently executable change; break equal-size ties by
stable component name. Record the untested differences instead of expanding the
search. Source-policy leakage, incompatible features/checkpoints or an inseparable
ranker change are audit findings, not eligible restorations. If the encoder
category has no verified difference, omit it without replacing it with an
unverified ensemble. Do not fit A to accommodate a changed representation.

Write and commit `manifests/arm_matrix.json`, resolved config, cohort/draw and
exclusion hashes, implementation and tests before new local outcome inspection.
The source-driven resolution of these initially unknown settings is authorized;
record decisions without asking the user to choose implementation details.

Run all-view R1/R2 for all eligible arms on both cohorts. Five-draw stress tests
are required for S/L; restoration-arm stress tests are optional budget-permitting
and must be declared before outcomes. No combined restoration arm in EXP006.
One-at-a-time effects need not add to the L-minus-S difference; unresolved
interactions remain unresolved. Local attribution does not prove the cause of
the historical public .018 gap.

## 5. Measurements and public replay gate

Report identity-level MRR@25, paired deltas with 5,000 identity bootstrap draws
(seed 20260925), Hit@1/25, candidate survival, conditional MRR, view support,
ranking/list disagreements, channel changes, timings and resource costs. Pair
arms/regimes/draws by identity; average five draws within identity before
resampling. All intervals are descriptive on these exposed cohorts. Separate
candidate membership changes from fixed-list ranking changes; mass/view arms
are not pure ranking ablations when membership changes. No hidden-mixture weights.

**Only S and L can be submitted in EXP006.** Restoration arms stay local and
require a future preregistered fresh evaluation before any deployment promotion.
Both controls were named before this experiment; do not select among local arms
using public scores. A matched S/L replay is allowed only after:

- Both actual historical systems are sufficiently pinned and independently
  reproduced, including their model/checkpoint membership and output behavior.
- Required local S/L broad+NP R1/R2 results and count diagnostics are complete,
  controls reproduce and identity/source/content exclusion checks pass.
- Both packages handle new IDs, variable row counts and changed spectra
  dynamically; no visible-fixture-only feature cache is used.
- Each private notebook completes and its exact-version CSV matches its own
  pinned local replay byte-for-byte, with schema/identity/order checks passing.
- Both bundle hashes and a two-arm comparison manifest are committed, and
  current official submission constraints/quota and remaining budget permit both.

There is **no MRR superiority gate for this fixed-baseline replay**: determining
their ordering is the question. This is a prospective reproduction protocol,
not a waiver of failed EXP004/005 challenger gates. Report local losses before
submission. No known leakage or invalid inference can pass the integrity gate.
If L cannot be faithfully reproduced, do not submit S alone as a matched test.
Complete local evidence and state which historical claims remain unverified.

Submit both frozen controls without altering either after the first score.
Monitor actual submission IDs to terminal state and nonblank numeric score;
zero is a score, blank is not. Compare new paired scores, then compare each to
its historical score. Never explain a score change solely by a checkpoint count
unless an appropriate controlled comparison supports it. Recommend a baseline
with explicit local/domain limitations; do not silently replace production files.

## 6. Implementation, jobs and validation

Keep new code in `experiments/exp006/casmi_exp006/`, thin launchers in `scripts/`
and tests in `tests/` underneath EXP006. Use the configured private data root.
Import shared code where contracts match; preserve identifiable historical code
and its licenses separately. Do not invoke EXP004 adapters that mutate EXP004
runtime paths. Use immutable manifests, atomic outputs and an append-only ledger.

Implement a runner with `audit`, `freeze`, `profile`, `local`, `package`, `submit`,
`status` and `report` stages. No such EXP006 runner exists at handoff time.
Record actual commands in STATUS once implemented. Reference reusable watcher
logic in `experiments/exp005/casmi_exp005/`; do not duplicate a controller blindly.

Schedule substantial work. Profile 64 exposed queries before full inference,
including both regimes, view policies and all resolved arms. Limits: one H100,
8 H100-hours, 32 summed job-wall-hours, eight aggregate CPU workers, 48 GiB/job,
25 GiB incremental disk, 2 GiB downloads. A6000 excluded. Failed attempts count.
Do not drop required S/L diagnostics, enlarge budgets or shrink cohorts after
outcomes. Drop only preregistered optional restoration-arm count stress tests
if needed; otherwise stop expensive work and finish the audit/report.

Use a persistent lightweight watcher with one-controller lock, launch intent,
job UUID, receipt, output validation, budget reservations and event cursor.
Reconcile owned `squeue`/`sacct` and submission records before any retry; a missing
queue entry is not success. Poll queued/running/Kaggle every 300/120/300 seconds
outside the model. Read <=1,000-token snapshots at meaningful state changes;
on failure start with the last 80 log lines. Inspect 20-minute no-progress cases
against expected runtime; do not automatically kill a slow or queued job.
Retry transient reads at most three times with 30/120/300-second backoff.

Kaggle ceilings: two scored controls, four accepted attempts total, two per arm
only for verified unscored infrastructure failures, four private non-submitting
notebook runs and six aggregate GPU-hours. Use exact server-issued versions
and the installed CLI/API's verified syntax. Reconcile ambiguous responses
before retrying; never duplicate an accepted submission. Inspect >12-hour
pending scoring without automatic resubmission. No score-driven retry.

Test model/checkpoint hash identity, feature-column order, tie/serialization
behavior, view/metadata alignment, candidate and exclusion contracts, deliberate
overlap rejection, cache invalidation, zero-credit failures, identity bootstrap
aggregation and hidden-input dynamic handling. Validate deterministic historical
ranker reconstruction if used. Run the required repository and affected experiment
pytest suites in pinned environments; retain skipped/dependency failures honestly.
Re-run tests only for changes or unresolved failures, not unchanged progress.

Stay with execution and scoring. If interrupted, persist exact resume/status
commands, watcher/session identifier, cursor, owned jobs and next action. Do not
claim a future wakeup unless actually scheduled. Routine progress belongs in
files; notify only major results, material failures/budget risk, essential user
actions and completion, subject to higher-priority host communication rules.

## 7. Completion

Write `reports/SHORT_REPORT.md`, full evidence in `reports/REPORT.md`, the verified
difference matrix, local paired tables, replay/parity/submission receipts and
resource totals. Distinguish verified mechanisms, excluded hypotheses and
unresolved differences. Preserve negative findings and append relevant evidence
to shared community memory. Update navigation/status, validate report numbers,
reconcile owned jobs and commit only owned changes locally. No remote is configured.

Final response: what explains the gap and what remains unknown; recommended
baseline; paired new scores or the exact unmet replay gate; short report link;
actual resources and commit. An audit-only completion is valid when provenance
prevents replay. Do not claim a recovered .296 system from source similarity alone.
