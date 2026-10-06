# Decision log

Append entries. Mark superseded decisions explicitly rather than rewriting history.

## D020 — EXP002 restricted pilot is not selection evidence

- Date: 2026-09-17
- Status: implemented engineering checkpoint; not a scientific model comparison.
- Decision: freeze the fresh EXP002 split and fixed P1 catalog, then save a restricted CPU pilot to exercise model serialization, candidate/source exclusions, deterministic negative selection, and smoke scoring early.
- Rationale: early fit artifacts expose pipeline failures without opening confirmation or treating an incomplete feature provider as a deployable model.
- Consequences: the provider lacks the v2 direct-library, analogue, fragmentation, and frozen-encoder channels; it is non-deployable and cannot trigger a Kaggle submission. The deferred P0/P1/P2 coverage study remains out of scope.

## D021 — use an available RTX A6000 for fused frozen-encoder inference

- Date: 2026-09-17
- Status: implemented before full-pilot outcomes.
- Decision: replace the unstarted H100 request with one idle RTX A6000 allocation, 8 CPUs, and 40 GiB RAM after the requested 48 GiB could not fit the RTX node.
- Rationale: inference uses the already pinned frozen encoder and batch size can be reduced if memory requires it; waiting for an H100 priority slot would delay a prerequisite without changing the scientific sample, model, or feature definition.
- Consequences: the prior unstarted jobs 271099/271102/271103 were cancelled and superseded by 271108/271109/271110. Record the GPU type and actual resource usage with outputs; no comparison threshold or cohort changes.

## D022 — RTX A6000 is excluded from Experiment 002 execution

- Date: 2026-09-17
- Status: implemented; supersedes D021.
- Decision: do not allocate or use an RTX A6000 for any remaining Experiment 002 stage. Job `271116` was cancelled after 4 minutes 10 seconds, and dependent jobs `271117` and `271118` were cancelled before execution. Its incomplete output is ineligible and will not be read.
- Rationale: the user explicitly made the A6000 off limits after D021's scheduling choice.
- Consequences: reschedule the fused frozen-encoder prerequisite exclusively on an H100; retain the failed empty-spectrum event in the ledger for auditability. The experiment definition, sealed confirmation split, model comparison, and deferred P0/P1/P2 scope do not change.

## D023 — replace an uncheckpointed pilot feature attempt with the equivalent vectorized path

- Date: 2026-09-18
- Status: implemented before pilot outcome.
- Decision: cancel CPU feature job `271128` after 1:20:50 because it had produced no artifact or checkpoint, then rerun the identical 128-identity/R1-R2 pilot as `271230` using the committed vectorized entropy-search implementation.
- Rationale: the original Python per-reference loop was trending toward the four-hour allocation limit; the replacement retains the pinned spectral primitive, exclusions, candidate lists, features, seed, and model protocol while only changing execution dispatch.
- Consequences: dependent empty-output jobs `271129`/`271174`/`271175`/`271176` were cancelled and resubmitted as `271231`/`271232`/`271233`/`271234`. Do not use any output from the cancelled chain.

## D024 — load vectorized representative selection before accepting a pilot runtime

- Date: 2026-09-18
- Status: implemented before pilot outcome.
- Decision: cancel CPU pilot job `271230` after 1:38:02 with no artifact, after committing a deterministic vectorized analogue-representative selector. Rerun the same pilot as `271290`; its dependent chain is `271291`/`271292`/`271293`/`271294`.
- Rationale: the prior job had imported the earlier Python-dictionary selection path. The new path preserves post-exclusion richest-representative selection and its earliest-row tiebreaker, while avoiding per-query Python scans.
- Consequences: this is a second execution-only replacement, not a changed feature/model/split/candidate experiment. No canceled output is eligible.

## D000 — protocol handoff

- Date: 2026-09-16
- Status: proposed defaults; no server measurements
- Decision: diagnose coverage, ranking, multiview evidence and input support before new model training.
- Rationale: published examples and public baselines do not determine which bottleneck dominates on clean local evaluation.
- Alternatives: immediately train a set conditioner or generator; deferred until a measured failure motivates it.
- Consequences: CPU-first core, capped optional pretrained inference, separate R1/R2/R3 regimes.
- Evidence: supplied literature/pilot snapshots and linked public sources; independent data audit pending.
- Falsifier: local results show a different dominant failure and justify revising the proposed next experiment.

## D001 — initialize a standalone local experiment repository

- Date: 2026-09-16T15:00:02Z
- Status: implemented administrative setup; no predictive outcome examined
- Decision: initialize this delivered handoff as its own Git repository on `exp/001-data-baseline-20260916`, and add a conservative `.gitignore` before acquisition.
- Rationale: neither the experiment directory nor its accessible parent was a Git repository. The protocol requires local commits and explicitly permits initialization. The delivered pack manifest referenced a missing `.gitignore`; raw data, private credentials, model assets, and row-level outputs must remain untracked.
- Alternatives: initialize a parent repository or commit raw artifacts; rejected because the parent has no repository and the protocol requires manifest-based provenance for large/private data.
- Consequences: the initial commit will pin only supplied/procedural files and tracking templates. Raw evidence remains recoverable through manifests and exact commands.
- Evidence: locally observed Git errors and directory inventory; this is a locally measured administrative fact, not scientific evidence.
- Falsifier: discovery of an intended enclosing Git worktree before the first commit; none was present at initialization.

## D002 — acquire the current full official training release, not a local row slice

- Date: 2026-09-16T15:14:00Z
- Status: implemented; transfer in progress, no data-derived result examined
- Decision: download the full current `train.parquet` after authenticated file listing confirmed 3,033,286,496 bytes, along with the two small interface files first.
- Rationale: the full official artifact is below the 20 GiB competition-transfer cap and disk headroom is ample. A local prefix/column sample would reduce processing only after the same monolithic transfer and therefore would not be a valid acquisition shortcut.
- Alternatives: use the dummy test or a local sample as validation; rejected because the host says the test is unlabeled interface data and the protocol prohibits treating a row sample as a reduced download.
- Consequences: full SHA-256, footer, schema, and correction-status audit are pending download completion. The active Kaggle transfer is resumable without force-overwrite.
- Evidence: authenticated Kaggle CLI listing and host/staff source records in `docs/SOURCE_LOG.md`; no local train rows have been read.
- Falsifier: transfer failure, release size change, or insufficient headroom; then follow the documented official/fallback order and label lost scope.

## Entry template

- ID and UTC:
- Code commit / related run IDs:
- Decision and status:
- Observation (with table/path, denominator, uncertainty):
- Alternatives considered:
- Why this option:
- Scope, budget and comparability consequences:
- What would reverse the decision:
- Confirmation already examined? If yes, label subsequent analysis exploratory:

## D003 — enforce private Weka project storage for all large data

