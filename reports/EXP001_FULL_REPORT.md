# CASMI Experiment 001 — Full Report

## Current evidence synthesis — evidence reviewed 2026-09-17 from `dfda278`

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

## Evidence categories and reporting rule

- **Locally measured:** a saved aggregate table, manifest, checkpoint, or terminal ledger event.
- **Official specification / host-staff clarification:** a source statement already recorded in `docs/SOURCE_LOG.md`; this renderer does not re-fetch it.
- **Author-reported:** literature/notebook/model statements labeled as such in saved support artifacts.
- **Inferred:** a constrained interpretation of locally measured evidence, marked as inference.
- **Untested:** no local execution or verification artifact exists.

Measured zero is preserved as `0.0000`. An absent experiment is **not run**; a missing field in a present artifact is **not reported**.

## Scope and provenance

### Locally measured manifest inventory

| Manifest | Path | Locally observed status |
| --- | --- | --- |
| data | manifests/data_manifest.json | JSON object; SHA-256 `73880e9e28dc…` |
| audit | manifests/audit_manifest.json | JSON object; SHA-256 `796215258de1…` |
| audit_validation | manifests/audit_validation_manifest.json | JSON object; SHA-256 `1e4646570b26…` |
| splits | manifests/splits_manifest.json | JSON object; SHA-256 `a0e37eb10d34…` |
| assets | manifests/asset_manifest.json | JSON object; SHA-256 `772d249f961c…` |
| preflight | manifests/preflight.json | JSON object; SHA-256 `2ab7c87a8865…` |
| multiview_selection | manifests/multiview_selection.json | JSON object; SHA-256 `1e9262b7d81b…` |
| result_supersessions | manifests/result_supersessions.json | JSON object; SHA-256 `8e5a45b94cc6…` |

### Stage and checkpoint state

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

### Official scoring record, not locally recomputed by this report stage

`docs/SOURCE_LOG.md` records an **official specification** retrieved on the run date: molecule-level MRR@25 using tautomer canonicalization and connectivity InChIKey14 matching. No executable official scorer is recorded as downloaded. The audit-artifact validation gate is separate and does not establish official scorer fidelity.

### Audit-artifact validation gate

**Audit-artifact validation gate: passed.** Recorded audit key `e3ea00987d0c19b9`, validation key `47fb467601a4d5bb`, usable labeled rows 2,539,608, and auxiliary release-identity alignment `incompatible_auxiliary_identity_mismatch (2,468,267 auxiliary-field matches; 71,341 auxiliary-field mismatches)`. The auxiliary field is audit-only and does not replace the documented scorer identity. This gate verifies locally saved audit-artifact/release consistency; it does **not** compare with an executable official scorer, validate submission behavior, or establish official scorer fidelity.

### Resource and run ledger

Ledger terminal records: 19. Summed wall elapsed: 4977.2 s across 19 terminal run record(s); reported allocated GPU time: not reported; maximum per-process peak RSS: 8.872 GiB. These are ledger fields, not inferred scheduler allocation; the current report run is not terminal at render time and is excluded.

Terminal-run blockers: Stopped before scoring after integrity review found canonical-adduct, source-specific P0 provenance, and usable-view selection gaps; archived pre-repair partial metadata is exclud….

## Data and chemistry audit

### Locally measured data inventory

| Source | Rows | Valid labels | Unique identities | Views |
| --- | --- | --- | --- | --- |
| drug_plus | 2545 | not reported | 2534 | not reported |
| enveda-180 | 1153785 | not reported | 182941 | not reported |
| enveda-np-examples | 1184 | not reported | 250 | not reported |
| gnps | 220849 | not reported | 45647 | not reported |
| masaryk | 652 | not reported | 415 | not reported |
| massbank | 101727 | not reported | 9151 | not reported |
| mona | 92416 | not reported | 11620 | not reported |
| msdial | 40765 | not reported | 9101 | not reported |
| pluskal_ms2 | 527581 | not reported | 46810 | not reported |
| riken | 347171 | not reported | 15846 | not reported |
| spectraverse | 50933 | not reported | 9631 | not reported |

### Locally measured source overlap

| Source A | Source B | Intersection identities | Denominator A | Denominator B |
| --- | --- | --- | --- | --- |
| not reported | not reported | 2534 | not reported | not reported |
| not reported | not reported | 3 | not reported | not reported |
| not reported | not reported | 145 | not reported | not reported |
| not reported | not reported | 2185 | not reported | not reported |
| not reported | not reported | 227 | not reported | not reported |
| not reported | not reported | 1654 | not reported | not reported |
| not reported | not reported | 1762 | not reported | not reported |
| not reported | not reported | 1289 | not reported | not reported |
| not reported | not reported | 1633 | not reported | not reported |
| not reported | not reported | 1846 | not reported | not reported |
| not reported | not reported | 159 | not reported | not reported |
| not reported | not reported | 3 | not reported | not reported |
| not reported | not reported | 182941 | not reported | not reported |
| not reported | not reported | 0 | not reported | not reported |
| not reported | not reported | 807 | not reported | not reported |
| not reported | not reported | 0 | not reported | not reported |
| not reported | not reported | 2 | not reported | not reported |
| not reported | not reported | 7 | not reported | not reported |
| not reported | not reported | 3 | not reported | not reported |
| not reported | not reported | 2276 | not reported | not reported |
| not reported | not reported | 7 | not reported | not reported |
| not reported | not reported | 0 | not reported | not reported |
| not reported | not reported | 145 | not reported | not reported |
| not reported | not reported | 0 | not reported | not reported |
| not reported | not reported | 250 | not reported | not reported |

Showing 25 of 121 rows.

### Locally measured ion and peak checks

| Source | Adduct | N | Residual summary | Tolerance coverage |
| --- | --- | --- | --- | --- |
| drug_plus | [M+H]+ | 2012 | not reported | not reported |
| drug_plus | [M+K]+ | 164 | not reported | not reported |
| drug_plus | [M+NH4]+ | 71 | not reported | not reported |
| drug_plus | [M+Na]+ | 225 | not reported | not reported |
| enveda-180 | [M+CH2O2-H]- | 24556 | not reported | not reported |
| enveda-180 | [M+Cl]- | 2407 | not reported | not reported |
| enveda-180 | [M+H]+ | 588507 | not reported | not reported |
| enveda-180 | [M+K]+ | 1084 | not reported | not reported |
| enveda-180 | [M+NH4]+ | 4702 | not reported | not reported |
| enveda-180 | [M+Na]+ | 15957 | not reported | not reported |
| enveda-180 | [M-H]- | 184747 | not reported | not reported |
| enveda-np-examples | [M+CH2O2-H]- | 105 | not reported | not reported |
| enveda-np-examples | [M+Cl]- | 7 | not reported | not reported |
| enveda-np-examples | [M+H]+ | 569 | not reported | not reported |
| enveda-np-examples | [M+K]+ | 16 | not reported | not reported |
| enveda-np-examples | [M+NH4]+ | 98 | not reported | not reported |
| enveda-np-examples | [M+Na]+ | 80 | not reported | not reported |
| enveda-np-examples | [M-2H2O+H]+ | 8 | not reported | not reported |
| enveda-np-examples | [M-H2O+H]+ | 24 | not reported | not reported |
| enveda-np-examples | [M-H2O-H]- | 1 | not reported | not reported |
| enveda-np-examples | [M-H]- | 276 | not reported | not reported |
| gnps | [M+CH2O2-H]- | 3321 | not reported | not reported |
| gnps | [M+Cl]- | 1416 | not reported | not reported |
| gnps | [M+H]+ | 134815 | not reported | not reported |
| gnps | [M+K]+ | 6334 | not reported | not reported |

Showing 25 of 87 rows.

| Source | Rows | Valid peaks | Missing / invalid | Notes |
| --- | --- | --- | --- | --- |
| not reported | 682 | not reported | not reported | not reported |
| not reported | 507711 | not reported | not reported | not reported |
| not reported | 864292 | not reported | not reported | not reported |
| not reported | 295457 | not reported | not reported | not reported |
| not reported | 445590 | not reported | not reported | not reported |
| not reported | 426558 | not reported | not reported | not reported |

No schema, correction-status, row-count, or chemistry conclusion is inferred from a missing artifact.

## Evaluation contract

The planned unit is molecule identity and the planned endpoint is MRR@25, but only a recorded table/checkpoint establishes execution fidelity for a cohort. A passed audit-artifact validation gate is required before interpreting audit-derived candidates or splits; it verifies local artifact/release consistency, not official scorer fidelity.

### Locally measured frozen cohort counts

| Cohort | Regime | Identities | Views | Disjointness |
| --- | --- | --- | --- | --- |
| development | not reported | 256 | not reported | not reported |
| confirmation | not reported | 512 | not reported | not reported |
| bridge_development | not reported | 125 | not reported | not reported |
| bridge_confirmation | not reported | 125 | not reported | not reported |
| smoke | not reported | 64 | not reported | not reported |

### Locally measured R1/R2/R3 exclusion audit

| Cohort | Regime | Asset / pool | Query identities | Overlaps | Status |
| --- | --- | --- | --- | --- | --- |
| not reported | not reported | not reported | not reported | not reported | not reported |
| not reported | not reported | not reported | not reported | not reported | not reported |
| not reported | not reported | not reported | not reported | not reported | not reported |
| not reported | not reported | not reported | not reported | not reported | not reported |
| not reported | not reported | not reported | not reported | not reported | not reported |
| not reported | not reported | not reported | not reported | not reported | not reported |
| not reported | not reported | not reported | not reported | not reported | not reported |
| not reported | not reported | not reported | not reported | not reported | not reported |
| not reported | not reported | not reported | not reported | not reported | not reported |
| not reported | not reported | not reported | not reported | not reported | not reported |
| not reported | not reported | not reported | not reported | not reported | not reported |

The report does not assert R2/R3 exclusion passed without a saved audit/checkpoint. Integrity tests are not scored validation performance.

## Baseline matrix

All values below are **documented-rule local evaluations** rendered directly from `tables/baselines.csv`; none is copied from a narrative or derived from a target threshold. Audit-artifact validation does not establish executable official scorer fidelity.

