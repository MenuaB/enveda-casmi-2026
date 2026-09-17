# EXP001 evidence review and next local comparison — 2026-09-17

This review resumes `dfda278` on `exp/001-data-baseline-20260916`. It analyzes saved results and the implementation; it does not create a new scored experiment. Numeric provenance and reference notebook hashes are in `manifests/exp001_evidence_review_20260917.json`. Historical reports remain intact. This review supersedes their earlier next-step recommendations and stale operational status.

## What the public experiments establish

| Recorded system | Version / submission | Public MRR@25 | Time to CSV |
| --- | --- | ---: | ---: |
| Full public-author reproduction | v2 / 56300153 | 0.296 | 3,328 s |
| Remove COCONUT | v4 / 56303431 | 0.153 | 3,217 s |
| Remove mass-shifted analogue evidence | v5 / 56304995 | 0.280 | 734 s |

The full-minus-P0 difference is +0.143; the full-minus-no-analogue difference is +0.016. Catalog inclusion is the largest measured intervention. These are net end-to-end effects on one public split, not an additive decomposition of the score. The missing P0/no-analogue condition means catalog–analogue interaction is not identified. There are no per-query public labels/results from which to estimate a paired sampling interval. Repeated executions alone would not establish generalization to another split. Private-leaderboard generalization remains untested.

Removing analogue search shortened the recorded run by 2,594 seconds (77.9%; 4.53x speedup) while retaining 94.6% of the public MRR. This supports v5 as a fast development control and v2 as the quality reference. These are single timing observations, not controlled performance benchmarks. The shared ranker was not retrained for missing analogue evidence; 0.280 is not an estimate of the best attainable fast model. Feature ranks computed from all-zero analogue scores can also become arbitrary tie-order features.

The +0.143 is not a direct measurement of hidden answer coverage. `build_pool()` prefers COCONUT entries when their keys overlap training keys; disabling COCONUT rebuilds those entries from training SMILES. Shared-key representatives, masses, and fingerprints can therefore change. `rank_features()` also depends on pool-wide ranks, means, maxima, and candidate count. Adding candidates can change scores for old candidates even with fixed model weights. This does not invalidate the measured system improvement; it limits attribution to coverage alone.

## Local evidence: use consistent denominators

The P1 experiment used the already-opened development cohort, so it is exploratory. It compared the source-excluded P0 catalog with a pinned COCONUT scorer-key catalog, not necessarily the exact candidate representation used by the Kaggle notebook.

| Membership diagnostic | P0 | P1 = P0 + COCONUT | Difference |
| --- | ---: | ---: | ---: |
| Full pool, all 256 identities | 116/256 = 45.3% | 173/256 = 67.6% | +22.3 pp |
| Strict 10 ppm, all 256; unsupported count as zero | 97/256 = 37.9% | 138/256 = 53.9% | +16.0 pp |
| Nearest 200, all 256; unsupported count as zero | 108/256 = 42.2% | 151/256 = 59.0% | +16.8 pp |

The saved paired 95% interval for full membership gain is +17.2 to +27.7 pp. COCONUT-only full membership is 141/256. Among the 234 mass-supported queries, nearest-200 coverage is 46.2% versus 64.5%; its saved paired gain is +18.4 pp (95% +13.2 to +23.5). These supported-subset intervals must not be relabeled as full-cohort intervals.

Code inspection of `p1._metrics()` confirms that strict 10 ppm and nearest-200 are **parallel diagnostics**. Nearest-200 is not truncated from the 10 ppm window; its higher survival is consistent with searching outside that window. It is also not top-25 survival after ranking. Existing P1 output contains no ranked P1 predictions, conditional MRR, or P2 measurement.

The nearest-200 comparison gains 45 identities and loses 2, net +43. Expanding the cap to 1,000 raises P1 survival from 151 to 155: four additional answers, or 1.6 pp over all 256. This shows some pruning headroom but does not establish that a fivefold scoring cap is worthwhile. Fifty-seven additional full-pool identities and 43 net additional nearest-200 survivors are different quantities.