- Date: 2026-09-16T15:54:34Z
- Status: implemented administrative/data-governance setup; no scientific result examined
- Decision: store raw, staged, and processed experiment data only at `/mnt/weka/mbedrosian/data/enveda-casmi-2026/CASMI_Experiment_001`, reached through the repository `data` symlink and enforced by the stage runner.
- Rationale: explicit user direction requires large data under the user’s Weka area and a distinct project directory. The target is private (`0700`) and separate from the repository path.
- Alternatives: retaining the interrupted 1.63 GB transfer locally or committing a user-specific symlink; rejected. The staging directory was moved unchanged, then the user-specific link was ignored while a tracked validator and setup command preserve the policy.
- Consequences: every stage now fails before work if `data` does not resolve exactly to the configured target. Manifests will record external absolute data paths and hashes; no raw or row-level files are committed.
- Evidence: locally measured mount layout, ownership/mode, link target, and checked storage tests; no data content interpretation.
- Falsifier: an explicit user-approved storage change after a safe migration and updated configuration.

## D004 — pin the completed current official release

- Date: 2026-09-16T15:58:12Z
- Status: implemented acquisition; no accuracy result examined
- Decision: use the completed full official `train.parquet` release (2,539,608 rows; 3,033,286,496 bytes; SHA-256 `9423f90ec08b941a9646b535bf0606183e86ff0c5a297978f5a70693d41bcd98`) for the audit and all subsequent Experiment 001 evaluation.
- Rationale: the verified current artifact fits the transfer cap and replaces any hypothetical local sampling shortcut. It was promoted immutably on private Weka after the Kaggle partial marker disappeared and both parquet schema/footer inspection and SHA-256 completed.
- Alternatives: dummy test as validation, partial local scan as a smaller download, or historical release; rejected by protocol and host clarification.
- Consequences: data-derived results must name this hash, exact RDKit 2026.03.3 normalizer pin, and no claim may treat the dummy test as labeled data.
- Evidence: `manifests/data_manifest.json`, `manifests/schema_train.json`, and acquisition ledger run `acquire-20260916T155800Z-f8a06069`; locally measured.
- Falsifier: a documented corruption/schema mismatch or later official release change requiring a new acquisition record.

## D005 — cancel pre-score audit and repair identity/provenance/view integrity

- Date: 2026-09-16T16:18:14Z
- Code commit / related run IDs: pre-repair audit `audit-20260916T160016Z-ea1c553c`; ledger recovery `c193832`.
- Decision and status: implemented cancellation; corrected replacement audit pending execution.
- Observation: the run was stopped before scoring after 90,112 rows and no accuracy metric was produced. Its 5,386,811-byte partial metadata artifact is preserved under the private Weka cancellation archive, SHA-256 `b34617da99e01d32a1a6bf1af409a9014cefaf56b59e3fd9b54634748b974bee`. A deterministic local 64-row identity spot check found 11/64 release `inchikey14` values differ from the locally pinned tautomer-canonicalize/InChIKey14 implementation.
- Alternatives considered: treat the release identity field as the score identity, keep the partial index, or score before verifying P0/view exclusions; rejected.
- Why this option: the official evaluation wording, not an auxiliary release column, controls the local score identity. Candidate source membership and exact-content view eligibility must be immutable before coverage or ranking claims.
- Scope, budget and comparability consequences: the partial artifact is retained but excluded; the replacement recomputes official identities, preserves source-specific P0 rows, records canonical and raw adducts separately, and builds pseudo-groups only where acquisition IDs are absent. No GPU or extra download budget was consumed.
- What would reverse the decision: a shipped/equivalent official scorer that demonstrates different normalization behavior; then the replacement identity layer must be re-pinned and all derived artifacts regenerated.
- Confirmation already examined? No; no metric or confirmation output has been opened.

## D006 — retain documented-rule score identity but flag unverified scorer compatibility

- Date: 2026-09-16T17:14:15Z
- Code commit / related run IDs: corrected audit `audit-20260916T164313Z-4bffd754`; independent validation `audit_validate-20260916T170844Z-76b13d7c`; audit key `e3ea00987d0c19b9`.
- Decision and status: implemented for all local experiment artifacts; downstream stages must consume the independently validated audit pointer and must not substitute the release auxiliary identity field.
- Observation (with table/path, denominator, uncertainty): the corrected audit scanned 2,539,608 / 2,539,608 valid labelled and usable rows and created 274,195 local score identities under the documented RDKit 2026.03.3 rule. Independent validation found valid-format release `inchikey14` values on every row, with 2,468,267 matches and 71,341 mismatches (2.8091%; 97.1909% agreement) against that local rule. There is no executable official scorer in the authenticated current file listing, so exact public-score compatibility remains unverified.
- Alternatives considered: redefine evaluation identity to release `inchikey14`, ignore the mismatch, or stop all local evaluation. Rejected: the published scorer wording controls the intended local rule; suppressing the mismatch would overstate confidence; and protocol requires evidence-producing baselines with caveats.
- Why this option: it preserves the official documented rule, makes the compatibility risk quantitative and visible, and allows candidate/ranking/multiview diagnostics while preventing their presentation as executable-scorer-verified leaderboard estimates.
- Scope, budget and comparability consequences: all subsequent results are labelled “documented-rule local evaluation.” The source-by-identity pseudo-groups are exploratory because acquisition IDs are absent. Audit artifacts are immutable private-Weka outputs and validation records their hashes before split/baseline stages run.
- What would reverse the decision: obtain an official executable scorer or authoritative identity implementation that resolves the 71,341-row discrepancy; then rebuild audit, splits, exclusion sets, and every affected metric.
- Confirmation already examined? No; no baseline metric or confirmation output has been opened.

## D007 — freeze and validate source-aware held-out cohorts before scoring

- Date: 2026-09-16T17:35:45Z
- Code commit / related run IDs: split `split-20260916T173420Z-ad38cbd0`, input commit `3b48843`, split key `e790f2b004793e78`.
- Decision and status: implemented; use these immutable cohorts and R1/R2/R3 intervention definitions for all first-pass baseline comparisons.
- Observation (with table/path, denominator, uncertainty): 256 development, 512 confirmation, 125 bridge-development, 125 bridge-confirmation, and 64 smoke identities were selected deterministically. Independent readback confirms 1,018 unique selected identities equal the R2 exclusion set and 8,422 selected `(identity, source, content)` query tuples equal the R1 exact-content exclusion asset. There are 181 development and 356 confirmation multiview pseudo-groups; both exceed the 100-group target but do not establish acquisition-level multiview availability.
- Alternatives considered: reuse all labels as candidate/spectral reference material, select row-level cohorts, or treat source-wide observations of an identity as one acquisition. Rejected because each would contaminate the stated regimes or overstate multiview evidence.
- Why this option: it makes source-aware P0 membership, R1 content-copy filtering, and R2 identity-level spectral exclusion explicit and deterministic before accuracy is opened.
- Scope, budget and comparability consequences: R1 may retain independently measured other-source spectra; R2 removes every selected identity from spectral assets; R3 additionally removes its candidate identity. Candidate structures are source-aware P0 membership and never answer-injected. Every result remains a documented-rule local evaluation.
- What would reverse the decision: a corrected audit identity layer, changed release hash, or discovered violation of split artifact hashes/disjointness; then rebuild and revalidate the split before reuse.
- Confirmation already examined? No; confirmation baseline or multiview metrics remain unopened.

