# EXP004 — validation sensitivity and controlled reranking

Status: **execution authorized; implementation and execution not started**.
Prepared 2026-09-24 from repository revision
`e4ba5fa3a58397b3e1205df8b4fb554616c2c55a`.
Configuration: `experiments/exp004/configs/exp004.yaml` (runner not implemented).
Community evidence: `docs/COMMUNITY_INSIGHTS.md`.
Execution instructions: `experiments/exp004/EXECUTION_HANDOFF.md`.
All project paths in this document are relative to the Git repository root,
unless an absolute path is shown.

## 1. Questions and boundaries

EXP003 repaired shared inference, but H2's local R2 gain of +0.03309 reversed
to -0.007 publicly. Its confirmation cohort contained zero source-defined
test-like NP identities; only 231/512 answers survived candidate generation.
Those observations do not establish a cause, nor prove a general ranking ceiling.

EXP004 asks three questions in one bounded study:

1. Where do answers disappear, and how much remaining error comes from ranking?
2. Do spectrum count and source change the ordering of frozen A and H2?
3. Do same-formula negative mining and explicit channel agreement improve a
   matched shared-path ranker, separately or in combination?

Tracks D1 (failure analysis) and D2 (count sensitivity) are independent readouts
of fixed predictions. They can share inputs and compute with M (model matrix).
They are not statistically independent samples. M's two factors may interact;
the full 2x2 matrix measures that interaction instead of assuming zero correlation.
No factor is bundled with a catalog, mass-window, encoder, or preprocessing change.

The September 24 user follow-up authorizes the executing agent to implement,
run, monitor, and make the gated public submissions autonomously. The current
handoff-writing task does not itself launch experiments. Public comparison is
required when the frozen local gates pass, within the stated budgets; if they
fail, finish the diagnostics and report that no submission was warranted.
The earlier design-only restriction is superseded for execution. Scientific
factors, cohorts, thresholds and evidence limits remain unchanged.

## 2. Fixed assets and prerequisite S0

Use EXP003's exact candidate pool, encoder, shared feature provider, physical
state handling, reference index, deterministic ordering, and A/H2 model bytes.
Reference assets/config: `configs/exp003.yaml`, `manifests/exp003/`,
`casmi_exp003/{shared,provider,reference}.py`. Keep the original files and results.
Inherit 10 ppm selection with a 30 ppm fallback only when the eligible tight
list is empty, 80 analogues, similarity power three, and no candidate cap.

Before new outcomes:

- Retrieve/version/hash the official scorer linked by the host in CI-001.
  Check normalization and list semantics: tautomer/stereo equivalents, charges,
  salts, invalid SMILES, repeated identities, empty entries, trailing separators,
  25/26 entries, missing/extra/duplicate IDs, nulls, and wrong/missing predictions.
  Determine behavior from the executable scorer, not assumed conventions.
- Run parity on synthetic fixtures and a fixed 64-identity already-exposed
  development fixture. Synthetic tests establish software behavior only.
- If identity semantics differ, rebuild affected keys, exclusion sets, and
  caches before locking cohorts. Preserve old results under their original
  scorer version; publish a separate bridge comparison. Do not interpret a
  normalization repair as a model-factor benefit.
- Audit preprocessing/config correspondence. Some EXP003 provider settings are
  literal constants; record their effective values. Do not silently turn planned
  YAML values into different inference behavior.
- Reconcile every prior exposure/fit/inspection list, including all EXP003
  training/development/confirmation IDs and manually inspected examples. Record
  public encoder and author-model training exposure as unknown where unverified.

Commit the final source, resolved config, asset/scorer hashes, cohort assignments,
draw manifests, and budget after metadata-only feasibility checks, before new
predictive outcomes. This design is not yet an executable frozen run manifest.

## 3. Cohorts, identities, and evidence strength

| Cohort | Target | Role |
| --- | ---: | --- |
| Existing EXP003 development + confirmation | 768 before deduplication | Retrospective D1; now exposed, never fresh confirmation |
| enveda-np-examples | Up to 250 canonical identities | Exposed target-domain diagnostic only |
| Reused EXP002 training identities | 2,048 | Fit all four new rankers under identical exclusions |
| Fresh development | 256 | Select one fixed challenger |
| Fresh confirmation | 512 | One-time selected-challenger evaluation |