| Method | Cohort | Regime | Pool | Run | Cap | N molecules | Full / mass / shortlist coverage | MRR@25 | Hit@1 / Hit@25 | Seconds/molecule | Failures | Evidence status |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| neutral_mass_absolute_distance_deterministic | smoke | R1 | P0_reference_source_structures | baseline-20260916T173856Z-b28b8db8 | 200 | 64 | 0.2500 / 0.2500 / 0.2500 | 0.0938 | 0.0469 / 0.2500 | not reported | not reported | measured |
| indexed_entropy_jsd_retrieval_approximation | smoke | R1 | P0_reference_source_structures | baseline-20260916T173856Z-b28b8db8 | 200 | 64 | 0.2500 / 0.2500 / 0.2500 | 0.1731 | 0.1719 / 0.1875 | not reported | not reported | measured |
| nearest_neighbor_fingerprint_propagation_fallback | smoke | R1 | P0_reference_source_structures | baseline-20260916T173856Z-b28b8db8 | 200 | 64 | 0.2500 / 0.2500 / 0.2500 | 0.1105 | 0.0938 / 0.1719 | not reported | not reported | superseded; replacement `baseline-20260916T180203Z-d2e5f054`; superseded: B2 used raw source-specific normalized SMILES instead of immutable canonical tautomer SMILES; rep… |
| neutral_mass_absolute_distance_deterministic | smoke | R2 | P0_reference_source_structures | baseline-20260916T173856Z-b28b8db8 | 200 | 64 | 0.2500 / 0.2500 / 0.2500 | 0.0938 | 0.0469 / 0.2500 | not reported | not reported | measured |
| indexed_entropy_jsd_retrieval_approximation | smoke | R2 | P0_reference_source_structures | baseline-20260916T173856Z-b28b8db8 | 200 | 64 | 0.2500 / 0.2500 / 0.2500 | 0.0000 | 0.0000 / 0.0000 | not reported | not reported | measured |
| nearest_neighbor_fingerprint_propagation_fallback | smoke | R2 | P0_reference_source_structures | baseline-20260916T173856Z-b28b8db8 | 200 | 64 | 0.2500 / 0.2500 / 0.2500 | 0.0336 | 0.0312 / 0.0625 | not reported | not reported | superseded; replacement `baseline-20260916T180203Z-d2e5f054`; superseded: B2 used raw source-specific normalized SMILES instead of immutable canonical tautomer SMILES; rep… |
| neutral_mass_absolute_distance_deterministic | smoke | R1 | P0_reference_source_structures | baseline-20260916T180203Z-d2e5f054 | 200 | 64 | 0.2500 / 0.2500 / 0.2500 | 0.0938 | 0.0469 / 0.2500 | not reported | not reported | measured |
| indexed_entropy_jsd_retrieval_approximation | smoke | R1 | P0_reference_source_structures | baseline-20260916T180203Z-d2e5f054 | 200 | 64 | 0.2500 / 0.2500 / 0.2500 | 0.1731 | 0.1719 / 0.1875 | not reported | not reported | measured |
| nearest_neighbor_fingerprint_propagation_fallback | smoke | R1 | P0_reference_source_structures | baseline-20260916T180203Z-d2e5f054 | 200 | 64 | 0.2500 / 0.2500 / 0.2500 | 0.1087 | 0.0938 / 0.1562 | not reported | not reported | measured |
| neutral_mass_absolute_distance_deterministic | smoke | R2 | P0_reference_source_structures | baseline-20260916T180203Z-d2e5f054 | 200 | 64 | 0.2500 / 0.2500 / 0.2500 | 0.0938 | 0.0469 / 0.2500 | not reported | not reported | measured |
| indexed_entropy_jsd_retrieval_approximation | smoke | R2 | P0_reference_source_structures | baseline-20260916T180203Z-d2e5f054 | 200 | 64 | 0.2500 / 0.2500 / 0.2500 | 0.0000 | 0.0000 / 0.0000 | not reported | not reported | measured |
| nearest_neighbor_fingerprint_propagation_fallback | smoke | R2 | P0_reference_source_structures | baseline-20260916T180203Z-d2e5f054 | 200 | 64 | 0.2500 / 0.2500 / 0.2500 | 0.0330 | 0.0312 / 0.0625 | not reported | not reported | measured |
| neutral_mass_absolute_distance_deterministic | development | R1 | P0_reference_source_structures | baseline-20260916T180648Z-9af9fa5c | 200 | 256 | 0.4531 / 0.4531 / 0.4219 | 0.2964 | 0.2344 / 0.4141 | not reported | not reported | measured |
| indexed_entropy_jsd_retrieval_approximation | development | R1 | P0_reference_source_structures | baseline-20260916T180648Z-9af9fa5c | 200 | 256 | 0.4531 / 0.4531 / 0.4219 | 0.3222 | 0.3164 / 0.3477 | not reported | not reported | measured |
| nearest_neighbor_fingerprint_propagation_fallback | development | R1 | P0_reference_source_structures | baseline-20260916T180648Z-9af9fa5c | 200 | 256 | 0.4531 / 0.4531 / 0.4219 | 0.1994 | 0.1719 / 0.2578 | not reported | not reported | measured |
| neutral_mass_absolute_distance_deterministic | development | R1 | P0_reference_source_structures | baseline-20260916T180648Z-9af9fa5c | 1000 | 256 | 0.4531 / 0.4531 / 0.4219 | 0.2964 | 0.2344 / 0.4141 | not reported | not reported | measured |
| indexed_entropy_jsd_retrieval_approximation | development | R1 | P0_reference_source_structures | baseline-20260916T180648Z-9af9fa5c | 1000 | 256 | 0.4531 / 0.4531 / 0.4219 | 0.3155 | 0.3086 / 0.3359 | not reported | not reported | measured |
| nearest_neighbor_fingerprint_propagation_fallback | development | R1 | P0_reference_source_structures | baseline-20260916T180648Z-9af9fa5c | 1000 | 256 | 0.4531 / 0.4531 / 0.4219 | 0.1635 | 0.1406 / 0.2266 | not reported | not reported | measured |
| neutral_mass_absolute_distance_deterministic | development | R2 | P0_reference_source_structures | baseline-20260916T180648Z-9af9fa5c | 200 | 256 | 0.4531 / 0.4531 / 0.4219 | 0.2964 | 0.2344 / 0.4141 | not reported | not reported | measured |
| indexed_entropy_jsd_retrieval_approximation | development | R2 | P0_reference_source_structures | baseline-20260916T180648Z-9af9fa5c | 200 | 256 | 0.4531 / 0.4531 / 0.4219 | 0.0000 | 0.0000 / 0.0000 | not reported | not reported | measured |
| nearest_neighbor_fingerprint_propagation_fallback | development | R2 | P0_reference_source_structures | baseline-20260916T180648Z-9af9fa5c | 200 | 256 | 0.4531 / 0.4531 / 0.4219 | 0.0947 | 0.0703 / 0.1758 | not reported | not reported | measured |
| neutral_mass_absolute_distance_deterministic | development | R2 | P0_reference_source_structures | baseline-20260916T180648Z-9af9fa5c | 1000 | 256 | 0.4531 / 0.4531 / 0.4219 | 0.2964 | 0.2344 / 0.4141 | not reported | not reported | measured |
| indexed_entropy_jsd_retrieval_approximation | development | R2 | P0_reference_source_structures | baseline-20260916T180648Z-9af9fa5c | 1000 | 256 | 0.4531 / 0.4531 / 0.4219 | 0.0000 | 0.0000 / 0.0000 | not reported | not reported | measured |
| nearest_neighbor_fingerprint_propagation_fallback | development | R2 | P0_reference_source_structures | baseline-20260916T180648Z-9af9fa5c | 1000 | 256 | 0.4531 / 0.4531 / 0.4219 | 0.0661 | 0.0469 / 0.1250 | not reported | not reported | measured |
| neutral_mass_absolute_distance_deterministic | confirmation | R1 | P0_reference_source_structures | baseline-20260916T185319Z-3d0b005e | 200 | 512 | 0.5742 / 0.5742 / 0.5098 | 0.3394 | 0.2715 / 0.4883 | not reported | not reported | measured |
| indexed_entropy_jsd_retrieval_approximation | confirmation | R1 | P0_reference_source_structures | baseline-20260916T185319Z-3d0b005e | 200 | 512 | 0.5742 / 0.5742 / 0.5098 | 0.4396 | 0.4336 / 0.4551 | not reported | not reported | measured |
| nearest_neighbor_fingerprint_propagation_fallback | confirmation | R1 | P0_reference_source_structures | baseline-20260916T185319Z-3d0b005e | 200 | 512 | 0.5742 / 0.5742 / 0.5098 | 0.2655 | 0.2285 / 0.3672 | not reported | not reported | measured |
| neutral_mass_absolute_distance_deterministic | confirmation | R2 | P0_reference_source_structures | baseline-20260916T185319Z-3d0b005e | 200 | 512 | 0.5742 / 0.5742 / 0.5098 | 0.3394 | 0.2715 / 0.4883 | not reported | not reported | measured |
| indexed_entropy_jsd_retrieval_approximation | confirmation | R2 | P0_reference_source_structures | baseline-20260916T185319Z-3d0b005e | 200 | 512 | 0.5742 / 0.5742 / 0.5098 | 0.0000 | 0.0000 / 0.0000 | not reported | not reported | measured |
| nearest_neighbor_fingerprint_propagation_fallback | confirmation | R2 | P0_reference_source_structures | baseline-20260916T185319Z-3d0b005e | 200 | 512 | 0.5742 / 0.5742 / 0.5098 | 0.0864 | 0.0508 / 0.2324 | not reported | not reported | measured |
| neutral_mass_absolute_distance_deterministic | smoke | R1 | P0_reference_source_structures | baseline-20260916T194505Z-f3c2a357 | 200 | 64 | 0.2500 / 0.2500 / 0.2500 | 0.0938 | 0.0469 / 0.2500 | not reported | not reported | measured |
| indexed_entropy_jsd_retrieval_approximation | smoke | R1 | P0_reference_source_structures | baseline-20260916T194505Z-f3c2a357 | 200 | 64 | 0.2500 / 0.2500 / 0.2500 | 0.1731 | 0.1719 / 0.1875 | not reported | not reported | measured |
| nearest_neighbor_fingerprint_propagation_fallback | smoke | R1 | P0_reference_source_structures | baseline-20260916T194505Z-f3c2a357 | 200 | 64 | 0.2500 / 0.2500 / 0.2500 | 0.1087 | 0.0938 / 0.1562 | not reported | not reported | measured |
| neutral_mass_absolute_distance_deterministic | smoke | R2 | P0_reference_source_structures | baseline-20260916T194505Z-f3c2a357 | 200 | 64 | 0.2500 / 0.2500 / 0.2500 | 0.0938 | 0.0469 / 0.2500 | not reported | not reported | measured |
| indexed_entropy_jsd_retrieval_approximation | smoke | R2 | P0_reference_source_structures | baseline-20260916T194505Z-f3c2a357 | 200 | 64 | 0.2500 / 0.2500 / 0.2500 | 0.0000 | 0.0000 / 0.0000 | not reported | not reported | measured |
| nearest_neighbor_fingerprint_propagation_fallback | smoke | R2 | P0_reference_source_structures | baseline-20260916T194505Z-f3c2a357 | 200 | 64 | 0.2500 / 0.2500 / 0.2500 | 0.0330 | 0.0312 / 0.0625 | not reported | not reported | measured |

### Paired intervals and supported-subset comparisons

