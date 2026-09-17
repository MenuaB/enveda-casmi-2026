# EXP001 stage 2: catalog expansion and hard-negative ranking

> Superseded as the immediate next experiment by the user's subsequent instruction to train first. Execute `EXPERIMENT_002.md` and `configs/exp002.yaml`; the ChEBI/P2 matrix below is retained as a deferred historical proposal, not a training prerequisite.

Planning version: 2026-09-17, based on analysis commit `7b1894c`.
Status: recommended design; no new assets, splits, models, or predictions have been produced. This document is not an executable configuration. Commit the resolved asset/split/config manifests before scoring.

## Question and expected decision

Can a modest catalog expansion supply additional correct structures, and can a spectrum-conditioned ranker retain those gains without damaging ordering of already-reachable answers?

There are two interventions: candidate membership and training-negative selection. Keep the feature set, model family, spectral evidence, and preprocessing fixed to separate their effects. The outcome is one selected full system, or a documented decision not to submit. The experiment can support local competition development; unknown pretrained checkpoint exposure and domain shift prevent a private-leaderboard or never-seen-pretraining claim.

## 1. Pin three nested catalogs

| Pool | Definition | Role |
| --- | --- | --- |
| P0 | Source-excluded official reference structures, snapshotted before spectral exclusions | Coverage control |
| P1 | P0 plus the existing pinned COCONUT snapshot | Current catalog reference |
| P2 | P1 plus one pinned ChEBI 3-star structure-bearing release | Bounded expansion hypothesis |

