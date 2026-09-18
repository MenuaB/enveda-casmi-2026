# Experiment 002 wrap-up: executor handoff

Prepared 2026-09-18. This is an execution specification, not evidence that the
wrap-up has run or succeeded.

## 1. Mission and current user authorization

Finish Experiment 002 by investigating the public-score regression and slow
Kaggle execution, validating deployment parity, and making a bounded number of
additional scientific submissions if the checks support them. Deliver a clear
speed/accuracy decision with reproducible evidence.

The user authorized continuing these steps as Experiment 002 wrap-up, including
more submissions to conclude. They then asked the current agent to **only write
detailed instructions for another agent to perform the work**. The current
agent stopped implementation; the receiving agent should execute this handoff
when the user assigns it to them.

The user's authorization supersedes the original Experiment 002 one-submission
restriction and related old stop rules for this extension. Do not ask again for
routine local work, scheduled compute, necessary private Kaggle notebook/model
uploads, or the additional submissions described here. Preserve the original
protocol/results as historical records. No public publication is requested.

Read `AGENTS.md`, `EXPERIMENT_002.md`, and `docs/EXP002_WRAPUP.md`. User instructions
take precedence. No subagents were requested for this task.

## 2. Workspace and exact starting state

Repository:

```text
/mnt/weka/mbedrosian/code/enveda-casmi-2026/CASMI_Experiment_001
```

The equivalent user-facing path is:
`/home/mbedrosian/code/enveda-casmi-2026/CASMI_Experiment_001`.
The parent directory is not itself a Git repository.

Current branch: `exp/002-wrapup-runtime-parity-20260918`.

Relevant commits:

- `e169831`: completed original training/evaluation/deployment record; immutable
  source of the v7 notebook.
- `9aa076d`: wrap-up authorization, scope, and configuration.
- `9328430`: initial profiling scaffold. **This scaffold has not passed execution.**
- The documentation commit containing this handoff is later; inspect `git log`.

Leave the pre-existing untracked `slurm-271403.out` and `slurm-271452.out` alone.
Do not stash, delete, or commit them. Inspect status and applicable nested
instructions before editing. Stay on the wrap-up branch or create an explicitly
identified continuation branch; do not reset the original experiment.

Environments:

- `.uv-analogue/bin/python`: scientific/model environment, Python 3.12, pinned
  Torch/RDKit/sklearn stack from the original experiment.
- `.venv/bin/python -m pytest`: original repository test environment.
- `.venv/bin/kaggle`: authenticated Kaggle CLI. Never print credential values.
- Do not assume the CLI environment has the same Python version as the model
  environment. Do not upgrade the scientific stack casually.

Bulky output root:
`/mnt/weka/mbedrosian/data/enveda-casmi-2026/CASMI_Experiment_002`.
New wrap-up artifacts belong in its `wrapup/` subdirectory. Original Experiment 1
inputs are reached through the existing repository `data` symlink.

## 3. Actual results already available

Live Kaggle submission listing was checked on 2026-09-18:

| Submission | Notebook version / variant | Public MRR@25 | Recorded time to visible CSV |
| --- | --- | ---: | ---: |
| 56300153 | EXP001 v2, full author-derived system | 0.296 | 3,328 s |
| 56304995 | EXP001 v5, analogue channel disabled | 0.280 | 734 s |
| 56326260 | EXP002 v7, frozen hard-negative ranker | 0.265 | 5,976 s |

All three submissions were COMPLETE. Recheck before new work. Historical report
and submission manifests still describe 56326260 as pending; retain the original
timestamped observation and append a current completion record.

These runtimes are observations from notebook executions, not a matched-hardware
benchmark and not measurements of Kaggle queue latency or hidden scoring time.
The downloaded dummy/visible output is an interface fixture; its apparent
accuracy is not scientific validation.

Original confirmation: 512 identities, 232 correct answers admitted to the ranker.