| Baseline | Comparison | Cohort | Regime | Run | Cap | View budget | N | Δ MRR@25 | 95% interval | Improved / worsened | Evidence status |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| B0 | B1 | smoke | R1 | baseline-20260916T173856Z-b28b8db8 | 200 | not reported | 64 | 0.0793 | 0.0028 to 0.1592 | 9 / 5 | measured |
| B0 | B2 | smoke | R1 | baseline-20260916T173856Z-b28b8db8 | 200 | not reported | 64 | 0.0167 | -0.0652 to 0.1000 | 7 / 8 | superseded; replacement `baseline-20260916T180203Z-d2e5f054`; superseded because it contains the raw-SMILES B2 fallback result; the repaired smoke run supplies the replace… |
| B1 | B2 | smoke | R1 | baseline-20260916T173856Z-b28b8db8 | 200 | not reported | 64 | -0.0625 | -0.1252 to -0.0062 | 2 / 5 | superseded; replacement `baseline-20260916T180203Z-d2e5f054`; superseded because it contains the raw-SMILES B2 fallback result; the repaired smoke run supplies the replace… |
| B0 | B1 | smoke | R2 | baseline-20260916T173856Z-b28b8db8 | 200 | not reported | 64 | -0.0938 | -0.1555 to -0.0448 | 0 / 16 | measured |
| B0 | B2 | smoke | R2 | baseline-20260916T173856Z-b28b8db8 | 200 | not reported | 64 | -0.0602 | -0.1290 to 0.0054 | 2 / 14 | superseded; replacement `baseline-20260916T180203Z-d2e5f054`; superseded because it contains the raw-SMILES B2 fallback result; the repaired smoke run supplies the replace… |
| B1 | B2 | smoke | R2 | baseline-20260916T173856Z-b28b8db8 | 200 | not reported | 64 | 0.0336 | 0.0010 to 0.0818 | 4 / 0 | superseded; replacement `baseline-20260916T180203Z-d2e5f054`; superseded because it contains the raw-SMILES B2 fallback result; the repaired smoke run supplies the replace… |
| B0 | B1 | smoke | R1 | baseline-20260916T180203Z-d2e5f054 | 200 | not reported | 64 | 0.0793 | 0.0028 to 0.1592 | 9 / 5 | measured |
| B0 | B2 | smoke | R1 | baseline-20260916T180203Z-d2e5f054 | 200 | not reported | 64 | 0.0149 | -0.0680 to 0.0984 | 7 / 8 | measured |
| B1 | B2 | smoke | R1 | baseline-20260916T180203Z-d2e5f054 | 200 | not reported | 64 | -0.0644 | -0.1282 to -0.0077 | 2 / 5 | measured |
| B0 | B1 | smoke | R2 | baseline-20260916T180203Z-d2e5f054 | 200 | not reported | 64 | -0.0938 | -0.1555 to -0.0448 | 0 / 16 | measured |
| B0 | B2 | smoke | R2 | baseline-20260916T180203Z-d2e5f054 | 200 | not reported | 64 | -0.0608 | -0.1298 to 0.0054 | 2 / 14 | measured |
| B1 | B2 | smoke | R2 | baseline-20260916T180203Z-d2e5f054 | 200 | not reported | 64 | 0.0330 | 0.0007 to 0.0807 | 4 / 0 | measured |
| B0 | B1 | development | R1 | baseline-20260916T180648Z-9af9fa5c | 200 | not reported | 256 | 0.0258 | -0.0181 to 0.0681 | 38 / 25 | measured |
| B0 | B2 | development | R1 | baseline-20260916T180648Z-9af9fa5c | 200 | not reported | 256 | -0.0970 | -0.1469 to -0.0496 | 25 / 56 | measured |
| B1 | B2 | development | R1 | baseline-20260916T180648Z-9af9fa5c | 200 | not reported | 256 | -0.1228 | -0.1667 to -0.0838 | 8 / 42 | measured |
| B0 | B1 | development | R1 | baseline-20260916T180648Z-9af9fa5c | 1000 | not reported | 256 | 0.0190 | -0.0245 to 0.0628 | 37 / 27 | measured |
| B0 | B2 | development | R1 | baseline-20260916T180648Z-9af9fa5c | 1000 | not reported | 256 | -0.1329 | -0.1844 to -0.0833 | 22 / 65 | measured |
| B1 | B2 | development | R1 | baseline-20260916T180648Z-9af9fa5c | 1000 | not reported | 256 | -0.1520 | -0.1980 to -0.1104 | 7 / 47 | measured |
| B0 | B1 | development | R2 | baseline-20260916T180648Z-9af9fa5c | 200 | not reported | 256 | -0.2964 | -0.3494 to -0.2454 | 0 / 106 | measured |
| B0 | B2 | development | R2 | baseline-20260916T180648Z-9af9fa5c | 200 | not reported | 256 | -0.2017 | -0.2530 to -0.1530 | 11 / 86 | measured |
| B1 | B2 | development | R2 | baseline-20260916T180648Z-9af9fa5c | 200 | not reported | 256 | 0.0947 | 0.0646 to 0.1281 | 45 / 0 | measured |
| B0 | B1 | development | R2 | baseline-20260916T180648Z-9af9fa5c | 1000 | not reported | 256 | -0.2964 | -0.3494 to -0.2454 | 0 / 106 | measured |
| B0 | B2 | development | R2 | baseline-20260916T180648Z-9af9fa5c | 1000 | not reported | 256 | -0.2304 | -0.2834 to -0.1796 | 11 / 90 | measured |
| B1 | B2 | development | R2 | baseline-20260916T180648Z-9af9fa5c | 1000 | not reported | 256 | 0.0661 | 0.0414 to 0.0937 | 32 / 0 | measured |
| V0 | V1 | development | R2 | multiview-20260916T183006Z-df9e3074 | 200 | 1 | 0 | not reported | not reported to not reported | not reported / not reported | no_common_eligible_queries |
| V0 | V2 | development | R2 | multiview-20260916T183006Z-df9e3074 | 200 | 1 | 0 | not reported | not reported to not reported | not reported / not reported | no_common_eligible_queries |
| V0 | V3 | development | R2 | multiview-20260916T183006Z-df9e3074 | 200 | 1 | 76 | 0.0000 | 0.0000 to 0.0000 | 0 / 0 | paired_bootstrap_complete |
| V0 | V4 | development | R2 | multiview-20260916T183006Z-df9e3074 | 200 | 1 | 24 | 0.0000 | 0.0000 to 0.0000 | 0 / 0 | paired_bootstrap_complete |
| V0 | V5 | development | R2 | multiview-20260916T183006Z-df9e3074 | 200 | 1 | 0 | not reported | not reported to not reported | not reported / not reported | no_common_eligible_queries |
| V0 | O1 | development | R2 | multiview-20260916T183006Z-df9e3074 | 200 | 1 | 0 | not reported | not reported to not reported | not reported / not reported | no_common_eligible_queries |
| V0 | V1 | development | R2 | multiview-20260916T183006Z-df9e3074 | 200 | 2 | 152 | -0.0021 | -0.0256 to 0.0179 | 13 / 5 | paired_bootstrap_complete |
| V0 | V2 | development | R2 | multiview-20260916T183006Z-df9e3074 | 200 | 2 | 152 | -0.0124 | -0.0333 to 0.0042 | 7 / 7 | paired_bootstrap_complete |
| V0 | V3 | development | R2 | multiview-20260916T183006Z-df9e3074 | 200 | 2 | 100 | -0.0092 | -0.0354 to 0.0117 | 5 / 4 | paired_bootstrap_complete |
| V0 | V4 | development | R2 | multiview-20260916T183006Z-df9e3074 | 200 | 2 | 24 | 0.0000 | 0.0000 to 0.0000 | 0 / 0 | paired_bootstrap_complete |
| V0 | V5 | development | R2 | multiview-20260916T183006Z-df9e3074 | 200 | 2 | 19 | 0.0000 | 0.0000 to 0.0000 | 0 / 0 | paired_bootstrap_complete |
| V0 | O1 | development | R2 | multiview-20260916T183006Z-df9e3074 | 200 | 2 | 152 | 0.0098 | 0.0035 to 0.0184 | 15 / 0 | paired_bootstrap_complete |
| V0 | V1 | development | R2 | multiview-20260916T183006Z-df9e3074 | 200 | 4 | 152 | -0.0063 | -0.0306 to 0.0149 | 12 / 9 | paired_bootstrap_complete |
| V0 | V2 | development | R2 | multiview-20260916T183006Z-df9e3074 | 200 | 4 | 152 | -0.0288 | -0.0618 to -0.0022 | 11 / 14 | paired_bootstrap_complete |
| V0 | V3 | development | R2 | multiview-20260916T183006Z-df9e3074 | 200 | 4 | 100 | -0.0163 | -0.0457 to 0.0065 | 3 / 8 | paired_bootstrap_complete |
| V0 | V4 | development | R2 | multiview-20260916T183006Z-df9e3074 | 200 | 4 | 26 | -0.0455 | -0.1295 to 0.0000 | 0 / 2 | paired_bootstrap_complete |
| V0 | V5 | development | R2 | multiview-20260916T183006Z-df9e3074 | 200 | 4 | 21 | -0.0552 | -0.1580 to 0.0000 | 0 / 2 | paired_bootstrap_complete |
| V0 | O1 | development | R2 | multiview-20260916T183006Z-df9e3074 | 200 | 4 | 152 | 0.0278 | 0.0105 to 0.0509 | 20 / 0 | paired_bootstrap_complete |
| V0 | V1 | development | R2 | multiview-20260916T183006Z-df9e3074 | 200 | all | 152 | -0.0106 | -0.0338 to 0.0085 | 16 / 10 | paired_bootstrap_complete |
| V0 | V2 | development | R2 | multiview-20260916T183006Z-df9e3074 | 200 | all | 152 | -0.0226 | -0.0556 to 0.0053 | 16 / 15 | paired_bootstrap_complete |
| V0 | V3 | development | R2 | multiview-20260916T183006Z-df9e3074 | 200 | all | 100 | -0.0362 | -0.0691 to -0.0089 | 5 / 10 | paired_bootstrap_complete |
| V0 | V4 | development | R2 | multiview-20260916T183006Z-df9e3074 | 200 | all | 28 | -0.0426 | -0.1202 to 0.0000 | 0 / 3 | paired_bootstrap_complete |
| V0 | V5 | development | R2 | multiview-20260916T183006Z-df9e3074 | 200 | all | 23 | -0.0519 | -0.1498 to 0.0048 | 1 / 2 | paired_bootstrap_complete |
| V0 | O1 | development | R2 | multiview-20260916T183006Z-df9e3074 | 200 | all | 152 | 0.0505 | 0.0269 to 0.0782 | 28 / 0 | paired_bootstrap_complete |
| V0 | V1 | development | R2 | multiview-20260916T183006Z-df9e3074 | 1000 | 1 | 0 | not reported | not reported to not reported | not reported / not reported | no_common_eligible_queries |
| V0 | V2 | development | R2 | multiview-20260916T183006Z-df9e3074 | 1000 | 1 | 0 | not reported | not reported to not reported | not reported / not reported | no_common_eligible_queries |
| V0 | V3 | development | R2 | multiview-20260916T183006Z-df9e3074 | 1000 | 1 | 76 | 0.0000 | 0.0000 to 0.0000 | 0 / 0 | paired_bootstrap_complete |
| V0 | V4 | development | R2 | multiview-20260916T183006Z-df9e3074 | 1000 | 1 | 24 | 0.0000 | 0.0000 to 0.0000 | 0 / 0 | paired_bootstrap_complete |
| V0 | V5 | development | R2 | multiview-20260916T183006Z-df9e3074 | 1000 | 1 | 0 | not reported | not reported to not reported | not reported / not reported | no_common_eligible_queries |
| V0 | O1 | development | R2 | multiview-20260916T183006Z-df9e3074 | 1000 | 1 | 0 | not reported | not reported to not reported | not reported / not reported | no_common_eligible_queries |
| V0 | V1 | development | R2 | multiview-20260916T183006Z-df9e3074 | 1000 | 2 | 152 | -0.0049 | -0.0227 to 0.0074 | 9 / 3 | paired_bootstrap_complete |
| V0 | V2 | development | R2 | multiview-20260916T183006Z-df9e3074 | 1000 | 2 | 152 | -0.0174 | -0.0402 to -0.0006 | 4 / 7 | paired_bootstrap_complete |
| V0 | V3 | development | R2 | multiview-20260916T183006Z-df9e3074 | 1000 | 2 | 100 | -0.0099 | -0.0340 to 0.0071 | 4 / 3 | paired_bootstrap_complete |
| V0 | V4 | development | R2 | multiview-20260916T183006Z-df9e3074 | 1000 | 2 | 24 | 0.0000 | 0.0000 to 0.0000 | 0 / 0 | paired_bootstrap_complete |
| V0 | V5 | development | R2 | multiview-20260916T183006Z-df9e3074 | 1000 | 2 | 19 | 0.0000 | 0.0000 to 0.0000 | 0 / 0 | paired_bootstrap_complete |
| V0 | O1 | development | R2 | multiview-20260916T183006Z-df9e3074 | 1000 | 2 | 152 | 0.0088 | 0.0016 to 0.0203 | 9 / 0 | paired_bootstrap_complete |
| V0 | V1 | development | R2 | multiview-20260916T183006Z-df9e3074 | 1000 | 4 | 152 | -0.0072 | -0.0253 to 0.0051 | 8 / 6 | paired_bootstrap_complete |
| V0 | V2 | development | R2 | multiview-20260916T183006Z-df9e3074 | 1000 | 4 | 152 | -0.0293 | -0.0573 to -0.0065 | 7 / 11 | paired_bootstrap_complete |
| V0 | V3 | development | R2 | multiview-20260916T183006Z-df9e3074 | 1000 | 4 | 100 | -0.0129 | -0.0372 to 0.0045 | 3 / 5 | paired_bootstrap_complete |
| V0 | V4 | development | R2 | multiview-20260916T183006Z-df9e3074 | 1000 | 4 | 26 | -0.0212 | -0.0615 to 0.0000 | 0 / 2 | paired_bootstrap_complete |
| V0 | V5 | development | R2 | multiview-20260916T183006Z-df9e3074 | 1000 | 4 | 21 | -0.0262 | -0.0762 to 0.0000 | 0 / 2 | paired_bootstrap_complete |
| V0 | O1 | development | R2 | multiview-20260916T183006Z-df9e3074 | 1000 | 4 | 152 | 0.0145 | 0.0045 to 0.0280 | 12 / 0 | paired_bootstrap_complete |
| V0 | V1 | development | R2 | multiview-20260916T183006Z-df9e3074 | 1000 | all | 152 | -0.0131 | -0.0339 to 0.0062 | 7 / 8 | paired_bootstrap_complete |
| V0 | V2 | development | R2 | multiview-20260916T183006Z-df9e3074 | 1000 | all | 152 | -0.0230 | -0.0523 to 0.0012 | 12 / 11 | paired_bootstrap_complete |
| V0 | V3 | development | R2 | multiview-20260916T183006Z-df9e3074 | 1000 | all | 100 | -0.0318 | -0.0702 to 0.0005 | 2 / 8 | paired_bootstrap_complete |
| V0 | V4 | development | R2 | multiview-20260916T183006Z-df9e3074 | 1000 | all | 28 | -0.0196 | -0.0571 to 0.0000 | 0 / 2 | paired_bootstrap_complete |
| V0 | V5 | development | R2 | multiview-20260916T183006Z-df9e3074 | 1000 | all | 23 | -0.0239 | -0.0696 to 0.0000 | 0 / 2 | paired_bootstrap_complete |
| V0 | O1 | development | R2 | multiview-20260916T183006Z-df9e3074 | 1000 | all | 152 | 0.0353 | 0.0172 to 0.0572 | 20 / 0 | paired_bootstrap_complete |
| B0 | B1 | confirmation | R1 | baseline-20260916T185319Z-3d0b005e | 200 | not reported | 512 | 0.1002 | 0.0671 to 0.1313 | 106 / 34 | measured |
| B0 | B2 | confirmation | R1 | baseline-20260916T185319Z-3d0b005e | 200 | not reported | 512 | -0.0739 | -0.1142 to -0.0361 | 73 / 118 | measured |
| B1 | B2 | confirmation | R1 | baseline-20260916T185319Z-3d0b005e | 200 | not reported | 512 | -0.1741 | -0.2044 to -0.1443 | 2 / 116 | measured |
| B0 | B1 | confirmation | R2 | baseline-20260916T185319Z-3d0b005e | 200 | not reported | 512 | -0.3394 | -0.3787 to -0.3026 | 0 / 250 | measured |
| B0 | B2 | confirmation | R2 | baseline-20260916T185319Z-3d0b005e | 200 | not reported | 512 | -0.2530 | -0.2936 to -0.2158 | 25 / 213 | measured |
| B1 | B2 | confirmation | R2 | baseline-20260916T185319Z-3d0b005e | 200 | not reported | 512 | 0.0864 | 0.0670 to 0.1070 | 119 / 0 | measured |
| V0 | V1 | confirmation | R2 | multiview-20260916T190439Z-17df04b1 | 200 | all | 308 | -0.0098 | -0.0301 to 0.0103 | 40 / 42 | paired_bootstrap_complete |
| B0 | B1 | smoke | R1 | baseline-20260916T194505Z-f3c2a357 | 200 | not reported | 64 | 0.0793 | 0.0028 to 0.1592 | 9 / 5 | measured |
| B0 | B2 | smoke | R1 | baseline-20260916T194505Z-f3c2a357 | 200 | not reported | 64 | 0.0149 | -0.0680 to 0.0984 | 7 / 8 | measured |
| B1 | B2 | smoke | R1 | baseline-20260916T194505Z-f3c2a357 | 200 | not reported | 64 | -0.0644 | -0.1282 to -0.0077 | 2 / 5 | measured |
| B0 | B1 | smoke | R2 | baseline-20260916T194505Z-f3c2a357 | 200 | not reported | 64 | -0.0938 | -0.1555 to -0.0448 | 0 / 16 | measured |
| B0 | B2 | smoke | R2 | baseline-20260916T194505Z-f3c2a357 | 200 | not reported | 64 | -0.0608 | -0.1298 to 0.0054 | 2 / 14 | measured |
| B1 | B2 | smoke | R2 | baseline-20260916T194505Z-f3c2a357 | 200 | not reported | 64 | 0.0330 | 0.0007 to 0.0807 | 4 / 0 | measured |

## Candidate expansion and error attribution

### Coverage and pruning accounting