For fresh cohorts, exclude the complete canonical prior-exposure union, not just
EXP003 IDs. Exclude training IDs and source/content copies across cohorts. Use
one deterministic source-specific pseudo-group per identity, at most 16 raw views,
following the EXP003 grouping rule. No acquisition IDs are invented.

Sample equally across the fixed nine source strata in the configuration, with
deterministic hash order within source, and round-robin allocation of remaining
slots. Process identities in ascending canonical-key order and choose source
assignment using metadata before sampling; prioritize a source with fewer
assigned identities, breaking ties by configured source order.
Freeze assignment before selecting development/confirmation. Underfilled strata
are reported and their unused slots redistributed in the same fixed order.
No sampling or replenishment may depend on candidate membership, formula,
prediction success, or model score. Record polarity/mass/view distributions.

Source balance prevents a single library from dominating this benchmark; it
does not create a verified NP cohort. Do not relabel GNPS/RIKEN membership,
COCONUT membership, or a different random seed as untouched timsTOF NP evidence.
The known NP cohort remains exploratory even if re-split. For its analyses,
exclude identities used to fit project models; report each model's overlap and
unsupported denominators. Unknown public encoder exposure remains a limitation.

Fresh confirmation is independent of project ranker fitting and selection, not
proof of encoder-unseen molecules or hidden-test representativeness. A valid
outcome is improved broad-cohort ranking with transfer still unresolved.

Reference regimes remain explicit:

- R1 evaluation removes query-source references and exact spectral content
  copies, but allows independently measured same-identity spectra elsewhere.
- R2 evaluation additionally removes all fresh development/confirmation
  identities from every reference/analogue asset. For exposed NP/retrospective
  diagnostics, remove the entire corresponding evaluation cohort in R2.
- During new ranker training, both regimes exclude fresh evaluation identities
  and exposed NP diagnostic identities from references. Training R2 additionally
  excludes the query's canonical identity fold (five fixed folds).
- Structure candidates remain available under the fixed source-eligibility
  rules; reference-spectrum exclusion does not remove catalog structures.

## 4. D1 — failure decomposition, without altering inference

Use fixed A/H2 predictions and candidate traces on the exposed cohorts first;
report fresh-cohort results only at their allowed stage. Give mutually exclusive
first-failure counts, in actual pipeline order:

1. No usable view / unavailable encoder representation (record subreason).
2. Answer absent from the full canonical structure pool.
3. Answer in pool but excluded by candidate-source eligibility.
4. Answer eligible but absent from the actual mass-window result. Distinguish
   outside 30 ppm, inside fallback but tight decoys suppressed fallback, and
   other mass/adduct discrepancies. Include empty-window status.
5. Answer admitted but rank >25.
6. Answer rank 2–25.
7. Answer rank 1.

Also report overlapping metadata flags separately: mutually exclusive bucket
order must not conceal, for example, catalog absence on an unsupported query.
Rows sum to the full identity denominator for each cohort/regime/model.
If an infrastructure failure prevents prediction, do not silently drop it or
claim a completed scientific run; distinguish it from defined unsupported input.

Post-hoc only, measure formula match, fingerprint Tanimoto, and Murcko-scaffold
match between truth and candidates ranked above it. Define headroom as the
per-query reciprocal-rank gain from an explicitly labeled oracle; recompute
MRR@25 after removing same-formula blockers. Oracles never influence predictions.
Report candidate survival, conditional MRR, overall MRR, and numerator counts.
No answer is inserted to manufacture trainable examples or deployable recall.

Deliverable: `failure_taxonomy.csv`, source/adduct strata, and separate oracle
headroom. This decides whether later work should target catalogs, support/mass
handling, or ranking; none of those later interventions is smuggled into M.

## 5. D2 — spectrum-count and domain sensitivity

Frozen A/H2 are evaluated on three label-free policies: one spectrum, up to
three spectra, and all available views (maximum 16 before shared filtering).
The primary model-matrix endpoint is **up to three spectra, averaged over five
fixed draws**; this is a low-count stress condition, not an estimate of the
hidden count histogram. Report all-view results separately.

