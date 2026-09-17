# Experiment 002 — train a spectrum-conditioned reranker on the existing catalog

Protocol 1.0 · 17 September 2026 · execution handoff, not completed results

## 1. Mission, authorization, and precedence

**Train our own reranker now, using the existing public-train + COCONUT candidate resource.** Produce saved trained models and a controlled local development comparison before considering any catalog expansion. The core is a learning experiment, not another prerequisite P0/P1/P2 study.

The user explicitly authorized GPU inference/training, isolated environments, model/data downloads, internet research, and direct Kaggle submission. The executing agent may perform these actions autonomously within this experiment, including the necessary private Kaggle model/dependency dataset and private notebook. Do not ask for the same permission again. Actual account-side requirements cannot be fabricated; use existing credentials without printing them. Ordinary resource scheduling, attribution, and competition rules still apply.

This instruction supersedes Experiment 001's old prohibitions on training/submission and the stage ordering in `docs/EXP001_STAGE2_PLAN.md`. That plan's ChEBI/P2 matrix is deferred. Preserve `AGENTS.md`; do not rewrite it to remove historical restrictions. `casmi_exp001/config.py` rejects training/submission configurations, so build a small Experiment 002 runner/validator instead of weakening Experiment 001's validator. Broad access is not a request to train a new encoder, install every model, or use all GPUs.

Configuration: `configs/exp002.yaml`. Input provenance: `manifests/exp002/input_snapshot.json`. Short executor prompt: `docs/EXP002_EXECUTION_HANDOFF.md`. The config is a specification; `casmi_exp002.run` and its stages do not exist at handoff. Implement them, do not report the example commands as already runnable.

## 2. Evidence and hypothesis

| Saved EXP001 result | Public MRR@25 | Time to CSV |
| --- | ---: | ---: |
| Full public-author analogue reproduction, v2, submission 56300153 | 0.296 | 3,328 s |
| Remove COCONUT, v4, submission 56303431 | 0.153 | 3,217 s |
| Remove mass-shifted analogue evidence, v5, submission 56304995 | 0.280 | 734 s |

These are recorded public scores, not newly fetched measurements. No private score/generalization claim is available. Catalog inclusion is the largest measured system contribution, but changing catalogs also changes representations and candidate-relative features. Analogue evidence has a smaller positive contribution and a substantial cost.

The earlier four-feature local reranker had only 108 positive-bearing training identities. On 125 bridge-confirmation identities it scored 0.51297 versus raw fingerprint 0.51549, paired delta -0.00252 (95% -0.02462 to +0.01987). Raw candidate survival was 108/125, top-25 hits 107/125, and top-1 hits 45/125. This does not demonstrate a learned-ranker gain, but leaves substantial ordering headroom on that cohort.

**Primary hypothesis:** fitting a richer 25-feature spectrum-conditioned ranker on a larger disjoint training cohort improves MRR on the same P1 candidate lists. **Mechanism hypothesis:** hard-negative selection improves ordering beyond uniform-negative training at equal training-query and negative-row budgets. A useful result can be a trained uniform model with no hard-mining benefit, or a well-measured negative result.

## 3. Preservation and directory contract

Repository root: `/mnt/weka/mbedrosian/code/enveda-casmi-2026/CASMI_Experiment_001`. This is the existing Git repository despite its name; do not initialize a nested repo or copy its whole data directory.

- Full v2 source: `ec8487169405a226242fd7a3b99eaa34fe92347c`, tag `exp001-full-baseline-v2-ec84871`.
- Current `kaggle_submission/` is v5 and must remain an ablation. Create `kaggle_submission_exp002/` for the new notebook.
- Read-only experiment inputs: `/mnt/weka/mbedrosian/data/enveda-casmi-2026/CASMI_Experiment_001`, reached by the existing `data` symlink.
- New bulky artifacts: `/mnt/weka/mbedrosian/data/enveda-casmi-2026/CASMI_Experiment_002`. Use absolute paths; no new data symlink is required.
- New lightweight records: `manifests/exp002/`, `tables/exp002/`, `docs/EXP002_STATUS.md`, and `reports/EXP002_REPORT.md`.
- Logs/run metadata: ignored `runs/exp002/<unique-run-id>/`; model weights and row-level predictions stay in the new Weka data root and are referenced by hash.