| Method | Cohort | Regime | Run | Cap | Full coverage | Mass coverage | Shortlist coverage | Conditional MRR@25 | MRR@25 | Evidence status |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| neutral_mass_absolute_distance_deterministic | smoke | R1 | baseline-20260916T173856Z-b28b8db8 | 200 | 0.2500 | 0.2500 | 0.2500 | 0.3752 | 0.0938 | measured |
| indexed_entropy_jsd_retrieval_approximation | smoke | R1 | baseline-20260916T173856Z-b28b8db8 | 200 | 0.2500 | 0.2500 | 0.2500 | 0.6923 | 0.1731 | measured |
| nearest_neighbor_fingerprint_propagation_fallback | smoke | R1 | baseline-20260916T173856Z-b28b8db8 | 200 | 0.2500 | 0.2500 | 0.2500 | 0.4421 | 0.1105 | superseded; replacement `baseline-20260916T180203Z-d2e5f054`; superseded: B2 used raw source-specific normalized SMILES instead of immutable canonical tautomer SMILES; rep… |
| neutral_mass_absolute_distance_deterministic | smoke | R2 | baseline-20260916T173856Z-b28b8db8 | 200 | 0.2500 | 0.2500 | 0.2500 | 0.3752 | 0.0938 | measured |
| indexed_entropy_jsd_retrieval_approximation | smoke | R2 | baseline-20260916T173856Z-b28b8db8 | 200 | 0.2500 | 0.2500 | 0.2500 | 0.0000 | 0.0000 | measured |
| nearest_neighbor_fingerprint_propagation_fallback | smoke | R2 | baseline-20260916T173856Z-b28b8db8 | 200 | 0.2500 | 0.2500 | 0.2500 | 0.1344 | 0.0336 | superseded; replacement `baseline-20260916T180203Z-d2e5f054`; superseded: B2 used raw source-specific normalized SMILES instead of immutable canonical tautomer SMILES; rep… |
| neutral_mass_absolute_distance_deterministic | smoke | R1 | baseline-20260916T180203Z-d2e5f054 | 200 | 0.2500 | 0.2500 | 0.2500 | 0.3752 | 0.0938 | measured |
| indexed_entropy_jsd_retrieval_approximation | smoke | R1 | baseline-20260916T180203Z-d2e5f054 | 200 | 0.2500 | 0.2500 | 0.2500 | 0.6923 | 0.1731 | measured |
| nearest_neighbor_fingerprint_propagation_fallback | smoke | R1 | baseline-20260916T180203Z-d2e5f054 | 200 | 0.2500 | 0.2500 | 0.2500 | 0.4349 | 0.1087 | measured |
| neutral_mass_absolute_distance_deterministic | smoke | R2 | baseline-20260916T180203Z-d2e5f054 | 200 | 0.2500 | 0.2500 | 0.2500 | 0.3752 | 0.0938 | measured |
| indexed_entropy_jsd_retrieval_approximation | smoke | R2 | baseline-20260916T180203Z-d2e5f054 | 200 | 0.2500 | 0.2500 | 0.2500 | 0.0000 | 0.0000 | measured |
| nearest_neighbor_fingerprint_propagation_fallback | smoke | R2 | baseline-20260916T180203Z-d2e5f054 | 200 | 0.2500 | 0.2500 | 0.2500 | 0.1321 | 0.0330 | measured |
| neutral_mass_absolute_distance_deterministic | development | R1 | baseline-20260916T180648Z-9af9fa5c | 200 | 0.4531 | 0.4531 | 0.4219 | 0.7026 | 0.2964 | measured |
| indexed_entropy_jsd_retrieval_approximation | development | R1 | baseline-20260916T180648Z-9af9fa5c | 200 | 0.4531 | 0.4531 | 0.4219 | 0.7638 | 0.3222 | measured |
| nearest_neighbor_fingerprint_propagation_fallback | development | R1 | baseline-20260916T180648Z-9af9fa5c | 200 | 0.4531 | 0.4531 | 0.4219 | 0.4727 | 0.1994 | measured |
| neutral_mass_absolute_distance_deterministic | development | R1 | baseline-20260916T180648Z-9af9fa5c | 1000 | 0.4531 | 0.4531 | 0.4219 | 0.7026 | 0.2964 | measured |
| indexed_entropy_jsd_retrieval_approximation | development | R1 | baseline-20260916T180648Z-9af9fa5c | 1000 | 0.4531 | 0.4531 | 0.4219 | 0.7478 | 0.3155 | measured |
| nearest_neighbor_fingerprint_propagation_fallback | development | R1 | baseline-20260916T180648Z-9af9fa5c | 1000 | 0.4531 | 0.4531 | 0.4219 | 0.3876 | 0.1635 | measured |
| neutral_mass_absolute_distance_deterministic | development | R2 | baseline-20260916T180648Z-9af9fa5c | 200 | 0.4531 | 0.4531 | 0.4219 | 0.7026 | 0.2964 | measured |
| indexed_entropy_jsd_retrieval_approximation | development | R2 | baseline-20260916T180648Z-9af9fa5c | 200 | 0.4531 | 0.4531 | 0.4219 | 0.0000 | 0.0000 | measured |
| nearest_neighbor_fingerprint_propagation_fallback | development | R2 | baseline-20260916T180648Z-9af9fa5c | 200 | 0.4531 | 0.4531 | 0.4219 | 0.2246 | 0.0947 | measured |
| neutral_mass_absolute_distance_deterministic | development | R2 | baseline-20260916T180648Z-9af9fa5c | 1000 | 0.4531 | 0.4531 | 0.4219 | 0.7026 | 0.2964 | measured |
| indexed_entropy_jsd_retrieval_approximation | development | R2 | baseline-20260916T180648Z-9af9fa5c | 1000 | 0.4531 | 0.4531 | 0.4219 | 0.0000 | 0.0000 | measured |
| nearest_neighbor_fingerprint_propagation_fallback | development | R2 | baseline-20260916T180648Z-9af9fa5c | 1000 | 0.4531 | 0.4531 | 0.4219 | 0.1566 | 0.0661 | measured |
| neutral_mass_absolute_distance_deterministic | confirmation | R1 | baseline-20260916T185319Z-3d0b005e | 200 | 0.5742 | 0.5742 | 0.5098 | 0.6658 | 0.3394 | measured |
| indexed_entropy_jsd_retrieval_approximation | confirmation | R1 | baseline-20260916T185319Z-3d0b005e | 200 | 0.5742 | 0.5742 | 0.5098 | 0.8624 | 0.4396 | measured |
| nearest_neighbor_fingerprint_propagation_fallback | confirmation | R1 | baseline-20260916T185319Z-3d0b005e | 200 | 0.5742 | 0.5742 | 0.5098 | 0.5208 | 0.2655 | measured |
| neutral_mass_absolute_distance_deterministic | confirmation | R2 | baseline-20260916T185319Z-3d0b005e | 200 | 0.5742 | 0.5742 | 0.5098 | 0.6658 | 0.3394 | measured |
| indexed_entropy_jsd_retrieval_approximation | confirmation | R2 | baseline-20260916T185319Z-3d0b005e | 200 | 0.5742 | 0.5742 | 0.5098 | 0.0000 | 0.0000 | measured |
| nearest_neighbor_fingerprint_propagation_fallback | confirmation | R2 | baseline-20260916T185319Z-3d0b005e | 200 | 0.5742 | 0.5742 | 0.5098 | 0.1695 | 0.0864 | measured |
| neutral_mass_absolute_distance_deterministic | smoke | R1 | baseline-20260916T194505Z-f3c2a357 | 200 | 0.2500 | 0.2500 | 0.2500 | 0.3752 | 0.0938 | measured |
| indexed_entropy_jsd_retrieval_approximation | smoke | R1 | baseline-20260916T194505Z-f3c2a357 | 200 | 0.2500 | 0.2500 | 0.2500 | 0.6923 | 0.1731 | measured |
| nearest_neighbor_fingerprint_propagation_fallback | smoke | R1 | baseline-20260916T194505Z-f3c2a357 | 200 | 0.2500 | 0.2500 | 0.2500 | 0.4349 | 0.1087 | measured |
| neutral_mass_absolute_distance_deterministic | smoke | R2 | baseline-20260916T194505Z-f3c2a357 | 200 | 0.2500 | 0.2500 | 0.2500 | 0.3752 | 0.0938 | measured |
| indexed_entropy_jsd_retrieval_approximation | smoke | R2 | baseline-20260916T194505Z-f3c2a357 | 200 | 0.2500 | 0.2500 | 0.2500 | 0.0000 | 0.0000 | measured |
| nearest_neighbor_fingerprint_propagation_fallback | smoke | R2 | baseline-20260916T194505Z-f3c2a357 | 200 | 0.2500 | 0.2500 | 0.2500 | 0.1321 | 0.0330 | measured |

### Failure-stage evidence

This is a direct aggregation of saved per-query `*_failure_stage` fields in `tables/candidate_failure_accounting.csv`, separated by producing run, cohort, regime, cap, and method. Repeated runs are not silently pooled.