## D008 — smoke confirms exclusions; B2 representation repair is required before scale-up

- Date: 2026-09-16T17:49:14Z
- Code commit / related run IDs: smoke baseline `baseline-20260916T173856Z-b28b8db8`, split input `e6c42aa`, index audit key `e3ea00987d0c19b9`.
- Decision and status: preserve this smoke run; repair and rerun the B2 fallback before development; do not select an H1–H4 premise or open confirmation.
- Observation (with table/path, denominator, uncertainty): P0 contains 16 / 64 answers before/after mass filter/after cap. R1 local MRR@25 is B0 0.0938, B1 0.1731, B2 fallback 0.1105; R2 B0 0.0938, B1 0 by construction, B2 0.0336. The R1 B1−B0 paired bootstrap delta is +0.0793 (95% interval +0.0028, +0.1592; n=64). The catalog reports 2,759 source-raw-SMILES conflicts but only 119 canonical-tautomer conflicts; because B2 wrongly used the raw field and suppressed all 2,759 representations, its smoke metrics are not scale-up evidence. B0/B1/P0 coverage and exclusion checks remain valid. Every value uses the documented local rule and remains unverified against an executable official scorer.
- Alternatives considered: scale the affected B2 result, choose a raw source representation arbitrarily, or treat B2 as the public analogue reproduction. Rejected: the immutable P0 snapshot provides canonical tautomer representations; only genuinely ambiguous canonical identities should remain unsupported; B2 deliberately has lower-fidelity fallback status.
- Why this option: smoke establishes full-release indexing, R1/R2 masks, P0 accounting, score decomposition, and artifact persistence within the cap, while exposing a precise fallback-only representation defect before development.
- Scope, budget and comparability consequences: the cache holds all audited spectra but no new labels are fitted. P1 remains unavailable, B1 R2 is explicitly non-evidence, and the source-by-identity grouping caveat remains active. The first smoke B2 run stays in the ledger/tables and will be labelled superseded for B2 interpretation rather than deleted.
- What would reverse the decision: any failed output invariant, index/audit mismatch, resource cap violation, or a newly pinned P1 asset requiring a separately recorded same-cohort comparison.
- Confirmation already examined? No; repaired smoke is next.


## D009 — validate the canonical B2 repair, then proceed to frozen development

- Date: 2026-09-16T18:03:06Z
- Code commit / related run IDs: canonical catalog repair `7e1c635`; repaired smoke `baseline-20260916T180203Z-d2e5f054`.
- Decision and status: implemented and independently validated; preserve both smoke runs, treat the earlier B2 rows as superseded, and proceed to the pre-frozen development baseline without opening confirmation.
- Observation (with table/path, denominator, uncertainty): repaired B2 uses immutable canonical-tautomer representations, with 2,759 raw-source SMILES conflicts but 119 canonical conflicts across 274,195 P0 identities. On the frozen 64-identity smoke cohort, documented-rule local MRR is R1 B0 0.0938, B1 0.1731, B2 0.1087; R2 B0 0.0938, B1 0 by construction, B2 0.0330. P0 answer membership is 16 / 64. Independent read-only checks passed six aggregate rows and 128 per-query records, including exact coverage decomposition and R2-B1 status assertions. Smoke uncertainty remains screening-only; paired bootstrap intervals are descriptive and not a decision basis.
- Alternatives considered: discard the first smoke artifact, retain raw source SMILES, or select a model/premise from the repaired smoke. Rejected: append-only provenance preserves the defect evidence; canonical audit fields are the appropriate scored-identity representation; and n=64 is insufficient for premise selection.
- Why this option: it repairs only B2 structure lookup without changing candidate membership or held-out exclusions, makes the remaining ambiguity measurable, and keeps the next comparison frozen.
- Scope, budget and comparability consequences: no new labels, no training, no GPU, and no transfer. P1 remains not run because no pinned eligible asset exists. Results remain documented-rule local evaluation because executable official scorer compatibility is unresolved.
- What would reverse the decision: a failure of the immutable audit gate, changed split hashes, output-invariant failure, or official scorer evidence requiring identity regeneration.
- Confirmation already examined? No; development is next.


## D010 — preserve validated development baseline; harden multiview before evaluation

- Date: 2026-09-16T18:14:10Z
- Code commit / related run IDs: development baseline `baseline-20260916T180648Z-9af9fa5c`, input commit `5e6d3e6`.
- Decision and status: development baseline completed and is retained; do not open confirmation or run the current multiview implementation until polarity/adduct-compatible filtering and an explicit frozen-selection manifest are implemented and tested.
- Observation (with table/path, denominator, uncertainty): across 256 frozen development identities, P0 answer membership at cap 200 is 108 / 256 (42.1875%). Documented-rule local R1 MRR is B0 0.2964, B1 0.3222, B2 0.1994. The B1-minus-B0 paired delta is +0.0258 with 95% bootstrap interval -0.0181 to +0.0681; B2-minus-B0 is -0.0970 (-0.1469 to -0.0496). All 12 aggregate and 1,024 per-query-setting output records passed independent accounting checks. The split pseudo-groups contain mixed polarity/adduct views, so unfiltered fusion would not answer the stated multiview question.
- Alternatives considered: treat B1 smoke/development lift as conclusive, run every multiview setting on confirmation, or fuse all source-identity rows regardless of ion state. Rejected: the interval crosses zero; confirmation would become a selection set; cross-ion/adduct fusion is unsupported by the fallback.
- Why this option: candidate coverage and hard-alternative ranking remain separately interpretable in the existing baselines, while a narrow metadata-driven filter preserves all frozen identities, candidate universes, and R1/R2 exclusions for a valid multiview diagnostic.
- Scope, budget and comparability consequences: no split or baseline rerun is needed for a runtime fusion-view filter; the filter artifact and calibration context must be hashed. The confirmation selection domain will be R2, cap 200, all compatible views, deployable V1/V2 only; V3–V5 remain development diagnostics and O1 remains answer-aware diagnostic only.
- What would reverse the decision: missing or conflicting immutable view metadata, fewer than 100 compatible groups, changed audit/split hashes, or a failure of leakage/candidate-universe assertions.
- Confirmation already examined? No; no confirmation metric has been opened.

## D011 — constrain multiview fusion to compatible ion state and freeze one development selection