Create a unique execution branch from the handoff commit, for example `exp/002-p1-ranker-20260917`. Preserve unrelated edits and existing branches. Do not overwrite the old split/audit manifests or call old stages that overwrite them. No remote is configured at preparation time; local commits are not a remote backup.

## 4. Reuse the actual available inputs

The input snapshot lists exact paths, byte counts, SHA-256 values, schemas, environment versions, and source commits. Verify hashes before loading/reusing artifacts. No full competition re-download is needed if the snapshot matches.

- Official train: 2,539,608 spectra; SHA-256 `9423f90ec08b941a9646b535bf0606183e86ff0c5a297978f5a70693d41bcd98`.
- Audit: 274,195 scored identities and a cached normalization map for 277,566 input structure strings. `manifests/audit_manifest.json` gives identity-index, row-metadata, and source-membership paths.
- P0 source snapshot: 333,946 identity/source rows, built before spectral exclusions. A held-out query source must not supply its own structures unless an eligible other source or COCONUT independently supplies them.
- Frozen encoder: `data/external/public_analogue/2026-09-17/fp_model/fp_model_s2.pt`, 144,110,162 bytes, SHA-256 `d193f7ef1489b3a5605baa03c980722208667c67656adf2481238d0c38365147`.
- **Deployed COCONUT asset:** `coconut_candidates/coco_fp.npy` has shape `(436389, 867)` packed uint8; `coco_mass.npy` has 436,389 float64 values; metadata has keys/SMILES and `nbits=6930`; `fp_bits.npy` contains 6,930 selected indices.
- Author ranker data: `ranker_features/rank_train.npz`, SHA-256 `f90adc996857698b54219fba0979ac6a32b63b63926bbbd64088efe37f57f04d`, X shape `(142762,25)`, Y/M/G vectors. These are candidate rows, not 142,762 independent molecules. G is an integer group label without a verified scored-identity mapping.

Do not substitute the separate 738,827-row COCONUT raw/key-table snapshot used for the prior coverage diagnostic. Its processed catalog has 476,438 identities and many representation conflicts; it is not byte-equivalent to the deployed asset. It may supply exact-SMILES normalization cache hits after validation, but it must not add candidate membership to EXP002. No ChEBI, LIPID MAPS, PubChem expansion, generator, or R3 experiment is required.

The visible 1,213-row test file and 400-row sample output are interface fixtures, not labeled validation and not the known hidden scoring denominator.

## 5. Environment and resource plan

Verified existing model environment: `.uv-analogue/bin/python`, Python 3.12.3, Torch 2.11.0+cu128, RDKit 2026.03.3 (distribution version 2026.3.3), scikit-learn 1.9.1, NumPy 2.5.3, PyArrow 25.0.1, Numba 0.67.0, PyYAML 6.0.3. Freeze: `manifests/analogue_environment_freeze.txt`. It currently lacks pytest and Kaggle. `.venv/bin/kaggle` and `.venv/bin/python -m pytest` serve the old CLI/audit workflow. `uv` is available at `/opt/conda/bin/uv`.

Prefer reuse of the verified model environment for initial inference. If isolation or test dependencies are needed, create `.venv-exp002` with Python 3.12 and install the recorded freeze, using the official CUDA 12.8 PyTorch wheel index for `torch==2.11.0+cu128`. Resolve/freeze any added test packages; do not silently upgrade the scientific stack. Network installation is authorized. Timebox dependency troubleshooting to two hours, then use the working environment or document the exact blocker. Never conflate installing a checkpoint with executing it.

Planning caps for this new experiment: 8 CPU workers, 48 GiB RAM, one GPU, 12 aggregate allocated GPU-hours including Kaggle GPU attempts, 24 cumulative elapsed local job-hours, 25 GiB additional artifacts, 10 GiB additional downloads, and 15 GiB free headroom. These are separate EXP002 accounting defaults, not estimates of unused EXP001 allocation. Charge failed allocations. Reduce query concurrency before changing the scientific sample; record any pre-outcome resource downscale in config/decisions.