| Run | Evaluation / parent cohort | Regime | Cap | Method | Failure stage | N / denominator |
| --- | --- | --- | --- | --- | --- | --- |
| baseline-20260916T173856Z-b28b8db8 | smoke / development | R1 | 200 | B0 | answer_absent_full_P0 | 44 / 64 |
| baseline-20260916T173856Z-b28b8db8 | smoke / development | R1 | 200 | B1 | answer_absent_full_P0 | 48 / 64 |
| baseline-20260916T173856Z-b28b8db8 | smoke / development | R1 | 200 | B2 | answer_absent_full_P0 | 48 / 64 |
| baseline-20260916T173856Z-b28b8db8 | smoke / development | R1 | 200 | B0 | answer_ranked_top25 | 16 / 64 |
| baseline-20260916T173856Z-b28b8db8 | smoke / development | R1 | 200 | B1 | answer_ranked_top25 | 12 / 64 |
| baseline-20260916T173856Z-b28b8db8 | smoke / development | R1 | 200 | B2 | answer_ranked_top25 | 11 / 64 |
| baseline-20260916T173856Z-b28b8db8 | smoke / development | R1 | 200 | B1 | answer_present_but_not_ranked_top25 | 4 / 64 |
| baseline-20260916T173856Z-b28b8db8 | smoke / development | R1 | 200 | B2 | answer_present_but_not_ranked_top25 | 5 / 64 |
| baseline-20260916T173856Z-b28b8db8 | smoke / development | R1 | 200 | B0 | unsupported_adduct_or_precursor | 4 / 64 |
| baseline-20260916T173856Z-b28b8db8 | smoke / development | R2 | 200 | B0 | answer_absent_full_P0 | 44 / 64 |
| baseline-20260916T173856Z-b28b8db8 | smoke / development | R2 | 200 | B1 | r2_exact_library_zero_by_construction | 64 / 64 |
| baseline-20260916T173856Z-b28b8db8 | smoke / development | R2 | 200 | B2 | answer_absent_full_P0 | 48 / 64 |
| baseline-20260916T173856Z-b28b8db8 | smoke / development | R2 | 200 | B0 | answer_ranked_top25 | 16 / 64 |
| baseline-20260916T173856Z-b28b8db8 | smoke / development | R2 | 200 | B2 | answer_ranked_top25 | 4 / 64 |
| baseline-20260916T173856Z-b28b8db8 | smoke / development | R2 | 200 | B2 | answer_present_but_not_ranked_top25 | 12 / 64 |
| baseline-20260916T173856Z-b28b8db8 | smoke / development | R2 | 200 | B0 | unsupported_adduct_or_precursor | 4 / 64 |
| baseline-20260916T180203Z-d2e5f054 | smoke / development | R1 | 200 | B0 | answer_absent_full_P0 | 44 / 64 |
| baseline-20260916T180203Z-d2e5f054 | smoke / development | R1 | 200 | B1 | answer_absent_full_P0 | 48 / 64 |
| baseline-20260916T180203Z-d2e5f054 | smoke / development | R1 | 200 | B2 | answer_absent_full_P0 | 48 / 64 |
| baseline-20260916T180203Z-d2e5f054 | smoke / development | R1 | 200 | B0 | answer_ranked_top25 | 16 / 64 |
| baseline-20260916T180203Z-d2e5f054 | smoke / development | R1 | 200 | B1 | answer_ranked_top25 | 12 / 64 |
| baseline-20260916T180203Z-d2e5f054 | smoke / development | R1 | 200 | B2 | answer_ranked_top25 | 10 / 64 |
| baseline-20260916T180203Z-d2e5f054 | smoke / development | R1 | 200 | B1 | answer_present_but_not_ranked_top25 | 4 / 64 |
| baseline-20260916T180203Z-d2e5f054 | smoke / development | R1 | 200 | B2 | answer_present_but_not_ranked_top25 | 6 / 64 |
| baseline-20260916T180203Z-d2e5f054 | smoke / development | R1 | 200 | B0 | unsupported_adduct_or_precursor | 4 / 64 |
| baseline-20260916T180203Z-d2e5f054 | smoke / development | R2 | 200 | B0 | answer_absent_full_P0 | 44 / 64 |
| baseline-20260916T180203Z-d2e5f054 | smoke / development | R2 | 200 | B1 | r2_exact_library_zero_by_construction | 64 / 64 |
| baseline-20260916T180203Z-d2e5f054 | smoke / development | R2 | 200 | B2 | answer_absent_full_P0 | 48 / 64 |
| baseline-20260916T180203Z-d2e5f054 | smoke / development | R2 | 200 | B0 | answer_ranked_top25 | 16 / 64 |
| baseline-20260916T180203Z-d2e5f054 | smoke / development | R2 | 200 | B2 | answer_ranked_top25 | 4 / 64 |
| baseline-20260916T180203Z-d2e5f054 | smoke / development | R2 | 200 | B2 | answer_present_but_not_ranked_top25 | 12 / 64 |
| baseline-20260916T180203Z-d2e5f054 | smoke / development | R2 | 200 | B0 | unsupported_adduct_or_precursor | 4 / 64 |
| baseline-20260916T180648Z-9af9fa5c | development | R1 | 200 | B0 | answer_absent_full_P0 | 124 / 256 |
| baseline-20260916T180648Z-9af9fa5c | development | R1 | 200 | B1 | answer_absent_full_P0 | 140 / 256 |
| baseline-20260916T180648Z-9af9fa5c | development | R1 | 200 | B2 | answer_absent_full_P0 | 140 / 256 |
| baseline-20260916T180648Z-9af9fa5c | development | R1 | 200 | B0 | answer_ranked_top25 | 106 / 256 |
| baseline-20260916T180648Z-9af9fa5c | development | R1 | 200 | B1 | answer_ranked_top25 | 89 / 256 |
| baseline-20260916T180648Z-9af9fa5c | development | R1 | 200 | B2 | answer_ranked_top25 | 66 / 256 |
| baseline-20260916T180648Z-9af9fa5c | development | R1 | 200 | B0 | unsupported_adduct_or_precursor | 22 / 256 |
| baseline-20260916T180648Z-9af9fa5c | development | R1 | 200 | B0 | answer_lost_at_candidate_cap | 2 / 256 |
| baseline-20260916T180648Z-9af9fa5c | development | R1 | 200 | B1 | answer_lost_at_candidate_cap | 8 / 256 |
| baseline-20260916T180648Z-9af9fa5c | development | R1 | 200 | B2 | answer_lost_at_candidate_cap | 8 / 256 |
| baseline-20260916T180648Z-9af9fa5c | development | R1 | 200 | B1 | answer_present_but_not_ranked_top25 | 19 / 256 |
| baseline-20260916T180648Z-9af9fa5c | development | R1 | 200 | B2 | answer_present_but_not_ranked_top25 | 42 / 256 |
| baseline-20260916T180648Z-9af9fa5c | development | R1 | 200 | B0 | answer_present_but_not_ranked_top25 | 2 / 256 |
| baseline-20260916T180648Z-9af9fa5c | development | R1 | 1000 | B0 | answer_absent_full_P0 | 124 / 256 |
| baseline-20260916T180648Z-9af9fa5c | development | R1 | 1000 | B1 | answer_absent_full_P0 | 140 / 256 |
| baseline-20260916T180648Z-9af9fa5c | development | R1 | 1000 | B2 | answer_absent_full_P0 | 140 / 256 |
| baseline-20260916T180648Z-9af9fa5c | development | R1 | 1000 | B0 | answer_ranked_top25 | 106 / 256 |
| baseline-20260916T180648Z-9af9fa5c | development | R1 | 1000 | B1 | answer_ranked_top25 | 86 / 256 |
| baseline-20260916T180648Z-9af9fa5c | development | R1 | 1000 | B2 | answer_ranked_top25 | 58 / 256 |
| baseline-20260916T180648Z-9af9fa5c | development | R1 | 1000 | B1 | answer_present_but_not_ranked_top25 | 22 / 256 |
| baseline-20260916T180648Z-9af9fa5c | development | R1 | 1000 | B0 | unsupported_adduct_or_precursor | 22 / 256 |
| baseline-20260916T180648Z-9af9fa5c | development | R1 | 1000 | B0 | answer_lost_at_candidate_cap | 2 / 256 |
| baseline-20260916T180648Z-9af9fa5c | development | R1 | 1000 | B1 | answer_lost_at_candidate_cap | 8 / 256 |
| baseline-20260916T180648Z-9af9fa5c | development | R1 | 1000 | B2 | answer_lost_at_candidate_cap | 8 / 256 |
| baseline-20260916T180648Z-9af9fa5c | development | R1 | 1000 | B2 | answer_present_but_not_ranked_top25 | 50 / 256 |
| baseline-20260916T180648Z-9af9fa5c | development | R1 | 1000 | B0 | answer_present_but_not_ranked_top25 | 2 / 256 |
| baseline-20260916T180648Z-9af9fa5c | development | R2 | 200 | B0 | answer_absent_full_P0 | 124 / 256 |
| baseline-20260916T180648Z-9af9fa5c | development | R2 | 200 | B1 | r2_exact_library_zero_by_construction | 256 / 256 |
| baseline-20260916T180648Z-9af9fa5c | development | R2 | 200 | B2 | answer_absent_full_P0 | 140 / 256 |
| baseline-20260916T180648Z-9af9fa5c | development | R2 | 200 | B0 | answer_ranked_top25 | 106 / 256 |
| baseline-20260916T180648Z-9af9fa5c | development | R2 | 200 | B2 | answer_ranked_top25 | 45 / 256 |
| baseline-20260916T180648Z-9af9fa5c | development | R2 | 200 | B0 | unsupported_adduct_or_precursor | 22 / 256 |
| baseline-20260916T180648Z-9af9fa5c | development | R2 | 200 | B0 | answer_lost_at_candidate_cap | 2 / 256 |
| baseline-20260916T180648Z-9af9fa5c | development | R2 | 200 | B2 | answer_lost_at_candidate_cap | 8 / 256 |
| baseline-20260916T180648Z-9af9fa5c | development | R2 | 200 | B2 | answer_present_but_not_ranked_top25 | 63 / 256 |
| baseline-20260916T180648Z-9af9fa5c | development | R2 | 200 | B0 | answer_present_but_not_ranked_top25 | 2 / 256 |
| baseline-20260916T180648Z-9af9fa5c | development | R2 | 1000 | B0 | answer_absent_full_P0 | 124 / 256 |
| baseline-20260916T180648Z-9af9fa5c | development | R2 | 1000 | B1 | r2_exact_library_zero_by_construction | 256 / 256 |
| baseline-20260916T180648Z-9af9fa5c | development | R2 | 1000 | B2 | answer_absent_full_P0 | 140 / 256 |
| baseline-20260916T180648Z-9af9fa5c | development | R2 | 1000 | B0 | answer_ranked_top25 | 106 / 256 |
| baseline-20260916T180648Z-9af9fa5c | development | R2 | 1000 | B2 | answer_ranked_top25 | 32 / 256 |
| baseline-20260916T180648Z-9af9fa5c | development | R2 | 1000 | B2 | answer_present_but_not_ranked_top25 | 76 / 256 |
| baseline-20260916T180648Z-9af9fa5c | development | R2 | 1000 | B0 | unsupported_adduct_or_precursor | 22 / 256 |
| baseline-20260916T180648Z-9af9fa5c | development | R2 | 1000 | B0 | answer_lost_at_candidate_cap | 2 / 256 |
| baseline-20260916T180648Z-9af9fa5c | development | R2 | 1000 | B2 | answer_lost_at_candidate_cap | 8 / 256 |
| baseline-20260916T180648Z-9af9fa5c | development | R2 | 1000 | B0 | answer_present_but_not_ranked_top25 | 2 / 256 |
| baseline-20260916T185319Z-3d0b005e | confirmation | R1 | 200 | B0 | answer_ranked_top25 | 250 / 512 |
| baseline-20260916T185319Z-3d0b005e | confirmation | R1 | 200 | B1 | answer_ranked_top25 | 233 / 512 |
| baseline-20260916T185319Z-3d0b005e | confirmation | R1 | 200 | B2 | answer_ranked_top25 | 188 / 512 |
| baseline-20260916T185319Z-3d0b005e | confirmation | R1 | 200 | B0 | unsupported_adduct_or_precursor | 68 / 512 |
| baseline-20260916T185319Z-3d0b005e | confirmation | R1 | 200 | B1 | answer_absent_full_P0 | 218 / 512 |
| baseline-20260916T185319Z-3d0b005e | confirmation | R1 | 200 | B2 | answer_absent_full_P0 | 218 / 512 |
| baseline-20260916T185319Z-3d0b005e | confirmation | R1 | 200 | B0 | answer_absent_full_P0 | 172 / 512 |
| baseline-20260916T185319Z-3d0b005e | confirmation | R1 | 200 | B2 | answer_present_but_not_ranked_top25 | 73 / 512 |
| baseline-20260916T185319Z-3d0b005e | confirmation | R1 | 200 | B0 | answer_present_but_not_ranked_top25 | 11 / 512 |
| baseline-20260916T185319Z-3d0b005e | confirmation | R1 | 200 | B1 | answer_present_but_not_ranked_top25 | 28 / 512 |
| baseline-20260916T185319Z-3d0b005e | confirmation | R1 | 200 | B0 | answer_lost_at_candidate_cap | 11 / 512 |
| baseline-20260916T185319Z-3d0b005e | confirmation | R1 | 200 | B1 | answer_lost_at_candidate_cap | 33 / 512 |
| baseline-20260916T185319Z-3d0b005e | confirmation | R1 | 200 | B2 | answer_lost_at_candidate_cap | 33 / 512 |
| baseline-20260916T185319Z-3d0b005e | confirmation | R2 | 200 | B0 | answer_ranked_top25 | 250 / 512 |
| baseline-20260916T185319Z-3d0b005e | confirmation | R2 | 200 | B1 | r2_exact_library_zero_by_construction | 512 / 512 |
| baseline-20260916T185319Z-3d0b005e | confirmation | R2 | 200 | B2 | answer_present_but_not_ranked_top25 | 142 / 512 |
| baseline-20260916T185319Z-3d0b005e | confirmation | R2 | 200 | B0 | unsupported_adduct_or_precursor | 68 / 512 |
| baseline-20260916T185319Z-3d0b005e | confirmation | R2 | 200 | B2 | answer_absent_full_P0 | 218 / 512 |
| baseline-20260916T185319Z-3d0b005e | confirmation | R2 | 200 | B0 | answer_absent_full_P0 | 172 / 512 |
| baseline-20260916T185319Z-3d0b005e | confirmation | R2 | 200 | B2 | answer_ranked_top25 | 119 / 512 |
| baseline-20260916T185319Z-3d0b005e | confirmation | R2 | 200 | B0 | answer_present_but_not_ranked_top25 | 11 / 512 |
| baseline-20260916T185319Z-3d0b005e | confirmation | R2 | 200 | B0 | answer_lost_at_candidate_cap | 11 / 512 |
| baseline-20260916T185319Z-3d0b005e | confirmation | R2 | 200 | B2 | answer_lost_at_candidate_cap | 33 / 512 |
| baseline-20260916T194505Z-f3c2a357 | smoke / development | R1 | 200 | B0 | answer_absent_full_P0 | 44 / 64 |
| baseline-20260916T194505Z-f3c2a357 | smoke / development | R1 | 200 | B1 | answer_absent_full_P0 | 48 / 64 |
| baseline-20260916T194505Z-f3c2a357 | smoke / development | R1 | 200 | B2 | answer_absent_full_P0 | 48 / 64 |
| baseline-20260916T194505Z-f3c2a357 | smoke / development | R1 | 200 | B0 | answer_ranked_top25 | 16 / 64 |
| baseline-20260916T194505Z-f3c2a357 | smoke / development | R1 | 200 | B1 | answer_ranked_top25 | 12 / 64 |
| baseline-20260916T194505Z-f3c2a357 | smoke / development | R1 | 200 | B2 | answer_ranked_top25 | 10 / 64 |
| baseline-20260916T194505Z-f3c2a357 | smoke / development | R1 | 200 | B1 | answer_present_but_not_ranked_top25 | 4 / 64 |
| baseline-20260916T194505Z-f3c2a357 | smoke / development | R1 | 200 | B2 | answer_present_but_not_ranked_top25 | 6 / 64 |
| baseline-20260916T194505Z-f3c2a357 | smoke / development | R1 | 200 | B0 | unsupported_adduct_or_precursor | 4 / 64 |
| baseline-20260916T194505Z-f3c2a357 | smoke / development | R2 | 200 | B0 | answer_absent_full_P0 | 44 / 64 |
| baseline-20260916T194505Z-f3c2a357 | smoke / development | R2 | 200 | B1 | r2_exact_library_zero_by_construction | 64 / 64 |
| baseline-20260916T194505Z-f3c2a357 | smoke / development | R2 | 200 | B2 | answer_absent_full_P0 | 48 / 64 |
| baseline-20260916T194505Z-f3c2a357 | smoke / development | R2 | 200 | B0 | answer_ranked_top25 | 16 / 64 |
| baseline-20260916T194505Z-f3c2a357 | smoke / development | R2 | 200 | B2 | answer_ranked_top25 | 4 / 64 |
| baseline-20260916T194505Z-f3c2a357 | smoke / development | R2 | 200 | B2 | answer_present_but_not_ranked_top25 | 12 / 64 |
| baseline-20260916T194505Z-f3c2a357 | smoke / development | R2 | 200 | B0 | unsupported_adduct_or_precursor | 4 / 64 |

Absent aggregate failure attribution means **not run**, not zero failures.

## Multiview evidence

### Frozen development selection contract

[Locally measured] Development-only selection froze `V1-V0` at R2/cap 200/all views; selection status `frozen_development_selection_not_confirmation_evidence`; manifest SHA-256 `1e9262b7d81b…`. Only a paired confirmation row that repeats this exact manifest, selected pair, regime, cap, view budget, compatibility-filter version, fixed candidate universe, and frozen-development calibration can inform H2.

### Per-method aggregate results