| Model | R1 MRR@25 | R2 MRR@25 |
| --- | ---: | ---: |
| Raw frozen fingerprint | 0.371140 | 0.371140 |
| Author-derived ranker | 0.427038 | 0.351652 |
| Project uniform-negative ranker | 0.429372 | 0.390134 |
| Project hard-negative ranker | 0.428567 | 0.390111 |

R2 hard-negative minus raw: +0.018971, paired 95% CI [0.008687, 0.029705].
R2 hard-negative minus author: +0.038459, CI [0.024712, 0.052543].
R2 hard-negative minus uniform: -0.000023, CI [-0.005253, 0.005146].
Hard mining's development advantage did not replicate on confirmation.

Only 790 of 2,048 allocated training identities contributed usable positive and
negative pairs: 33,150 rows, 1,580 positives, 31,570 negatives across two regimes.
The encoder was frozen. This was not new encoder training.

Frozen selected model:

```text
/mnt/weka/mbedrosian/data/enveda-casmi-2026/CASMI_Experiment_002/models/full_hard_negative.joblib
SHA-256: 965f1f8005fbe293d86e404ea70abff698a93008218eb2b02fbf84c5a81fec97
```

Author and uniform models are alongside it; hashes/counts are in
`manifests/exp002/training_full.json`. Saved development and confirmation detailed
JSON paths/hashes are in their corresponding evaluation manifests. Their MRR
aggregates were recomputed during review and matched the manifests.

## 4. Runtime finding and incomplete profiling attempt

`runs/exp002/kaggle-output-v7/exp002-p1-frozen-trained-reranker.log` says:

- The fingerprint checkpoint ran **on CPU**.
- Candidate pool construction finished around 274 s (712,199 entries).
- Reference setup finished around 301 s (275,632 representative spectra).
- The 400-query loop wrote the CSV at approximately 5,984 s from worker start;
  the notebook's own total was 5,976 s.

This establishes CPU execution, not the cause of every extra minute. Measure
stage costs before selecting optimizations. The original runtime gate compared
rankers sharing feature costs and merely required <=1.5x the author runtime;
it did not require an end-to-end speed improvement.

Initial profiling code exists in `casmi_exp002/wrapup.py` and its thin launcher
`scripts/slurm_exp002_wrapup.sh`. Settings are in `configs/exp002_wrapup.yaml`.
It extracts definitions from the immutable notebook, hydrates the actual inputs,
and intends to profile 16 deterministic dummy molecules without scoring labels.

Slurm job **271926 FAILED after 6 seconds** on 8 CPUs / 48 GiB, with no GPU.
It failed before profiling because `native_runtime()` included notebook cell 16,
which is Markdown, in generated Python. The resulting SyntaxError is at line
534 of the generated file. Do not call this a completed profile.

Paths:

```text
/mnt/weka/mbedrosian/data/enveda-casmi-2026/CASMI_Experiment_002/logs/wrapup-271926.out
/mnt/weka/mbedrosian/data/enveda-casmi-2026/CASMI_Experiment_002/logs/wrapup-271926.err
/mnt/weka/mbedrosian/data/enveda-casmi-2026/CASMI_Experiment_002/wrapup/profile-271926/native_runtime.py
```

No job from this wrap-up is running at handoff. No new notebook was pushed, no
model was uploaded, and no additional competition submission was made.

First repair the extraction to select code cells explicitly and verify the
required definitions are present. Compile generated Python without executing
the expensive pipeline. Also verify the inferred `test.parquet` location against
the data manifest; verify asset paths before rerunning. The cache currently uses
only the notebook hash in its filename: bind any retained reusable cache to the
train release, fingerprint indices, catalog and environment hashes too.

The profiler currently uses dummy molecules. Add old/current development
engineering fixtures for scientifically relevant parity checks, especially
mixed-view/adduct cases, large candidate lists, and tied evidence. Do not tune on
confirmation examples. Do not present dummy predictions as held-out accuracy.

## 5. Audit parity in layers; do not assume equal feature width means parity