- Date: 2026-09-16T18:28:54Z
- Code commit / related run IDs: pending multiview safety implementation commit; no multiview result run yet.
- Decision and status: implemented and test-validated before multiview execution. Retain only frozen-query views whose audited polarity and normalized adduct exactly match `view_rank=0`; preserve V0 if the anchor lacks either field but prohibit fusion. Development will freeze exactly one R2/cap-200/all-compatible-view V1/V2 comparison for confirmation.
- Observation (with table/path, denominator, uncertainty): review of immutable query rows found source-by-identity pseudo-groups can mix ion state, so prior all-view fusion would not isolate multiple compatible spectra. The new path writes a hashed per-query filter artifact, requires retained content hashes to be in frozen R1 exclusions, and binds the development filter hash into the label-free calibration context. Synthetic tests cover mixed polarity/adduct, missing metadata, content mismatch, selection immutability, and reportable input contracts; 80 tests and 10 subtests passed. There is no measured multiview MRR@25 yet.
- Alternatives considered: fuse all pseudo-group rows, silently discard incompatible rows without provenance, or run every development winner on confirmation. Rejected: cross-ion fusion is unsupported; silent narrowing obscures eligibility; confirmation must not serve as a selection set.
- Why this option: it changes only fusion-view eligibility, not identities, P0 candidates, primary spectra, R1/R2 masks, or B0/B1/B2 baselines. It produces a conservative valid multiview diagnostic while preserving a reproducible confirmation test.
- Scope, budget and comparability consequences: predeclared development diagnostics remain possible; only V1/V2 may be selected; O1 remains answer-aware diagnostic; V3–V5 remain development-only diagnostics. No training, GPU, or download is introduced.
- What would reverse the decision: missing/conflicting immutable metadata, fewer than 100 compatible development or confirmation groups, filter/exclusion assertion failure, or a protocol-authorized cross-ion calibration design.
- Confirmation already examined? No; development multiview is next.

## D012 — development multiview does not support a deployable fusion gain; freeze V1 mechanically for confirmation

- Date: 2026-09-16T18:38:17Z
- Code commit / related run IDs: multiview guard `bb1ecfd`; development multiview `multiview-20260916T183006Z-df9e3074`; selection manifest `manifests/multiview_selection.json`.
- Decision and status: implemented and independently validated. Do not claim a multiview improvement from development. Freeze V1, selected deterministically over V2 within the predeclared R2/cap-200/all-compatible-view domain, then evaluate only V1−V0 once on confirmation.
- Observation (with table/path, denominator, uncertainty): the immutable filter retained 991 / 1,629 views and 152 / 256 compatible fusion-eligible identities. For R2/cap-200/all views, V1−V0 is -0.0106 (95% bootstrap interval -0.0338 to +0.0085; n=152) and V2−V0 is -0.0226 (-0.0556 to +0.0053; n=152). V3 is negative on its 100 eligible identities; V4/V5 have 28/23 eligible identities and are development-only diagnostics. O1 is +0.0505 (+0.0269 to +0.0782; n=152) but answer-aware and nondeployable.
- Alternatives considered: select O1, cherry-pick a later apparent positive setting, stop without confirmation, or run all methods on confirmation. Rejected: O1 uses the answer; confirmation is not a selection set; the predeclared rule requires one frozen deployable comparison even when its development effect is not positive.
- Why this option: it preserves an honest negative development result, keeps the confirmation question narrow, and allows a definitive falsification of simple compatible-view mean fusion without model training.
- Scope, budget and comparability consequences: confirmation will use only R2, cap 200, all compatible views, V0 and V1, matching audit/split/config/filter/calibration hashes. The candidate universe remains fixed. No claim extends to cross-ion spectra, acquisitions, generators, or official executable scoring.
- What would reverse the decision: selection/artifact hash mismatch, fewer than 100 compatible confirmation identities, output invariant failure, or a confirmation artifact produced with any method/budget outside the pinned manifest.
- Confirmation already examined? No; the single frozen comparison is next.

## D013 — retain superseded B2 evidence and gate multiview interpretation on the exact frozen confirmation pair

- Date: 2026-09-16T18:52:14Z
- Code commit / related run IDs: pending report/selection-provenance commit; replacement smoke `baseline-20260916T180203Z-d2e5f054`; frozen selection `manifests/multiview_selection.json`.
- Decision and status: implemented and regression-tested before confirmation. Preserve all original rows, mark only raw-SMILES B2 smoke aggregates/pairs superseded in an append-only registry, and require confirmation multiview metrics to carry and match the frozen selection manifest/path/hash/pair before they can affect H2.
- Observation (with table/path, denominator, uncertainty): the original B2 smoke rows were already repaired without altering B0/B1, P0, identities, or exclusions. The report regression suite covers an old high B2 row versus its repaired replacement, positive O1/V2 rows preceding V1, and smoke failure rows whose stored parent cohort is development. It passed 26 focused tests. These are code/report-integrity observations; they are not new CASMI accuracy measurements.
- Alternatives considered: delete the bad row, pool it with repaired evidence, let the first/strongest confirmation multiview row control H2, or infer smoke from the stored per-query cohort. Rejected: deletion destroys provenance; pooling biases an aggregate; O1/unselected settings turn confirmation into selection; and the parent split is not the evaluation cohort.
- Why this option: it preserves unsuccessful evidence, prevents answer-aware or selection-leaking confirmation claims, and makes denominators/runs visible enough to distinguish smoke, development, and confirmation.
- Scope, budget and comparability consequences: all confirmation fusion output must be exactly R2/cap-200/all-compatible-view V0/V1 with fixed candidates, frozen-development calibration, and the hashed selection manifest. No metric has been opened from confirmation; no training, GPU, or additional download occurs.
- What would reverse the decision: a protocol-authorized replacement selection rule, a selection/audit/split/config hash mismatch, or a failed output/accounting invariant. Any such change requires a new manifest and does not retrofit the current confirmation test.
- Confirmation already examined? No; confirmation baseline and the single selected fusion comparison remain unrun.

## D014 — confirmation baseline supports P0 coverage as the immediate diagnostic target, while preserving the frozen fusion test

- Date: 2026-09-16T19:04:12Z
- Code commit / related run IDs: report/selection guard `92acff0`; confirmation baseline `baseline-20260916T185319Z-3d0b005e`.
- Decision and status: independently validated confirmation baseline is retained. Do not use R1 B1 lift as a deployable ranker claim because R2 B1 is explicitly zero by construction; run exactly the already-selected V1−V0 R2/cap-200/all-compatible-view comparison once before final premise selection.
- Observation (with table/path, denominator, uncertainty): P0 answer membership is 294 / 512 full/mass and 261 / 512 shortlist (57.4219% / 50.9766%) in both regimes. R1 documented-rule local MRR@25 is B0 0.3394, B1 0.4396, B2 0.2655; B1−B0 is +0.1002 (95% bootstrap interval +0.0671 to +0.1313; n=512). R2 is B0 0.3394, B1 0.0000 by construction, B2 0.0864; B2−B0 is −0.2530 (-0.2936 to -0.2158). Independent read-only validation recomputed all six aggregates, 1,024 query records, six paired intervals, 1,024 B2 ranks, frozen IDs, R2 exclusions, and terminal hashes exactly.
- Alternatives considered: declare hard ranking from R1 B1, choose candidate expansion immediately, or run multiple confirmation fusion settings. Rejected: B1 is not a valid R2 ranking test; P1/common-answer expansion is not available; and confirmation remains a single frozen fusion evaluation.
- Why this option: roughly half the held-out identities lack a P0 shortlist candidate, a direct measured limit on any ranker/fusion result, while the valid fusion question can still rule in/out gain within a fixed candidate universe.
- Scope, budget and comparability consequences: no model training, GPU, P1 download, or change to split/candidates/identity rule. The next run has a fixed V0/V1 candidate universe and frozen development calibration. All values remain documented-rule local, with executable official scorer fidelity unresolved.
- What would reverse the decision: a pinned P1 asset plus a valid common-answer expansion comparison, an official scorer identity change, a confirmation filter/selection mismatch, or a failed invariant. Such evidence would require a separately pinned rerun rather than reinterpretation.
- Confirmation already examined? Baseline yes; multiview no. Only the single frozen V1−V0 test remains.

