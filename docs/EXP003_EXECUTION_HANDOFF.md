# Experiment 003 — deployment-consistent reranking and faster analogue retrieval

Prepared 19 September 2026. This document is an execution specification for the
next agent. No EXP003 implementation, training, evaluation, or submission has
been performed by the preparing agent.

## 1. Objective and authorization

Answer this question:

> Does fitting our own reranker improve performance when training, local
> evaluation, and Kaggle share the same candidate/feature/inference implementation?

Make iteration materially faster by optimizing the measured analogue-search
bottleneck. Preserve predictions for the engineering control; evaluate any
semantic change as a separate scientific intervention.

The user asked for this handoff after accepting EXP002 as finished and requesting
the next stage. They previously authorized training, scheduled CPU/GPU work,
private Kaggle packaging/execution, and additional scientific submissions for
the project. This document itself is not an instruction to launch work in the
preparing task. When assigned execution by the user, carry out this bounded plan
using the existing project authorization, including gated submissions. Historical
EXP001 no-training/no-submission rules and EXP002 per-experiment submission limits
do not redefine this new experiment. Do not ask again for routine authorized work.

No public notebook/dataset publication, purchases, account/legal enrollment,
messages to other people, or unrelated changes are requested. No subagents are
requested; follow the active platform's delegation rules.

Read repository `AGENTS.md` and preserve it. User instructions take precedence.
Keep the work local and precise, with thin shell launchers and Python logic.

## 2. Starting repository and artifacts

Repository root:

```text
/mnt/weka/mbedrosian/code/enveda-casmi-2026/CASMI_Experiment_001
```

Equivalent user-facing root:
`/home/mbedrosian/code/enveda-casmi-2026/CASMI_Experiment_001`.
The parent directory is not a Git repository. Do not initialize another repo.

EXP002 final results commit: `6497c7f365af9f918e522690b28aa701d7fafb83`.
This handoff is on `plan/003-deployment-consistent-reranking-20260919` in a later
documentation commit. Create a unique execution branch from the handoff commit,
for example `exp/003-shared-inference-20260919`. Do not reset historical branches.

Unrelated untracked files at preparation: `slurm-271403.out` and
`slurm-271452.out`. Leave them untouched. No Git remote is configured at
preparation; local commits are not a remote backup.

Read these first:

- `reports/EXP002_REPORT.md`, with the interpretation corrections in section 3.
- `docs/EXP002_STATUS.md`; its lower sections are historical, not current state.
- `manifests/exp002/{training_full,development_evaluation,confirmation_evaluation}.json`.
- `manifests/exp002/{input_snapshot,splits,assets,encoder_logits,package}.json`.
- `casmi_exp002/{run,provider,reference,spectral,fragment,v2_features,wrapup}.py`.
- `casmi_exp001/analogue.py`, for encoder preprocessing/model implementation.
- The original and compiled Kaggle notebooks listed below.

Original full baseline is preserved at commit
`ec8487169405a226242fd7a3b99eaa34fe92347c`, tag
`exp001-full-baseline-v2-ec84871`. Current `kaggle_submission/` is the no-analogue
ablation, not the full baseline.

EXP002 deployment directories:

```text
kaggle_submission_exp002/exp002_p1_trained_ranker.ipynb
kaggle_submission_exp002_wrapup_compiled/exp002_wrapup_compiled_reranker.ipynb
```

Original EXP002 model directory:

```text
/mnt/weka/mbedrosian/data/enveda-casmi-2026/CASMI_Experiment_002/models
```

| Frozen artifact | SHA-256 |
| --- | --- |
| `full_hard_negative.joblib` | `965f1f8005fbe293d86e404ea70abff698a93008218eb2b02fbf84c5a81fec97` |
| `full_uniform.joblib` | `47f25ea32d85fae1eb696b4ebe9f069f9ffac24fc76ab191f5ae7c2fb9d69a66` |
| `author_derived.joblib` | `0e250528200f1bf73ca9f0b73c505b59d4cd1db214ff0ece6377e1e0762f87d5` |

Frozen encoder: existing
`data/external/public_analogue/2026-09-17/fp_model/fp_model_s2.pt`, SHA-256
`d193f7ef1489b3a5605baa03c980722208667c67656adf2481238d0c38365147`.
Its 6,930 selected fingerprint indices and deployed COCONUT asset must remain
pinned. Verify all hashes before loading. Do not substitute the other COCONUT
snapshot from the older coverage study or glob-load additional checkpoints.