Keep numerical export parity, feature parity, candidate parity, and end-to-end
rank parity as separate reported checks. The existing report only records a
very small numerical error for exported HGB probabilities on fixed feature rows;
that does not prove spectra-to-predictions equivalence.

Concrete differences requiring measurement:

1. **Adduct/view handling.** `provider.py` converts every view inside one try block;
   a failed conversion drops the whole query. The notebook supports additional
   adducts and takes the median of finite masses. The official hidden test uses
   ten documented adducts, all on timsTOF; training contains more. Therefore the
   106/512 local conversion failures are not an estimate of hidden-test failure.
   Measure mixed valid/invalid groups and report applicability to test metadata.
2. **Fingerprint fusion.** Compare `_stage_encoder_logits()` in `run.py` against
   notebook `model_logits`, `_merge_peaks`, `_logits_from`, and `_logits_raw`.
   Inspect first-view metadata, mixed polarity, synthetic merged-view ion mode,
   ordering of near-duplicate peaks, and empty-view metadata alignment. Local
   training reduces merged ion mode to a sign; the notebook passes its mean.
   Determine actual feature/rank impact on development, without asserting a
   cause of the leaderboard regression before measurement.
3. **Candidate representation.** Local `_candidate_pool()` combines raw COCONUT
   metadata keys with audited P0 identities; notebook pool construction uses
   source `inchikey14` and `normalized_smiles`. Audit tautomer-normalized identity,
   duplicates, mass, fingerprint and representative SMILES consistency. Local
   source exclusions and full deployment references are intentional differences;
   impose identical assets/masks when checking implementation equivalence.
4. **Relative ranks and final ties.** Local `v2_features._rank_norm` uses stable
   mergesort; the notebook uses default `np.argsort`. Local final ranking uses
   identity tie-breaking, the notebook default argsort. All-zero library/analogue
   channels make this relevant. Preserve old results; classify any changed tie
   policy as a semantic repair, not an output-preserving optimization.
5. **Spectral cleaning/search.** Compare exact cleaning, top-peak selection,
   ordering, dtype, shifted matching, reference selection and tie handling.
   Local cleaning caches and notebook on-the-fly cleaning are separate code.
6. **Fragmentation.** Compare generated mass sets, cleaning, ion-mode handling,
   tolerance and explain scores. The notebook creates a multiprocessing pool
   inside each query; profile this overhead separately from fragmentation work.

For confirmation, the observed failure breakdown is 232 answer survivors,
133 nonempty lists without the answer, 106 conversion failures, and 41 empty
windows. Do not label all 280 missing answers as catalog absence.

## 6. Execution sequence

### A. Establish provenance and fix the profiler

Check status, branch, manifest hashes, available resources, and live Kaggle
submission status. Record the execution commit and environment. Repair only the
necessary scaffold issues and commit them before the profiling run.

```bash
cd /mnt/weka/mbedrosian/code/enveda-casmi-2026/CASMI_Experiment_001
git status --short
git log -5 --oneline
squeue -u mbedrosian
.venv/bin/kaggle competitions submissions enveda-CASMI26-molecule-id-mass-spectra
# After repairing and checking the generated code:
sbatch scripts/slurm_exp002_wrapup.sh --stage profile
```

Record job ID, output directory, setup time and per-stage query timings. Separate
JIT warm-up from steady state, and allocations from actual compute. Use exact
same query order and thread limits when comparing timings.

### B. Profile and implement measured performance changes

Measure pool construction, library loading/cleaning, direct matching, analogue
matching, fragmentation, encoder inference, feature construction and HGB scoring.

Candidate optimizations, only if profiling supports them:

- Correct accelerator selection and fail clearly if a GPU-required run gets CPU.
- Precompute immutable cleaned reference spectra once instead of per query.
- Reuse a bounded fragmentation worker pool; cache masses for repeated SMILES.
- Batch encoder inference while retaining exact view/metadata alignment.
- Cache immutable candidate fingerprints and reference indices with provenance.
- Compile the portable numerical tree scorer if it is a measured bottleneck.