The bridge experiment is informative about ordering. On 125 bridge-confirmation identities, the raw spectrum-to-fingerprint scorer retained 108 answers (86.4%) and achieved MRR 0.51549, conditional-on-input-survival MRR 0.59663, Hit@1 45/125, and Hit@25 107/125. Thus 17 answers were absent from the candidate window, one surviving answer missed top 25, and 62 were found at ranks 2–25. This is ordering headroom on this bridge: improving top-25 inclusion alone cannot explain most of the remaining gap. It is not a direct comparison with the broad P1 cohort or public score.

The four-feature local reranker scored 0.51297 versus 0.51549 raw: paired delta -0.00252, 95% interval [-0.02462, +0.01987], 20 improved / 26 worsened / 79 tied. Only 108 training identities supplied positives. This rejects a claim of demonstrated benefit for that small calibration experiment; it does not reject spectrum-conditioned hard-negative ranking generally. Public checkpoint training exposure remains unknown.

The older broad confirmation fallback is weaker: R2 B2 MRR 0.0864 versus mass-only B0 0.3394. B2 is a nearest-neighbor propagation approximation, not the reproduced Kaggle method. R2 direct-library B1 is zero by construction after exact-reference exclusion, not evidence against spectral information. The selected multiview comparison was -0.00982 (95% [-0.03006, +0.01029], 308 eligible of 512). Neither the fallback nor fusion results justify prioritizing a new aggregation model. No generator inference result exists.

## Define the next experiment before opening new outcomes

This is a protocol proposal, not an already frozen or executed comparison. The experiment configuration still describes the original protocol. Required preregistration artifacts must be committed before new prediction outcomes are inspected.

1. **Reserve fresh identities.** Exclude all previously selected development, confirmation, bridge, smoke, manually inspected, and fitted identities. Smoke is already nested in development; the four old main cohorts contain 1,018 identities. Audit additional fit/manual exposure rather than assuming that count is exhaustive. Target 256 new development and 512 new confirmation identities with deterministic source/mass/polarity/view stratification. Use separate ranker training identities, capped at 20,000. Select using identity and allowed metadata, never baseline success or catalog membership. Record actual denominators; do not promise another fresh NP bridge if its eligible identities are exhausted.
2. **Separate spectral exclusion from structural membership.** Primary evaluation is R2: remove all new evaluation identities across every source from fitting, library spectra, analogue representatives, calibration, and derived spectral caches. Exclude each training query's exact spectra from its own training feature construction as well, using identity folds. Snapshot structural membership before those removals, excluding the held-out query source. Naturally available query structures may remain in candidate pools. Report an R1 reference-allowed regression comparison separately, without guessing the hidden R1/R2 mixture.
3. **Freeze nested pools.** P0 = eligible reference-source structures; P1 = P0 plus the pinned COCONUT snapshot; P2 = P1 plus one targeted, permitted external catalog. P2 is not yet defined by an acquired asset. Pin its exact source, release, license, hashes, and normalization before outcomes; do not call COCONUT-only or an answer-complete label pool P2. Choose a canonical representative once per identity and use it in every pool where that identity appears. Preserve source membership only for accounting. Use the same normalized representation for all candidate fingerprints and keep reference-molecule fingerprints independent of which output pool is enabled.
4. **Match the deployable candidate path.** Freeze the v2 10 ppm policy with 30 ppm fallback only when the tight pool is empty. Record which branch ran. Even nested catalogs need not produce nested filtered lists: a new tight-window distractor can suppress a previously used wider fallback. Keep nearest-200/1,000 as separately named cap diagnostics. Score the complete admitted candidate set where feasible; any computational cap must be declared and measured. Freeze views, preprocessing, score implementation, weights, and deterministic tie-breaking across P0/P1/P2.
5. **Measure the full chain on identical queries.** Record full membership, post-mass-filter membership, valid-feature/scorer-input survival, any cap survival, final top-25 survival, rank, MRR@25, Hit@1/5/10/25, and runtime. Keep failures/unsupported cases at zero in the full denominator, with supported-subset metrics alongside. Compute conditional MRR on the scorer-input survivors, retaining zeros for ranks beyond 25. Verify `MRR = input survival fraction × conditional MRR`. Separately, `MRR = Hit@25 × mean(1/rank | rank <= 25)`; the two conditional populations are not interchangeable.
6. **Attribute changes.** Paired bootstrap by identity with 2,000 resamples and seed fixed before evaluation. For each expansion report both-pool survivors, newly reachable, lost, and absent-in-both strata. Their denominator-weighted reciprocal-rank differences must sum to the overall difference. On common survivors, assess distractor damage. Frozen weights do not imply frozen candidate-relative features: report such changes explicitly, with raw fingerprint-dot ranking as a useful pool-independent score control.