Reuse `.uv-analogue/bin/python` for scientific/model work and
`.venv/bin/python -m pytest` / `.venv/bin/kaggle` for existing tests/CLI. These
environments have different Python/package versions; inspect rather than assume.
Record a new environment freeze without silently upgrading the pinned stack.

## 3. What EXP002 actually established

Submission listing was verified on 2026-09-19:

| Submission | System | Public MRR@25 | Recorded visible notebook time |
| --- | --- | ---: | ---: |
| 56300153 | EXP001 full author-derived baseline | 0.296 | 3,328 s |
| 56304995 | EXP001 without analogue evidence | 0.280 | 734 s |
| 56326260 | EXP002 frozen trained ranker | 0.265 | 5,976 s |
| 56332375 | EXP002 compiled scorer control | 0.265 | 3,333 s |

All were COMPLETE. Recheck before submissions. These visible runtimes are not
matched-hardware benchmarks, queue durations, or hidden-evaluation timings.

EXP002 used 2,048 training, 256 development, 512 confirmation identities. Only
790 training identities supplied positive/negative pairs: 33,150 candidate rows
across two regimes, not 33,150 independent molecules. Encoder weights stayed frozen.

Confirmation R2 MRR: raw fingerprint 0.371140, author 0.351652, selected trained
ranker 0.390111. Trained-minus-raw was +0.018971 with paired 95% CI
[0.008687, 0.029705]. Trained-minus-author was +0.038459 with CI
[0.024712, 0.052543]. R1 approximately matched the author. Hard versus uniform
was -0.000023 on R2 confirmation, CI [-0.005253, 0.005146]. Hard mining is not a
confirmed improvement; do not add another mining sweep.

The compiled tree scorer matched complete ranks on 64 engineering queries,
reducing scorer time from 263.28 s to 0.131 s after 2.56 s compilation. Probability
error was at most 1.39e-17. Both visible CSV hashes equal
`a79c96c8de74f4984dcf4a90e8c8925a2e077523a60b35fbe127a37a4b82bc71`.
That is exact visible-output evidence; matching hidden public scores alone does
not prove every hidden ranked list is identical.

Corrections to carry forward:

- Observed notebook runtime fell 44%, about 1.79x faster. The report's phrase
  "not an end-to-end optimization" understates that measured improvement.
- The report infers a direct-library-heavy deployment mixture from the dummy
  file. That inference is unsupported. The host confirmed public scoring uses
  hidden data; dummy matches do not reveal the hidden novelty-class mixture.
- Only 232/512 confirmation answers reached ranking. The remaining 280 comprise
  133 nonempty lists missing the answer, 106 conversion failures, and 41 empty
  windows. This is pipeline survival, not a measurement of pure catalog absence.
- A development audit found 254 notebook-supported groups versus 223 locally
  supported, a difference of 31. This combines adduct-table and all-view-policy
  differences; it does not isolate one root cause. Four groups mix notebook-valid
  and invalid views. The audit did not implement or score a repair.
- Both Kaggle logs say the fingerprint model ran on CPU. Requesting `NvidiaTeslaT4`
  did not establish actual GPU inference. Diagnose runtime/device/image selection.
- Local training versus deployment parity is not yet established. The second
  scored run only tested acceleration, not the cause of the accuracy regression.

Verified engineering evidence lives under:

```text
/mnt/weka/mbedrosian/data/enveda-casmi-2026/CASMI_Experiment_002/wrapup/fixture-271934/profile.json
/mnt/weka/mbedrosian/data/enveda-casmi-2026/CASMI_Experiment_002/wrapup/ranker-parity-271937/ranker_parity.json
/mnt/weka/mbedrosian/data/enveda-casmi-2026/CASMI_Experiment_002/wrapup/adduct-parity-271944/adduct_parity.json
```

64-query stage totals: analogue 445.17 s, CPU encoder 104.53 s, fragmentation
43.94 s, direct search 8.75 s, feature construction 2.99 s, original portable
scorer 323.97 s. Analogue search dominates after compilation. Do not spend another
scored submission proving the compiled scorer again.

## 4. Experiment namespace, defaults, and scope

