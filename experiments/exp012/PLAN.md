# EXP012 — reproduce a stronger complete competition pipeline

Designed 2026-10-03. Planning only: no inference, fitting, GPU jobs, uploads or
submissions have run. On execution invocation, implement this plan and finish
the bounded private scored workflow. Configuration and sources live alongside it.

## Objective and evidence from EXP001–011

Produce one independently scored, reproducible challenger to **EXP009 G .357**
using a stronger complete public pipeline. Target the source-reported .40+ range;
do not promise it. A higher public score becomes the working baseline, not proof
of private-set superiority or a winning system. The October 3 leader was .471.

EXP001 established useful candidate supply and analogue evidence. EXP002–006
produced repeated unsuccessful local reranker/router selections. EXP007 never
ran. EXP008's stronger public pipeline reached .341; EXP009's frozen GLACIER
reached .357, with adaptation .353. EXP010's corrected scorer reached .294 despite
positive local diagnostics. EXP011's frozen MIST integration reached .297 with
large local losses too. Preserve those conclusions and keep the failed recipes
closed. The next investment is an entire stronger system, as in EXP008.

## One scientific arm, selected before looking at its accuracy

**Primary P:** frozen public source
`wangpenghua/casmi26-v29-fusion-pop-glmh`, October 3 snapshot pinned in
`manifests/source_selection.json`. The author reports .415 for a version with
private popularity arrays; the published copy substitutes public arrays. Our
experiment reproduces the **pinned public copy**, not necessarily the exact
historical .415 bytes. Report this distinction throughout.

Its complete system combines the Ahmed v4n engine/ranker, a broad PubChem tier,
public popularity priors, a second two-ranker engine, ICEBERG and H+-restricted
GLACIER, and the author's final fusion. Reproduce these jointly, including the
existing modest generation policy and library-confidence gates.

**Fallback F:** pinned
`huseyinemreaksoy/casmi26-sub-v4b-0-409-on-the-public`, author-reported .409.
Use only if a source-specific integration problem makes P infeasible after at
most four active engineering hours. Record the exact problem and commit the
selection before any accuracy-based decision. Both share the same 14 assets:
F is not a remedy for a common asset, provenance or permission problem.
Do not try F because P scores poorly or misses .415. Only one selected source
gets a scientific submission. Neither source is a menu of interchangeable pieces.

Keep G's pinned .357 notebook/model/output intact. No replacement ranker,
retraining, MIST, weight search, new catalog construction, custom G blending,
author-source upgrade mid-run, or component ablation is part of EXP012.

## Source and asset contract

Read `SOURCES.md`, `manifests/source_selection.json` and `manifests/assets.json`.
All 14 declared datasets passed metadata/file-list access during design; their
listed files total 15,370,477,622 bytes (about 14.31 GiB). Model/pool binaries were
not downloaded or executed during design. Prefer direct read-only Kaggle mounts
for the final run, reusing verified local assets for smoke work when useful.

Pin each mounted dataset version where supported, then hash every actually used
source/model/array/wheel. Check upstream MANIFEST files and retain our own manifest
for assets without one. Resolve each filename within its intended dataset; do
not select the shortest ambiguous glob hit. Fail on unexpected content drift.
Preserve source authorship, licenses and the public-popularity substitution.

Document lineage separately from the Kaggle license label. MSG forward models
and competition-trained models have existing host guidance in CI-020 and the
linked training-model clarification. `Other` or inherited noncommercial labels
alone do not justify inventing a new permission request or rejecting assets
already covered by that guidance. Check the actual notices and current official
rules for a concrete unresolved conflict. Do not substitute NIST weights, accept
new terms, contact authors/organizers, or make public uploads.

Specific checks:
- Packaged GLACIER derives from the same MSG checkpoint as G. Its file hash
  differs because optimizer/trainer state was removed. Compare hyperparameters
  and tensor content where the original pinned checkpoint is available.
- Packaged ICEBERG declares MSG `msg_all` lineage. Preserve its notice and inspect
  the checkpoint/source before running; do not follow generic NIST defaults.
