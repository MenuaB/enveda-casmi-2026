# CASMI Experiment 001 — Decision Memo

## Current decision — evidence reviewed 2026-09-17 from `dfda278`

**Prioritize candidate coverage, then ranking of the expanded catalog.** The measured public full-system score is 0.296; removing COCONUT gives 0.153 (delta -0.143), while removing mass-shifted analogue search gives 0.280 (delta -0.016). This supports catalog inclusion as the largest measured lever on this public split. It does not establish private-leaderboard generalization or isolate a pure coverage effect: catalog changes can also change shared structure representations and candidate-relative features.

Keep full v2 at `ec84871` as the quality reference. Current `kaggle_submission/` remains v5, the fast ablation. Its recorded runtime is 734 versus 3,328 seconds (4.53x faster; 77.9% less time), retaining 94.6% of public MRR. These are single-run timings. The no-analogue ranker was not retrained, so this is not the best achievable fast-model score.

Local P1 full membership rose 116/256 to 173/256 (+22.3 pp; paired 95% +17.2 to +27.7). Its nearest-200 diagnostic is independent of the 10 ppm filter and does not measure final top-25 survival. On all 256 queries, nearest-200 coverage is 42.2% to 59.0%; the previously reported 46.2% to 64.5% uses only 234 mass-supported queries. No local P1 ranking on this diagnostic cohort or P2 result exists.

Bridge evidence supports examining ordering: 108/125 answers survive, 107/125 reach top 25, but only 45/125 rank first. The four-feature reranker produced no demonstrated improvement (paired delta -0.00252; 95% -0.02462 to +0.01987). This small negative result does not rule out a better spectrum-conditioned ranker. Simple multiview fusion also has no demonstrated confirmation gain.

The next experiment is a fresh identity-disjoint P0/P1/P2 comparison, followed by a bounded hard-negative ranker only after candidate accounting and leakage checks work. P2 still needs a pinned external source. Old confirmation cohorts are already opened; new cohort membership and training exclusions must be committed before new outcomes. The public checkpoint and supplied ranker training groups have unresolved historical exposure, so local disjointness cannot be called never-seen pretraining generalization.

Freeze one complete system after development; use an untouched confirmation comparison and integrity checks before one pre-registered public submission. Coverage alone is not a submission gate. Notebook completion is not a competition submission.

Detailed analysis, metric definitions, confounds, and the proposed local protocol: [evidence review](../docs/EXP001_EVIDENCE_REVIEW_20260917.md). Verified arithmetic and immutable source references: [review manifest](../manifests/exp001_evidence_review_20260917.json).

**Status:** analysis complete; fresh comparison and new training not run. Earlier generated verdicts and dated supplements below are retained as historical records and are superseded by this current decision where they conflict.

---

Generated UTC: 2026-09-16T19:49:19.840834+00:00
Renderer: `exp001-report-v4`
Report run ID: `report-20260916T194918Z-7922463a`
Repository revision at render: `fd5d54c31bc06cfbbd5992b1ee8eff990e470cad`

This memo renders saved local evidence. It does not create scientific measurements, infer missing values, or treat a context-document claim as a local result.

## Verdict

Candidate coverage is the most defensible immediate premise: the R2 B0 control retains 0.5098 of the frozen `confirmation` cohort after the P0 shortlist (N=512). This is below the configured 0.7000 survival screen; the saved multiview/ranking evidence does not establish a deployable alternative.

Confidence and scope: limited to manifest/table evidence available at render time. A missing value is shown as **not run** or **not reported**, never as zero.

## Actual evidence

| Stage | Locally observed status |
| --- | --- |
| acquire | completed (verified checkpoint) |
| audit | completed (verified checkpoint; expected derived/append-only artifacts advanced) |
| audit_validate | completed (verified checkpoint) |
| split | completed (verified checkpoint) |
| baseline | completed (verified checkpoint) |
| multiview | completed (verified checkpoint; expected derived/append-only artifacts advanced) |
| compatibility | completed (verified checkpoint) |