Use Slurm. `research` exposes H100s and `research_cpu` exists as checked during preparation; availability/account permissions must be checked again. GPU feature jobs should request `--partition=research --gres=gpu:h100:1 --cpus-per-task=8 --mem=48G`; CPU ranker jobs need no GPU. Use at most four-hour checkpointable jobs. Do not reserve a GPU while hours of CPU-only analogue work run: compute/cache encoder logits in a short GPU stage, release it, then perform spectral/fragment features and HGB training on CPU. Avoid 8 outer workers each launching 8 BLAS threads; total worker/thread usage must fit allocation. Existing `scripts/slurm_analogue_*.sh` demonstrate scheduling, but their commands/output paths are EXP001-specific and must not be reused unchanged.

## 6. Fresh split and exposure accounting

Seed `20260918`, namespace `exp002-p1-ranker-v1`; use stable SHA-256 ranking, not Python `hash()`. Select by scored identity and allowed metadata with deterministic source/observed-mass/polarity/view-count stratification. Record selection algorithm, ordering, and exclusions before predictions.

Reserve 512 confirmation identities, 256 development identities, and 2,048 training identities, mutually disjoint. A 64-identity smoke set is a development subset; a 128-identity pilot training set is a training subset. Training may be reduced to 1,024 only from resource profiling, before full development model comparisons; confirmation size is not adaptively extended. No upscaling or replenishment based on answer survival or model success.

Blacklist all old selected development/confirmation/bridge identities plus any additional locally fitted or manually inspected query identities. The old four principal cohorts contain 1,018 identities; smoke overlaps development. Audit old per-query run manifests to extend this blacklist where necessary. Merely appearing as a candidate/reference structure or in metadata preprocessing does not by itself make every official-train identity unusable; distinguish structural availability from query-label-driven model development. Supplied checkpoint/archive training exposure remains an explicitly separate unknown, not something a new split seed resolves.

Use the existing audited per-row metadata and canonical identity map. `inchikey14` in the raw release is auxiliary: 71,341 rows previously disagreed with the documented scorer identity. Do not use it to enforce held-out exclusions. Query groups are within-source identity pseudogroups because true acquisition IDs are absent. Reuse the audited quality/energy-diversity selection, capped at 16 views, without label-based selection. Retain source and content hashes for all views. The same frozen view policy and preprocessing must be used by every ranker and the final notebook.

Persist split assignments, query row indices, exclusion sets and answer keys under the new data root; track hashes/counts only. Development may be inspected. Confirmation scoring is accessible only through the final evaluation stage after a frozen selection manifest; do not print its candidate memberships, example structures, or partial scores during implementation.

## 7. R1/R2 feature construction without spectral leakage

| Feature set | Reference-spectrum exclusion |
| --- | --- |
| R2 training | All EXP002 dev/confirmation identities; all training identities in the query's one of five identity folds; query-source rows and exact query-content copies |
| R1 training | All EXP002 dev/confirmation identities; query-source rows and exact query-content copies; independent other-source spectra of the training identity may remain |
| R2 development/confirmation | Every EXP002 development and confirmation identity across all sources; query-source rows/content copies |
| R1 development/confirmation | Query-source rows and exact query-content copies; independent other-source exact-identity references intentionally allowed |

Apply exclusions before selecting the richest representative spectrum per identity, analogue retrieval, direct retrieval, score normalization, or any derived cache. Every cache key includes release hash, scored-identity mapping, source mask, regime, fold/exclusion hash, preprocessing hash and code version. Spectral structures in a candidate catalog are permitted; prohibited held-out spectra and fitted targets are not. Do not hide the intentional R1 reference availability under a claim of R2 exclusion.

The frozen encoder is identical in every arm. Report its historical exposure as unknown. The author-trained reference is also exposure-uncertain and is a deployment anchor, not the clean control for a never-seen-identity claim. No need to reconstruct all checkpoint pretraining before starting our own auditable ranker fit; preserve the limitation.

## 8. One candidate path for all models

P1 is the pinned deployed COCONUT structure set plus the eligible source-excluded reference snapshot. Build membership before R2 spectral exclusions. Normalize scorer identities with RDKit TautomerEnumerator.Canonicalize → InChIKey14, without extra salt stripping or neutralization. Reuse exact-input-SMILES normalization cache hits; normalize residuals once in workers. A process timeout is 10 seconds per structure with one 60-second retry. Quarantine unresolved records and report them; never guess their key or drop entire query denominators. A widespread normalization defect invalidates the cache and must be repaired before scored runs.

