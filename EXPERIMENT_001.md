# Experiment 001: where does molecular identification fail?

Protocol version 1.0 • 16 September 2026 • Proposed experiment, no results yet

## 1. Objective and exit decision

Build the smallest credible empirical basis for choosing the next research project. The input is one or more MS/MS spectra plus permitted acquisition metadata for an unknown molecule. The output is a ranked list of up to 25 molecular structures. A spectrum is not a molecule-level example: several rows can describe the same unknown.

The primary question is: **when our baseline fails, is the correct structure absent from the available candidate pool, removed by preprocessing/pruning, or present but ranked badly?** The secondary question is whether additional spectra supply useful information beyond a strong single-view baseline and simple score fusion.

Pre-register four competing explanations, with no preferred winner:

| Hypothesis | Observation that supports it | Observation that weakens it |
| --- | --- | --- |
| H1: ranking is the tractable bottleneck | High candidate coverage; poor conditional ranking; harder isomers reduce accuracy on a fixed query cohort | The true structure is usually absent before ranking |
| H2: additional views contain useful information | Paired gains from simple fusion or clear oracle headroom on eligible groups | Additional views produce no gain, and oracle headroom is small |
| H3: coverage is the bottleneck | Legitimate pool expansion adds answers; deployable generation contributes novel correct candidates | Candidate coverage is already high and generation adds no measured exact hits |
| H4: current evaluation/inputs are the bottleneck | Results change materially after correct exclusion, identity, adduct or release handling | Integrity checks pass and results are stable under sensible preprocessing |

Return one evidence-backed initial premise, its limitations, and one next experiment. “The data do not yet distinguish H1 from H3” is an acceptable finding. A broad literature survey, a leaderboard submission, a new trained generator, and full reproduction of every cited model are outside this first experiment.

## 2. Scope, schedule, and budgets

Target 3–5 working days, plus download/queue delays. Checkpoints are approximately: session 1 acquisition and schema; session 2 identity, data audit and splits; session 3 baselines and coverage; session 4 view ablations; session 5 optional generation and final synthesis. Do not spend the entire period installing models.

Default limits: one allocated GPU, 12 aggregate GPU-hours, 8 CPU workers, 48 GiB resident memory, 100 GiB additional disk, 20 GiB competition-data transfer and a further 20 GiB for optional external assets. Keep at least 15 GiB disk headroom. These caps are project choices, not measured requirements. Use smaller allocations if imposed by the server. Charge failed GPU attempts against the budget. Report elapsed allocation time and compute-active time separately when possible.

Core acquisition/audit/baselines take priority over model assets. Use at most 4 GPU-hours per generation family and retain the remainder for smoke tests/retries; do not train a large model. Timebox each model's dependency work to 2 hours and public analogue-baseline integration to 4 hours. If a baseline cannot run, implement a clearly named simpler fallback and mark the stronger reproduction incomplete.

The published data appeared to be only a few GB in the preceding review; that is a prior observation, not a current size guarantee. Full download is the default if the actual file listing and disk headroom allow it.

## 3. Acquire and pin the evidence

### 3.1 Preflight and source authority

Run the supplied `scripts/preflight.py`. Inspect existing project files and datasets before downloading replacements. Inventory resource allocation, free storage, Python, GPU, credential presence, and existing Git state. Record only credential presence, never values. Use a private environment and inspect the current Kaggle CLI help.