ChEBI is the recommended first additional source because it has curated biological-chemistry entries, downloadable structure files, and stated CC BY 4.0 licensing. Its monthly releases include separate 3-star SDF files. These are source facts, not evidence that it improves CASMI coverage. See [official downloads](https://www.ebi.ac.uk/chebi/downloads) and [database scope/licensing](https://www.ebi.ac.uk/chebi/about), checked 2026-09-17. The public notebook's comments about adding ChEBI/LIPID MAPS are author-reported and do not establish this experiment's outcome.

Acquire only this one new source. Pin the actual release, raw hash, license/attribution, source IDs, and derived hash before evaluating membership on new queries. Timebox source integration to two working hours; if unavailable or incompatible, report P2 blocked and finish P0/P1 rather than silently substituting another catalog.

Use the official documented tautomer/InChIKey14 normalization and pinned RDKit version throughout. Keep one deterministic structure representative, exact mass, and fingerprint per scored identity, independent of which pool is enabled. Preserve prior representatives when adding a new identity source. Report invalid structures, normalization timeouts, mass conflicts, feature failures, and duplicates. No new neutralization, salt stripping, formula inference, or generator conditioning in this experiment. Audit charged/disconnected ChEBI structures against the existing neutral-mass path; full membership and mass/scoring eligibility are separate quantities, and unsupported forms cannot be silently treated as recoverable neutral candidates.

Freeze the deployable 10 ppm window with 30 ppm fallback only if the tight window is empty. Record fallback changes across pools. Score all admitted candidates; nearest-200/1,000 remain independent diagnostic caps unless profiling forces an explicit preregistered cap. Candidate provenance and answer-derived formula are diagnostic fields, never inference features.

## 2. Reserve identities and validate the local adapter

- Seed: `20260918`, with separate stable hash namespaces for training, development, confirmation, and bootstrap sampling.
- Development: 256 identities; its 64-identity subset is the engineering smoke/profile set.
- Confirmation: 512 identities, sealed through all development and model selection. All views belong to the identity's split.
- Training: initially 2,048 separate identities. This is a bounded learning experiment, not 20,000 full analogue evaluations by default. Before opening development comparisons, use the smoke timing estimate to freeze either 2,048 or a downscaled 1,024. Record a deviation if neither fits the budget; do not reduce after looking at confirmation outcomes.
- Exclude all previously opened, fitted, and manually inspected query identities. The old four main cohorts contain 1,018 identities, but audit additional exposure rather than treating this as a complete blacklist. Do not select new cohorts based on catalog membership or baseline success.
- Retain the existing deterministic source/mass/polarity/view-count stratification. Freeze a source-level pseudogroup and label-free view selection, capped at 16. Report molecule and spectrum counts and actual eligibility; do not promise a second fresh NP bridge.

Primary regime: R2, excluding evaluation identities from spectral indexes, analogue representatives, calibration, and fitting across every source. Use five identity folds to construct R2 training features without exact-identity spectral evidence from the query fold. Evaluation identities stay excluded from every training feature asset. Structural membership remains natural and source-excluded, with no answer injection. Also construct R1 examples with query-source and exact-content exclusions, allowing independent other-source references. Give each training identity equal total weight, split equally across its R1/R2 examples; this is a training convention, not an estimate of hidden class prevalence.

Extract a thin local adapter from the preserved v2 source, with separate label-free inference and post-hoc scoring interfaces. On the old development fixture, establish reference behavior before introducing representation changes. Log required local source/exclusion adaptations and representation-induced rank differences explicitly. Freeze shared preprocessing and candidate construction before new development comparisons; baseline repairs are separate committed changes, not silent accuracy improvements attributed to the ranker.

The shipped `rank_train.npz` contains integer group IDs with no verified identity mapping. Rebuild its 25-feature training examples on the new training split for the primary controlled comparison. Keep the original author-trained ranker as a historical/deployment anchor, not proof of a clean local fit. The fingerprint encoder is frozen and identical in all arms; its historical training exposure remains unknown.

## 3. Run a small controlled matrix

Both new rankers train on the same training identities and the same maximal available pool (P2, or P1 if P2 acquisition failed). Fit once per training method, then keep weights fixed when changing evaluation pools.

| Ranker | P0 | P1 | P2 |
| --- | --- | --- | --- |
| U: uniform-negative 25-feature ranker | Catalog control | Primary local reference | Expansion alone |
| H: hard-negative 25-feature ranker | Diagnostic | Ranking change | Expansion plus ranking change |

This six-condition matrix is development-only. Add raw fingerprint-dot ranking as a cheap score control to identify changes caused by candidate-relative feature normalization. Original v2 and v5 are preserved separately; U is an auditable local refit, not a claim to reproduce the public 0.296 exactly.

Use HistGradientBoostingClassifier with the existing full ranker's 25 features and model settings: depth 6, 500 iterations, learning rate 0.03, minimum leaf size 80, L2 1.0. Freeze random seed and explicitly disable automatic row-random early stopping. No architecture sweep or new spectrum encoder. Any later model selection by early stopping must use identity-disjoint validation, not candidate rows from the same query.

- U: include the true candidate if naturally admitted, plus at most 32 uniformly sampled wrong admitted identities per query/regime.
- H: include the same positive, the 16 highest raw fingerprint-dot-scoring wrong admitted identities, and 16 uniformly sampled remaining negatives. When fewer than 32 exist, use all. Deterministic tie-breaking and no duplicate negatives.
- Give positive and negative classes equal total weight within each training query/regime; normalize each identity's total contribution. Candidate-absent queries remain in evaluation but cannot supply positive ranking pairs; report their training count separately. Queries without a positive-and-negative pair contribute no ranking fit example.
- H mines with the frozen spectrum-conditioned fingerprint score, so no fitted-model in-sample mining loop is required. Its known checkpoint-exposure limitation applies equally to U and H.

Cache query logits, direct/analogue spectral evidence, candidate fingerprints, and fragment scores for reuse. Recompute candidate-relative rank features per pool. Keep analogue evidence enabled for the six final development comparisons and the final confirmation pair. v5 is useful for adapter smoke checks and preliminary profiling, but fast-only results cannot select the final system by themselves.

## 4. Measure what changes

For each identity, pool, regime, and ranker, record: full membership, mass-filter membership, scorer-input survival, any explicit cap survival, top-25 survival, answer rank, reciprocal rank, candidate counts, and elapsed time. Failed and unsupported queries receive zero in the full-cohort metrics. Publish supported-subset results separately.

Primary metric: molecule-level MRR@25. Secondary: Hit@1/5/10/25 and conditional MRR among scorer-input survivors (including zero credit for answers ranked below 25). Verify the exact identity `MRR = input-survival fraction × conditional MRR`. Final top-25 survival is Hit@25, not nearest-200 coverage.

For P1−P0 and P2−P1, report newly reachable, lost, common-survivor, and absent-in-both groups. Their denominator-weighted reciprocal-rank changes must sum to the total change. Report common-survivor distractor damage and fallback-branch changes. For H−U on a fixed pool, candidate membership must be identical.

Bootstrap paired differences by molecule identity with 2,000 resamples; retain all views together. Report source, mass, ion, candidate-density, and actual R1-reference-availability strata descriptively. Do not select deployment routing or source weights from evaluation labels. Do not estimate hidden class proportions from local cohorts.

## 5. Select once, then confirm once

Practical gates below are proposed experiment choices, not measured optima or a power guarantee. Freeze them in execution config before development comparisons.

Select at most one challenger from P1/H, P2/U, and P2/H against P1/U, using development R2 MRR. Eligibility requires at least +0.010 absolute development MRR, no more than 0.010 observed R1 loss on the full development cohort, and median per-query runtime no more than 1.5 times P1/U under identical resources. If eligible challengers differ by less than 0.002 MRR, prefer the smaller pool, then U over H. Do not train a second mining round or add catalogs in response to this matrix.

If none qualifies, stop with the measured failure decomposition; leave confirmation sealed. If one qualifies, freeze its complete system/config/weights and run only P1/U versus that challenger on the 512 confirmation identities under R2 and R1. Confirm only if:

1. R2 MRR improves by at least +0.010 and its paired 95% interval lies above zero.
2. The R1 paired 95% lower bound is greater than -0.010, and runtime stays within 1.5 times the control.
3. Normalization, split exclusions, no-answer-injection, candidate deduplication, and metric accounting checks pass.

The R1 gate is deliberately conservative; an imprecise interval means insufficient evidence, not proof of harm. A failed gate triggers no submission and no tuning on this confirmation cohort. Any further study needs a new preregistered holdout. The sealed size is fixed at 512; no optional stopping or sample extension after seeing its result.

This identifies improvement over the clean local refit. Separately compare the frozen candidate system with the v2 adapter on development before the confirmation lock; do not promote a system that loses point-estimate MRR in either R1 or R2 against that deployment anchor. If the author ranker's group exposure remains unknown, label this anchor comparison descriptive. Confirmed clean-refit improvement alone is not proof that it beats the original public-trained model on hidden data.

After all gates, at most one pre-registered full-system public submission is eligible. Record the selected combined change, local evidence, immutable assets, and expected runtime. Follow the verified Code Competition runbook: committed notebook → completed exact version and checked CSV → explicit competition submission → verified submission ID/score. No public probes for infrastructure, source selection, or hyperparameters.

## 6. Resource envelope and deliverables

Use at most 8 CPU workers, 48 GiB RAM, one allocated GPU, and 4 additional GPU-hours for this stage, bounded by the reconciled remaining original experiment budget. Plan for at most 16 hours of elapsed local experiment jobs and 10 GiB incremental local artifacts, also within remaining original caps; profile before scaling and save checkpoints/logs. No job or download is launched by this planning document. Timings are budgets, not promises.

Delivery order:

1. Pinned catalog/exposure manifest; fresh cohort manifest; executable configuration; 64-query adapter correctness and timing report.
2. Development coverage/ranking table for P0/P1/P2 with the two fixed rankers and explicit costs. This is the first useful experiment deliverable even if no challenger qualifies.
3. At most one frozen challenger plus untouched confirmation results, a decision memo, and a reproducible full-system artifact if it qualifies.

Implementation should extend the existing runner with explicit new split/catalog/evaluation stages and separate artifact names, preserving old runs. Do not invoke the current `p1` or `analogue` stages and label their old-cohort outputs stage-2 results. No executable stage-2 command exists yet. The immediate next work is catalog pinning and adapter/split implementation; no fresh confirmation scoring or ranker fit occurs until those artifacts are committed.