Create `configs/exp003.yaml`, `manifests/exp003/`, `tables/exp003/`,
`docs/EXP003_STATUS.md`, `reports/EXP003_REPORT.md`, and ignored `runs/exp003/`.
New bulky artifacts belong under
`/mnt/weka/mbedrosian/data/enveda-casmi-2026/CASMI_Experiment_003`.
Do not overwrite EXP001/002 manifests, caches, cohorts, reports or model bytes.

Commit an executable config and finalized protocol before predictive comparisons.
The following are proposed EXP003 defaults, not completed measurements:

| Setting | Default |
| --- | --- |
| Seed / namespace | `20260919` / `exp003-shared-inference-v1` |
| Engineering parity fixture | 64 old-development queries, deterministic selection |
| Visible runtime benchmark | All available dummy groups; compare the same input both ways |
| Training identities | Reuse original EXP002 training assignment, regenerated features |
| Fresh development / confirmation targets | 256 / 512 identities |
| New fitted model | One uniform-negative HGB, original hyperparameters/weighting |
| CPU workers / RAM / local GPUs | <=8 / 48 GiB / <=1 H100 at once |
| Initial local GPU / job-hour caps | 8 GPU-hours / 24 aggregate allocated job-hours |
| Initial Kaggle GPU budget | 6 aggregate GPU-hours, including hidden reruns if allocated |
| Incremental disk / downloads / free headroom | 25 GiB / 5 GiB / 15 GiB |
| Per-job walltime | <=4 hours with checkpoint/resume |
| Scientific submissions | At most two: shared author control and selected project model |
| Runtime target | <1,200 seconds on the fixed approximately 400-group fixture |
| Bootstrap | 2,000 paired identity resamples, 95%, fixed seed |

The runtime target is a testable engineering objective, not an expected result or
permission to remove expensive evidence. If it is missed, report the measured
speed/accuracy outcome rather than hiding the miss or expanding work indefinitely.
Source availability, hardware and identity merges may reduce cohort sizes. Record
such decisions before scored outcomes; never replenish based on answer survival.

Keep the existing catalog sources, encoder checkpoint, 25 feature meanings,
10 ppm window / 30 ppm empty-window fallback, 80 analogues, +/-200 Da analogue
window, exponent 3, and all four evidence channels initially. Normalization and
representation repairs can legitimately change membership; quantify those as
semantic changes rather than calling the candidate lists historically identical.

No encoder fine-tuning/ensembling, new catalogs, generator, new agreement features,
mass-window sweep, confidence gate, or broad HGB search in this experiment.

## 5. Implement one shared inference path and prove its contracts

Use the smallest shared Python implementation that both local feature generation
and the offline notebook consume. A hash-pinned bundled module is sufficient;
do not build a new framework. Do not maintain separate manually transcribed
copies. Notebook packaging must import/embed the exact shared implementation.
Keep model loading, permitted reference masks and environment setup explicit.

Before editing, trace spectra -> view selection -> neutral mass -> candidate
representations -> encoder/direct/analogue/fragment evidence -> 25 features ->
model score -> scored-identity ranking. Document every intentional difference
between a historical implementation and the new shared one.

Required contracts:

1. **Query identity and metadata alignment.** A scoring query is a molecule group.
   Empty/invalid views must be filtered together with their metadata. Stable row
   order and view limits are part of the frozen configuration.
2. **Adduct conversion.** Verify the official ten test adducts with round trips.
   Reuse supported valid views instead of dropping a group because one view
   fails. Explicitly specify which views enter mass estimation and each evidence
   channel. Groups with no usable views remain in evaluation as zero credit.
   Do not copy questionable additional ions such as `[M-2H]-` blindly.
3. **View fusion.** Freeze one physically interpretable policy before fitting.
   Audit existing pooled peaks, first-view adduct/instrument metadata, merged
   collision energy and mixed polarity. Never attach a synthetic peak list to
   incompatible metadata silently. If heterogeneous fusion is changed, record
   it as a semantic intervention and apply it to all shared-path arms.
4. **Scored identity and representatives.** Use the documented RDKit 2026.03.3
   tautomer-canonicalization -> InChIKey first-block rule. The release's auxiliary
   `inchikey14` is not an unquestioned scoring oracle. Verify identity -> emitted
   SMILES -> identity round trips. Keep one deterministic representative and
   compute fingerprint/mass from that exact representation. No stale bit rows.