Avoid candidate caps, wider/narrower mass windows, disabled channels, new models,
and changed fusion weights in the acceleration control. Those change predictions
and must be separate scientific variants. Do not run GPU allocations for long
CPU-only stages. Keep total thread/worker usage within the scheduler allocation.

### C. Validate acceleration, then specify any semantic repair

For a deterministic 64-query engineering fixture, compare preserved and accelerated
implementations using identical candidates and evidence. Save candidate and ranked
identity lists, feature differences by column, score differences, output hashes,
and stage timings. Require exact candidate membership and rank-for-rank equality
for an acceleration claim. Configured numerical tolerances are 1e-6 absolute and
relative; investigate any rank changes even when values pass those tolerances.

Use real development/dummy fixtures for engineering evidence. Synthetic tests are
appropriate for tie handling, missing-view alignment and adduct arithmetic, but
are not performance/generalization evidence. Run the repository's required tests:

```bash
.venv/bin/python -m pytest -q tests
```

The original report records 91 tests and 10 subtests passing. That is historical;
the new profiler has not been validated by those results. Add targeted tests for
consequential changes, not boilerplate that mirrors the implementation.

If feature/candidate semantics need repair, name the intervention and compare it
with the accelerated unchanged control on development. Do not silently repair
both sides, refit a model, or call the original confirmation result validation
of a changed deployment pipeline. Preserve selected model bytes unless a new
training experiment is explicitly scoped; prefer an inference-only wrap-up.

### D. Additional submissions: bounded, preregistered, verified

The extension allows **at most two additional scored submissions**. Use fewer
if no justified scientific comparison remains. Infrastructure-only tests must be
non-submitting runs. Do not use a score to select a repair and then claim clean
confirmation of the same repair.

Before each scored variant, append a record stating:

- The question it answers and the comparator submission.
- Exact model, feature, catalog and code hashes; notebook version to be filled
  from the push response.
- What changes and why; whether candidate membership or ranking can change.
- Development results and engineering parity checks, including failures.
- Device, runtime expectation, failure/stop conditions and budget remaining.

A sensible first scored comparison is the frozen trained model with a concrete,
validated deployment-parity repair, after acceleration is verified. A second may
isolate a remaining factor or provide a matched implementation of the author
control. Choose the exact variants from the audit evidence, not an arbitrary
ensemble or community parameter sweep. If there is no defensible repair, close
with the negative result and validated runtime work instead of filling a quota.

Use new wrap-up notebook directories/slugs so original v7 remains reviewable.
Inspect ownership before reusing a slug. Upload only necessary private artifacts;
attach original competition data through Kaggle, not redistributed raw files.
Model loading must fail on missing/mismatched assets; no silent channel omission,
feature padding/truncation or accidental glob-based checkpoint ensembling.

The installed CLI passes `--accelerator` directly as the API machine-shape value.
The earlier generic `--accelerator GPU` did not result in observed GPU inference.
Verify a supported exact machine shape before pushing (do not assume a flag name
is sufficient). Log `torch.cuda.is_available()`, device name and CPU thread count.
Keep offline inference and private notebook settings explicit. Confirm runtime
and serialization compatibility before consuming a scored submission.

Command pattern (replace placeholders only with verified values):

```bash
.venv/bin/kaggle kernels push -p WRAPUP_NOTEBOOK_DIR --accelerator VERIFIED_MACHINE_SHAPE -t 14400
.venv/bin/kaggle kernels status OWNER/WRAPUP_SLUG
.venv/bin/kaggle kernels logs OWNER/WRAPUP_SLUG
.venv/bin/kaggle kernels output OWNER/WRAPUP_SLUG -p runs/exp002/wrapup-kaggle-EXACT_VERSION
.venv/bin/kaggle competitions submit enveda-CASMI26-molecule-id-mass-spectra -f runs/exp002/wrapup-kaggle-EXACT_VERSION/submission.csv -k OWNER/WRAPUP_SLUG -v EXACT_VERSION -m 'EXP002 wrap-up: preregistered comparison description'
.venv/bin/kaggle competitions submissions enveda-CASMI26-molecule-id-mass-spectra
```