Use a hash permutation of view rows per identity/draw; keep the original primary
valid view as anchor and sample remaining views without replacement. The one-
view arm contains the anchor; the three-view arm contains it plus up to two
other rows. Retain original ordering when calling the shared provider. Keeping
the anchor controls ion-state choice, but sampled incompatible rows can still
be discarded: report requested, selected, compatible, and final usable counts.
Never duplicate spectra to reach a target. Cache a repeated subset once when
draws coincide (including one-view groups).

Recompute mass estimates, candidate lists, per-view/merged encoder fusion,
direct/analogue/fragment channels, and all candidate-relative features from the
same selected rows. Every model sees identical rows within a draw. A cache is
keyed by actual row content, draw, preprocessing, exclusions, and model hashes.

Primary D2 is an end-to-end comparison, so any mass/candidate change is part of
its effect. Add a separate **fixed-all-view-candidate diagnostic**: hold the
label-free all-view mass/list fixed while recomputing spectrum evidence from
subsets. Mark it as an isolation diagnostic, not a deployable three-view system.
It separates ranking sensitivity from changing candidate survival.

Run D2's expensive fixed-list and one-view diagnostics on a metadata-stratified
128-identity subset of each exposed cohort (deduplicate overlap). Run all-view
and five three-view draws on fresh development and selected confirmation arms.
No count policy is chosen after looking at scores; five draws are averaged
within identity, not treated as five independent molecules.

Report A/H2 ordering and paired deltas by source, polarity, retained-view bins,
mass bins, and catalog survival, with cell counts and uncertainty. Freeze bin
edges from the planning config, not from observed score changes. Strata below
30 identities are descriptive only. Do not fit a CV-to-leaderboard mapping from
the two EXP003 public scores or infer hidden class shares.

## 6. M — four-arm factorial reranker comparison

| Arm | Negative sampling | Features |
| --- | --- | --- |
| B00 | 16 ordinary hard + up to 16 uniform | Shared 25 |
| B10 | Same-formula preference within the 16 hard slots + uniform | Shared 25 |
| B01 | Same sampled rows as B00 | Shared 25 + three agreement features |
| B11 | Same sampled rows as B10 | Shared 25 + three agreement features |

A, frozen H2, and raw fingerprint F are scored as anchors, not refitted to make
factor contrasts. B00 is a matched new refit, not assumed byte-identical to H2.
Report B00–H2 separately so regenerated features cannot masquerade as a factor.

**Mining factor.** For each naturally trainable query/regime, exclude the
positive canonical identity. Rank negatives by frozen raw fingerprint score,
then canonical identity. B10/B11 fill up to 16 hard slots with negatives whose
canonical molecular formula equals the training answer's; fill any
shortfall with the remaining highest-scoring negatives. Both sampling policies
then select up to 16 uniform remaining negatives without replacement. Use the
same identity/regime seed and hash priority for uniform sampling across factors.
For unavailable/invalid formula, fall back to ordinary mining and report it.
Candidate formulas use RDKit `CalcMolFormula` on the canonicalized structures,
with no extra neutralization or salt stripping; no query formula is supplied
at inference. Record how many training identities actually have
same-formula negatives and how many sampled rows change.

**Agreement factor.** For direct-library, analogue-power, and raw fingerprint
scores on the full admitted candidate list, compute `q = 1 - r/(n-1)` where
`r` is the zero-based average rank of tied scores in descending order. If `n <= 1`
or that channel is constant, set q to zero. Append exactly `q_direct*q_analogue`,
`q_direct*q_fingerprint`, and `q_analogue*q_fingerprint` in that order. These
features are label-free and computed before negative sampling. They leave the
existing 25 columns unchanged and avoid fictitious agreement from arbitrary
tie order when direct evidence is absent in R2. No feature search or six-feature
community-system reproduction is claimed.

Fit exactly four HGB models, all on the same 2,048-identity training assignment,
same all-view features, same seed/hyperparameters as configured, and the same
trainable query/regime pairs. Missing positives remain untrainable, not injected.
Each trainable identity receives equal total weight; distribute it equally over
its available R1/R2 pairs, then 0.5 to the positive and 0.5 across negatives.
No encoder training, additional mining round, seed ensemble, or refit after
selection. If the mining factor changes zero rows or agreement columns are
degenerate everywhere, report a null intervention and do not claim a test of
the intended mechanism. Do not replace it with a new factor after seeing scores.