- `fe_D.pt` is a DreaMS-derived fingerprint model with its own notice. Capture
  that lineage and competition-training exposure; do not treat it as a fresh
  locally trained model or an independent validation checkpoint.
- Popularity arrays are position-aligned to the 105,875,489-row PubChem tier and
  710,701-row pool. Verify lengths, upstream hashes, array ordering and a fixed
  sample of structure/key mappings. Equal array length alone is not alignment.
  Do not import unused patent/natural-product annotations into the scoring rule.

## Preserve science; repair deployment mechanics only

Use the original notebook as the execution base, keeping its embedded modules
identifiable. Save a compact patch and explain every deviation. Do not port this
whole system into our old pipeline before obtaining a score.

Allowed changes: private metadata, unambiguous paths, offline dependencies,
bounded threads/workers/batches, resumable staging, component-health logging,
output validation, full-input execution and a fix for a demonstrated integration
defect. Reordering candidates, changing preprocessing, scores, thresholds,
generation depth, model choice or fusion weights is a scientific change outside
this experiment. When batch/thread changes affect results materially, resolve
the discrepancy before submission and record numerical tolerances.

The source's important scientific settings must be extracted verbatim and
machine-checked in `manifests/semantic_contract.json` before execution. For P,
these include top-N 60, PubChem pass-1 depth 5000, popularity weight .25 and
union 200, pool popularity weight .15, library gate .9, relative gate 600,
insertion slots [2,4,6,8,10] / [4,8,12,16,20], final fusion alpha .6 and k=3,
ICEBERG/GLACIER weights 1, and GLACIER genuine H+ views only. Preserve the actual
FPNet branch selected by the supplied assets; do not reconcile author ablation
prose by silently dropping a model. The notebook bytes are the executable source.

Two different RDKit versions are intentional: the main pipeline uses the
competition 2026.03.3 wheel, while forward-model subprocesses use 2025.03.6 as
documented by their packages. Isolate processes/sites. Do not globally upgrade
the forward-model environment or allow its wheel to replace the main wheel.

## Eliminate misleading smoke and silent degraded runs

The public source fingerprints the visible test and processes 12 molecules on a
normal commit. **Remove that data-dependent switch from the deployable notebook.**
Use a single dynamic, full-input inference path for every run. Validation mode
must be disabled. Smoke subsets are separate developer inputs to the same code;
never truncate the deployed test or write filler answers for unprocessed rows.

Require completion receipts for the main engine, second engine, PubChem search,
popularity alignment, ICEBERG and GLACIER. Inspect subprocess metadata and
expected/attempted/completed/unsupported counts: these packages can return null
scores with exit code zero. A nonempty dictionary or a CSV file is insufficient.
Missing models, broken imports, OOM, unexpected empty stages and budget exhaustion
are infrastructure failures, not a valid full-pipeline reproduction. Stop and
repair them inside the cap. Normal query-level unsupported cases preserve the
source's documented fallback and are counted separately.

Keep source forward-model budgets (P: ICEBERG 5400 s, GLACIER 4000 s) and native
work ordering. Do not extend them to chase a score or knowingly submit a globally
truncated stage as a full reproduction. Diagnose scheduling/batching/cache issues
first; if the complete required work cannot fit, report the resource blocker.

## Stages and validation

1. **Freeze and acquire.** Inspect Git/jobs, choose a unique branch, verify source
   hashes and asset access, collect current notebook/runtime/quota requirements,
   and commit source selection/config before predictive outcomes. Cache by hashes.
   Timebox dependency repair to two hours per distinct environment. Complete
   independent work before declaring an external blocker.
2. **Smoke and stress.** Run 16 deterministically selected interface molecules
   and 16 distinct metadata-selected stress molecules (high view/peak count and
   mass-window candidate count, without labels). Selection uses the seed/hash
   rule in config. Check one reordered-input replay by molecule identity. Include
   synthetic malformed/empty/unsupported input fixtures only for interface tests.
   Verify each component and estimate full runtime/RAM/disk with 25% headroom.
