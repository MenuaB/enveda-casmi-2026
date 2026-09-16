# Experiment 001 execution status

Status: **in progress — frozen cohorts and R1/R2 exclusions verified; smoke baseline next**.

- Last updated UTC: 2026-09-16T17:35:45Z
- Current stage: commit split artifacts and independent exclusion assertions, then run the required 64-identity R1/R2 smoke profile.
- Latest working commit: `3b48843 audit: pin validated full-release evidence`; split output is ready for the next milestone commit.
- Data mode: full official release pinned: 2,539,608 train rows, SHA-256 `9423f90ec08b941a9646b535bf0606183e86ff0c5a297978f5a70693d41bcd98`, stored only on private Weka.
- GPU-hours consumed / cap: 0 / 12 (no allocation requested or inference run).
- Incremental disk and download use: 2.83 GiB official train plus 4.7 MiB interface artifacts on Weka / 20 GiB transfer cap; 39 TiB Weka free.
- Running job IDs: no Slurm allocation and no active transfer. Split `split-20260916T173420Z-ad38cbd0` completed in 26.3 s after revalidating the immutable audit pointer and five audit artifact hashes.
- Blockers: no authorization blocker. The validation found 71,341 / 2,539,608 (2.8091%) valid release `inchikey14` values disagree with the locally pinned implementation of the documented scorer rule. The downloadable release has no executable official scorer, so all forthcoming local metrics remain documented-rule evaluations, not executable-scorer-verified scores.
- Next command: `OMP_NUM_THREADS=8 OPENBLAS_NUM_THREADS=8 MKL_NUM_THREADS=8 .venv/bin/python -m casmi_exp001.run --stage baseline --cohort smoke --config configs/exp001.yaml --workers 8` after the split milestone commit.

## Execution update (2026-09-16T15:54:34Z)

- The repository `data` entry is a local symlink to `/mnt/weka/mbedrosian/data/enveda-casmi-2026/CASMI_Experiment_001`; the configured stage runner validates that it is an exact private, project-specific Weka target before every stage. The symlink itself is intentionally ignored because it is user-specific.
- The prior 1.63 GB resumable official train staging directory was moved unchanged to that target. Its interface companions retain SHA-256 values `34c45718efeb03b9d130c7f1ed5a1a72f92c8818479a49d5feef08b5a9f18e04` (submission interface) and `2fa29c4aa06e93b48e0cd6619fd2de3f4e956f0019d242141678b7287f2b43e0` (dummy test).
- The dummy interface schema was inspected only for parser compatibility (1,213 rows; `ms2_mzs`, `ms2_normalized_intensities`, `collision_energy_ev`, and `ionization_mode`). It supplies no labels and has not been used for accuracy, cohort selection, or tuning.
- Acquisition verified the full training schema (18 fields, 2,539,608 rows) and SHA-256 `9423f90ec08b941a9646b535bf0606183e86ff0c5a297978f5a70693d41bcd98`; it did not infer the announced water-loss correction from names or hashes.


## Timestamped execution plan (2026-09-16T15:00:02Z)

1. Pin the supplied protocol/configuration and a project-local bootstrap environment; run preflight, inspect Slurm allocation, and record non-sensitive resource facts.
2. Verify current official competition pages, CLI semantics, file listing, scoring behavior, rules/access state, and the water-loss correction. Download only verified official files that fit the 20 GiB transfer and 100 GiB disk caps; otherwise use the protocol fallback without relabeling it as CASMI evidence.
3. Build a manifest-backed data layer: schema inventory, molecule/row/group identity index, official-compatible normalization, peak/adduct audits, source overlap, deterministic cohorts, and R1/R2 exclusion assertions.
4. Implement a resumable local stage runner and consequential integrity tests. Commit scoring/split code before any scored baseline output.
5. Run B0/B1 and the clearly labelled analogue-propagation fallback/reproduction path on 64 development identities, then broaden only when timing and data integrity allow. Measure P0/P1 coverage/pruning/ranking separately.
6. Freeze development choices; run the controlled multiview ablation and one confirmation pass where eligible. Audit FRIGID/MSFlow compatibility, attempting only small inference that remains within dependencies and resource caps.
7. Reconcile the append-only ledger, provenance manifests, aggregate tables, reports, and a final reproducibility check; commit the completed handoff.

## Stage checklist

