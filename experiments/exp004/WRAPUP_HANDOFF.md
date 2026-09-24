# Finish EXP004 diagnostics and reporting

Current task: complete the outstanding diagnostic work and correct the report.
The original model comparison has finished and selected **no challenger**.
This handoff is an addendum to [PROTOCOL.md](PROTOCOL.md), not a new selection
protocol. Starting evidence revision: `0c83798` (inspect current state; no reset).

## 1. Scope, autonomy and hard boundaries

Execute the work below autonomously, including small code fixes/tests, scheduled
diagnostic inference where needed, monitoring, report corrections and commits.
Do not stop after suggesting fixes. Use the existing shared pipeline and pinned
environments/assets. Keep normal progress in files; notify the user only about
major findings, material blockers/budget risk, required user action and completion,
subject to higher-priority host communication requirements.

**Do not fit/refit models, tune features or thresholds, reselect a winner, open
EXP004's 512 fresh confirmation identities for prediction, build deployment
packages, or make Kaggle submissions.** The failed development gate still
controls those actions. Previously opened **EXP003** confirmation traces are
permitted retrospective evidence; they are not the sealed EXP004 confirmation.
Reading frozen EXP004 confirmation identity keys solely for exclusion/integrity
is permitted; hydrating its spectra, labels for analysis, or outcomes is not.

Preserve the original config, model bytes, feature caches, `core_results.json`,
draw manifests, execution receipts and selection decision. Write new diagnostic
receipts separately. If an audit reveals a consequential scientific defect,
identify affected results and their validity limits; do not quietly repair the
scored pipeline and claim its old outcomes remain valid. Mark any invalid result
explicitly and keep the no-promotion decision pending a separately frozen study.

Work inside `experiments/exp004/`. Use `manifests/wrapup/`, `tables/wrapup/`,
ignored `runs/wrapup/`, and the existing private EXP004 data root's `wrapup/`
subdirectory. Do not copy model/data assets or create another Git repository.

## 2. Read once and inventory

From Git root
`/mnt/weka/mbedrosian/code/enveda-casmi-2026/CASMI_Experiment_001`, read:

- Root/scoped `AGENTS.md`; this handoff; `STATUS.md`; `reports/SHORT_REPORT.md`.
- Protocol sections 3–7 and 10 for the intended cohort, failure taxonomy,
  view-draw and factorial-analysis contracts.
- `manifests/core_results.json`, `core_execution_receipt.json`, `cohorts.json`,
  `d1_retrospective.json`, `d2_one_view.json` and the existing result tables.
- Relevant helpers in `casmi_exp004/compute.py`, `run.py`, `core.py`, and
  `casmi_exp003/{provider,shared}.py`; expand reading only for a dependency.
- `../../docs/COMMUNITY_INSIGHTS.md` before updating its local evidence.

Paths above without a project prefix are relative to `experiments/exp004/`.
Resume an existing wrap-up branch or create a unique one without overwriting
others' work. Preserve unrelated `slurm-271403.out` and `slurm-271452.out`.

Record the starting Git revision and hashes of frozen models, original selection,
draw/cohort manifests and scored feature artifacts in `manifests/wrapup/input_snapshot.json`.
Validate caches against their recorded inputs/exclusions/code before reuse: the
current compute adapter sometimes accepts a cache simply because its file exists.
If provenance cannot be established, say so; file existence is not verification.
Recover original fit audits from saved receipts where available rather than
refitting merely to reproduce missing metadata.

## 3. W1 — repair candidate-failure attribution

The fresh-development report calls 142/256 cases mass-window answer absence.
In `compute.py`'s core taxonomy, `mass_filter_answer_present == false` is assigned
that label without testing candidate-source eligibility. The retrospective
taxonomy already distinguishes `answer_excluded_candidate_source`. Also inspect
the generic `status != supported` branch: an empty candidate window must not be
misreported as an encoder/view failure.

Implement one diagnostic classification helper, used consistently for fresh
development and the exposed EXP003 traces, without changing candidate generation
or ranks. Reconstruct the actual stage order from the frozen provider:

1. Unusable views / encoder failure, with exact subreason.
2. Answer absent from the full canonical pool.
3. Answer in pool but ineligible under candidate-source filtering.
4. Eligible answer missing from the actual chosen mass window. Distinguish
   beyond the fallback window; within fallback but tight eligible decoys
   prevented fallback; other mass/precursor/metadata causes; unresolved cases.
5. Answer admitted but ranked beyond 25.
6. Rank 2–25.
7. Rank 1.