## Train only after this diagnostic works

Use the existing spectrum-to-fingerprint prediction plus analogue and fragment evidence to build a bounded ranker; a new large spectrum encoder is not required. Mine hard negatives from high-scoring wrong candidates actually admitted by the expanded deployable catalog, including close-mass/isomer competitors. Normalize training weight per query so dense candidate windows do not dominate. Fit only on training identities; use development for model choice. Candidate-origin flags and label-derived formula features are prohibited in inference. Same-formula training negatives are permissible only within labeled training; confirmation candidate lists must remain label-free.

The shipped ranker archive has X/Y/M/G arrays; G is an integer group ID, not a verified scored-identity mapping. Its 142,762 candidate rows cannot be described as 142,762 independent molecules. Until G is mapped to identities, its overlap with a newly drawn local cohort is unknown. Rebuild auditable training features for the new ranker rather than treating a new split seed as proof of disjointness. The frozen public fingerprint checkpoint also has unknown historical exposure: report local split/index disjointness separately from pretrained-model exposure. If strict never-seen-in-pretraining evaluation is required, an auditable checkpoint or disjoint refit is an additional dependency.

Compare the new ranker against the frozen scorer on the same chosen catalog, then the complete proposed system against the preserved full reference. Fast no-analogue runs are for screening. Keep analogue evidence in both final-quality comparison arms unless a separate development result supports changing that choice. Profile 64 development queries before scaling; respect 8 CPU workers, 48 GiB RAM, and recorded resource caps. Reconcile historical Kaggle allocation time before claiming remaining GPU budget: CSV wall times are not GPU-hour accounting.

Freeze exactly one full-system candidate after development. Require a positive paired confirmation MRR difference with the 95% interval above zero, all integrity checks passing, and a recorded R1 regression assessment before considering one public submission. Record an acceptable R1 regression margin and resource ceiling before confirmation; these are not yet frozen. An inconclusive result triggers no submission and makes the opened cohort exploratory for subsequent model selection. Coverage gains alone do not pass the end-to-end gate.

## Preservation and operational state

The full v2 reference is `ec8487169405a226242fd7a3b99eaa34fe92347c`; v4 source is available at `976ef00`; current `kaggle_submission/` is v5. File hashes in the review manifest pin all three. Local annotated tag `exp001-full-baseline-v2-ec84871` retains the v2 commit. Preserve these snapshots and their attribution; do not reset the working tree to reconstruct v2. A separate detached worktree can be created with `git worktree add --detach ../casmi-exp001-v2-reference ec84871` when needed.

Follow `docs/KAGGLE_SUBMISSION_RUNBOOK.md`: commit source, push notebook, verify COMPLETE and output CSV, submit the exact kernel version, then verify competition submission ID and score. Notebook completion alone is not submission. No Kaggle action, download, new prediction run, or training was performed during this review.

Validation: repository tests passed (88 tests, 10 subtests). Bare pytest failed during optional external FRIGID test collection because torch is absent from the audit environment; no dependency installation was attempted for this documentation review. No Git remote is configured, so a local commit is not a remote backup.