## D015 — reject deployable compatible-view fusion as the immediate next build; retain coverage as the leading diagnostic premise

- Date: 2026-09-16T19:36:38Z
- Code commit / related run IDs: confirmation baseline input `662b989`; confirmation multiview `multiview-20260916T190439Z-17df04b1`; frozen selection SHA `1e9262b7d81b3091021b4ad7661e97ba65f2496248f82eef2c022b2026dfd0b2`.
- Decision and status: independently validated confirmation fusion is retained as a negative/inconclusive result. Do not build a learned view aggregator next. Candidate coverage remains the most defensible initial premise because P0 shortlist survival is directly limited on confirmation; this is an inference about the next diagnostic, not evidence that a particular expansion succeeds.
- Observation (with table/path, denominator, uncertainty): the only permitted pair was V1−V0, R2/cap-200/all compatible views, with 308 / 512 common ion-compatible identities (204 V0 fallbacks) after retaining 1,839 / 3,018 views. Documented-rule local V0/V1 MRR@25 is 0.0864134 / 0.0805040. The paired delta is −0.0098234, 95% bootstrap interval −0.0300647 to +0.0102868, n=308, improved/worsened/tied=40/42/226. Independent static audit plus full raw-input replay reproduced every metric/paired bootstrap value at 1e-15 and found zero candidate-universe violations. The confirmation B0 control separately retains only 261 / 512 P0 shortlist answers.
- Alternatives considered: treat oracle headroom or development results as evidence, retry V2/other budgets on confirmation, build learned fusion, or manufacture R3 retrieval zeros. Rejected: O1 is answer-aware; confirmation was pre-frozen to V1; the confidence interval does not clear zero; and R3 is meaningful here only for an actually runnable generator recovery test.
- Why this option: this negative confirmation test removes simple compatible-view fusion as the first intervention while the direct candidate-survival ceiling remains. It prevents a model-selection narrative from an oracle or development-only diagnostic.
- Scope, budget and comparability consequences: no additional model training, GPU, external asset, or confirmation setting is authorized by this result. R3 is recorded **not run** because both candidate removal and recovery would be constructed without an executable generator. Official scorer compatibility and pseudo-group limitations remain unresolved.
- What would reverse the decision: a different predeclared/validated view question, a separate target-domain acquisition grouping, or a new fixed-pool learned aggregation experiment justified after candidate coverage improves. A positive unselected confirmation comparison cannot reverse it.
- Confirmation already examined? Yes: baseline and exactly one frozen V1−V0 comparison. No other confirmation multiview method was opened.

## D016 — repair report-only checkpoint interpretation and denominator parsing before final handoff

- Date: 2026-09-16T19:41:15Z
- Code commit / related run IDs: unsuccessful render `report-20260916T193707Z-433262db`; repair commit pending; no new scored run.
- Decision and status: retain the first report attempt in the ledger, but do not use its H4 verdict. Rerender only after a tested renderer repair that distinguishes verified immutable artifacts from expected downstream advancement of derived/append-only tables and reads populated aliases after blank legacy columns.
- Observation (with table/path, denominator, uncertainty): the first report listed audit/baseline checkpoint “artifacts changed.” Direct checks show all immutable private-Weka audit artifacts match both the audit checkpoint and passed audit-validation manifest; only derived `tables/*` snapshots had advanced, and the baseline `tables/paired_comparisons.csv` naturally advanced after multiview appended rows. The selected V1−V0 row has blank `n_molecules` but populated `n_common_eligible=308`, causing a display-only missing denominator. No aggregate value, split, candidate, output hash, or bootstrap interval changed.
- Alternatives considered: accept an H4 conclusion, overwrite/delete the first render, rerun data audit/baselines/multiview, or ignore all checkpoint changes. Rejected: H4 would be false; deletion loses provenance; recomputation would waste budget without repairing the display; and blanket suppression would hide substantive immutable corruption.
- Why this option: preserve full evidence provenance while allowing expected append-only evolution only for explicitly scoped table paths, with immutable hashes still checked. The test suite exercises a passed audit gate with advanced derived tables and a blank legacy denominator alias.
- Scope, budget and comparability consequences: report-only code changes; no data, checkpoint, candidate, score, calibration, or confirmation setting is rerun. The next report is generated from the same saved evidence and must carry the new code revision.
- What would reverse the decision: any immutable audit/split/data hash mismatch, a non-allowed checkpoint path change, or a report test failure; then stop and repair the underlying pipeline rather than render an interpretation.
- Confirmation already examined? Yes; this entry changes only reporting interpretation, not the measured confirmation evidence.

## D017 — verify a fresh-process smoke reproduction and preserve shared-table checkpoint semantics

- Date: 2026-09-16T19:48:53Z
- Code commit / related run IDs: fresh smoke `baseline-20260916T194505Z-f3c2a357`; canonical repaired smoke `baseline-20260916T180203Z-d2e5f054`; final report refinement pending.
- Decision and status: fresh smoke reproduction passes exactly and is retained as a separate append-only run. Treat it as reproducibility evidence, not a new independent cohort. Allow the report to label `tables/paired_comparisons.csv` as expected append-only advancement for both baseline and multiview checkpoints, while retaining hard failure for every other changed checkpoint path.
- Observation (with table/path, denominator, uncertainty): current-code smoke completed 64 frozen identities in R1/R2/cap-200. After removing only `producing_run_id`, all six aggregate rows, six paired 2,000-resample comparisons, 128 failure rows, and 128 B2 score records equal the repaired canonical smoke artifact; every latest terminal hash and baseline checkpoint hash matches. The later smoke pair append causes the older multiview snapshot of the shared pair table to differ, without changing any V0/V1 row.
- Alternatives considered: skip a fresh-process reproduction, overwrite the repaired smoke, pool both smoke runs as evidence, or ignore all later checkpoint changes. Rejected: the protocol requires an executable smoke reproduction; overwriting/pooling obscures provenance; blanket suppression could hide immutable corruption.
- Why this option: it verifies reproducibility under the final code while preserving one measured smoke cohort and retains transparent expected shared-table behavior without weakening immutable-asset checks.
- Scope, budget and comparability consequences: no change to data, normalization, candidates, split, calibration, or confirmation evidence. One 54.31-second CPU smoke replay used no GPU or new download.
- What would reverse the decision: any mismatched content after run-ID removal, terminal/hash mismatch, or a changed non-allowed checkpoint path; then treat the mismatch as a pipeline defect rather than reporting state.
- Confirmation already examined? Yes; no confirmation artifact was rerun or changed.