All four arms run on fresh development and the available non-fit NP diagnostic
cohort, using the five three-view draws and all-view policy, with full
denominators. The NP cohort remains development evidence. Report:

- Mining simple effects: B10−B00 and B11−B01.
- Agreement simple effects: B01−B00 and B11−B10.
- Interaction: B11−B10−B01+B00, computed within identity before aggregation.
- Average factorial effects, plus each arm versus A/H2/F and B00.

Development factor intervals are descriptive because this set selects a model.
Do not declare interaction absent from a nonsignificant interval. Only one
selected challenger, A, H2, F, and B00 advance to confirmation; factor attribution
on development remains exploratory unless separately confirmed in future work.

## 7. Selection, confirmation, and stopping rules

Use mean reciprocal rank per identity across five three-view draws, then average
identities equally. Unsupported/answer-absent cases contribute zero. Main endpoint
is R2 MRR@25; R1 is a safety endpoint. Report all-view R1/R2 as robustness checks.
Use 5,000 paired bootstrap draws over canonical identities; carry all view draws,
regimes and arms for each sampled identity together. Report Monte Carlo variation
across view draws separately; it is not an enlarged sample size.

Eligible development challengers are B10/B01/B11 with primary R2 improvement
at least +0.010 versus A and +0.005 versus B00, R1 point difference versus A
at least −0.010, and no more than −0.010 all-view R2 loss versus A. Runtime must
be at most 1.5x A on matched all-view inference, including cold setup separately.
Apply the same point non-regression margin on eligible, non-fit NP diagnostic
identities if at least 100 are available; otherwise state that target-domain
safety is untested. This known NP set is development evidence, not a second
confirmation set. No subgroup-based deployment routing is fitted.

Choose the eligible arm with highest primary development R2 MRR. Within 0.002,
prefer B10, then B01, then B11 (less inference work/fewer changed components).
Freeze selection and model hashes before any fresh confirmation prediction.
If no arm qualifies, stop M without opening confirmation and finish D1/D2.

For the selected model, require confirmation primary R2 gains of at least
+0.010 versus A and +0.005 versus B00, with both paired **97.5% two-sided**
bootstrap intervals strictly above zero (Bonferroni familywise 95% for these
two planned superiority contrasts). Require the paired 95% R1 difference
interval versus A to have lower bound above −0.010. All-view R2 point loss
versus A must not exceed 0.010. These are broad-cohort promotion gates, not a
claim of hidden-test transfer. All failed gates and missing cases are reported.

After confirmation, no tuning, reselection, extra arm, or threshold adjustment
belongs to EXP004. Any reused confirmation data becomes exposed development.

## 8. Compute sharing, budget, and execution order

One immutable feature cache per cohort/regime/view subset serves all four
rankers. Agreement features and mining add CPU work on those cached matrices;
they do not require four encoder or analogue-retrieval passes. Reuse old caches
only when every dependency, including reference exclusions, matches; otherwise
regenerate. Existing training caches will generally need fresh exclusions.

Execution ceilings: eight aggregate CPU workers, 48 GiB RAM per job, one allocated
H100, eight local GPU-hours, 32 summed job-wall-hours, 25 GiB incremental disk,
and 2 GiB downloads. No A6000. Sum simultaneous job durations against the cap;
record CPU-hours and GPU allocation-hours separately. Profile 64 exposed queries
first and estimate the full matrix plus all draw costs before scaling.
Prioritize S0/D1, core fresh and NP safety comparisons, then optional fixed-list/one-view
diagnostics. If core cannot fit, stop before model outcomes and revise/recommit
the plan; never shrink confirmation or draws in response to scores. Each job
must checkpoint shards, reserve scheduler resources, and retain its exact log.