Use the existing candidate indices, source membership, actual supported-view
neutral mass and tight/fallback branch. Never infer source eligibility from the
model score or confuse a missing candidate with a bad mass measurement. Keep
overlapping diagnostic flags separately from first-failure buckets. Retain all
identities and unsupported cases; reconcile totals to 256 for EXP004 development
and 256/512 for the corresponding exposed EXP003 cohorts.

Deliver corrected A/H2 all-view R2 counts and source/adduct strata, plus an
old-to-new bucket transition table. Summarize candidate survival over all five
three-view draws from existing traces to determine whether count changes alter
membership. Do not rerun expensive channels when cached labels/metadata suffice.

Document the exact candidate-source policy locally versus the deployed EXP003
path (including actual query-source values). Separate restrictions on spectral
references from restrictions on known structure candidates. A metadata-only
counterfactual may report answer survival with candidate-source filtering
disabled and the same label-free tight/fallback algorithm rerun, but label it
as a diagnostic, not measured deployable MRR or proof the policy should change.
Do not remove the restriction in the scored baseline or inject answers.

Add focused fixtures for source rejection despite a correct mass, genuinely
out-of-window mass, fallback suppressed by eligible tight decoys, actual fallback,
empty candidate window, absent pool identity and unusable encoder/view. Verify
existing ranks and original selection/model hashes are unchanged.

## 4. W2 — distinguish prior inspection from project fitting in NP diagnostics

The reported reason for skipping NP safety is that the full prior-exposure union
leaves no eligible NP identities. That exclusion is required for *fresh*
development/confirmation. Protocol section 3 explicitly permits already-exposed
`enveda-np-examples` as exploratory diagnostics, excluding project-fit identities.
Do not assume these two exclusion sets are equal.

Reconstruct the complete canonical NP identity set directly from audited
`enveda-np-examples` source membership, before removing prior exposures. Select
its query spectra from that source, preserving its instrument provenance; do
not let a generic source-selection helper substitute another library's spectra.

Write an overlap table with:

- Total canonical NP identities and identities with usable query spectra.
- Prior inspection/development/confirmation exposure (descriptive flag only).
- Membership in the project training assignments and, where recoverable,
  actually fitted rows for H2 and B00/B10/B01/B11.
- Eligible non-fit identities per model and their common intersection.
- Unknown public A/encoder training exposure, explicitly separate from known
  project training. Do not label unknown exposure as zero overlap.

Use the common set outside all compared project-fit identities for paired
results. If actual fit membership cannot be verified, conservatively exclude
the full project training assignments and document the over-exclusion. Do not
exclude the entire prior-inspection union as a substitute. Freeze/hash this
diagnostic cohort and its row/draw definitions before generating its new scores.
If genuinely no identities remain, report exact set counts proving why.

If any eligible identities remain, evaluate the existing frozen A/H2/F and four
B models on this exposed diagnostic cohort under R1/R2, all views and the five
predefined three-view draws. Share features across models. Preserve unsupported
identities as zeros, pair by canonical identity and keep all draws together.
For R2 exclude every diagnostic identity's spectra from every reference/analogue
asset; preserve the original structure-candidate semantics. Check fresh EXP004
evaluation exclusions where required. Audit whether NP identities were also
excluded from reference assets used to generate the original project training
features; if not, state that additional exposure limitation, without refitting.

Apply the original 100-identity threshold only to interpreting the planned NP
safety check: below it, provide descriptive results with counts rather than
pretending the gate was tested. All new NP results are retrospective diagnostic
evidence. They cannot turn the failed original selection into a passing one,
authorize confirmation, or justify a public submission.

## 5. W3 — finish the planned factorial and uncertainty analysis

The report lists individual arms but omits the explicit factorial contrasts.
Use existing per-identity predictions or re-score validated feature caches with
the exact saved models; do not regenerate features or train to recover a table.
Confirm every identity/regime has all five expected draws (and one all-view
record), not an accidental mean over whichever draws survived.

For both regimes and both policies, compute:

- Mining simple effects: B10−B00 and B11−B01.
- Agreement simple effects: B01−B00 and B11−B10.
- Average mining effect: half the sum of the two mining effects.
- Average agreement effect: half the sum of the two agreement effects.
- Interaction: B11−B10−B01+B00.

Compute contrasts within identity; average the five draws within each identity
before inference. Use the configured 5,000 paired identity bootstrap samples,
with 95% descriptive intervals on these development analyses. Reuse bootstrap
indices across contrasts and preserve regime/draw/arm pairing. Report draw-to-
draw variation separately; five draws do not multiply the number of molecules.
Reproduce the published arm means to their displayed precision and reconcile
discrepancies before writing conclusions. Missing/invalid caches are an evidence
issue, not permission to choose a different convenient subset.