## D018 — final Experiment 001 handoff: coverage leads, expansion remains the one untested discriminating experiment

- Date: 2026-09-16T19:50:58Z
- Code commit / related run IDs: final report `report-20260916T194918Z-7922463a`; final smoke reproduction `baseline-20260916T194505Z-f3c2a357`; final code before handoff `fd5d54c`.
- Decision and status: complete this narrow experiment without training, a Kaggle submission, P1 acquisition, or artificial R3 retrieval zero. Use candidate coverage as the evidence-backed initial premise and make a pinned P1/common-answer expansion comparison the only next experiment.
- Observation (with table/path, denominator, uncertainty): confirmation P0 B0 shortlist survival is 261 / 512 (50.9766%), full/mass membership 294 / 512 (57.4219%), below the configured 70% screening level. The only manifest-selected compatible-view confirmation pair is V1−V0 = −0.0098234 (95% bootstrap interval −0.0300647 to +0.0102868; n=308), so H2 is not supported. R1 B1−B0 is +0.1002134 (+0.0670828 to +0.1313332; n=512), but R2 B1 is constructed zero and therefore does not license an R2 ranker conclusion. Final report parse/invariant validation has zero findings; fresh smoke exactly reproduces the repaired smoke artifacts.
- Alternatives considered: claim a generator/ranker/fusion result, rerun unselected confirmation methods, download an unpinned P1 asset, or treat official wording as executable scorer verification. Rejected: each lacks the required compatible measured evidence or would violate the frozen scope.
- Why this option: P0 candidate absence/survival is the first direct ceiling on every current ranking/fusion method, while fusion confirmation is negative/inconclusive and P1 expansion efficacy has not been measured. The proposed next test directly separates coverage benefit from fixed-pool ranking effects.
- Scope, budget and comparability consequences: 4,978.15 ledger seconds across 20 terminal runs, 0 GPU-hours, max recorded RSS 8.87 GiB; 4.5 GiB project data remains only in the private distinct Weka directory. All accuracy values remain documented-rule local evaluations, not executable-official-scorer or hidden-leaderboard results.
- What would reverse the decision: a valid P1 expansion with <5-point survival gain, a controlled fixed-pool ranker/fusion gain on a candidate-complete setting, or an executable official scorer that changes normalization/evaluation; each requires a new pinned run rather than reinterpretation.
- Confirmation already examined? Yes: baseline plus exactly one frozen V1−V0 multiview comparison. No other confirmation setting was opened.

## D019 — P1 external-catalogue extension reverses the “P0 coverage alone chooses the next build” claim

- Date: 2026-09-17T00:00:00Z
- Code / run: `p1-20260916T210056Z-853b6137`; `tables/p1_coverage.csv`; `tables/p1_coverage_comparisons.csv`.
- Decision and status: the original P0-only conclusion is superseded. A pinned COCONUT expansion demonstrably raises local candidate membership, but no ranking method has yet been evaluated on the expanded pool. The next experiment must test a trained/reproduced spectrum-conditioned ranker under controlled P0 versus P1 comparison; a catalogue-only result cannot select catalogue versus ranker as the competition investment.
- Observation: on the already-used 256-identity development cohort, P0 full membership was 116/256 = 45.3% (bootstrap 95% 39.1–51.2), COCONUT-only 141/256 = 55.1% (48.4–60.9), and P1 union 173/256 = 67.6% (61.7–73.0). Paired P1−P0 is +57/256 = +22.3 points (17.2–27.7; 57 added, 0 removed). On the 234 mass-supported identities, nearest-200 survival changes 108/234 to 151/234, +18.4 points (13.2–23.5; 45 added, 2 removed). P1’s 476,438 identities derive from a public author-supplied scorer-key table; raw and key-table rows both locally count to 738,827, but no official executable scorer was supplied.
- Alternatives considered: retain P0-only “coverage first”; call this proof that COCONUT wins; or use the old confirmation cohort as a final P1 test. Rejected: P0 was an artificial source-excluded public-train pool; P1 measures membership not rank quality; confirmation was already opened and cannot be presented as a new selected test.
- Why this option: the result establishes real local structural-resource headroom, while a 200-candidate cap already shows two P0 survivors displaced by new near-mass structures. This directly motivates a common-answer ranking test instead of an unsupported catalogue-versus-ranker conclusion.
- Scope: no submission, model training, ranker fitting, or generator inference; no GPU. This is an exploratory development extension with author-derived identity assets explicitly labeled.

## D020 — Treat the published formula as the scoring contract; notebook-route leaderboard submissions

- Date: 2026-09-17
- Decision: use the published RDKit tautomer-canonicalize/InChIKey14 rule plus molecule-level MRR@25 directly for local evaluation. Do not make a downloadable scorer executable a research blocker or repeated discussion point.
- Rationale: the competition overview explicitly defines the metric and matching procedure. An executable could clarify a rare normalization edge case, but it is not needed to build, train, or compare candidates/rankers under the stated protocol.
- Submission finding: current public overview labels this a Kaggle **Code Competition**. It requires submission through a committed Kaggle Notebook, internet disabled, and an output file named `submission.csv`; direct API CSV upload returns HTTP 400. No agent-specific prohibition was found in the accessible overview or locally archived rule summary.
- Consequence: future leaderboard attempts must package the committed inference path into a compliant Kaggle Notebook. The existing direct-upload rejection is retained as an interface failure, not interpreted as an agent restriction or a score.

## D021 — notebook submission awaits Kaggle `kernels.editor` authorization

- Date: 2026-09-17
- Decision: do not retry an identical notebook creation request until the locally configured Kaggle identity has been refreshed with notebook write authorization.
- Evidence: the compliant notebook push reached `SaveKernel` and returned HTTP 403; it created neither kernel nor run. The account independently reports 30.00 remaining GPU-hours and can perform competition/data/leaderboard reads.
- Required external action: authenticate interactively with `.venv/bin/kaggle auth login --force`, or configure a Kaggle personal/API token authorized for `kernels.editor` (plus ordinary competition access) in the local credential store. Never paste the secret into chat, source control, status files, or logs.
- Retry command: `.venv/bin/kaggle kernels push -p kaggle_submission --accelerator GPU -t 32400`. Once it creates the notebook, monitor with `.venv/bin/kaggle kernels status menoobedrosian/exp001-public-analogue-reproduction`; the notebook itself commits `submission.csv` under the Code Competition route.

## D022 — complete the Kaggle OAuth login from an interactive terminal

- Date: 2026-09-17
- Observation: `kaggle auth login --force --no-launch-browser` requested the broad `resources.admin:*` scope but terminated at its one-time-code prompt with EOF because the experiment runner has no interactive stdin. It did not refresh authentication.
- Decision: require this one user-operated, external authorization action rather than exposing a verification code or token through chat. Run `.venv/bin/kaggle auth login --force` in an interactive shell on this machine, complete the browser flow, and enter its code there.
- Next: rerun the already committed notebook push unchanged. If it remains 403, verify Kaggle web enrollment/rule acceptance for the competition; do not change experiment code, inputs, or scoring on speculation.