3. **Full private rehearsal.** Execute the entire visible interface input in one
   offline private Kaggle notebook with every required component. Prove correct
   input/output molecule sets, valid parseable structures, at most 25 ranked
   identities, metric-compatible deduplication, and no missing/extra queries.
   Do not require exactly 25 when fewer valid structures exist. Validate both
   raw SMILES and normalized identities. Keep per-stage manifests and hashes.
4. **One scored submission.** Submit the exact validated notebook version and
   monitor to numeric score or terminal failure, using persisted resumable state
   and idempotent API reconciliation. Never submit a partial smoke artifact.
5. **Closeout.** Compare with .357 and report reproduction fidelity, runtime,
   component health, exact score/receipt, versions/hashes and the retain decision.
   Preserve private stage lists/candidate-origin summaries for later analysis.

Do not require a new 512-molecule validation exercise, a new fit or fresh
confirmation to reproduce a public pipeline. EXP004 confirmation stays sealed;
NP250 and EXP010/011 diagnostics remain exposed, with frozen-pretraining overlap.
Visible train-overlapping queries provide deployment evidence, not accuracy.

If an already available, correctly masked, full-pipeline paired diagnostic can
be evaluated without building a new validation project, report it as ancillary.
Apply a catastrophic-regression stop only if **both** R1 and R2 have at least
128 identities, delta MRR@25 <= -.03, and identity-bootstrap upper 95% bound < 0.
Mixed, small or unsupported-subset results cannot trigger that stop. Do not
manufacture R1/R2 by reusing one mask, or read labels to choose candidates.
No diagnostic is mandatory when those valid caches do not exist.

Required tests target real integration risks: embedded-source/manifest parity,
scientific-constant preservation, duplicate/key normalization, arbitrary test
IDs/counts/order, no-label input contract, independent subprocess environments,
stage failure detection, no smoke path, and exact selected-version submission.
Add a deliberate exit-zero/all-null simulator fixture that must fail the health
gate. Compare patched/unpatched calculations on the same small input where
practical; infrastructure health changes may alter success/failure, not ranking.
Run relevant owned tests, excluding downloaded third-party test suites.

## Resource and retry limits

- Local: 12 additional H100-hours (or conservatively accounted equivalent),
  at most 2 GPUs, 8 CPU workers per job, 128 CPU core-hours, 30 GiB new downloads,
  60 GiB working disk beyond reused immutable assets. Training is not authorized.
- Kaggle: 24 GPU allocation-hours total for this experiment, accounting each
  allocated device and including failed/hidden executions where available;
  the account's smaller remaining quota takes precedence. Budget one full
  rehearsal plus one hidden scoring run, with room for one necessary repair.
  Check current official limits; the source states a 9-hour per-run cap and
  estimates 4–5 hours on T4, neither yet measured by us. Aim <=75% of the actual
  run limit; do not assume H100 timing transfers directly to Kaggle T4.
- At most one initial scientific submission plus one corrected submission for
  a documented implementation/integrity failure with identical scientific
  settings. No extra submission for an unfavorable numeric score.
- Transient requests: at most three retries with bounded backoff. Reconcile
  existing jobs/notebooks/submissions before retrying. Target a score within
  two working days; a quota/queue delay is recorded and resumed, not a reason
  to invent an alternate experiment or repeatedly upload duplicates.

## Decision and deliverables

Promote the valid selected arm if public score > .357; keep G available. An
outcome >= .400 meets the intended substantial-baseline-upgrade target. Between
.357 and .400, keep the improvement and report the shortfall. At <= .357,
retain G and close the reproduction; first attribute any gap to documented
asset/source differences or stage completeness, without automatic tuning.
The author's .415/.409 and leader .471 are context, not promised outcomes.

Finish `reports/SHORT_REPORT.md`, `STATUS.md`, `DECISIONS.md`, source/asset/patch
and semantic manifests, stage receipts, notebook/output hashes, exact submission
ID/version/score, resources and a proposed next investment. Report only aggregate
candidate-origin and disagreement evidence; do not infer hidden labels from it.
Any improvement belongs to the reproduced bundle until a later ablation isolates
components. Update project pointers/community findings, commit, and leave no
owned process unaccounted for. Do not launch EXP013 or another optimization loop.