Choose one eligible representative per scored identity, preferring the pinned deployed COCONUT representative, then eligible reference representations with deterministic lexicographic ties. Cache fingerprint/mass for that exact representative. Verify raw packed fingerprints against recomputation on a deterministic 64-structure sample spanning sources, overlaps, and normalization changes. Any selected representation differing from the raw asset must get a recomputed fingerprint; do not pair keys/SMILES with stale fingerprint rows. Audit the emitted SMILES-to-scored-identity mapping. This identity bookkeeping may change the unmodified v2 pool: record it as a shared adapter correction, applied to all local arms, not an improvement caused by learning.

Infer neutral mass from permitted precursor/adduct fields, using the vetted v2 adduct table with explicit tuple semantics `(molecule multiplicity, absolute charge, signed mass delta)`. Audit suspicious entries before use: for example its `[M-2H]-` string is assigned charge magnitude 2, so do not silently copy this into an authoritative parser. Prefer existing tested arithmetic for supported forms, verify added v2 forms with round trips, and quarantine unresolved adducts consistently across arms. Preserve the ten competition ions. Never use label neutral mass or `precursor_error_ppm` as inference inputs.

Use the v2 median of finite view-derived neutral masses, ±10 ppm, then ±30 ppm only if the tight window is empty. The query-view/fusion policy is fixed before fitting; retain v2 aggregation behavior unless a concrete correctness defect requires a documented shared repair. Do not add a learned view model. An unsupported query gets empty predictions and zero score locally. For Kaggle, if nonempty strings are required, reproduce a declared fixed fallback such as `CCO`, count it, and score the same fallback in the deployment-equivalence report.

Score the complete mass-compatible candidate list; no 200-candidate cap in the primary run. If runtime demands a cap, stop before scored comparisons and preregister that change for every model. No answer injection, true-formula filtering, candidate-origin flag, NP-likeness flag, query-source identity prior, or answer-membership feature. Reference fingerprints used for analogue propagation are cached independently of the output pool.

## 9. Feature adapter and exact model inputs

Extract/attribute the v2 pure functions into a small shared module consumed by both local runner and notebook. Do not execute the notebook's top-level fitting/output cells on import. Reuse `casmi_exp001` normalization, adduct, scoring, and audited metadata helpers where their contracts match; existing `analogue.py` is only a four-feature P0 bridge evaluator and is not an EXP002 trainer.

The encoder has 6,930 output logits. Preserve its native v2 peak preparation (distinct from library-spectrum cleaning), checkpoint architecture and selected fingerprint bits. Encoder evaluation mode, no gradient, float32, batch size 32 (reduce to 16/8 after GPU OOM), deterministic row-to-metadata alignment. The old notebook's `_logits_from` can filter empty peak arrays without filtering the matching metadata rows; test and repair this shared alignment defect before fitting. Mixed-ion/view pseudogroups remain a limitation unless the fixed shared adapter applies a documented compatible-view policy; do not silently merge this intervention with a learned-model claim.

Enable all 25 feature channels for final models: direct-library evidence, mass-shifted analogue propagation, fingerprint logits, and the pinned lightweight fragmentation code. Library cleaning uses floor 0.002, max 256 peaks, 0.01 Da tolerance, intensity power 1 and entropy weighting; analogue window ±200 Da, 80 neighbors, similarity power 3. Pin fragment behavior and RDKit; missing the fragment dependency must not silently replace its features with zeros in only one environment.

Feature order (zero-based):

| Columns | Meaning |
| --- | --- |
| 0–4 | direct similarity, its within-list rank, list maximum, difference from maximum, nonzero flag |
| 5–8 | maximum Tanimoto × spectral-similarity³ analogue score, its rank, list maximum, difference from maximum |
| 9–13 | maximum Tanimoto × similarity, maximum candidate–analogue Tanimoto, top-analogue Tanimoto, similarity³-weighted mean Tanimoto, top analogue spectral similarity |
| 14 | log candidate count |
| 15–20 | raw fingerprint-dot z-score, rank, difference from maximum; bit-count-corrected dot z-score and rank; raw maximum flag |
| 21–24 | fragment score, rank, difference from maximum, z-score |