### Cohort-specific execution inventory

| Stage | Evaluation cohort | Observed producing run / regime / cap |
| --- | --- | --- |
| baseline | smoke | baseline-20260916T173856Z-b28b8db8/R1/200; baseline-20260916T173856Z-b28b8db8/R2/200; baseline-20260916T180203Z-d2e5f054/R1/200; baseline-20260916T180203Z-d2e5f054/R2/200; baseline-20260916T194505Z-f3c2a357/R1/200; baseline-20260916T194505Z-f3c2a357/R2/200 |
| baseline | development | baseline-20260916T180648Z-9af9fa5c/R1/1000; baseline-20260916T180648Z-9af9fa5c/R1/200; baseline-20260916T180648Z-9af9fa5c/R2/1000; baseline-20260916T180648Z-9af9fa5c/R2/200 |
| baseline | confirmation | baseline-20260916T185319Z-3d0b005e/R1/200; baseline-20260916T185319Z-3d0b005e/R2/200 |
| multiview | smoke | not run |
| multiview | development | multiview-20260916T183006Z-df9e3074/R2/1000; multiview-20260916T183006Z-df9e3074/R2/200 |
| multiview | confirmation | multiview-20260916T190439Z-17df04b1/R2/200 |

Data version, query identities, reference-index size, candidate sources, official-scorer fidelity, and baseline fidelity are asserted only where their producing artifact exists.

## Audit-artifact validation gate

**Audit-artifact validation gate: passed.** Recorded audit key `e3ea00987d0c19b9`, validation key `47fb467601a4d5bb`, usable labeled rows 2,539,608, and auxiliary release-identity alignment `incompatible_auxiliary_identity_mismatch (2,468,267 auxiliary-field matches; 71,341 auxiliary-field mismatches)`. The auxiliary field is audit-only and does not replace the documented scorer identity. This gate verifies locally saved audit-artifact/release consistency; it does **not** compare with an executable official scorer, validate submission behavior, or establish official scorer fidelity.

## Five protocol decision numbers

| Quantity | Value | Source / limitation |
| --- | --- | --- |
| Candidate coverage (full / shortlist) | 0.5742 / 0.5098 | `tables/baselines.csv` row 29 (neutral_mass_absolute_distance_deterministic, confirmation, R2). |
| R2 MRR@25 | 0.3394 | `tables/baselines.csv` row 29 (neutral_mass_absolute_distance_deterministic, confirmation, R2). |
| Conditional Hit@1 after shortlist survival | 0.5326 | `tables/baselines.csv` row 29 (neutral_mass_absolute_distance_deterministic, confirmation, R2). |
| Paired multiview Δ MRR@25 | Δ -0.0098; 95% interval -0.0301 to 0.0103; N=308 | `tables/paired_comparisons.csv` row 80 (manifest-selected confirmation pair). |
| Generator incremental exact hits | not run | `tables/model_support.csv` when an executed result is recorded. |

## Supported initial premise

Evidence category: **locally measured evidence plus explicitly marked inference**.

[Locally measured] P0 shortlist survival is 0.5098 for the source-blind R2 B0 control. [Inference] Expanding or repairing the candidate universe is the first intervention most likely to expose headroom. This does not establish that any particular P1 source or generator will improve accuracy.

| Hypothesis | Evidence status |
| --- | --- |
| H1 ranking | inconclusive |
| H2 multiview | inconclusive |
| H3 coverage | direct P0 shortlist-survival shortfall; expansion benefit remains untested |
| H4 pipeline | inconclusive |

## What does not follow

- No claim about hidden-test composition, leaderboard outcome, or scientific novelty follows from these local aggregates.
- No diffusion-versus-flow conclusion follows: compatibility metadata is not model inference.
- An author-reported notebook or context claim remains author-reported until reproduced locally.
- A missing stage is not a measured zero, and an integrity fixture is not a labeled-validation result.
- Conditional R3 generator recovery: **Not run.** R3 deliberately removes candidates to test generator recovery. No compatible pretrained generator/input/checkpoint path was runnable within this experiment’s cap, so a retrieval-only forced-zero R3 run would not add generation evidence and was not substituted.