| Stage | Work | Dependency/output |
| --- | --- | --- |
| S0 | Scorer parity, exposure/assets audit, 64-query profile | Integrity and feasibility gate |
| S1 | Metadata-only cohort and draw freeze; commit | Hash-pinned run protocol |
| S2 | D1 retrospective taxonomy and D2 exposed diagnostics | Can share scheduled work after S1; no protocol tuning |
| S3 | Regenerate training/development features; fit four arms | Same cache, rows/weights audited across factors |
| S4 | Development matrix, interaction and strata; lock selection | At most one challenger |
| S5 | Selected confirmation, once, or skip if no eligible model | Frozen comparisons only |
| S6 | Dynamic deployment parity; submit A and selected model if gates pass | Otherwise record reason skipped |
| S7 | Verify scoring outcomes, report all tracks, update community entries | Useful even if no challenger passes |

Parallel here means independent analyses or scheduler tasks within aggregate
limits, not an instruction to spawn additional agent workers.

## 9. Authorized, gated public comparison

The user has authorized competition submissions and autonomous monitoring.
After all local gates pass, prepare and submit the matched A control and selected
challenger without another permission request. Both model/pipeline bundles must
be locked before either public score is read. Use all available supplied input
views under the inherited EXP003 max-16/shared physical-state policy for both
deployments; the three-view draws are an evaluation stress condition, not a new
ensemble or a hidden-input subsampling policy. Freeze this in the run manifest.

At most two scored scientific arms and four accepted submission attempts total
are permitted (at most two per arm, second only to repair an unscored execution
failure). No resubmission of a successfully scored arm. At most four
non-submitting notebook executions total (two initial plus up to two repairs).
All are bounded by six aggregate Kaggle GPU allocation-hours, including hidden
reruns and failures. Check current quota/runtime feasibility before pushing;
record unknown hidden allocation use as unknown and reserve a conservative
estimate from observed runs. Do not spend an unbounded unmeasured budget.
EXP003's A score is historical evidence, not a replacement for this matched run.

Apply all `docs/EXP003_DEPLOYMENT_LESSONS.md` checks: dynamic arbitrary inputs,
new-ID smoke tests, full completion, pinned assets/device, local/notebook exact
CSV parity, per-arm model payload, and actual nonblank scoring outcome.
Count and record failed attempts separately. Public scores are descriptive;
no public confidence interval, class-mixture calibration, or noise floor is
inferred from these submissions. Private account-owned notebook and immutable
code/model input datasets needed for execution are authorized; public publishing
of those artifacts or sharing competition data remains outside scope. Use the
official competition attachment for competition files. See the handoff for
idempotent submission and monitoring requirements.

## 10. Required artifacts and implementation handoff

Use `experiments/exp004/manifests/`, `experiments/exp004/runs/`,
`experiments/exp004/tables/`, `experiments/exp004/reports/`, and private large files
under `/mnt/weka/mbedrosian/data/enveda-casmi-2026/CASMI_Experiment_004`.
Record scorer/assets/code/environment hashes, exact cohort/exclusion/draw lists,
cache lineage, training row/weight audits, timing, and append-only stage ledger.
Track only compact aggregates/manifests in Git, not row-level predictions.

Required report tables: failure taxonomy; source/domain overlap and counts;
requested/realized view counts; D2 end-to-end and fixed-candidate effects;
four-arm development matrix and interaction; selection; selected confirmation
or reason skipped; cold/warm runtime and total allocations. Community updates
must cite the actual run evidence and preserve disproved/deferred leads.

Implement `experiments/exp004/casmi_exp004/`, with thin launchers under
`experiments/exp004/scripts/` and tests under `experiments/exp004/tests/`.
Reuse the shared provider/index; do not extend
EXP003's frozen selection logic or rewrite inference. Meaningful tests cover
official scoring, deliberate cross-library/tautomer leakage, training-only
formula access, same-factor sampled-row equality, full-list agreement/ties,
paired subset regeneration, full denominators, and confirmation locking.
Run the existing project tests and the new scoped tests together before new
accuracy claims; use the handoff's explicit Python import path. Retain optional
environment failures separately.

There is **no EXP004 runnable stage command yet**. The next implementation action
is to read this protocol and the planning config, implement S0 and the scoped
runner, then pin source/version manifests. Do not pass this config to the EXP003
runner, which has a different frozen contract.