Read the current [competition data page](https://www.kaggle.com/competitions/enveda-CASMI26-molecule-id-mass-spectra/data), [evaluation page](https://www.kaggle.com/competitions/enveda-CASMI26-molecule-id-mass-spectra/overview/evaluation), and [rules](https://www.kaggle.com/competitions/enveda-CASMI26-molecule-id-mass-spectra/rules). Record date, URL, and concise relevant facts in `docs/SOURCE_LOG.md`. Rules acceptance is a user account prerequisite, not something to bypass programmatically. Inspect current host clarifications before trusting notebook commentary.

The [staff training-data correction](https://www.kaggle.com/competitions/enveda-CASMI26-molecule-id-mass-spectra/discussion/741471) concerns water-loss adducts. Verify the current release; do not assume that a file named `train.parquet` is the corrected one. Kaggle may not expose a convenient semantic version. Record whatever release timestamps/checksums are actually available and state when correction status cannot be proven from upstream metadata.

### 3.2 Download commands

Current commands are based on [official Kaggle competition CLI documentation](https://github.com/Kaggle/kaggle-cli/blob/main/docs/competitions.md); confirm installed help before execution. Authenticate using the server's existing supported method described in the [official authentication instructions](https://github.com/Kaggle/kaggle-cli/blob/main/docs/README.md). A token file or preconfigured environment is appropriate; never insert a real token into a tracked command.

```bash
python3 -m venv .venv
. .venv/bin/activate
python -m pip install -r requirements-bootstrap.txt
python -m pip freeze > manifests/bootstrap_environment.txt
mkdir -p data/downloads data/raw manifests private
kaggle --version
kaggle competitions files enveda-CASMI26-molecule-id-mass-spectra --page-size 200 -v > manifests/kaggle_files.csv
```

Follow pagination if necessary. Store a sanitized listing and metadata. From that listing, identify the actual labeled training file, dummy test, sample submission, and any scorer/evaluation assets. Download the small interface/scoring assets first, then the labeled data. Use `-f` with each actual listed filename, for example **only if the listing confirms that name**:

```bash
kaggle competitions download enveda-CASMI26-molecule-id-mass-spectra -f train.parquet -p data/downloads
```

Alternatively download all competition files only after the total fits the caps. Do not use force-overwrite casually. Download into a new staging directory, validate, and promote to an immutable release directory. Detect whether the result is an archive or a Parquet file rather than assuming either. Before extraction, check expanded size, available storage and safe member paths; reject path traversal. Hash both downloaded and extracted artifacts and validate Parquet footers. Reuse verified files instead of downloading repeatedly.

For every input record: source URL or competition/file reference; download UTC; upstream version if available; size; SHA-256; local relative path; role; schema fingerprint; rows; licenses/access restrictions; and whether it is full, sampled, corrected-status-unconfirmed, or a fallback. A changed training hash invalidates identity indexes, splits tied to row keys, and derived mass caches.

### 3.3 Public discussion and baseline refresh

Review the correction, [host leaderboard clarification](https://www.kaggle.com/competitions/enveda-CASMI26-molecule-id-mass-spectra/discussion/741404), [NP validation discussion](https://www.kaggle.com/competitions/enveda-CASMI26-molecule-id-mass-spectra/discussion/741597), and [analogue baseline](https://www.kaggle.com/code/prvsiyan/analog-propagation-casmi-2026-baseline). The [CLI](https://github.com/Kaggle/kaggle-cli/blob/main/docs/competitions.md) currently exposes read-only topic commands:

```bash
kaggle competitions topics list enveda-CASMI26-molecule-id-mass-spectra -s recent
kaggle competitions topics show enveda-CASMI26-molecule-id-mass-spectra/741471
```

Inspect help if installed syntax differs. The [kernel CLI](https://github.com/Kaggle/kaggle-cli/blob/main/docs/kernels.md) can fetch public notebook source:

```bash
kaggle kernels pull prvsiyan/analog-propagation-casmi-2026-baseline -p external/analog-propagation -m
```

Record fetched notebook version, code hash, datasets, model assets and licenses. A current download may differ from the previously reviewed version 6. Read before executing; remove or adapt hardcoded paths and output/publication actions deliberately. Do not assume a displayed leaderboard score can be reproduced on local data. No Discord membership or messages are required for this run.

### 3.4 If the full data are too large or unavailable

Use this fallback order and document the scope lost:

1. Reuse a verified current local copy or fetch only needed official files.
2. Download the full compressed training artifact if network/disk permit, then scan selected columns and materialize a molecule-group sample. This saves processing and RAM, **not initial transfer**.
3. If the release has independently downloadable shards, fetch a deterministic stratified shard subset. Record missing sources and chemistry; it is not a full-corpus leakage audit.
4. Use an official labeled sample if provided, or an explicitly licensed public spectral dataset such as [MassSpecGym](https://huggingface.co/datasets/roman-bushuiev/MassSpecGym) solely to validate the pipeline. Mark results as proxy-domain and prohibit competition-specific conclusions.
5. With no authorized labeled data, complete environment, acquisition code, synthetic integrity tests, and source review. Record the blocked steps and exact resume instructions.

Do not claim `head()`, Parquet column projection, or row-group selection avoids downloading a monolithic ZIP. Remote Parquet range reads are optional only if the authorized endpoint demonstrably supports them; measure bytes transferred and never retain signed credentials in manifests. A file containing the first N rows is a debugging fixture, not a representative research sample.

## 4. Build the trustworthy data layer

### 4.1 Schema and identity

Run `scripts/inspect_parquet.py FILE --output manifests/schema_train.json` for each file. Inspect list nesting and actual column names. The prior public schema showed train and test identifiers differ; train may lack `molecule_id` and `spectrum_id`. Build stable local row keys from file SHA-256 and absolute row index. Record row offsets across batches.

Implement the current official normalization and scoring convention. Prior documentation describes tautomer standardization and connectivity InChIKey matching. Do not invent a salt-stripping, charge-neutralization, or tautomer pipeline and call it official. Locate the scorer and pin its version, or implement the documented behavior with fixtures and clearly label any unresolved mismatch. Preserve original structures plus normalized scoring identities. Quarantine unparsable labels and report their count; do not silently drop them.

Maintain three distinct concepts: scored molecule identity; acquisition/source group; individual spectrum. Use scored identity for split exclusion across libraries. Use within-source acquisition information, where available, to assemble plausible multiview queries. Never merge all laboratories for a molecule and present the result as a single experimental acquisition. When acquisition IDs are absent, label source-level pseudo-groups as approximations.

Create a complete metadata identity index before choosing labeled cohorts whenever feasible. Process Arrow batches (initially 8,192 rows); normalize each distinct structure once and cache. Avoid converting 2.5 million nested arrays into pandas/Python objects at once. Store heavy outputs under ignored `data/processed/` with hashes in tracked manifests.

### 4.2 Required audit tables and plots

Produce aggregate tables for:

- Rows, valid labeled rows, unique scored identities, formulas, sources and instrument families. Distinguish counts before/after normalization.
- Per-source molecules, spectra per molecule, mass ranges, polarity/adduct counts, missingness and collision-energy patterns. Present molecule-weighted and row-weighted distributions separately.
- A source-by-source identity-overlap matrix; especially NP examples versus every spectral source. Report how many query identities have references elsewhere.
- Peak validity: length mismatches, NaN/Inf, nonpositive m/z, negative intensities, empty/all-zero spectra, duplicate m/z positions, unsorted peaks, peak counts, intensity scale and maximum fragment m/z relative to precursor.
- Exact spectrum-content duplicate hashes separately from repeated metadata tuples. Include precursor/adduct/polarity and canonicalized peak pairs in the content definition. Rounding-based near matches are a separate diagnostic, not proof of copied scans.
- Collision energy as a list/set, missingness, units/conversions, individual versus merged rows, and overlap between energy sets. Set overlap does not establish shared scans.
- Supported elements, atom/bond counts, SMILES/SAFE token lengths when relevant, and broad mass bins. These inform future model compatibility, not hidden-test frequency estimates.

Save 6–8 useful plots, not dozens of redundant charts: source overlap; spectra/group; mass by source; adduct coverage; source/adduct mass residuals; merged-energy prevalence; candidate coverage versus MRR; paired multiview gains. Save the underlying numeric table for each figure.

### 4.3 Ion arithmetic and preprocessing

Explicitly audit the ten ion forms listed in the prior official description: `[M+H]+`, `[M+NH4]+`, `[M-H2O+H]+`, `[M-2H2O+H]+`, `[M+Na]+`, `[M+K]+`, `[M-H]-`, `[M-H2O-H]-`, `[M+CH2O2-H]-`, `[M+Cl]-`. Discover and separately account for additional training adducts.

Use a chemically validated adduct mass/charge table with provenance and round-trip tests. General relation: ion m/z = (neutral mass + signed adduct mass change)/absolute charge. Treat proton, electron and neutral atomic masses consistently. Water-loss ions require adding the lost neutral mass back when recovering M. Never parse every plus/minus symbol as a charge count. Compare inferred neutral mass with label-derived exact mass for **audit only**; derive no held-out inference feature from the answer.

Report signed/absolute ppm and Da residuals by source and ion, with median, 95th/99th percentiles and rejection fractions under proposed tolerances. Inspect m/z precision: two-decimal rounding may explain apparently large ppm errors. Do not globally discard all rows outside 10 ppm. Fit any tolerances on training/development observations and freeze them before confirmation.

Preserve raw peaks. Default retrieval preprocessing should follow the chosen implementation; explicitly record normalization, precursor removal, peak merging and tolerance units. Screen intensity floors 0 and 0.1% of each spectrum's maximum and peak caps 128/256 on development only. Add 1% as an optional third setting if low-intensity noise is a measured issue. Avoid a large grid. Formula labels, precursor residuals computed from labels, and source-specific answer flags are audit/training fields, never deployment inputs. Missing base-peak intensity is a mask, not automatically zero physical signal.

## 5. Cohorts and evaluation regimes

### 5.1 Cohort selection

After constructing the identity index, make deterministic identity-level selections using a fixed seed and stable cryptographic hashing (not Python's randomized `hash()`). Record selections before running prediction comparisons. Use approximately 256 development and 512 confirmation identities from a broad cross-library pool, stratified by available source, neutral-mass bin, polarity and view count. Reserve a separate 64-identity smoke subset drawn from development. Target at least 100 multiview identities in each broad cohort when feasible; report actual counts and any oversampling. Show representative-distribution results separately from an enriched diagnostic cohort.

Use the approximately 250 platform/chemistry-matched NP identities as a **separately reported bridge cohort**, with an approximately half development/half confirmation split if available. Remove these identities from the broad cohorts to avoid pseudo-replication. Do not promise 250 valid or disjoint identities before checking. Sample size is a cap/target, not a reason to substitute additional sources silently.

If fitting a small public calibrator is necessary, select up to 20,000 separate training identities. No new neural model training is required. Reduce the fitting cohort to fit time; disclose it as a deviation from the published baseline. Keep all labeled confirmation identities out of spectral model/calibrator fitting. All development screening and manual cases must finish before finalizing comparison settings and opening confirmation prediction results; if confirmation is reused, mark subsequent work exploratory and reserve a new future cohort. Labels remain accessible to an evaluation module for scoring and diagnostic accounting only.

Select query source deterministically without considering baseline performance. Organize comparisons into query-source folds so the structural candidate pool can exclude contributions from the held-out query source. If multiple sources are queried, build the corresponding per-source pool masks rather than silently using all query labels as database entries. Use within-source groups, maximum 16 retained query spectra, with documented label-free quality and diversity rules. Keep counts before the cap. Reference indexes should use the full eligible corpus if affordable; sample molecules in the reference index only when necessary, report its reduced coverage, and keep it fixed between methods.

### 5.2 Regime definitions

| Regime | Spectral assets | Candidate structures | What it measures |
| --- | --- | --- | --- |
| R1: reference present/allowed | Remove query source rows and exact query-content copies; independently measured other-source references may remain | Natural membership in pinned pools | Known-compound cross-source identification |
| R2: exact references excluded | Remove every development and confirmation query identity from fitting, spectral indexes, analogue sets and derived spectral caches across all libraries | Retain structures naturally present in eligible structure pools | Ranking known database structures without their labeled reference spectra |
| R3: candidate absent simulation | R2 exclusions | Additionally remove query scored identities from all retrieval pools | Whether a generator restores exact hits under deliberately missing candidates |

In R1, report separately the subset that actually has references and the full selected cohort; “allowed” is not “present for everyone.” Filter exact copies across sources as well. In R2, using an existing structure as a candidate is intentional; using its labeled spectrum is prohibited. Audit pretrained assets for historical exposure and distinguish “spectra excluded from this run” from “never seen in any pretraining.” Unknown checkpoint exposure remains unknown.

For each query-source fold, snapshot candidate structures from the eligible reference sources before R2 spectral exclusions. The held-out query source must not contribute structures to this pool. A query identity occurring independently in another eligible source may remain as a structure even though all its spectra are removed in R2. Record source membership and construction explicitly; do not inject missing answers from held-out query labels. A pool built from every training label guarantees answer inclusion for these local training queries and cannot measure realistic candidate coverage. Remove candidate provenance features that reveal query identities retained from the training pool, or supply a source-blind primary control. R3 is constructed using labels for the exclusion intervention; this does not make candidate absence prevalence representative of the hidden task.

Assert exclusions by normalized identity, including tautomer-equivalent records. Persist counts and example hashes of violations. A scaffold/similarity holdout is optional secondary stress testing; do not replace R2 with an entirely different chemical-generalization question.

## 6. Minimal runnable experiment matrix

### 6.1 Required baselines

| ID | Method | Purpose |
| --- | --- | --- |
| B0 | Neutral-mass-compatible candidate ordering with deterministic ties | Weak sanity check for ion arithmetic, candidate coverage and scorer |
| B1 | Exact-library spectral retrieval with a standard entropy implementation; modified cosine if practical | R1 reference-identification baseline and implementation cross-check |
| B2 | Public analogue-propagation baseline adapted to pinned inputs and proper exclusions | Primary practical R2 baseline |

Plain exact-library search in R2 **cannot return the correct identity after all its reference spectra are removed**. Its exact hit rate is consequently zero by construction; do not mistake this for evidence that molecular information disappeared from the spectrum. Analogue propagation must transfer evidence from neighboring reference molecules to structures in the candidate pool.

Use a library-supported, indexed search implementation or the public notebook's index rather than dense all-pairs comparisons. Record its precision/peak handling and search mode. Reproduce the public method's key stages—spectral analogue evidence, candidate molecular similarities, and calibrated aggregation—where assets allow. If you only implement a nearest-neighbor fingerprint average, name it an approximation. Do not label it a reproduced 0.266 system.

Run B0/B1/B2 on 64 development queries, verify candidate lists and timing, then expand. Use all eligible queries in aggregate metrics; unsupported or failed predictions contribute zero unless the whole run is invalid. Save failure counts separately. Calibrators/weights must be fitted using disjoint training or out-of-fold predictions. Never fit fusion weights on confirmation.

### 6.2 Candidate-pool experiment: coverage versus ranking

P0 is the pinned reference-source structure pool for the current query-source fold, built before spectral identity exclusions but excluding all structural contributions from the held-out query source. P1 is P0 plus an eligible pinned [COCONUT](https://coconut.naturalproducts.net/) snapshot. Also report COCONUT-only membership as an independent structural-resource diagnostic. This design allows missing answers and useful coverage gains without injecting them from the query labels. Apply consistent scored-identity deduplication and label-free mass filtering. Audit licenses and release size before download. If COCONUT is blocked, report P0 only and keep coverage conclusions conditional on that limited pool.

An optional P-all diagnostic may include all official training structures to isolate ranking with guaranteed answer inclusion; label it explicitly as answer-complete and never use it to support a chemical-coverage conclusion. Do not compare its coverage to deployment as though they were the same setting.

Record both full pool membership and candidate membership after each filter/cap. Start with caps of 200, and test 1,000 on the same development queries if runtime allows. A mass-compatible pool can still be too large to score exhaustively; a deterministic mass-distance shortlist is a baseline, not an oracle. Tie-breaking must be independent of query labels and candidate origin.

For each query and method, log: answer naturally in full pool; after mass filter; after shortlist; after scoring; answer rank; candidate count; number of same-formula candidates; and time. Ground-truth formula may be used **only after prediction** to characterize hard cases. Do not use it to construct deployable formula-restricted lists.

Compare P0 and P1 on the same queries, with frozen scores/weights. Also compare ranking on the intersection where the correct structure survives both pools, so gains from coverage and losses from harder distractors are separable. Rerun the same comparison after retraining a calibrator only if budget permits; label it as a separate experiment.

Optional hard-decoy stress test: enlarge candidate lists with mass-compatible structural isomers from an already available source. Oracle same-formula selection may be used to construct a clearly labelled diagnostic challenge with fixed lists; it is not an end-to-end score. Do not download all PubChem for this first experiment. Conclude “ranking degraded under this pool expansion,” not “larger chemical databases are harmful.”

### 6.3 Multiple-spectrum experiment

Use B2's fixed candidate universe and fixed spectral/scoring parameters for the primary information comparison; per-view candidate retrieval unions are a separate operational experiment. Without this control, apparent fusion gains may just reflect a larger candidate pool.

On a common eligible query cohort, compare:

- V0: one view chosen by a fixed label-free quality rule, calibrated on development only (valid informative peak count and documented tie-breaking are a starting point).
- V1: mean of calibrated per-candidate scores across views.
- V2: maximum per-view score per candidate.
- V3: singleton-energy rows only, using the selected simple fusion.
- V4: merged-energy rows only, using the same fusion.
- V5: their union, using the same fusion.
- O1, **oracle diagnostic**: choose the view yielding the highest reciprocal rank after seeing the answer; never deploy or present this as attainable performance.

Mean/max are meaningful only for comparable score scales. Fit score normalization on disjoint/development data, document how absent candidates are handled, and avoid treating missing scores as favorable. Report the overall cohort with fallbacks as well as common-subset paired comparisons. A molecule with no merged row cannot enter the V3/V4 paired comparison.

Use counts 1/2/4/all views, capped at 16, where supported. Record how views are selected; use the same budget and selection for compared methods. Distinguish individual energies, merged lists, polarities and adducts. Compare positive-only/negative-only/joint only where the baseline supports cross-ion fusion. Do not infer scan reuse solely from overlapping energy lists.

Select one fusion setting on development, then freeze it for confirmation. Optional oracle candidate union and candidate-wise best rank expose information headroom but must remain in the diagnostic section.

### 6.4 Diffusion and flow: compatibility first, small inference second

Audit [FRIGID](https://github.com/coleygroup/FRIGID) and [MSFlow](https://github.com/ghaith-mq/MSFlow), using their actual released checkpoints and interfaces. For each record: repository commit, weight hash/size, preprocessing, required formula/descriptors, ion support, energy handling, element vocabulary, atom/token/mass limits, known training exposure, license and offline dependencies. Do not assume either accepts all ten ions or arbitrary high-mass natural products.

If runnable within the caps, select 32 fixed **development** molecules across supported conditions, not handpicked post-success. Use 64 raw proposals per molecule total across views/formulas. Invalid/repeated proposals count toward the budget. If a model requires a formula, a deployable run must use predicted hypotheses from a compatible method. Correct-formula inference is allowed only as a separately labelled oracle diagnostic. If no valid predictor supports the input, record the blockage rather than passing labels secretly.

For each model report: supported/attempted/total molecules; valid fraction; unique normalized candidates; exact candidate recall at 64; incremental correct hits beyond retrieval; formula recall if applicable; inference time/memory; failure categories. Unsupported examples remain in the overall denominator, with conditional supported-subset metrics alongside. First verify at least one spectrum-conditioned runnable path before scaling to 32.

Apply R3 exclusions to retrieval pools and inspect generation recovery only if it actually runs. Unknown pretraining contamination limits any novelty claim. A zero on 32 molecules is too imprecise to reject a model family; a positive demonstrates feasibility, not a winning architecture. This is a system smoke comparison, not controlled evidence that diffusion is better than flow matching.

## 7. Metrics, uncertainty, and failure accounting

Primary metric is molecule-level MRR@25, after official-compatible normalization and duplicate handling. Verify the exact treatment of duplicate predictions with the scorer; do not silently compress ranks differently. Report Hit@1/5/10/25, full-pool coverage, post-filter coverage, shortlist recall@200/1000, and runtime per molecule. If an answer is absent or the predictor fails, its reciprocal rank is zero. Average once per query identity, never once per spectrum. Do not combine regimes using guessed hidden-class proportions.

For a fixed candidate shortlist C, let c be the fraction of molecules whose answer survives in C. Then MRR over that cohort equals c times the mean reciprocal rank conditional on survival, when missing answers score zero. Report both factors. This decomposition distinguishes candidate recall from ranking ability; it is not a causal model of the hidden leaderboard.

Bootstrap paired differences by molecule identity with 2,000 resamples and a fixed seed, using the same sampled identities for both methods. Reuse all views of an identity together. Report 95% intervals, denominators, raw corrected/incorrect pairs and absolute deltas. For source/domain comparisons report source-specific results; a narrow within-dataset interval does not cover unknown domain shift. On tiny subgroups provide counts and wide uncertainty rather than categorical claims. Avoid significance claims from many screened combinations; confirmation evaluates only the preselected comparison.

Assign each failed query a stage label using evaluation-only labels: invalid/unsupported input; missing full-pool identity; mass-filter loss; shortlist loss; formula-selection loss for generators; no exact generated candidate; answer present but ranked below 25; answer in top 25 but poorly ranked. Keep mutually exclusive end-to-end failure labels and also diagnostic flags. Ranker headroom is assessed only on candidates actually supplied to it.

Create 20 development-case cards: successes, rank failures, pool absences, water-loss/negative ions, high mass, merged-energy examples and suspicious metadata. Save peak plots, allowed metadata, predictions and post-hoc truth separately from deployment features. Cases are qualitative, not the statistical sample. Questions for the adviser should concern interpretation of fragmentation/ion forms; do not block the run waiting for advice.

## 8. Pre-registered decision gates

The numerical values below are practical screening choices, not literature-established constants or guaranteed statistical power. Log changes before confirmation and explain them.

| Outcome | Initial interpretation | Next experiment |
| --- | --- | --- |
| Identity/scoring/exclusion/adduct checks fail | Measurements are not yet reliable | Repair the failing layer and rerun a fixed cohort |
| Post-shortlist coverage ≥70%, but conditional Hit@1 <50%, plus concrete hard-candidate errors | Ranking may be a productive bottleneck | Small spectrum-conditioned ranker trained on disjoint identities, fixed pools, hard negatives |
| Pool expansion adds ≥5 percentage points of answer coverage but loses MRR on the common-answer subset | More structures are useful but the current ranker cannot discriminate them reliably | Ranker experiment under controlled candidate expansion |
| Simple fusion improves MRR by ≥0.02 on at least 100 eligible confirmation identities, with a paired interval above zero | Multiple views demonstrably help this baseline | First keep simple fusion; test learned aggregation only against it |
| Large oracle-view headroom but little simple-fusion gain | Choosing/weighting views may matter | A small quality/gating model; test whether headroom survives clean grouping |
| No simple-fusion gain and oracle headroom <0.02 | Weak immediate case for a new set model | Prioritize a different measured failure |
| Pool coverage stays low after legitimate expansion; deployable generator adds exact candidates | Generation is worth a larger controlled pilot | Compare the runnable diffusion/flow systems at equal budgets, with formula errors separated |
| Formula selection removes many attainable candidates | Generator conditioning may be bottlenecked upstream | Improve formula recall or test a compatible formula-free route |
| Intervals are wide or domains disagree | Evidence is inconclusive | Increase the relevant labeled cohort or acquire target-domain evidence |

Do not select a research claim simply because one threshold is crossed. Consider error counts, implementation integrity, target-domain support and cost. If several branches qualify, prefer the cheapest experiment that can distinguish the competing explanations. Public NP results are a small bridge, not proof of hidden-test performance. A manufactured R3 coverage gap does not establish how many hidden molecules require generation.

## 9. Required artifacts and completion criteria

Track the scripts, config/lock, `manifests/data_manifest.json`, `manifests/splits_manifest.json`, an asset/exposure inventory, `docs/STATUS.md`, `docs/DECISIONS.md`, `docs/SOURCE_LOG.md`, a run ledger, aggregate tables/figures, and the two final reports. Store row-level splits, predictions and large artifacts outside Git with hashes and regeneration commands.

The core is complete when:

1. Actual data scope is pinned and summarized, with explicit full/sample/fallback status.
2. Scoring/identity and regime exclusions pass consequential integrity tests.
3. B0 and B1 run; B2 either runs with stated fidelity or has a documented timeboxed blocker and an explicitly named fallback.
4. Coverage/filtering/ranking failures are measured, with R1 and R2 distinguished.
5. Eligible multiview comparisons run, or the actual lack of eligible groups is demonstrated.
6. FRIGID/MSFlow compatibility is documented; inference is either measured or specifically blocked/omitted under the cap.
7. The decision memo uses actual results, reports uncertainty and proposes one next experiment.
8. A fresh process can reproduce a smoke result from recorded files/config/code; the final Git status and commit are recorded.

If the core is incomplete, mark the overall status `partial` or `blocked`. Do not call a compatibility inventory a model reproduction or call a proxy-dataset experiment a CASMI validation. The final handoff must say what evidence is missing and how the next agent resumes without repeating completed work.