## Next experiment

Hypothesis: a pinned, permitted P1 structure source increases answer survival by at least 0.0500 on the same frozen R2 confirmation identities without changing the primary scoring/ranking path. Compare P0 versus P0+P1 with source membership, full/mass/shortlist accounting, and a common-answer paired MRR@25 analysis. Stop if the added source is unavailable, changes the frozen identity/scorer contract, or fails to improve shortlist survival by the prespecified absolute margin.

## If this premise is wrong

A valid P1/common-answer comparison with negligible coverage gain, or a fixed-pool ranker/fusion gain on a correctly available candidate universe, would reject candidate coverage as the leading next target.

## Execution handoff

- Code revision: `fd5d54c31bc06cfbbd5992b1ee8eff990e470cad`.
- Data manifest: `manifests/data_manifest.json` (present).
- Split manifest: `manifests/splits_manifest.json` (present).
- Resource record: Ledger terminal records: 19. Summed wall elapsed: 4977.2 s across 19 terminal run record(s); reported allocated GPU time: not reported; maximum per-process peak RSS: 8.872 GiB. These are ledger fields, not inferred scheduler allocation; the current report run is not terminal at render time and is excluded.
- Blockers from terminal ledger events: Stopped before scoring after integrity review found canonical-adduct, source-specific P0 provenance, and usable-view selection gaps; archived pre-repair partial metadata is exclud….

Run from the repository root. The executable and arguments below are copied from saved terminal records when available; CPU-heavy scored stages were launched with `OMP_NUM_THREADS=8 OPENBLAS_NUM_THREADS=8 MKL_NUM_THREADS=8` in the parent shell. `--resume` is optional only when the recorded code/config/input hashes still match.

```bash
# acquire (current full release revalidation): completed (verified checkpoint)
/mnt/weka/mbedrosian/code/enveda-casmi-2026/CASMI_Experiment_001/.venv/bin/python -m casmi_exp001.run --stage acquire --config configs/exp001.yaml --workers 1 --force

# audit: completed (verified checkpoint; expected derived/append-only artifacts advanced)
/mnt/weka/mbedrosian/code/enveda-casmi-2026/CASMI_Experiment_001/.venv/bin/python -m casmi_exp001.run --stage audit --config configs/exp001.yaml --workers 8

# audit validation: completed (verified checkpoint)
/mnt/weka/mbedrosian/code/enveda-casmi-2026/CASMI_Experiment_001/.venv/bin/python -m casmi_exp001.run --stage audit_validate --config configs/exp001.yaml --cohort all --regime not-applicable --workers 8

# split: completed (verified checkpoint)
/mnt/weka/mbedrosian/code/enveda-casmi-2026/CASMI_Experiment_001/.venv/bin/python -m casmi_exp001.run --stage split --config configs/exp001.yaml --workers 8

# repaired smoke baseline: completed (verified checkpoint)
/mnt/weka/mbedrosian/code/enveda-casmi-2026/CASMI_Experiment_001/.venv/bin/python -m casmi_exp001.run --stage baseline --cohort smoke --config configs/exp001.yaml --workers 8

# development baseline: completed (verified checkpoint)
/mnt/weka/mbedrosian/code/enveda-casmi-2026/CASMI_Experiment_001/.venv/bin/python -m casmi_exp001.run --stage baseline --cohort development --config configs/exp001.yaml --workers 8

# confirmation baseline: completed (verified checkpoint)
/mnt/weka/mbedrosian/code/enveda-casmi-2026/CASMI_Experiment_001/.venv/bin/python -m casmi_exp001.run --stage baseline --cohort confirmation --config configs/exp001.yaml --workers 8

# development multiview: completed (verified checkpoint; expected derived/append-only artifacts advanced)
/mnt/weka/mbedrosian/code/enveda-casmi-2026/CASMI_Experiment_001/.venv/bin/python -m casmi_exp001.run --stage multiview --cohort development --regime R2 --config configs/exp001.yaml --workers 8

# confirmation multiview: completed (verified checkpoint; expected derived/append-only artifacts advanced)
/mnt/weka/mbedrosian/code/enveda-casmi-2026/CASMI_Experiment_001/.venv/bin/python -m casmi_exp001.run --stage multiview --cohort confirmation --regime R2 --config configs/exp001.yaml --workers 8

# compatibility: completed (verified checkpoint)
/mnt/weka/mbedrosian/code/enveda-casmi-2026/CASMI_Experiment_001/.venv/bin/python -m casmi_exp001.run --stage compatibility --config configs/exp001.yaml --workers 1

# report: running at render time
/mnt/weka/mbedrosian/code/enveda-casmi-2026/CASMI_Experiment_001/.venv/bin/python -m casmi_exp001.run --stage report --config configs/exp001.yaml --workers 8
```