## D023 — pin the verified 25-feature ranker asset for Kaggle notebook reproduction

- Date: 2026-09-17
- Evidence: accepted Kaggle notebook version 1 loaded a mutable author dataset whose `rank_train.npz` had 31 features, then failed because the accompanying public `rank_features` code returns 25. The locally pinned author file has 142,762 rows x 25 columns and is hash-identical to the private version-1 snapshot.
- Decision: replace only `prvsiyan/casmi26-ranker-features` with private snapshot `menoobedrosian/casmi-exp001-ranker-features-v1` in notebook inputs. Do not append zero columns, truncate training data, or claim a repaired ranker without a matching asset.
- Scope: input-version pin only; architecture, candidate sources, public notebook inference code, metric, and test labels are unchanged.

## D024 — minimal Kaggle Code Competition execution discipline

- Date: 2026-09-17
- Rule: a notebook run and a competition submission are distinct. Use only the documented kernel-version submission command after a completed notebook has produced submission.csv; verify the submission ID before reporting success.
- Avoidance: no direct file-only uploads, diagnostic probe notebooks, extra notebook versions, or repeat submissions without a concrete documented failure or planned comparison.

## D025 — optimize the dominant analogue-search path before further iteration

- Date: 2026-09-17
- Observation: completed version 2 took 3,328 seconds; static candidate setup took about 323 seconds, while the 400-molecule ranking loop took about 3,020 seconds.
- Decision: cache static candidate/index artifacts but prioritize an output-equivalent acceleration of the analogue-search loop. No speed optimization may alter candidate membership, score logic, or ranking without a fixed-fixture equivalence check.
- Submission discipline: use non-submitting execution for speed verification; reserve leaderboard submissions for pre-registered scientific tests.

## D026 — fast analogue-channel ablation

- Date: 2026-09-17
- Pre-registered comparison: restore the version-2 full COCONUT catalog and disable only mass-shifted analogue search. The public ranker, direct-library features, fingerprint checkpoint, candidate windows, and preprocessing remain fixed.
- Why: version 2 used roughly 3,020 of 3,328 seconds in the 400-molecule ranking loop. A static cache saves only minutes; this test directly asks whether the dominant computation earns its runtime.
- Interpretation: a negligible public change licenses removal of analogue search for fast iteration; a material drop requires retaining and output-equivalently accelerating it.

## Evidence-review decision — preserve v2 and separate coverage from ranking (2026-09-17)

- Reviewed at dfda278; no new predictive outcomes. Candidate catalog inclusion is the largest measured public intervention (+0.143 MRR), while analogue search adds +0.016 at 2,594 seconds additional recorded CSV runtime.
- Interpret the catalog ablation as a net system effect: source-dependent shared representatives and candidate-relative features prevent pure coverage attribution. Preserve the reference at ec84871 and current v5 ablation separately.
- Correct diagnostic interpretation: P1 nearest-200 is independent of the strict 10 ppm filter, and 64.5% uses 234 supported queries; full-cohort P1 nearest-200 survival is 151/256 = 59.0%. No local ranked P1 result on this diagnostic cohort or P2 result exists.
- Next scope is a fresh split and pinned P0/P1/P2 comparison, then auditable spectrum-conditioned hard-negative ranking. P2 source and exact final confirmation gate require preregistration before outcomes. Existing public checkpoint/ranker exposure is not established by choosing a new split seed.
- Full reasoning and proposal: docs/EXP001_EVIDENCE_REVIEW_20260917.md. Existing config and predictive code remain unchanged; no new submission or external publication.

## Stage-2 planning decision — controlled catalog and negative-sampling comparison (2026-09-17)

- Plan: `docs/EXP001_STAGE2_PLAN.md`, based on evidence review commit 7b1894c. Planning only; no new acquisition, fit, prediction, or submission.
- Recommend P2 = P1 plus a pinned ChEBI 3-star structure-bearing release. Its biological scope, downloadable SDFs, and CC BY 4.0 are verified source facts; incremental coverage is unmeasured. A two-hour source-integration limit keeps this optional extension from blocking P0/P1.
- Keep the existing 25-feature model family, comparing uniformly sampled versus fingerprint-score hard negatives with fixed query weights, training identities, maximal training pool, and hyperparameters. The development matrix is three pools by two rankers. Rebuild auditable training features because the author archive group-to-identity mapping is unverified.
- Use fresh 256 development / 512 confirmation identities and initially 2,048 training identities; profile 64 development queries before scaling. Automatic candidate-row early stopping is disabled. Final comparisons retain analogue evidence.
- Select one challenger before confirmation. Proposed practical gates: +0.010 R2 MRR and positive paired interval; R1 lower interval above -0.010; runtime <=1.5x control. Gates, hashes, and execution config must be frozen before scored comparisons. No additional leaderboard probes.
- The clean local control is a refit, not the public 0.296 model. Compare the deployment anchor descriptively on development, preserving unknown public-asset exposure caveats. Full v2 remains at ec84871; current v5 and config unchanged.

## Experiment 002 authorization and training-first handoff (2026-09-17)

- The user explicitly authorized GPU inference/training, isolated environments, downloads/research and direct Kaggle submission, and requested a detailed handoff for another agent. These newer instructions supersede EXP001's old training/submission restriction for EXP002; AGENTS.md remains intact.
- `EXPERIMENT_002.md`, `configs/exp002.yaml` and `docs/EXP002_EXECUTION_HANDOFF.md` specify a fixed-P1 training experiment. Defer the older ChEBI/P2 matrix; train real pilot/full uniform and hard-negative 25-feature rankers with the frozen public encoder. Coverage is measured inside the same evaluation.
- Pin the actual deployed 436,389-entry COCONUT fingerprint catalog, distinct from the earlier 738,827-row raw/key-table coverage resource. Inputs and observed schemas are recorded in `manifests/exp002/input_snapshot.json`.
- Separate clean-fit comparison against raw fingerprint ranking from the exposure-uncertain public-author deployment anchor. One selected project model may proceed to the untouched confirmation and one authorized scored submission only if the recorded gates pass.
- Executor must implement its own scoped runner/validator; do not weaken `casmi_exp001/config.py`, which rejects this scope. Preserve v2/ec84871, v4/v5, original split/asset manifests and notebook files.
- Preparation performed no EXP002 fit, prediction, GPU allocation, model/data download or Kaggle submission. New EXP002 budgets are protocol defaults, not inferred remaining EXP001 resources.

## D027 — retain the frozen model and adopt a compiled scorer only as an acceleration control

- Date: 2026-09-18
- Evidence: CPU profiling of the immutable v7 definitions found portable HGB traversal to
  consume 323.97 s across a deterministic 64-query dummy fixture, second only to analogue
  matching (445.17 s). The Numba implementation matched candidate membership and every full
  rank order, with maximum probability difference 1.39e-17, while reducing scorer time from
  263.28 s to 0.131 s after a 2.56 s compilation.