**Compute these features over the complete admitted candidate list before sampling training negatives.** Computing relative ranks/maxima/z-scores on a sampled 33-candidate training list would create a different feature distribution from inference. Keep identity-ascending tie order fixed, including all-zero channels. Pin helper implementations and schema hash; require dimension exactly 25. The previous 31-column live archive mismatch must fail closed, never be padded/truncated into compatibility.

Store features plus query ID/regime/candidate ID and a separate training target/evaluation answer table. Inference accepts only spectra, allowed metadata, candidates and frozen assets; tests must show that changing evaluation answers cannot change prediction features/lists.

## 10. Fit our models and the two references

Four outputs share the same candidate lists and query features:

| ID | Role |
| --- | --- |
| F | Raw frozen-encoder fingerprint-dot rank, no project fitting |
| A | Author 25-feature ranker fitted once from the pinned archive, saved/frozen before new outcomes |
| U | Our 25-feature ranker with uniform negatives |
| H | Our 25-feature ranker with hard negatives |

A uses the v2 fitting recipe, M-based weight 0.5/0.5, with an explicitly pinned seed `20260918`; keep all other author settings. The original notebook did not pin every random choice, so this is a reproducible author-derived local reference, not a promise of byte-identical 0.296 output. Its archive exposure is unknown; record this on every comparison. Save A once and reuse its weights.

U and H use HistGradientBoostingClassifier: log-loss; max depth 6; max leaf nodes 31; max iterations 500; learning rate 0.03; min samples per leaf 80; L2 1.0; random state 20260918; `early_stopping=False`; no automatic class weights. HGB training is CPU work; GPU use is for encoder inference. This is our own trained ranker with public-derived features, not a newly trained fingerprint encoder or a novel architecture.

Train both from exactly the same feature corpus and identities with R1 and R2 examples. If the true candidate is naturally present and a wrong candidate exists, include one positive plus up to 32 unique negatives. U samples uniformly without replacement. H takes the 16 highest raw fingerprint-dot wrong candidates, then 16 random remaining negatives; backfill remaining slots uniformly when needed. If fewer than 32 wrong candidates exist, both use all. Break ties by scored identity. Seed random draws by identity/regime/arm, not iteration order. Do not drop a training identity merely because H's negatives are inconvenient.

Per trainable query/regime, positive weight totals 0.5 and negatives total 0.5. Give each identity total weight 1 across its trainable regimes, split 0.5/0.5 when both R1/R2 are trainable, otherwise assign its one trainable regime total weight 1. Identity weight is independent of candidate density and view count. Skip positive-absent or no-negative pairs in the loss, count them, and retain every query in evaluation. Do not manufacture positive candidates. The 0.5 regime weight is a training convention, not a hidden-class-mix estimate.

First fit a real pilot U/H on the 128 training-identity subset after features/exclusions pass; this should produce a saved model early. Then fit the fixed full 2,048-identity U/H models (or the preregistered 1,024 resource fallback). Do not require a separate P0/P1/P2 study or a proof of ranker headroom before training. Record fit counts, loss/staged-loss diagnostics on training, runtime, serialized model hash, and per-identity negative-sampling manifest. No architecture sweep, second mining round, encoder fine-tuning, or training-set expansion in this protocol. A severe implementation bug warrants repair and rerun with provenance, not pretending the first result never happened.

## 11. Development, selection, and confirmation

Evaluate F/A/U/H on all 256 development identities in R2 and R1. Main metrics: molecule-level MRR@25 and Hit@1/5/10/25. Record full membership, post-mass-filter membership, scorer-input survival, answer rank, top-25 survival, candidate density, unsupported/failure reasons, and timings from the same run. No additional coverage project is needed. Compare U−F, H−F, U−A, H−A and H−U. Paired bootstrap: 2,000 resamples by identity, 95%, seed 20260918; no repeated-view pseudo-replication.

Verify `overall MRR = input-survival fraction × conditional MRR`, where conditional MRR includes zero for surviving answers ranked below 25. Top-25 survival is Hit@25. All arms must have identical candidate membership and survival flags. If any differs, invalidate the controlled comparison. Describe source/mass/ion/candidate-count and R1-reference-present subsets, without choosing deployment source weights from labels.