Detailed evidence and numeric validation: [EXP001_FULL_REPORT.md](EXP001_FULL_REPORT.md).

---

## Post-handoff extension — superseding note (2026-09-17)

This section is newer than the generated verdict above. It records a completed, deliberately **exploratory** P1 acquisition run; it does not reopen or reinterpret the original confirmation test.

### What is measured

A pinned September 2026 COCONUT Lite snapshot and a public, inspectable COCONUT scorer-key table were acquired under the dedicated Weka project directory. The raw snapshot and key table both locally count to 738,827 rows. The key table’s claim that it applies RDKit 2026.03.3 tautomer canonicalization is **author-reported** (its package code is supplied); it is not an official executable scorer.

On the already-used frozen 256-identity development cohort:

| Candidate source | Full answer membership | 95% bootstrap interval |
| --- | ---: | ---: |
| P0 source-excluded train structures | 116/256 = 45.3% | 39.1–51.2% |
| COCONUT only | 141/256 = 55.1% | 48.4–60.9% |
| P1 = P0 + COCONUT | 173/256 = 67.6% | 61.7–73.0% |

The paired P1−P0 full-membership difference is +57/256 = +22.3 percentage points (2,000 paired bootstrap resamples: +17.2 to +27.7; 57 P1-only, 0 P0-only). Among the 234 mass-supported queries, nearest-200 survival is 108/234 = 46.2% P0 versus 151/234 = 64.5% P1, a +18.4-point paired difference (13.2–23.5); two P0 survivors are pushed outside the fixed 200-candidate cap by new near-mass distractors.

### Revised decision

The former claim that the P0 diagnostic alone makes “candidate coverage” the immediate competition build choice is **withdrawn**. The defensible premise is narrower: *this pinned COCONUT resource substantially increases local candidate membership*. It does not show whether expanding the catalogue improves end-to-end identification, because no trained/reproduced ranker has been scored on P1 and harder distractors can lower rank quality.

**One next experiment:** reproduce or train a spectrum-conditioned analogue/fingerprint ranker on strictly disjoint identities, then compare P0 and P1 on a newly reserved cohort, with candidate membership, common-answer MRR@25, and cap displacement reported separately. Do not submit until that route is trained and audited.

Public analogue notebook source, its candidate/fingerprint assets, and its ranker feature file are locally pinned but unexecuted. Its displayed scores are **author-reported**, not ours. No Kaggle submission, new model training, or generator inference occurred in this extension. Exact official executable-scorer parity remains unavailable because the current official listing contains no scorer artifact.

Evidence: `tables/p1_coverage.csv`, `tables/p1_coverage_comparisons.csv`, `manifests/stage_checkpoints/p1.json`, and `docs/SOURCE_LOG.md`.

## Learned-ranker bridge supplement (2026-09-17)