Report win/tie/loss identity counts and how many training query/regime samples
actually differed under same-formula mining, if recoverable without fitting.
An unchanged intervention or tiny changed subset limits the tested hypothesis.
Do not call a nonsignificant interaction proof of independence, or small negative
point estimates proof that these methods always hurt.

From existing D2 predictions, add paired intervals for A/H2 count-policy
differences and A–H2 ordering. The optional fixed-candidate D2 isolation study
may remain explicitly unperformed; do not describe its result as known. No
additional feature/mass-window/count-policy search belongs in this wrap-up.

## 6. Resources and efficient execution

Use the remaining original EXP004 budget, not a fresh full allowance. Reconcile
all recorded jobs first, including diagnostic jobs omitted from the report's
short job list. The reported 2:20:38 is job-wall time, not established total GPU
allocation-hours. Query `sacct` receipts for elapsed/allocated CPUs/GPUs, include
failed/cancelled jobs once, and do not double-count array/job-step rows.

Wrap-up ceilings are the minimum of remaining original budget and **2 local
H100 GPU-hours / 8 summed job-wall-hours / 5 GiB incremental disk**. Keep the
original eight aggregate CPU workers, 48 GiB/job, one H100, no A6000. No Kaggle
allocation or new model/data download is needed. Prefer CPU metadata analysis
and cached predictions; schedule new NP encoder/features only after profiling
a small already-exposed subset and reserving enough remaining budget.

Store resolved wrap-up paths/budgets/seeds in a separate
`configs/wrapup.yaml` before new diagnostic outcomes. Do not edit the frozen
scientific config to make stale runtime status fields appear current; describe
actual execution state in STATUS/receipts and flag that historical discrepancy.
This handoff sets bounds; the executor must implement/validate any new CLI rather
than invoke an invented stage in the original runner.

Use the existing watcher where usable; make a local repair only if necessary.
Poll compact job state, inspect targeted failure logs and resume validated
shards. No repeated full-document/model-context reads or routine chat updates.
Do not occupy an H100 for purely CPU analysis. If a remaining-budget shortfall
prevents a required diagnostic, finish all independent corrections and report
the exact uncompleted item rather than silently declaring everything complete.

## 7. W4 — correct the scientific record and close out

New artifacts (compact tracked summaries, private row-level counterparts):

- `manifests/wrapup/input_snapshot.json` and a final wrap-up receipt.
- `tables/wrapup/failure_taxonomy.csv`, `failure_bucket_transitions.csv`, and
  source-policy/candidate-survival diagnostics.
- `tables/wrapup/np_overlap.csv`, plus NP metrics/exclusion evidence or a proved
  zero-eligibility result.
- `tables/wrapup/factorial_effects.csv`, paired count effects and draw coverage.
- `manifests/wrapup/resources.json` with reconciled old/new job receipts and use.

Update `reports/REPORT.md` and `reports/SHORT_REPORT.md` with a dated correction
note linking the original revision and new artifacts. Preserve original model
means and the no-selection decision if validated. Replace the unsupported claim
that all 142 failures are mass errors; distinguish source eligibility and other
stages from true mass-filter misses. Correct the NP explanation with actual set
counts. Keep conditional/oracle MRR denominators explicit, and never present
oracle-removal gains as achieved accuracy.

Update `STATUS.md`, append `DECISIONS.md` and the experiment ledger, and append
a correction to `../../docs/COMMUNITY_INSIGHTS.md` identifying its earlier
142-mass-window statement as superseded. Preserve historical source claims.
Root status needs only a concise completion pointer and final resource total.

Run focused consequential tests plus the combined existing/scoped suite:

```bash
PYTHONPATH="$PWD/experiments/exp004:$PWD" .venv/bin/python -m pytest -q tests experiments/exp004/tests
```

Use the appropriate pinned scientific environment for any tests the test-only
environment cannot execute, recording outcomes and explicit skips. Verify all
aggregate numbers against saved evidence, original model/selection/cohort hashes
unchanged, EXP004 confirmation still unopened, and zero new fit/submission.
Inspect terminal states for owned jobs. Review staged files for private artifacts
and credentials, commit only your changes, and report the commit. There is no
configured remote backup; do not create one without an authorized destination.

Completion means the diagnostic gaps are resolved or precisely evidenced as
blocked, the record is corrected, and the original no-promotion outcome remains
unmodified unless explicitly marked invalid by a demonstrated defect. Final
response should link the short report and state corrected failure counts, NP
eligibility/results, factorial conclusion, resource use and commit. No request
for permission to submit: the failed gate already determines that no submission
belongs to this wrap-up.