Select at most one of U/H using development R2 MRR. Eligibility: at least +0.010 MRR versus F and +0.010 versus A, R1 point-estimate loss versus A no worse than 0.010, and median per-query full-system runtime ≤1.5× A on identical hardware. If both qualify within 0.002 MRR, choose U; otherwise choose the higher R2 MRR. These are practical predefined screens, not evidence that 512 queries guarantees adequate power. If neither qualifies, leave confirmation sealed, save both trained models, and report a completed negative learning experiment.

Freeze selected model bytes, input assets, feature schema, inference code, config, candidate construction, deployment fallback, and all thresholds in `manifests/exp002/selection.json` before opening confirmation. Do not refit on development or confirmation after this lock. The confirmation run evaluates the selected T, F, and A on all 512 identities in R2/R1; if T=H, evaluate the already-frozen U as a prespecified diagnostic for H−U, with no further selection.

Scientific clean-fit comparison: T−F (the encoder still has unknown pretraining exposure). Deployment comparison: T−A (A also has unknown training-group exposure). Mining comparison: H−U; only call hard mining beneficial if its own paired evidence supports that statement. Do not call all three comparisons independent discoveries.

The single-submission gate requires all of:

1. R2 T−F and T−A each at least +0.010 MRR and each paired 95% lower bound >0.
2. R1 T−A paired 95% lower bound >−0.010, using the full selected cohort; also report the actual-reference-present subset.
3. Full-system median runtime ratio ≤1.5, integrity checks pass, and deployment parity checks pass.

These conjunctive conservative gates may produce insufficient evidence even for a useful model. An inconclusive result triggers no submission, no threshold relaxation, no cherry-picked source subset, no optional sample extension, and no retuning on this confirmation cohort. Report the uncertainty and retain artifacts. Passing does not establish private generalization or compensate for unknown public-model exposure.

## 12. Implementation milestones and proposed CLI

Implement `casmi_exp002.run` with an EXP002-specific config validator and artifact namespace. Reuse simple existing utilities where safe; avoid duplicating the entire EXP001 framework. The following are **required new interfaces, not existing commands**:

```bash
.uv-analogue/bin/python -m casmi_exp002.run --stage preflight --config configs/exp002.yaml
.uv-analogue/bin/python -m casmi_exp002.run --stage split --config configs/exp002.yaml
.uv-analogue/bin/python -m casmi_exp002.run --stage assets --config configs/exp002.yaml
.uv-analogue/bin/python -m casmi_exp002.run --stage features_pilot --config configs/exp002.yaml
.uv-analogue/bin/python -m casmi_exp002.run --stage train_pilot --config configs/exp002.yaml
.uv-analogue/bin/python -m casmi_exp002.run --stage features_train --config configs/exp002.yaml --resume
.uv-analogue/bin/python -m casmi_exp002.run --stage train --config configs/exp002.yaml
.uv-analogue/bin/python -m casmi_exp002.run --stage evaluate_development --config configs/exp002.yaml
.uv-analogue/bin/python -m casmi_exp002.run --stage freeze --config configs/exp002.yaml
.uv-analogue/bin/python -m casmi_exp002.run --stage evaluate_confirmation --config configs/exp002.yaml
.uv-analogue/bin/python -m casmi_exp002.run --stage package --config configs/exp002.yaml
.uv-analogue/bin/python -m casmi_exp002.run --stage submit --config configs/exp002.yaml
.uv-analogue/bin/python -m casmi_exp002.run --stage report --config configs/exp002.yaml
```

Launch compute stages inside Slurm allocations via thin new scripts; keep data/model logic in Python. Distinguish GPU logits subjobs and CPU evidence subjobs in `features_*`; track both job IDs. Existing runnable read-only/bootstrap commands are in the short handoff. `freeze`, confirmation, package and submit must enforce prerequisite manifests rather than relying on an agent remembering the sequence.

Checkpoints are indexed by experiment/stage/cohort/regime/fold/model as applicable, not one mutable file per generic stage. Preserve exact code commit, config and input hashes, seed, environment, exclusion hash, feature schema, start/end times, attempt/failure counts, peak RAM, allocation time and output hashes. Feature work checkpoints by query shard; resume only compatible complete shards and preserve partial attempts. Retry transient failures at most three times. Save HGB weights atomically after fitting; a failed short CPU fit can restart deterministically, while costly features must not be recomputed unnecessarily.