Measured: a public pretrained spectrum-to-fingerprint checkpoint was run on 125 frozen, identity-disjoint bridge-confirmation molecules. Candidates were 274,076 validated P0 public-train identities, source-excluded per query and restricted to ±10 ppm; 108/125 survived (86.4%; bootstrap 95% 80.0–92.0). Raw fingerprint-dot ranking achieved MRR@25 0.5155 (95% bootstrap 0.4455–0.5844), H@1 0.3600, H@25 0.8560.

Measured: a local four-feature HistGradientBoosting calibration reranker was fitted only on 125 bridge-development identities (108 candidate-supported; 108 positives / 2,032 negatives) then evaluated once on bridge-confirmation. Its MRR@25 was 0.5130 (95% bootstrap 0.4434–0.5827), a paired −0.0025 versus raw (95% −0.0246 to +0.0199; 125 molecules). It did not improve this baseline.

Limits: the checkpoint is public but its original training provenance cannot establish that it excludes this local cohort. This is not a Kaggle score, a full reproduction of the public notebook, or evidence that ranking in general is unimportant: direct-library, analogue-spectrum, and fragmentation features were deliberately absent. The source-excluded candidate pool itself leaves 17/125 answers unrecoverable. The most targeted next experiment is a normalized P0+P1 candidate union with this raw scorer held fixed, measuring its marginal candidate survival before attempting a richer ranker.

## Public leaderboard submission attempt (2026-09-17)

Measured operational fact: a valid 400-row submission (`f31bf3e83d301ddf228e553c3a154d7f801c209520c6ce45179bb13232b6acd6`) was built from the raw pretrained fingerprint scorer and validated against the sample schema (25 slots per molecule). Kaggle accepted the upload bytes but returned HTTP 400 from `CreateSubmission` twice, with no submission ID or score. Read-only limits reported 5 daily submissions remaining and zero lifetime submissions; settings access returned HTTP 403. Therefore there is no public-leaderboard result to interpret.

Inference: even an accepted hidden-test score would test performance, not establish byte-for-byte scorer parity, because hidden labels prevent a local/server score comparison. A published executable or server-provided per-row evaluation fixture is still required for that claim.

## Scoring and submission-route clarification (2026-09-17)

The published RDKit-normalization plus MRR@25 formula is the operative score contract for this work. A downloadable scorer executable is not needed and is no longer treated as a blocker. Current Kaggle metadata identifies this as a **Code Competition**: submissions must be produced through a committed Kaggle Notebook, internet must be disabled, and the file must be named `submission.csv`. The rejected direct CSV/API attempts were therefore an invalid route, not evidence that AI agents are forbidden. No agent-specific prohibition was found in the accessible competition material.

## Correct Kaggle Code Competition route attempt (2026-09-17)

A private, internet-disabled Notebook reproduction was prepared with the required competition and public asset attachments and a `submission.csv` output path. The correct `kaggle kernels push` route returned HTTP 403 from `SaveKernel`; Kaggle created no notebook version and ran no code. This account/API credential has read access but lacks notebook-write permission. The committed `kaggle_submission/` directory is resumable once notebook creation/commit authorization is available.


## Kaggle public-baseline supplement (2026-09-17)

**Measured:** three controlled public-leaderboard results are now available. The author-derived full public analogue baseline scored 0.296 MRR@25 (submission 56300153). Removing only COCONUT candidate membership scored 0.153 (56303431), a -0.143 difference. Restoring the full catalog and removing only mass-shifted analogue evidence scored 0.280 (56304995), a -0.016 difference. The COCONUT result supports candidate coverage as the leading next investment on this public split; analogue evidence is beneficial but comparatively smaller.

**Limit:** each condition has one public run and no private score; this is not a distributional guarantee or a repeat-based uncertainty estimate. The system is a public-author reproduction, not a newly trained project model. The next work is a fresh local P0/P1/P2 coverage-plus-ranking comparison, then one pre-registered full-system leaderboard test.