5. **Candidates.** Build structure availability independently of R2 spectral
   exclusion. Apply source-eligibility masks before deciding whether the tight
   mass window is empty. Fallback uses permitted metadata only. No answer
   injection, label mass/formula, source-answer flag or hidden membership router.
6. **References.** Apply identity/source/content-copy exclusions before retrieval,
   representative selection and derived caches. Preserve richest-spectrum and
   tie semantics. Candidate structures may remain even when their spectra are
   excluded. Cache keys must capture masks/regime/fold as well as asset hashes.
7. **Features and ranking.** Exactly 25 documented columns, finite values, and
   full-list relative ranks/maxima/z-scores before negative sampling. Stable
   scored-identity tie-breaking for features/final outputs, with input ordered
   consistently. No arbitrary truncation/padding from a 31-feature archive.
8. **Serving.** Use exact fitted bytes or their validated numerical export; never
   fit in the notebook. Check model/schema/encoder/bit-index/catalog hashes and
   serialization/runtime compatibility. Fail explicitly on missing channels.

Separate three comparisons in the evidence:

- Historical -> shared path: semantic differences are expected and quantified.
- Shared local -> shared notebook: candidates/features/ranks must agree using
  identical assets, views, reference masks and model.
- Shared slow -> shared accelerated: this is the output-preservation control.

For each, save per-query candidate counts, identity overlap, per-column feature
errors, score errors, complete ranks, final top-25 identity lists, and durations.
Use fixed tolerances (initial float32 features: atol=rtol=1e-6) and investigate
all ranking changes. Equal width or close probability outputs is not end-to-end
parity. If CPU/GPU numerics change ranks, report that separately and evaluate it
as a prediction change; do not relax a tolerance after seeing desired scores.

## 6. Fresh evaluation and exposure accounting

Recompute the exclusion universe under the shared identity rule. Exclude every
EXP001/002 training, development, confirmation, bridge, pilot and manually
inspected query identity from the new development/confirmation cohorts, including
any new identity collisions after normalization. Preserve provenance of the
blacklist. Historical occurrence solely as an unlabeled catalog candidate or
reference is a different exposure category; document it rather than treating the
entire training corpus as unusable. Public encoder/author training exposure
remains unknown and must be disclosed.

Reuse the original EXP002 training assignment for the new fit to avoid confounding
pipeline changes with a larger training cohort. Regenerate its features; do not
reuse old rows whose semantics changed. Normalize/deduplicate assignments and
record any reduced counts. Retain originally untrainable identities in the
accounting; changed support is an outcome of the new pipeline, not permission to
choose easier replacements. Never fit on old or fresh confirmation identities.

Before predictions, inventory remaining sources, instrument families, test-adduct
availability, permitted observed mass, and view counts. Use deterministic SHA-256
sampling, not Python `hash()`. Prefer a test-like cohort using documented timsTOF
and relevant natural-product source metadata where available. Do not define
natural-product eligibility by membership in the candidate catalog or whether
the answer survives retrieval.

The test-like population may be too small after prior exposure exclusions. If
so, before fitting/scoring, freeze a broader instrument-stratified primary cohort
and a separately reported test-like subset. Give exact counts and limitations.
Do not force 256/512 by duplicating identities, silently relaxing eligibility,
or adaptively adding successful queries. Do not claim guaranteed CV/LB agreement.

Freeze source/view grouping, eligibility, stratification, sampling order and
assignment hashes before development scoring. Select development first and seal
confirmation metadata/labels from predictive work until selection is frozen.

Evaluate the same identities under two reference regimes:

- **R1:** exclude query-source spectra and exact content copies; independent
  other-source exact-identity reference spectra are intentionally allowed.
- **R2:** additionally remove every fresh development/confirmation identity's
  spectra across all sources. During training, use identity-fold exclusions and
  remove all fresh evaluation identities from reference spectra in both regimes.

Use identical candidates across model arms and R1/R2; only permitted spectral
reference evidence changes between regimes. Report R1 actual-reference-present
subsets as diagnostics, without treating R1 as proof of exact-reference presence.
Source exclusion is a validation control; hidden deployment uses all legitimate
public references and cannot know a query's hidden novelty class.