## 13. Required tests and cross-checks

Run repository-owned tests with `.venv/bin/python -m pytest -q tests`; the prior result was 88 tests plus 10 subtests. Bare pytest also collected third-party `external/FRIGID/.../test_inten.py` and failed because the audit environment lacks torch. Do not interpret that as a ranker regression; run new EXP002 model tests in the model environment with pytest installed and report both scopes explicitly. Do not broaden optional generator dependencies just to collect their tests.

Before scored claims, test:

- All train/dev/confirmation identities and spectral exclusion manifests; a deliberate cross-source overlap must fail.
- Training fold exclusions before representative selection, source-excluded structural membership before R2 removals, and R1 reference allowance exactly where declared.
- Normalized candidate deduplication, selected SMILES/fingerprint/key alignment, nonfinite masses/features, normalization quarantine and cache invalidation.
- Adduct round trips, water losses, charge/multimer handling, and unsupported-query accounting.
- Metadata alignment after empty-peak removal, shared view selection and missing-channel consistency.
- Full-list feature construction before negative sampling; exact 25-column feature parity between local and notebook; answer/source-origin columns absent from features.
- Correct positive/negative targets and per-identity weights; hard negatives are wrong admitted candidates, no duplicates or injected answers.
- Same candidate lists across all rankers; zero-credit missing predictions; scoring retains invalid/duplicate submitted rank positions rather than post-hoc compacting them.
- Deterministic model serialization/reload and smoke ranks; paired cohort equality and the survival/MRR identity.
- A frozen selection is required for confirmation, it cannot be overwritten after outcomes, and the submission gate fails closed on missing evidence.

Use a fixed old-development fixture for engineering parity. Accelerations must preserve candidate lists and ranks on that fixture; float32 feature differences require explicit tolerances and investigation of changed ranks. No claim of equivalence from runtime alone.

## 14. Kaggle packaging and one authorized submission

The user's direct-submission permission is already granted. Proceed without another permission request if gates pass. Refresh current competition rules, deadline, external-data conditions and submission limits through the existing authenticated account before packaging. Public web access to the evaluation page failed during handoff preparation; this is not evidence of changed rules. The locally recorded score contract remains the implementation starting point, and no missing downloadable scorer is a blocker by itself.

Use private notebook `menoobedrosian/exp002-p1-trained-ranker` and a private project model/dependency dataset, proposed slug `menoobedrosian/casmi-exp002-ranker-v1`. If a slug already exists, inspect ownership/version and create a unique suffix rather than overwriting unrelated work. No public dataset/notebook publication is required. Dataset creation defaults to private in the installed CLI; never add `--public`. Upload only required derived model/mapping/code/dependency artifacts permitted by the competition; use competition attachments for original competition data.

Ship the **exact confirmed fitted model**, feature implementation/schema, frozen encoder/bit-index hashes, catalog mapping, runtime config and model environment metadata. Do not rerun fit on development/confirmation inside the notebook. The inference runtime must match serialization requirements: validate Python/scikit-learn/NumPy/SciPy versions in the target image, bundle compatible offline wheels where needed, and fail on mismatch. The existing notebook's offline RDKit wheel dependency is not sufficient to guarantee HGB pickle compatibility. Use a local matching container or a non-submitting private notebook compatibility run when needed; no competition submission for infrastructure tests.

Kaggle inference uses the attached official training reference corpus and hidden input spectra. It does not know local query sources; source exclusion is a local-validation construction. Build the legitimate complete training+COCONUT catalog for deployment using the same normalized representation rules and scoring code. Use all permitted reference spectra, not a hidden-answer-based R1/R2 router. Record this expected local/deployment difference. Keep analogue enabled. `USE_COCONUT=True`, `USE_ANALOG=True`, `USE_BIO_DB=False`. Preserve provenance of public-author code and distinguish our fitted model from the frozen public encoder.

Build metadata from a reviewed copy of the full v2 snapshot, not by assuming current v5 is the full system. Remove foreign `id_no`; keep `is_private:true`, `enable_internet:false`, correct competition attachment, exact model dataset version/hash, and required fingerprint/bit assets. Prefer explicit file paths/hash verification over a glob that silently loads every attached checkpoint or ranker file. The old 31/25 feature mismatch and accidentally removed `fp_bits.npy` are known failure modes.