| Method | Cohort | Regime | Cap | View budget | N | Common eligible | V0 fallbacks | MRR@25 | Hit@1 | Fixed universe | Calibration status | Run | Selection manifest | Notes |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| V0 | development | R2 | 200 | 1 | 256 | 256 | 0 | 0.0947 | 0.0703 | True | development_exploratory_self_fit_label_free | multiview-20260916T183006Z-df9e3074 | not reported | Fixed quality-selected primary view; raw B2 ranking unchanged. Fusion considers only exact audited polarity/adduct matc… |
| V1 | development | R2 | 200 | 1 | 256 | 0 | 256 | 0.0947 | 0.0703 | True | development_exploratory_self_fit_label_free | multiview-20260916T183006Z-df9e3074 | not reported | Mean of calibrated compatible-view B2 scores; V0 fallback outside common multiview subset. Fusion considers only exact … |
| V2 | development | R2 | 200 | 1 | 256 | 0 | 256 | 0.0947 | 0.0703 | True | development_exploratory_self_fit_label_free | multiview-20260916T183006Z-df9e3074 | not reported | Maximum of calibrated compatible-view B2 scores; V0 fallback outside common multiview subset. Fusion considers only exa… |
| V3 | development | R2 | 200 | 1 | 256 | 76 | 180 | 0.0947 | 0.0703 | True | development_exploratory_self_fit_label_free | multiview-20260916T183006Z-df9e3074 | not reported | Compatible singleton-energy rows with calibrated mean fusion; V0 fallback when absent. Fusion considers only exact audi… |
| V4 | development | R2 | 200 | 1 | 256 | 24 | 232 | 0.0947 | 0.0703 | True | development_exploratory_self_fit_label_free | multiview-20260916T183006Z-df9e3074 | not reported | Compatible merged-energy rows with calibrated mean fusion; V0 fallback when absent. Fusion considers only exact audited… |
| V5 | development | R2 | 200 | 1 | 256 | 0 | 256 | 0.0947 | 0.0703 | True | development_exploratory_self_fit_label_free | multiview-20260916T183006Z-df9e3074 | not reported | Compatible singleton/merged union with calibrated mean fusion; V0 fallback unless both are present. Fusion considers on… |
| O1 | development | R2 | 200 | 1 | 256 | 0 | 256 | 0.0947 | 0.0703 | True | development_exploratory_self_fit_label_free | multiview-20260916T183006Z-df9e3074 | not reported | Oracle best individual compatible-view reciprocal rank after seeing the answer; diagnostic only, never deployable. Fusi… |
| V0 | development | R2 | 200 | 2 | 256 | 256 | 0 | 0.0947 | 0.0703 | True | development_exploratory_self_fit_label_free | multiview-20260916T183006Z-df9e3074 | not reported | Fixed quality-selected primary view; raw B2 ranking unchanged. Fusion considers only exact audited polarity/adduct matc… |
| V1 | development | R2 | 200 | 2 | 256 | 152 | 104 | 0.0935 | 0.0664 | True | development_exploratory_self_fit_label_free | multiview-20260916T183006Z-df9e3074 | not reported | Mean of calibrated compatible-view B2 scores; V0 fallback outside common multiview subset. Fusion considers only exact … |
| V2 | development | R2 | 200 | 2 | 256 | 152 | 104 | 0.0873 | 0.0586 | True | development_exploratory_self_fit_label_free | multiview-20260916T183006Z-df9e3074 | not reported | Maximum of calibrated compatible-view B2 scores; V0 fallback outside common multiview subset. Fusion considers only exa… |
| V3 | development | R2 | 200 | 2 | 256 | 100 | 156 | 0.0912 | 0.0625 | True | development_exploratory_self_fit_label_free | multiview-20260916T183006Z-df9e3074 | not reported | Compatible singleton-energy rows with calibrated mean fusion; V0 fallback when absent. Fusion considers only exact audi… |
| V4 | development | R2 | 200 | 2 | 256 | 24 | 232 | 0.0947 | 0.0703 | True | development_exploratory_self_fit_label_free | multiview-20260916T183006Z-df9e3074 | not reported | Compatible merged-energy rows with calibrated mean fusion; V0 fallback when absent. Fusion considers only exact audited… |
| V5 | development | R2 | 200 | 2 | 256 | 19 | 237 | 0.0947 | 0.0703 | True | development_exploratory_self_fit_label_free | multiview-20260916T183006Z-df9e3074 | not reported | Compatible singleton/merged union with calibrated mean fusion; V0 fallback unless both are present. Fusion considers on… |
| O1 | development | R2 | 200 | 2 | 256 | 152 | 104 | 0.1005 | 0.0703 | True | development_exploratory_self_fit_label_free | multiview-20260916T183006Z-df9e3074 | not reported | Oracle best individual compatible-view reciprocal rank after seeing the answer; diagnostic only, never deployable. Fusi… |
| V0 | development | R2 | 200 | 4 | 256 | 256 | 0 | 0.0947 | 0.0703 | True | development_exploratory_self_fit_label_free | multiview-20260916T183006Z-df9e3074 | not reported | Fixed quality-selected primary view; raw B2 ranking unchanged. Fusion considers only exact audited polarity/adduct matc… |
| V1 | development | R2 | 200 | 4 | 256 | 152 | 104 | 0.0910 | 0.0625 | True | development_exploratory_self_fit_label_free | multiview-20260916T183006Z-df9e3074 | not reported | Mean of calibrated compatible-view B2 scores; V0 fallback outside common multiview subset. Fusion considers only exact … |
| V2 | development | R2 | 200 | 4 | 256 | 152 | 104 | 0.0777 | 0.0469 | True | development_exploratory_self_fit_label_free | multiview-20260916T183006Z-df9e3074 | not reported | Maximum of calibrated compatible-view B2 scores; V0 fallback outside common multiview subset. Fusion considers only exa… |
| V3 | development | R2 | 200 | 4 | 256 | 100 | 156 | 0.0884 | 0.0586 | True | development_exploratory_self_fit_label_free | multiview-20260916T183006Z-df9e3074 | not reported | Compatible singleton-energy rows with calibrated mean fusion; V0 fallback when absent. Fusion considers only exact audi… |
| V4 | development | R2 | 200 | 4 | 256 | 26 | 230 | 0.0901 | 0.0664 | True | development_exploratory_self_fit_label_free | multiview-20260916T183006Z-df9e3074 | not reported | Compatible merged-energy rows with calibrated mean fusion; V0 fallback when absent. Fusion considers only exact audited… |
| V5 | development | R2 | 200 | 4 | 256 | 21 | 235 | 0.0902 | 0.0664 | True | development_exploratory_self_fit_label_free | multiview-20260916T183006Z-df9e3074 | not reported | Compatible singleton/merged union with calibrated mean fusion; V0 fallback unless both are present. Fusion considers on… |
| O1 | development | R2 | 200 | 4 | 256 | 152 | 104 | 0.1112 | 0.0781 | True | development_exploratory_self_fit_label_free | multiview-20260916T183006Z-df9e3074 | not reported | Oracle best individual compatible-view reciprocal rank after seeing the answer; diagnostic only, never deployable. Fusi… |
| V0 | development | R2 | 200 | all | 256 | 256 | 0 | 0.0947 | 0.0703 | True | development_exploratory_self_fit_label_free | multiview-20260916T183006Z-df9e3074 | not reported | Fixed quality-selected primary view; raw B2 ranking unchanged. Fusion considers only exact audited polarity/adduct matc… |
| V1 | development | R2 | 200 | all | 256 | 152 | 104 | 0.0885 | 0.0547 | True | development_exploratory_self_fit_label_free | multiview-20260916T183006Z-df9e3074 | not reported | Mean of calibrated compatible-view B2 scores; V0 fallback outside common multiview subset. Fusion considers only exact … |
| V2 | development | R2 | 200 | all | 256 | 152 | 104 | 0.0813 | 0.0469 | True | development_exploratory_self_fit_label_free | multiview-20260916T183006Z-df9e3074 | not reported | Maximum of calibrated compatible-view B2 scores; V0 fallback outside common multiview subset. Fusion considers only exa… |
| V3 | development | R2 | 200 | all | 256 | 100 | 156 | 0.0806 | 0.0469 | True | development_exploratory_self_fit_label_free | multiview-20260916T183006Z-df9e3074 | not reported | Compatible singleton-energy rows with calibrated mean fusion; V0 fallback when absent. Fusion considers only exact audi… |
| V4 | development | R2 | 200 | all | 256 | 28 | 228 | 0.0901 | 0.0664 | True | development_exploratory_self_fit_label_free | multiview-20260916T183006Z-df9e3074 | not reported | Compatible merged-energy rows with calibrated mean fusion; V0 fallback when absent. Fusion considers only exact audited… |
| V5 | development | R2 | 200 | all | 256 | 23 | 233 | 0.0901 | 0.0664 | True | development_exploratory_self_fit_label_free | multiview-20260916T183006Z-df9e3074 | not reported | Compatible singleton/merged union with calibrated mean fusion; V0 fallback unless both are present. Fusion considers on… |
| O1 | development | R2 | 200 | all | 256 | 152 | 104 | 0.1247 | 0.0820 | True | development_exploratory_self_fit_label_free | multiview-20260916T183006Z-df9e3074 | not reported | Oracle best individual compatible-view reciprocal rank after seeing the answer; diagnostic only, never deployable. Fusi… |
| V0 | development | R2 | 1000 | 1 | 256 | 256 | 0 | 0.0661 | 0.0469 | True | development_exploratory_self_fit_label_free | multiview-20260916T183006Z-df9e3074 | not reported | Fixed quality-selected primary view; raw B2 ranking unchanged. Fusion considers only exact audited polarity/adduct matc… |
| V1 | development | R2 | 1000 | 1 | 256 | 0 | 256 | 0.0661 | 0.0469 | True | development_exploratory_self_fit_label_free | multiview-20260916T183006Z-df9e3074 | not reported | Mean of calibrated compatible-view B2 scores; V0 fallback outside common multiview subset. Fusion considers only exact … |
| V2 | development | R2 | 1000 | 1 | 256 | 0 | 256 | 0.0661 | 0.0469 | True | development_exploratory_self_fit_label_free | multiview-20260916T183006Z-df9e3074 | not reported | Maximum of calibrated compatible-view B2 scores; V0 fallback outside common multiview subset. Fusion considers only exa… |
| V3 | development | R2 | 1000 | 1 | 256 | 76 | 180 | 0.0661 | 0.0469 | True | development_exploratory_self_fit_label_free | multiview-20260916T183006Z-df9e3074 | not reported | Compatible singleton-energy rows with calibrated mean fusion; V0 fallback when absent. Fusion considers only exact audi… |
| V4 | development | R2 | 1000 | 1 | 256 | 24 | 232 | 0.0661 | 0.0469 | True | development_exploratory_self_fit_label_free | multiview-20260916T183006Z-df9e3074 | not reported | Compatible merged-energy rows with calibrated mean fusion; V0 fallback when absent. Fusion considers only exact audited… |
| V5 | development | R2 | 1000 | 1 | 256 | 0 | 256 | 0.0661 | 0.0469 | True | development_exploratory_self_fit_label_free | multiview-20260916T183006Z-df9e3074 | not reported | Compatible singleton/merged union with calibrated mean fusion; V0 fallback unless both are present. Fusion considers on… |
| O1 | development | R2 | 1000 | 1 | 256 | 0 | 256 | 0.0661 | 0.0469 | True | development_exploratory_self_fit_label_free | multiview-20260916T183006Z-df9e3074 | not reported | Oracle best individual compatible-view reciprocal rank after seeing the answer; diagnostic only, never deployable. Fusi… |
| V0 | development | R2 | 1000 | 2 | 256 | 256 | 0 | 0.0661 | 0.0469 | True | development_exploratory_self_fit_label_free | multiview-20260916T183006Z-df9e3074 | not reported | Fixed quality-selected primary view; raw B2 ranking unchanged. Fusion considers only exact audited polarity/adduct matc… |
| V1 | development | R2 | 1000 | 2 | 256 | 152 | 104 | 0.0632 | 0.0430 | True | development_exploratory_self_fit_label_free | multiview-20260916T183006Z-df9e3074 | not reported | Mean of calibrated compatible-view B2 scores; V0 fallback outside common multiview subset. Fusion considers only exact … |
| V2 | development | R2 | 1000 | 2 | 256 | 152 | 104 | 0.0558 | 0.0352 | True | development_exploratory_self_fit_label_free | multiview-20260916T183006Z-df9e3074 | not reported | Maximum of calibrated compatible-view B2 scores; V0 fallback outside common multiview subset. Fusion considers only exa… |
| V3 | development | R2 | 1000 | 2 | 256 | 100 | 156 | 0.0622 | 0.0430 | True | development_exploratory_self_fit_label_free | multiview-20260916T183006Z-df9e3074 | not reported | Compatible singleton-energy rows with calibrated mean fusion; V0 fallback when absent. Fusion considers only exact audi… |
| V4 | development | R2 | 1000 | 2 | 256 | 24 | 232 | 0.0661 | 0.0469 | True | development_exploratory_self_fit_label_free | multiview-20260916T183006Z-df9e3074 | not reported | Compatible merged-energy rows with calibrated mean fusion; V0 fallback when absent. Fusion considers only exact audited… |
| V5 | development | R2 | 1000 | 2 | 256 | 19 | 237 | 0.0661 | 0.0469 | True | development_exploratory_self_fit_label_free | multiview-20260916T183006Z-df9e3074 | not reported | Compatible singleton/merged union with calibrated mean fusion; V0 fallback unless both are present. Fusion considers on… |
| O1 | development | R2 | 1000 | 2 | 256 | 152 | 104 | 0.0713 | 0.0508 | True | development_exploratory_self_fit_label_free | multiview-20260916T183006Z-df9e3074 | not reported | Oracle best individual compatible-view reciprocal rank after seeing the answer; diagnostic only, never deployable. Fusi… |
| V0 | development | R2 | 1000 | 4 | 256 | 256 | 0 | 0.0661 | 0.0469 | True | development_exploratory_self_fit_label_free | multiview-20260916T183006Z-df9e3074 | not reported | Fixed quality-selected primary view; raw B2 ranking unchanged. Fusion considers only exact audited polarity/adduct matc… |
| V1 | development | R2 | 1000 | 4 | 256 | 152 | 104 | 0.0618 | 0.0430 | True | development_exploratory_self_fit_label_free | multiview-20260916T183006Z-df9e3074 | not reported | Mean of calibrated compatible-view B2 scores; V0 fallback outside common multiview subset. Fusion considers only exact … |
| V2 | development | R2 | 1000 | 4 | 256 | 152 | 104 | 0.0487 | 0.0312 | True | development_exploratory_self_fit_label_free | multiview-20260916T183006Z-df9e3074 | not reported | Maximum of calibrated compatible-view B2 scores; V0 fallback outside common multiview subset. Fusion considers only exa… |
| V3 | development | R2 | 1000 | 4 | 256 | 100 | 156 | 0.0610 | 0.0430 | True | development_exploratory_self_fit_label_free | multiview-20260916T183006Z-df9e3074 | not reported | Compatible singleton-energy rows with calibrated mean fusion; V0 fallback when absent. Fusion considers only exact audi… |
| V4 | development | R2 | 1000 | 4 | 256 | 26 | 230 | 0.0639 | 0.0469 | True | development_exploratory_self_fit_label_free | multiview-20260916T183006Z-df9e3074 | not reported | Compatible merged-energy rows with calibrated mean fusion; V0 fallback when absent. Fusion considers only exact audited… |
| V5 | development | R2 | 1000 | 4 | 256 | 21 | 235 | 0.0639 | 0.0469 | True | development_exploratory_self_fit_label_free | multiview-20260916T183006Z-df9e3074 | not reported | Compatible singleton/merged union with calibrated mean fusion; V0 fallback unless both are present. Fusion considers on… |
| O1 | development | R2 | 1000 | 4 | 256 | 152 | 104 | 0.0747 | 0.0508 | True | development_exploratory_self_fit_label_free | multiview-20260916T183006Z-df9e3074 | not reported | Oracle best individual compatible-view reciprocal rank after seeing the answer; diagnostic only, never deployable. Fusi… |
| V0 | development | R2 | 1000 | all | 256 | 256 | 0 | 0.0661 | 0.0469 | True | development_exploratory_self_fit_label_free | multiview-20260916T183006Z-df9e3074 | not reported | Fixed quality-selected primary view; raw B2 ranking unchanged. Fusion considers only exact audited polarity/adduct matc… |
| V1 | development | R2 | 1000 | all | 256 | 152 | 104 | 0.0583 | 0.0391 | True | development_exploratory_self_fit_label_free | multiview-20260916T183006Z-df9e3074 | not reported | Mean of calibrated compatible-view B2 scores; V0 fallback outside common multiview subset. Fusion considers only exact … |
| V2 | development | R2 | 1000 | all | 256 | 152 | 104 | 0.0524 | 0.0312 | True | development_exploratory_self_fit_label_free | multiview-20260916T183006Z-df9e3074 | not reported | Maximum of calibrated compatible-view B2 scores; V0 fallback outside common multiview subset. Fusion considers only exa… |
| V3 | development | R2 | 1000 | all | 256 | 100 | 156 | 0.0536 | 0.0352 | True | development_exploratory_self_fit_label_free | multiview-20260916T183006Z-df9e3074 | not reported | Compatible singleton-energy rows with calibrated mean fusion; V0 fallback when absent. Fusion considers only exact audi… |
| V4 | development | R2 | 1000 | all | 256 | 28 | 228 | 0.0639 | 0.0469 | True | development_exploratory_self_fit_label_free | multiview-20260916T183006Z-df9e3074 | not reported | Compatible merged-energy rows with calibrated mean fusion; V0 fallback when absent. Fusion considers only exact audited… |
| V5 | development | R2 | 1000 | all | 256 | 23 | 233 | 0.0639 | 0.0469 | True | development_exploratory_self_fit_label_free | multiview-20260916T183006Z-df9e3074 | not reported | Compatible singleton/merged union with calibrated mean fusion; V0 fallback unless both are present. Fusion considers on… |
| O1 | development | R2 | 1000 | all | 256 | 152 | 104 | 0.0870 | 0.0547 | True | development_exploratory_self_fit_label_free | multiview-20260916T183006Z-df9e3074 | not reported | Oracle best individual compatible-view reciprocal rank after seeing the answer; diagnostic only, never deployable. Fusi… |
| V0 | confirmation | R2 | 200 | all | 512 | 512 | 0 | 0.0864 | 0.0508 | True | confirmation_frozen_development_calibration | multiview-20260916T190439Z-17df04b1 | manifests/multiview_selection.json | Fixed quality-selected primary view; raw B2 ranking unchanged. Fusion considers only exact audited polarity/adduct matc… |
| V1 | confirmation | R2 | 200 | all | 512 | 308 | 204 | 0.0805 | 0.0391 | True | confirmation_frozen_development_calibration | multiview-20260916T190439Z-17df04b1 | manifests/multiview_selection.json | Mean of calibrated compatible-view B2 scores; V0 fallback outside common multiview subset. Fusion considers only exact … |