Report overall and conditional MRR@25, Hit@1/5/10/25, candidate counts, and these
failure stages separately: metadata/view support, full-catalog answer presence,
post-source/mass-filter presence, scorer-input presence, top-25 presence. Labels
may be used for these post-hoc diagnostics but must not influence inference.
Check overall MRR = survival fraction x conditional MRR. Preserve all declared
query denominators, including failures. Do not equate candidate absence with
genuine Class 3 novelty or infer class proportions from leaderboard probes.

## 7. Fixed comparison arms and fitting

All arms below use the exact same shared candidates/features:

| Arm | Artifact / purpose |
| --- | --- |
| F | Raw frozen-encoder fingerprint-dot ranking; no fitted reranker |
| A | Frozen EXP002 author-derived model; deployment reference |
| H2 | Frozen EXP002 hard-negative model; tests the existing model with aligned inference |
| U2 | Frozen EXP002 uniform model; diagnostic control for the new uniform fit |
| U3 | One new uniform-negative model fitted on regenerated shared-path training features |

U2 is an inexpensive extra control: U3 vs H2 alone would confound pipeline changes
with the change from hard to uniform sampling. Only H2/U3 are candidate project
deployments. U2/F are diagnostic references, not extra selection opportunities.
A's archive exposure is unknown; the saved A is not necessarily byte-identical
to the historical stochastic author fit producing public 0.296.

Fit U3 with original EXP002 HGB settings: log-loss, learning rate .03, 500
iterations, 31 leaves, depth 6, min leaf 80, L2 1, no early stopping or automatic
class weights. Keep the original model/negative-sampling seed 20260918 for this
matched refit; use 20260919 for the new cohort/bootstrap. Record both roles.

Use up to 32 uniform wrong candidates without replacement, only when a positive
and at least one negative naturally survive. Features are computed before
sampling. Per query/regime positive weight totals .5 and negative weight totals
.5; identity total weight is 1 across usable R1/R2 regimes, split equally when
both exist. Record trainable identities, query/regimes, positive/negative rows,
skip reasons and sampling hashes. No mining, architecture sweep or seed ensemble.

Changing the pipeline may change trainable identities/negative lists even with
the same assignment and seed. U3-U2 measures that combined refit effect; do not
claim a pure causal effect of one feature without a further controlled ablation.

## 8. Selection, confirmation, and interpretation

Preregister gates before development outcomes. Suggested defaults:

- Candidate H2 or U3: R2 gain >=.010 over both F and A, R1 point loss no worse
  than .010 versus A, and runtime <=1.5x A on the identical shared implementation.
- Select the eligible H2/U3 with highest R2 MRR. Within .002, prefer frozen H2.
  If neither qualifies, stop predictive work with a negative result and leave
  fresh confirmation sealed. Engineering/runtime deliverables still matter.
- Freeze model bytes, code, assets, shared semantics and all thresholds before
  opening confirmation. Evaluate the selected T, A and F once. U2-U3 may be
  included as a predeclared diagnostic without changing the selection afterward.
- Confirmation: T-F and T-A R2 point gains >=.010, each paired 95% lower bound
  >0; R1 T-A paired lower bound >-.010; all integrity/parity checks pass.
- Bootstrap by identity, paired across arms, never by spectrum. R1/R2 outcomes
  on the same identities are dependent. Do not present several contrasts as
  independent discoveries or tune an unknown class mixture from their scores.

If eligibility or metadata inventory requires different defaults, commit the
change and rationale before observing predictions. Once development is opened,
do not relax gates or enlarge the cohort to obtain significance. No refit on
development/confirmation after the lock. A serious bug discovered after opening
confirmation invalidates that use of the holdout; preserve evidence and explain
the limitation rather than silently reusing it as untouched confirmation.

## 9. Runtime objective: accelerate the measured expensive work

Keep compiled HGB traversal. Profile the shared implementation on the same
64-query engineering fixture, then the full dummy fixture. Record cold setup,
JIT, warm per-stage costs, device, thread limits, CPU/GPU utilization and peak RAM.
Benchmark both implementations on the same allocation, not an H100 server
against a historical Kaggle CPU run. A 64-query extrapolation is not a measured
400-query runtime.

Prioritize exact operations:

1. Clean each eligible reference once; reuse packed/concatenated clean arrays.
2. Index masses and cache allowed representative rows with exclusion-aware keys.
3. Reuse bounded fragmentation workers and immutable fragment-mass caches.
4. Batch encoder work with verified metadata alignment; diagnose actual GPU use.
5. Remove repeated Python/dictionary construction and repeated allocation where
   profiling shows cost. Keep all reductions and ties deterministic.

Preserve full analogue search membership/score semantics and all feature channels.
An approximate index, analogue shortlist, candidate cap or direct-hit early exit
can change ranks and is outside the speed-only control. If exact changes cannot
meet 20 minutes, report the achieved runtime and propose that trade-off as later
work rather than silently introducing it.

Cache provenance includes release hash, canonical identity mapping/representative
selection, fingerprint bits, model, shared code, preprocessing, reference masks,
regime/fold, and numerical environment. Resume only compatible complete artifacts.

Use Slurm (`research_cpu` for CPU; `research` with an H100 for encoder work).
Avoid holding a GPU through hours of CPU-only features. Limit total threads,
workers and BLAS pools to the allocation. No A6000 use. Count failures and
reservations, not just successful kernel compute. Stop at recorded resource caps
with a useful partial/negative result if no bounded path remains.

## 10. Tests and deployment checks

Run `pytest` using the established environment after normal code changes:

```bash
.venv/bin/python -m pytest -q tests
```

The last historical result was 91 tests and 10 subtests passing; it does not
validate EXP003 changes. Add focused tests for label-free inference, deliberate
reference leakage, mixed/empty view alignment, adduct round trips, normalization
and candidate deduplication, feature order, tied scores, full-list negative
sampling, zero-credit failures, paired aggregation and cache invalidation.

Verify exact shared module hashes in local and notebook artifacts. For numerical
export, compare sklearn and portable/compiled outputs on real development feature
rows, then compare complete ranking and end-to-end fixture outputs. Preserve
separate reports for semantic corrections versus acceleration parity.

Kaggle packaging uses a new private EXP003 slug/directory and private model/code
dataset as needed. Pin the shared module, model, catalog mappings and dependencies;
do not rerun local fit inside Kaggle. Use competition attachments for original
competition files. Read hidden rows dynamically, never hard-code 400 IDs.

The previous notebook metadata requested a T4 but inference logged CPU. Check
supported CLI/API machine shapes and the pinned container's Torch/CUDA build.
Log CUDA availability/device and fail early when a GPU-required run gets CPU.
A consciously chosen CPU deployment is acceptable only with measured runtime
and explicit documentation. Do not claim the GPU was used because it was requested.

Before submitting: exact expected molecule ID set/order, one row per molecule,
parseable nonempty lists <=25, deduplicated by scored identity, logged fallback
count and CSV hash. Avoid dummy padding to exactly 25 guesses.

## 11. Kaggle scientific comparison and budget

At most two scored submissions: frozen A through the shared deployed path and
the selected project model through that same path. This makes the public
comparison less confounded by old notebook differences. Submit only after local
gates and deployment checks; use fewer if no justified project candidate exists.

Preregister both model/source hashes and intended comparison before submitting
either. Do not use the first public score to change the second model, weights,
feature pipeline or acceptance thresholds. Keep 0.296/0.280 historical baselines
as context; A's new shared-path score is the matched deployment comparator.

Infrastructure-only runs are non-submitting. Do not submit identical-output
speed controls again. A completed notebook does not automatically submit. Capture
the server-issued slug, exact version, output and status; an API may normalize a
requested slug. Check pending submissions before retrying ambiguous requests.

Command pattern, to fill with verified values rather than execute literally:

```bash
.venv/bin/kaggle kernels push -p EXP003_NOTEBOOK_DIR --accelerator VERIFIED_MACHINE_SHAPE -t 14400
.venv/bin/kaggle kernels status OWNER/SERVER_ISSUED_SLUG
.venv/bin/kaggle kernels logs OWNER/SERVER_ISSUED_SLUG
.venv/bin/kaggle kernels output OWNER/SERVER_ISSUED_SLUG -p runs/exp003/kaggle-EXACT_VERSION
.venv/bin/kaggle competitions submit enveda-CASMI26-molecule-id-mass-spectra -f runs/exp003/kaggle-EXACT_VERSION/submission.csv -k OWNER/SERVER_ISSUED_SLUG -v EXACT_VERSION -m 'EXP003 preregistered shared-pipeline comparison'
.venv/bin/kaggle competitions submissions enveda-CASMI26-molecule-id-mass-spectra
```