Before competition submit, validate the notebook output against the sample schema: one row for each expected molecule ID, exact ID set/order, no missing output, at most 25 parseable SMILES, no duplicate scored identities, and logged fallback count. Do not hard-code 400 IDs or a dummy-test row count. Check rank-for-rank equality between local packaged inference and notebook inference on a fixed fixture.

Installed CLI syntax was checked during preparation:

```bash
# Once private dataset metadata and contents are ready; no --public flag.
.venv/bin/kaggle datasets create -p /ABS/PATH/TO/EXP002_PRIVATE_MODEL_PACKAGE

# After committing the exact EXP002 notebook and metadata.
.venv/bin/kaggle kernels push -p kaggle_submission_exp002 --accelerator GPU -t 32400
.venv/bin/kaggle kernels status menoobedrosian/exp002-p1-trained-ranker
.venv/bin/kaggle kernels output menoobedrosian/exp002-p1-trained-ranker -p runs/exp002/kaggle-output-EXACT_VERSION

# Substitute the verified completed integer version, not a guessed latest version.
.venv/bin/kaggle competitions submit enveda-CASMI26-molecule-id-mass-spectra -f submission.csv -k menoobedrosian/exp002-p1-trained-ranker -v EXACT_VERSION -m 'EXP002 frozen P1 trained ranker; local confirmation gate passed'
.venv/bin/kaggle competitions submissions enveda-CASMI26-molecule-id-mass-spectra
```

These packaging commands are conditional on assets/gates, not instructions to submit this planning document. Record push response, exact notebook version, COMPLETE status, output CSV hash, competition submission ID, final status, public score and any failure. Notebook completion is not submission. Direct CSV-only submission is invalid for this Code Competition. Do not issue another submission while the first is pending; check the submissions list before retrying an ambiguous response. One scored scientific submission maximum; repair a failed notebook locally and retain its failure history. Do not submit a second model because the public score disappoints.

## 15. Deliverables, stop conditions, and completion

First useful deliverable: saved real pilot/full U/H models with their training counts and feature/exclusion manifests. Main deliverable: F/A/U/H development table and a decision about one frozen candidate. Conditional deliverables: one untouched confirmation comparison, an exact deployment package, and at most one verified Kaggle score.

Required records: `manifests/exp002/{inputs_verified,splits,assets,feature_schema,training,selection,confirmation,submission}.json` as applicable; model hashes/paths; per-query predictions/features under Weka; aggregate tables; environment freeze; `docs/EXP002_STATUS.md`; append-only run ledger; final report with separate clean-fit, exposure-uncertain author-reference, and public-score evidence. An absent stage is 'not run', never zero or implicitly successful.

If training completes and neither model beats the references, the experiment is a valid negative result. If confirmation is inconclusive, report no submission. If P1 coverage limits performance, save that diagnosis as motivation for a later catalog study; do not turn EXP002 back into a P2 acquisition project. If required code/data integrity is unresolved, label the result partial/blocked and give the exact next command. Unknown public pretraining exposure is a stated limitation, not a reason to avoid fitting our own clean ranker.

Before handing back: stop/finish own jobs or document live job IDs and monitoring commands; update status/budgets; rerun relevant tests; verify report numbers against saved tables; check for credentials/large raw artifacts; commit explicit files. Record the execution commit separately from the report commit. Final response must state what actually trained, candidate survival and MRR, uncertainty, GPU/CPU costs, submission ID/score if any, limitations, artifact paths and resume commands. Never claim private-leaderboard generalization.

## Sources used for operational design

- Existing repository evidence and pinned public notebook are the primary basis; this protocol does not claim a literature-derived expected gain.
- [Kaggle CLI competition documentation](https://github.com/Kaggle/kaggle-cli/blob/main/docs/competitions.md), checked 2026-09-17: code submissions specify kernel and version. Installed CLI help was checked; newer documented flags may not exist locally.
- [scikit-learn HGB API](https://scikit-learn.org/stable/modules/generated/sklearn.ensemble.HistGradientBoostingClassifier.html), checked 2026-09-17: model configuration and explicit early-stopping behavior. Our settings and weighting are experiment choices.