### Paired V0 comparisons

| Baseline | Comparison | Pair label | Cohort | Regime | N common eligible | Δ MRR@25 | 95% interval | Run | Cap | View budget | Fixed universe | Calibration status | Selection manifest | Evidence status |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| V0 | V1 | V1-V0 | development | R2 | 0 | not reported | not reported to not reported | multiview-20260916T183006Z-df9e3074 | 200 | 1 | True | development_exploratory_self_fit_label_free | not reported | no_common_eligible_queries |
| V0 | V2 | V2-V0 | development | R2 | 0 | not reported | not reported to not reported | multiview-20260916T183006Z-df9e3074 | 200 | 1 | True | development_exploratory_self_fit_label_free | not reported | no_common_eligible_queries |
| V0 | V3 | V3-V0 | development | R2 | 76 | 0.0000 | 0.0000 to 0.0000 | multiview-20260916T183006Z-df9e3074 | 200 | 1 | True | development_exploratory_self_fit_label_free | not reported | paired_bootstrap_complete |
| V0 | V4 | V4-V0 | development | R2 | 24 | 0.0000 | 0.0000 to 0.0000 | multiview-20260916T183006Z-df9e3074 | 200 | 1 | True | development_exploratory_self_fit_label_free | not reported | paired_bootstrap_complete |
| V0 | V5 | V5-V0 | development | R2 | 0 | not reported | not reported to not reported | multiview-20260916T183006Z-df9e3074 | 200 | 1 | True | development_exploratory_self_fit_label_free | not reported | no_common_eligible_queries |
| V0 | O1 | O1-V0 | development | R2 | 0 | not reported | not reported to not reported | multiview-20260916T183006Z-df9e3074 | 200 | 1 | True | development_exploratory_self_fit_label_free | not reported | no_common_eligible_queries |
| V0 | V1 | V1-V0 | development | R2 | 152 | -0.0021 | -0.0256 to 0.0179 | multiview-20260916T183006Z-df9e3074 | 200 | 2 | True | development_exploratory_self_fit_label_free | not reported | paired_bootstrap_complete |
| V0 | V2 | V2-V0 | development | R2 | 152 | -0.0124 | -0.0333 to 0.0042 | multiview-20260916T183006Z-df9e3074 | 200 | 2 | True | development_exploratory_self_fit_label_free | not reported | paired_bootstrap_complete |
| V0 | V3 | V3-V0 | development | R2 | 100 | -0.0092 | -0.0354 to 0.0117 | multiview-20260916T183006Z-df9e3074 | 200 | 2 | True | development_exploratory_self_fit_label_free | not reported | paired_bootstrap_complete |
| V0 | V4 | V4-V0 | development | R2 | 24 | 0.0000 | 0.0000 to 0.0000 | multiview-20260916T183006Z-df9e3074 | 200 | 2 | True | development_exploratory_self_fit_label_free | not reported | paired_bootstrap_complete |
| V0 | V5 | V5-V0 | development | R2 | 19 | 0.0000 | 0.0000 to 0.0000 | multiview-20260916T183006Z-df9e3074 | 200 | 2 | True | development_exploratory_self_fit_label_free | not reported | paired_bootstrap_complete |
| V0 | O1 | O1-V0 | development | R2 | 152 | 0.0098 | 0.0035 to 0.0184 | multiview-20260916T183006Z-df9e3074 | 200 | 2 | True | development_exploratory_self_fit_label_free | not reported | paired_bootstrap_complete |
| V0 | V1 | V1-V0 | development | R2 | 152 | -0.0063 | -0.0306 to 0.0149 | multiview-20260916T183006Z-df9e3074 | 200 | 4 | True | development_exploratory_self_fit_label_free | not reported | paired_bootstrap_complete |
| V0 | V2 | V2-V0 | development | R2 | 152 | -0.0288 | -0.0618 to -0.0022 | multiview-20260916T183006Z-df9e3074 | 200 | 4 | True | development_exploratory_self_fit_label_free | not reported | paired_bootstrap_complete |
| V0 | V3 | V3-V0 | development | R2 | 100 | -0.0163 | -0.0457 to 0.0065 | multiview-20260916T183006Z-df9e3074 | 200 | 4 | True | development_exploratory_self_fit_label_free | not reported | paired_bootstrap_complete |
| V0 | V4 | V4-V0 | development | R2 | 26 | -0.0455 | -0.1295 to 0.0000 | multiview-20260916T183006Z-df9e3074 | 200 | 4 | True | development_exploratory_self_fit_label_free | not reported | paired_bootstrap_complete |
| V0 | V5 | V5-V0 | development | R2 | 21 | -0.0552 | -0.1580 to 0.0000 | multiview-20260916T183006Z-df9e3074 | 200 | 4 | True | development_exploratory_self_fit_label_free | not reported | paired_bootstrap_complete |
| V0 | O1 | O1-V0 | development | R2 | 152 | 0.0278 | 0.0105 to 0.0509 | multiview-20260916T183006Z-df9e3074 | 200 | 4 | True | development_exploratory_self_fit_label_free | not reported | paired_bootstrap_complete |
| V0 | V1 | V1-V0 | development | R2 | 152 | -0.0106 | -0.0338 to 0.0085 | multiview-20260916T183006Z-df9e3074 | 200 | all | True | development_exploratory_self_fit_label_free | not reported | paired_bootstrap_complete |
| V0 | V2 | V2-V0 | development | R2 | 152 | -0.0226 | -0.0556 to 0.0053 | multiview-20260916T183006Z-df9e3074 | 200 | all | True | development_exploratory_self_fit_label_free | not reported | paired_bootstrap_complete |
| V0 | V3 | V3-V0 | development | R2 | 100 | -0.0362 | -0.0691 to -0.0089 | multiview-20260916T183006Z-df9e3074 | 200 | all | True | development_exploratory_self_fit_label_free | not reported | paired_bootstrap_complete |
| V0 | V4 | V4-V0 | development | R2 | 28 | -0.0426 | -0.1202 to 0.0000 | multiview-20260916T183006Z-df9e3074 | 200 | all | True | development_exploratory_self_fit_label_free | not reported | paired_bootstrap_complete |
| V0 | V5 | V5-V0 | development | R2 | 23 | -0.0519 | -0.1498 to 0.0048 | multiview-20260916T183006Z-df9e3074 | 200 | all | True | development_exploratory_self_fit_label_free | not reported | paired_bootstrap_complete |
| V0 | O1 | O1-V0 | development | R2 | 152 | 0.0505 | 0.0269 to 0.0782 | multiview-20260916T183006Z-df9e3074 | 200 | all | True | development_exploratory_self_fit_label_free | not reported | paired_bootstrap_complete |
| V0 | V1 | V1-V0 | development | R2 | 0 | not reported | not reported to not reported | multiview-20260916T183006Z-df9e3074 | 1000 | 1 | True | development_exploratory_self_fit_label_free | not reported | no_common_eligible_queries |
| V0 | V2 | V2-V0 | development | R2 | 0 | not reported | not reported to not reported | multiview-20260916T183006Z-df9e3074 | 1000 | 1 | True | development_exploratory_self_fit_label_free | not reported | no_common_eligible_queries |
| V0 | V3 | V3-V0 | development | R2 | 76 | 0.0000 | 0.0000 to 0.0000 | multiview-20260916T183006Z-df9e3074 | 1000 | 1 | True | development_exploratory_self_fit_label_free | not reported | paired_bootstrap_complete |
| V0 | V4 | V4-V0 | development | R2 | 24 | 0.0000 | 0.0000 to 0.0000 | multiview-20260916T183006Z-df9e3074 | 1000 | 1 | True | development_exploratory_self_fit_label_free | not reported | paired_bootstrap_complete |
| V0 | V5 | V5-V0 | development | R2 | 0 | not reported | not reported to not reported | multiview-20260916T183006Z-df9e3074 | 1000 | 1 | True | development_exploratory_self_fit_label_free | not reported | no_common_eligible_queries |
| V0 | O1 | O1-V0 | development | R2 | 0 | not reported | not reported to not reported | multiview-20260916T183006Z-df9e3074 | 1000 | 1 | True | development_exploratory_self_fit_label_free | not reported | no_common_eligible_queries |
| V0 | V1 | V1-V0 | development | R2 | 152 | -0.0049 | -0.0227 to 0.0074 | multiview-20260916T183006Z-df9e3074 | 1000 | 2 | True | development_exploratory_self_fit_label_free | not reported | paired_bootstrap_complete |
| V0 | V2 | V2-V0 | development | R2 | 152 | -0.0174 | -0.0402 to -0.0006 | multiview-20260916T183006Z-df9e3074 | 1000 | 2 | True | development_exploratory_self_fit_label_free | not reported | paired_bootstrap_complete |
| V0 | V3 | V3-V0 | development | R2 | 100 | -0.0099 | -0.0340 to 0.0071 | multiview-20260916T183006Z-df9e3074 | 1000 | 2 | True | development_exploratory_self_fit_label_free | not reported | paired_bootstrap_complete |
| V0 | V4 | V4-V0 | development | R2 | 24 | 0.0000 | 0.0000 to 0.0000 | multiview-20260916T183006Z-df9e3074 | 1000 | 2 | True | development_exploratory_self_fit_label_free | not reported | paired_bootstrap_complete |
| V0 | V5 | V5-V0 | development | R2 | 19 | 0.0000 | 0.0000 to 0.0000 | multiview-20260916T183006Z-df9e3074 | 1000 | 2 | True | development_exploratory_self_fit_label_free | not reported | paired_bootstrap_complete |
| V0 | O1 | O1-V0 | development | R2 | 152 | 0.0088 | 0.0016 to 0.0203 | multiview-20260916T183006Z-df9e3074 | 1000 | 2 | True | development_exploratory_self_fit_label_free | not reported | paired_bootstrap_complete |
| V0 | V1 | V1-V0 | development | R2 | 152 | -0.0072 | -0.0253 to 0.0051 | multiview-20260916T183006Z-df9e3074 | 1000 | 4 | True | development_exploratory_self_fit_label_free | not reported | paired_bootstrap_complete |
| V0 | V2 | V2-V0 | development | R2 | 152 | -0.0293 | -0.0573 to -0.0065 | multiview-20260916T183006Z-df9e3074 | 1000 | 4 | True | development_exploratory_self_fit_label_free | not reported | paired_bootstrap_complete |
| V0 | V3 | V3-V0 | development | R2 | 100 | -0.0129 | -0.0372 to 0.0045 | multiview-20260916T183006Z-df9e3074 | 1000 | 4 | True | development_exploratory_self_fit_label_free | not reported | paired_bootstrap_complete |
| V0 | V4 | V4-V0 | development | R2 | 26 | -0.0212 | -0.0615 to 0.0000 | multiview-20260916T183006Z-df9e3074 | 1000 | 4 | True | development_exploratory_self_fit_label_free | not reported | paired_bootstrap_complete |
| V0 | V5 | V5-V0 | development | R2 | 21 | -0.0262 | -0.0762 to 0.0000 | multiview-20260916T183006Z-df9e3074 | 1000 | 4 | True | development_exploratory_self_fit_label_free | not reported | paired_bootstrap_complete |
| V0 | O1 | O1-V0 | development | R2 | 152 | 0.0145 | 0.0045 to 0.0280 | multiview-20260916T183006Z-df9e3074 | 1000 | 4 | True | development_exploratory_self_fit_label_free | not reported | paired_bootstrap_complete |
| V0 | V1 | V1-V0 | development | R2 | 152 | -0.0131 | -0.0339 to 0.0062 | multiview-20260916T183006Z-df9e3074 | 1000 | all | True | development_exploratory_self_fit_label_free | not reported | paired_bootstrap_complete |
| V0 | V2 | V2-V0 | development | R2 | 152 | -0.0230 | -0.0523 to 0.0012 | multiview-20260916T183006Z-df9e3074 | 1000 | all | True | development_exploratory_self_fit_label_free | not reported | paired_bootstrap_complete |
| V0 | V3 | V3-V0 | development | R2 | 100 | -0.0318 | -0.0702 to 0.0005 | multiview-20260916T183006Z-df9e3074 | 1000 | all | True | development_exploratory_self_fit_label_free | not reported | paired_bootstrap_complete |
| V0 | V4 | V4-V0 | development | R2 | 28 | -0.0196 | -0.0571 to 0.0000 | multiview-20260916T183006Z-df9e3074 | 1000 | all | True | development_exploratory_self_fit_label_free | not reported | paired_bootstrap_complete |
| V0 | V5 | V5-V0 | development | R2 | 23 | -0.0239 | -0.0696 to 0.0000 | multiview-20260916T183006Z-df9e3074 | 1000 | all | True | development_exploratory_self_fit_label_free | not reported | paired_bootstrap_complete |
| V0 | O1 | O1-V0 | development | R2 | 152 | 0.0353 | 0.0172 to 0.0572 | multiview-20260916T183006Z-df9e3074 | 1000 | all | True | development_exploratory_self_fit_label_free | not reported | paired_bootstrap_complete |
| V0 | V1 | V1-V0 | confirmation | R2 | 308 | -0.0098 | -0.0301 to 0.0103 | multiview-20260916T190439Z-17df04b1 | 200 | all | True | confirmation_frozen_development_calibration | manifests/multiview_selection.json | paired_bootstrap_complete |