- Decision: preserve the selected model bytes, feature schema, candidates and ranking semantics;
  carry the compiled traversal forward only as a candidate output-preserving deployment change.
  Do not yet edit or submit a new Kaggle notebook.
- Rationale and consequence: the fixed engineering fixture supports the local speed claim, but
  it does not establish notebook/device parity or resolve the separately identified adduct,
  fusion, candidate-representation and tie-policy gaps. Those checks must precede a new private
  notebook or any of the two permitted additional scored submissions.

## D028 — do not promote the speed change before isolating all-view adduct semantics

- Date: 2026-09-18
- Evidence: development-only audit 271944 found 31 / 256 notebook-supported groups that the
  local provider drops because one view fails its limited conversion table; four groups mix
  notebook-supported and unsupported views. The visible interface fixture is all timsTOF and
  uses seven observed adduct labels, but that fixture is not a score-bearing representation of
  hidden-test frequency.
- Decision: treat finite-view mass aggregation plus any expanded conversion support as a named
  semantic-repair variant. Do not combine it silently with compiled scoring, refit the model, or
  consume an additional scored submission until its development candidate/feature/rank effects
  have been separately recorded.

## EXP004 planning — keep a reusable community record and separate factor effects

- Date: 2026-09-24; source revision `e4ba5fa3a58397b3e1205df8b4fb554616c2c55a`.
- User requested a separate persistent record of community insights, including
  ideas outside the active track, and an EXP004 design evaluating several things.
- Decision: create `docs/COMMUNITY_INSIGHTS.md` and require maintenance in
  `AGENTS.md`; preserve historical `SOURCE_LOG.md` entries and link updated facts.
- Design: candidate-failure taxonomy and view-count/source diagnostics share
  fixed inference assets with a four-fit 2x2 comparison of same-formula hard
  negatives and three channel-agreement features. Use B00 as a matched refit;
  measure interactions rather than assume the factors are uncorrelated.
- Rationale: EXP003 has zero fresh source-defined test-like NP identities and
  45.1% confirmation candidate survival, while new community examples often have
  much higher coverage. Their ranking diagnosis is a hypothesis to test here.
- Evidence: EXP003 report/manifests and community CI-001 through CI-015. The
  official metric source is now linked by the host; executable parity is pending.
- Scope: design/documents only. No fits, jobs, new predictive outcomes or public
  submissions. Config `0.1-design` is not executable; S0 must resolve source pins
  and the implementation must be committed before future comparisons.
- Confirmation: all prior outcomes remain exposed; only a new canonical-identity
  holdout may support new ranker confirmation. The existing NP set stays
  exploratory. No guessed hidden novelty weights or universal score noise floor.

## 2026-09-24 — EXP004 execution handoff moved into its experiment directory

- Per the user's follow-up, canonical EXP004 documents/config and future source,
  tests, scripts and outputs live in `experiments/exp004/`; `EXPERIMENTS.md` maps
  legacy experiments. Root/shared scientific artifacts remain in place.
- Execution and gated submissions are now authorized; handoff-writing itself
  starts no jobs. Routine decisions/progress move to the experiment's own
  `DECISIONS.md`/`STATUS.md`. Scientific factors/gates remain those in `c677734`.
- See `experiments/exp004/EXECUTION_HANDOFF.md` for job/submission idempotency,
  quiet monitoring, retry caps and completion conditions. No repeated routine
  user permission is needed for the described authorized execution.

## 2026-10-04 — promote EXP012 public v29 reproduction at .393

- EXP012 P scored .393 on submission 56813229, improving EXP009 G .357 by
  .036. Promote P as the working public champion under the frozen `> .357`
  rule; preserve G as the previous independent champion. The .400 substantial-
  upgrade target was not met.
- Interpret this as the current public-copy reproduction. The author's reported
  .415 used private popularity arrays unavailable in the pinned public source.
  No score-driven retry, fallback arm, new fit or tuning cycle is warranted.
- Deployment integrity is part of the evidence: exit-zero/all-null forward
  output, input-order sensitivity, nested competition mounts and a stale CPU-
  only Docker pin were all detected before the sole competition submission.
  Exact score/artifact provenance is in `experiments/exp012/manifests/result.json`.

## 2026-10-04 — close EXP013 unscored after the permitted repair

- The exhaustive PubChem worker passed enumeration, calibration, isolated
  forward-scoring and protected-output checks. It materially changes retrieval
  on the labelled weak-library replay, but the visible fixture is entirely
  protected and supplies no accuracy comparison.
- Kaggle version 1 exposed Python 3.13 incompatibility with the frozen `cp312`
  RDKit dependency. The one allowed implementation repair supplied the identical
  RDKit 2025.03.6 `cp313` wheel; version 2 then failed to discover its accepted
  dataset mount. Neither version reached competition submission.
- A broader mount-discovery edit would be a second repair and third version,
  outside the frozen protocol. Close with no P/E score and no hidden-accuracy
  claim. Retain EXP012 P `.393`; do not begin EXP014 from this result.

## 2026-10-05 — supersede the unscored EXP013 closure with paired scores

- The user explicitly reopened execution after the earlier repair-limit closure.
  Exact local rehearsals and component-health gates preceded every scored
  package; scientific notebook `ae501819...07795a` remained frozen.
- E submission 56839183 and contemporaneous P-control submission 56856390 both
  scored `.393`. E therefore failed the preregistered requirement to beat both
  P-control and archived EXP012 P `.393`; retain EXP012 without a score-based
  retry or new arm.
- Kaggle required the literal `submission.csv`, so P-control used a
  packaging-only twin that pinned the same scientific notebook and aliased the
  frozen control output. This prevents an exact one-version pairing and is a
  documented platform caveat, not a scientific recipe change.
- Close EXP013 scored with zero measured uplift. Do not begin EXP014.

## 2026-10-06 — close chapter 1 and use EXP014 attribution probes

- Close the EXP001–013 development chapter with EXP014 as its final diagnostic.
  The prior mode was too conservative, depended too heavily on public notebooks,
  and never produced a trustworthy local measurement of the .393 champion.
- Adopt the operating mode in `AGENTS.md`: own the core spectrum→structure
  model, establish identity-disjoint local validation first, compare several
  local arms, reserve public submissions for decisions local evaluation cannot
  answer, and keep paperwork proportionate. The former EXP004 confirmation
  cohort is now ordinary exposed development data, not sealed confirmation.
- EXP014 does not change a model, threshold, weight, candidate or rank. It
  post-processes the frozen EXP013 P-control lists with `[Xe]` placeholders to
  preserve positions while separately measuring TRAIN, PUBCHEM and GEN credit,
  top-1 credit, and credit behind the 0.9 library gate. EXP012 P remains champion
  regardless of the probe scores.
- Accept the fast-commit-path risk: a visible-fixture hash match may emit the
  locally rehearsed probe output after asset verification, while any competition
  rerun or nonmatching input must execute the full champion path. This minimizes
  version-creation quota, but means the exact full path of these versions first
  runs on Kaggle during hidden scoring; one implementation-error repair is the
  only authorized retry.