- [x] Read protocol and inspect repository state, including both context documents
- [x] Commit protocol, configuration and environment choice
- [x] Verify credential presence/access and list current official files
- [x] Acquire/hash/validate full official data on private Weka
- [x] Build identity index and audit sources/ions/energy
- [x] Independently validate immutable audit artifacts and documented-rule identity readiness
- [x] Enforce validation pointer/hash gate; construct and independently read back frozen cohorts and R1/R2 exclusions
- [ ] Run baseline smoke profile, then required diagnostics
- [ ] Run controlled multiview comparisons
- [x] Audit model compatibility; optional inference remains gated and unrun
- [ ] Freeze selected comparison; evaluate confirmation once
- [ ] Write decision/full reports; verify values and reproducibility
- [ ] Commit final handoff and record remaining work

## Resume note

Update with the exact environment activation, working directory, stage command, input manifest, and job-monitoring command. A new agent should resume from here without searching the entire chat history.

## Integrity-repair update (2026-09-16T16:34:32Z)

- The initial audit run `audit-20260916T160016Z-ea1c553c` was cancelled before any scoring or result interpretation. It had scanned 90,112 rows into a 5,386,811-byte partial metadata file; that file is preserved at the private Weka cancellation archive with SHA-256 `b34617da99e01d32a1a6bf1af409a9014cefaf56b59e3fd9b54634748b974bee` and is excluded from all evidence.
- Cancellation reason: review found three consequential gaps—canonical `adduct` vs raw `adduct_orig` handling, source-specific P0 candidate provenance, and usable/content-deduplicated energy-diverse view selection. The ledger has a terminal `cancelled` record with the archived artifact hash.
- A deterministic 64-row local check found 11 disagreements between the release `inchikey14` field and the locally pinned implementation of the published tautomer-canonicalize/InChIKey14 wording. This is a data/scorer-alignment observation, not an accuracy result. The corrected audit therefore computes score identities directly, reports field agreement, and does not let the auxiliary release field redefine scoring.
- Hardened acquisition revalidation (`acquire-20260916T163445Z-2677b6f9`) reused the current immutable Weka files only after exact listing-byte, parquet, and SHA-256 checks. It transferred no new data and recorded listing SHA-256 `9d4108014f677ae9a6f7080c2eb308df8e245e5defc9160f1059dad4b9b145de`.

## Corrected audit and validation update (2026-09-16T17:14:15Z)

- Corrected full audit `audit-20260916T164313Z-4bffd754` scanned all 2,539,608 rows in 1,442.03 seconds (parent peak RSS 4.40 GiB; no GPU). It found 2,539,608 valid labelled and usable spectra, 277,566 distinct raw SMILES strings, and 274,195 documented-rule local score identities. Its immutable audit key is `e3ea00987d0c19b9`; the audit manifest SHA-256 is `796215258de12eafc22258c22c7a34bd497ffa54ac1241f8f01f0e438007065e`.
- The release contains no acquisition identifier. The experiment therefore uses source-by-identity pseudo-groups for exploratory grouping only and must not claim observed within-acquisition multiview performance. All held-out split and candidate membership operations remain identity/source explicit.
- Independent validation `audit_validate-20260916T170844Z-76b13d7c` passed artifact, source-map, schema, zero-quarantine, and score-identity readiness checks. Validation key `47fb467601a4d5bb`; pointer/manifest SHA-256 `1e4646570b268a5af5faccdecdd0c4254582406c91756675201048cd0895c3f2`.
- The validation’s auxiliary-field audit covers every row: `inchikey14` is valid-format for 2,539,608 / 2,539,608 rows, matches 2,468,267 and mismatches 71,341 (97.1909% agreement). It does not redefine the documented score identity. This establishes a material, unresolved compatibility risk because no executable official scorer was included in the verified release listing.

## Split and exclusion validation update (2026-09-16T17:35:45Z)

- Split `split-20260916T173420Z-ad38cbd0` created immutable key `e790f2b004793e78` only after the downstream audit-validation gate re-hashed all five required audit assets. The split manifest SHA-256 is `a0e37eb10d34489286837474b3b68ff6a2eb4f22ea7dcdacf74f2dae99dbbea8`.
- Frozen identity counts are 256 development, 512 confirmation, 125 bridge-development, 125 bridge-confirmation, and 64 smoke identities. Smoke is a subset of development; broad and bridge cohorts are identity-disjoint.
- An independent readback assertion passed: all 1,018 selected identities occur exactly once in the assignment and exactly once in the R2 identity exclusion set; all 8,422 selected query-spectrum `(identity, source, content)` tuples occur in the R1 exact-content exclusion asset.
- Development has 181 and confirmation 356 retained multiview pseudo-groups, exceeding the configured 100-group target in both. These are source-by-identity pseudo-groups, not observed acquisitions.
- The split Parquet artifacts (about 0.5 MiB total) are private Weka outputs under `data/processed/split-9423f90ec08b941a-e790f2b004793e78/`; no score has yet been interpreted.