`O1` is an answer-aware oracle diagnostic, not a deployable method. Eligibility denominators, fixed candidate universe, calibration choice, and oracle headroom are rendered only from saved `tables/multiview.csv` and `tables/paired_comparisons.csv` fields; they are not inferred from an empty paired table.

## Generative compatibility and results

### Locally observed support matrix

| Model | Compatibility status | Local checkpoint | Raw spectrum path | Deployable formula path | Allocated GPU | Blockers |
| --- | --- | --- | --- | --- | --- | --- |
| FRIGID | compatibility_only | not_locally_present | False | False | False | no clean raw-spectrum path; no deployable non-oracle formula path; no allocated GPU; no locally verified checkpoint |
| MSFlow | compatibility_only | not_locally_present | False | False | False | no clean raw-spectrum path; no deployable non-oracle formula path; no allocated GPU; no locally verified checkpoint |

### Evidence status

- FRIGID: compatibility_only
- MSFlow: compatibility_only

Author-reported interface/checkpoint claims remain author-reported. Compatibility-only is not pretrained inference; missing incremental hits are **not run**, not zero.

### Conditional R3 candidate-absence recovery

**Not run.** R3 deliberately removes candidates to test generator recovery. No compatible pretrained generator/input/checkpoint path was runnable within this experiment’s cap, so a retrieval-only forced-zero R3 run would not add generation evidence and was not substituted.

## Conclusions and limitations

Candidate coverage is the most defensible immediate premise: the R2 B0 control retains 0.5098 of the frozen `confirmation` cohort after the P0 shortlist (N=512). This is below the configured 0.7000 survival screen; the saved multiview/ranking evidence does not establish a deployable alternative.

### Hypothesis assessment

| Hypothesis | Evidence status |
| --- | --- |
| H1 ranking | inconclusive |
| H2 multiview | inconclusive |
| H3 coverage | direct P0 shortlist-survival shortfall; expansion benefit remains untested |
| H4 pipeline | inconclusive |

### Supported initial premise

[Locally measured] P0 shortlist survival is 0.5098 for the source-blind R2 B0 control. [Inference] Expanding or repairing the candidate universe is the first intervention most likely to expose headroom. This does not establish that any particular P1 source or generator will improve accuracy.

### Next experiment

Hypothesis: a pinned, permitted P1 structure source increases answer survival by at least 0.0500 on the same frozen R2 confirmation identities without changing the primary scoring/ranking path. Compare P0 versus P0+P1 with source membership, full/mass/shortlist accounting, and a common-answer paired MRR@25 analysis. Stop if the added source is unavailable, changes the frozen identity/scorer contract, or fails to improve shortlist survival by the prespecified absolute margin.

### What would change the conclusion

A valid P1/common-answer comparison with negligible coverage gain, or a fixed-pool ranker/fusion gain on a correctly available candidate universe, would reject candidate coverage as the leading next target.

The main uncertainty is the first missing or unvalidated item in the stage table. No hidden-set extrapolation or diffusion-versus-flow claim is licensed by the available evidence.

## Reproduction and resources

- Repository revision at render: `fd5d54c31bc06cfbbd5992b1ee8eff990e470cad`.
- Reporting code: `casmi_exp001/report.py` (`exp001-report-v4`).
- Aggregate paths: `tables/data_inventory.csv`, `tables/overlap.csv`, `tables/ion_audit.csv`, `tables/peak_audit.csv`, `tables/split_counts.csv`, `tables/exclusion_audit.csv`, `tables/baselines.csv`, `tables/paired_comparisons.csv`, `tables/candidate_failure_accounting.csv`, `tables/multiview.csv`, `tables/model_support.csv`.
- Manifest paths: `manifests/data_manifest.json`, `manifests/audit_manifest.json`, `manifests/audit_validation_manifest.json`, `manifests/splits_manifest.json`, `manifests/asset_manifest.json`, `manifests/preflight.json`, `manifests/multiview_selection.json`, `manifests/result_supersessions.json`, plus `manifests/experiment_ledger.jsonl`.
- Total resource record: Ledger terminal records: 19. Summed wall elapsed: 4977.2 s across 19 terminal run record(s); reported allocated GPU time: not reported; maximum per-process peak RSS: 8.872 GiB. These are ledger fields, not inferred scheduler allocation; the current report run is not terminal at render time and is excluded.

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

## Report validation audit

- All rendered numeric values were read directly from aggregate CSV fields; no validation inconsistency was detected.

Validation scope: baseline and paired fields used in this report were parsed as finite values and checked against basic metric invariants where definitions share a denominator. The report renders aggregate values directly; it does not recreate scores from row-level predictions.

---

## Post-handoff acquisition and P1 coverage extension (2026-09-17)

### Scope

**Locally measured:** the project acquired the September 2026 COCONUT Lite raw CSV, the public COCONUT scorer-key Parquet, the public analogue-propagation notebook, its declared COCONUT fingerprint asset, spectrum-to-fingerprint checkpoint, and ranker-feature file. All large assets remain under the dedicated Weka project storage root. The raw COCONUT CSV has SHA-256 `6cfaa8685eb9bc44132239ba4544a03d4d3c36b634a0d67a78d55b7b6885bf7f`; the scorer-key Parquet has SHA-256 `0f5cecc253ff6c6a048d72fc48b763ff230b5c030c3c6b8d2cbe28606f709548`.

**Author-reported, locally inspected:** the scorer-key package says it derives RDKit-2026.03.3 tautomer-canonicalized InChIKey14 values from this COCONUT release. Locally, the raw file and its key table both have 738,827 rows and the key-table schema/bytes were pinned. The derivation was not independently recomputed: a direct raw re-normalization was stopped after rare structures triggered multi-minute RDKit tautomer enumeration. Therefore this is not official executable-scorer parity.

**Historical status, superseded on 2026-09-17:** at the original handoff, new ranker training and pretrained fingerprint inference had not run. The learned-ranker bridge supplement below records the later isolated environment, H100 compatibility smoke, pretrained fingerprint inference, and local calibration fit. Kaggle submission, FRIGID/MSFlow inference, and official-executable scorer comparison remain unrun.

### P1 candidate-pool result

P1 evaluated P0, COCONUT-only, and their identity-deduplicated union on the existing development cohort. This is exploratory, because P1 was acquired after the original confirmation cohort had already been used. It is a candidate-membership and mass-shortlist analysis, not an MRR/ranker result.

| Pool | Full membership | Mass-supported membership in ±10 ppm | Nearest-200 survival (mass-supported) |
| --- | ---: | ---: | ---: |
| P0 | 116/256 = 45.3% (95% bootstrap 39.1–51.2) | 97/234 = 41.5% (35.0–47.9) | 108/234 = 46.2% (39.7–52.6) |
| COCONUT | 141/256 = 55.1% (48.4–60.9) | 111/234 = 47.4% (41.0–54.3) | 124/234 = 53.0% (46.6–59.4) |
| P1 union | 173/256 = 67.6% (61.7–73.0) | 138/234 = 59.0% (52.1–65.4) | 151/234 = 64.5% (58.5–70.5) |

Paired P1−P0 differences (2,000 identity-level bootstrap resamples): full membership +57/256 = +22.3 points (17.2–27.7); ±10-ppm membership +41/234 = +17.5 points (12.4–22.2); nearest-200 survival +43/234 = +18.4 points (13.2–23.5). The nearest-200 comparison has 45 P1-only, 2 P0-only, and 187 ties: the two losses demonstrate that adding valid candidates can affect a fixed-cap ranking workload.

### Interpretation

The measured result supports only this premise: a permitted, pinned external natural-products catalogue can provide substantial local candidate coverage beyond the source-excluded public-train P0 pool. It does not identify the expected hidden-test distribution, validate the public/private leaderboard, prove the key-table derivation against an official executable scorer, or establish whether the new candidates improve ranking. The next discriminating experiment is a strict disjoint-trained analogue/fingerprint ranker comparison on a fresh cohort, with P0/P1 common-answer MRR@25 and coverage jointly reported.

Exact commands:

```bash
.venv/bin/python -m casmi_exp001.run --stage p1 --cohort development --config configs/exp001.yaml --workers 1
.venv/bin/python -m pytest -q tests
```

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