Commit the exact notebook and metadata before push. Capture the push response;
never guess the completed version. Before submit, validate exact sample ID
coverage/order, parseable nonempty predictions, <=25 candidates, scorer-identity
deduplication and declared fallback counts. No hard-coded 400-row assertion for
hidden inference. Notebook COMPLETE is not competition submission COMPLETE.
After an ambiguous submit response, inspect submissions before retrying.

Keep queue, visible execution and hidden scoring durations distinct. Do not
claim a faster hidden run from visible-output time alone. Do not extrapolate
public scores to private leaderboard performance.

## 7. Scope and resources

Initial extension caps are in `configs/exp002_wrapup.yaml`: one local H100 at a
time, <=8 CPU workers, 48 GiB RAM, 4 local GPU-hours, 12 local job-hours,
4 Kaggle GPU-hours and 10 GiB extra artifacts. Respect the exclusion of A6000.
Count failed allocations and actual notebook attempts. The only extension usage
so far is the failed 6-second CPU job 271926. No new Kaggle allocation was made.

No catalog expansion, encoder training, broad hyperparameter search, new
confirmation tuning, or unrelated pipeline redesign belongs to this wrap-up.
If a larger research change becomes necessary, identify it as the next experiment
instead of redefining EXP002 after seeing outcomes.

## 8. Community evidence: useful context, not established causal evidence

The user requested this discussion be read:
https://www.kaggle.com/competitions/enveda-CASMI26-molecule-id-mass-spectra/discussion/741745

Its author reports 0.339. The downloaded associated notebook includes encoder
ensembling, six evidence-agreement features, 4 seeds x 2 regime-weight settings,
8.5 ppm filtering, 100 analogues and similarity power 4. It also caps candidates
at 80, defaults ChEBI/LIPID MAPS off, and does not visibly implement the separate
confidence-gating stage advertised in the prose. It has not been reproduced by
us. Do not treat the title's rank or score as independently verified current facts.

Other relevant primary sources:

- Official test metadata/adduct scope:
  https://www.kaggle.com/competitions/enveda-CASMI26-molecule-id-mass-spectra/data
- CV/LB discussion, including cross-library identity leakage and speculative
  class-share estimates:
  https://www.kaggle.com/competitions/enveda-CASMI26-molecule-id-mass-spectra/discussion/741597
- Candidate dilution and MRR trade-offs:
  https://www.kaggle.com/competitions/enveda-CASMI26-molecule-id-mass-spectra/discussion/741659
- Host correction: public leaderboard uses a hidden split, not dummy test.parquet:
  https://www.kaggle.com/competitions/enveda-CASMI26-molecule-id-mass-spectra/discussion/741404

The community's inferred novelty-class percentages are not ground truth and
should not become our validation weights. These leads belong to later modeling
experiments unless they directly explain a measured parity defect.

## 9. Required final artifacts and conclusion

- Update `docs/EXP002_STATUS.md`, preserving historical observations.
- Write a wrap-up report with measured stage costs, parity findings, changes,
  tests, resources, and all additional public scores including negative results.
- Store compact manifests in `manifests/exp002/` under distinct wrap-up filenames;
  append run/submission records without overwriting original evidence.
- Keep row-level fixtures/features/predictions and model data in Weka, referenced
  by paths/hashes. Commit only appropriate lightweight code/config/docs/evidence.
- Report original vs accelerated runtime on matched fixtures, then actual Kaggle
  runtime separately. State any unresolved local/deployment differences.
- State which pipeline to retain: current evidence favors EXP001 full (0.296)
  for accuracy and the no-analogue variant (0.280) for speed. Change that decision
  only when the new evidence supports it.
- Finish or explicitly document running jobs. Commit your own explicit files;
  check remote configuration before claiming a backup.

The experiment can conclude negatively. Completion means the result, speed
trade-off, and remaining uncertainty are explained—not that another submission
must beat 0.296.