Commit notebook and metadata before pushing; record execution commit separately
from the later result commit. Preserve failed attempts. Report public score
deltas descriptively; no per-query hidden labels means no paired hidden confidence
interval can be manufactured. Keep queue time, visible execution and hidden
scoring completion separate. No private-leaderboard generalization claim.

## 12. Stages, outputs, and completion

Implement a small runner or explicit scripts that expose these stages. No
`casmi_exp003.run` currently exists; do not claim the interface below is runnable
until implemented and tested:

```text
preflight -> shared_semantics_audit -> freeze_shared_pipeline
-> inventory_and_split -> engineering_parity -> runtime_benchmark
-> training_features -> fit_U3 -> development -> freeze_selection
-> confirmation -> package_and_parity -> scientific_submissions -> report
```

Reorder independent engineering/inventory work when useful, but freeze eligibility
before predictive outcomes and freeze selection before confirmation. Produce
real checkpoints and saved models, not only an implementation plan. Do not let
optional runtime tuning postpone a scientifically valid negative conclusion.

Required outputs:

- Config with frozen cohort rules, semantics, assets, seeds, thresholds, budgets.
- Input/split/exclusion and cache provenance manifests, with exact paths/hashes.
- Semantic audit separating measured defects, intentional controls and unknowns.
- Shared-path local/notebook parity report and independent acceleration report.
- Stage runtime table with actual device; measured full-fixture time and target miss/hit.
- U3 artifact and effective training/negative-sampling counts.
- All-arm development table, frozen selection, and one confirmation comparison
  if eligible; unsupported denominators and per-stage coverage decomposition.
- Append-only run/submission ledger, including every failure and negative score.
- `reports/EXP003_REPORT.md` with a concrete decision and reproduction commands.

Keep row-level data/models in Weka and track compact evidence/code/config/docs.
Update `docs/EXP003_STATUS.md` after each stage and at least every 60 active
minutes, with job IDs, actual budget usage, uncertainty, and exact next command.
Add a pointer in the general status rather than rewriting EXP002's completed
history. Finish/cancel owned jobs or explicitly hand off monitoring. Run required
tests, verify report numbers against saved outputs, inspect staged files, and
commit only your work. State whether a remote backup actually exists.

The final decision must distinguish:

1. Whether shared inference fixed measured semantic mismatches.
2. Whether exact acceleration improved runtime and reached the target.
3. Whether a project ranker beat the shared author control on fresh local evidence.
4. Whether that direction transferred to the public comparison.

If local improvement still fails publicly, keep the stronger deployed baseline
and identify the remaining domain/exposure uncertainty. If learning fails locally,
save the negative result and use coverage/domain evidence to choose a later
experiment. Do not broaden EXP003 into catalog expansion or encoder training
after seeing a disappointing outcome.

## 13. First actions for the receiving agent

```bash
cd /mnt/weka/mbedrosian/code/enveda-casmi-2026/CASMI_Experiment_001
git status --short
git log -5 --oneline
git remote -v
squeue -u mbedrosian
.venv/bin/kaggle competitions submissions enveda-CASMI26-molecule-id-mass-spectra
```

Then read the sources above, create the execution branch, write/configure the
EXP003 protocol and status, verify assets, and start the shared-semantics audit.
Do not launch new Kaggle inference or refit anything before those initial checks.

Relevant official/community context (recheck current facts when needed):

- Test definition: https://www.kaggle.com/competitions/enveda-CASMI26-molecule-id-mass-spectra/data
- Host correction about hidden public scoring: https://www.kaggle.com/competitions/enveda-CASMI26-molecule-id-mass-spectra/discussion/741404
- CV/LB discussion: https://www.kaggle.com/competitions/enveda-CASMI26-molecule-id-mass-spectra/discussion/741597
- User-supplied community system: https://www.kaggle.com/competitions/enveda-CASMI26-molecule-id-mass-spectra/discussion/741745

The community's encoder ensembles, six agreement features and catalog changes
are later experiment ideas. Their claimed class shares/scores do not set EXP003
selection weights or replace our measured controls.
