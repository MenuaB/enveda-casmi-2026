# EXP010 — train a candidate scorer on demonstrated fragmentation evidence

Design date: 2026-09-29. Planned; no execution. Numeric choices and feature order
are in [config.json](config.json); this document defines their semantics. Scientific
changes require a dated reason and commit before predictive outcomes.

## Decision and competition strategy

Build one complete challenger to **EXP009 G .357**. Freeze pretrained GLACIER
and learn to rank with its actual evidence. Target first submission within 72
active hours and closure within five working days; record service delays separately.

EXP001's .296 versus .153 no-COCONUT ablation established an important catalog
effect. EXP002–005 showed that local ranker/mining/routing improvements can fail
publicly. EXP006 found domain-dependent multiview effects; EXP007 never ran.
EXP008's complete pipeline reached .341. EXP009's pretrained fragmentation
reached .357; adaptation reached .353. Invest in the demonstrated new evidence.

G discards score magnitude and gives GLACIER 25% of rank fusion. With all 32
candidates supported, baseline rank five cannot become first: its maximum is
`.75/15 + .25/11 = .072727`, below baseline rank one's minimum
`.75/11 + .25/42 = .074134`. This is a mechanism limitation, not proof that
unrestricted reranking improves accuracy. C tests that hypothesis.

Candidate recovery remains a separate strategic priority. Measure its opportunity;
do not infer hidden coverage from the old NP249/250 admission statistic.

## Arms and frozen inputs

| Arm | Definition | Role |
| --- | --- | --- |
| B | Exact EXP008 parent, submission 56576504, .341 | Local explanatory control |
| G | Exact EXP009 pretrained arm v4, submission 56675553, .357 | Champion |
| C | Same B candidates and GLACIER predictions, learned ordering | Only new scientific submission |

Required diagnostics are **B/G/C**. T is archived, not mandatory new inference.
Do not resubmit B/G just to spend slots. Freeze parent bytes, fitted rankers,
encoders, canonicalization, mass/catalog rules, GLACIER checkpoint, energies
[10,20,40], 0.01-Da matching, precursor exclusion and K=32. Verify source/asset
hashes. Capture/reuse exact B rankers; if the notebook fits them at runtime,
establish saved-output parity before extracting their features.

## S0–S2: preflight, cohorts and cost

### Resource amendment — 2026-09-30

The original 24-H100-hour ceiling produced an S2 resource stop after the two
exact-parent profiles. The user explicitly authorized up to **80 summed
H100-hours**, up to **four concurrent H100s** for independent frozen workload
shards, and up to **60 wall-hours per job**. This changes scheduling capacity,
not the scientific design: cohorts, parent bytes, R1/R2 exclusions, feature
schema, single fit, selection and confirmation contract remain frozen. Shards
must have disjoint identity/regime membership, stable-hash manifests and a
single merged cache receipt before fitting. Do not distribute a single parent
query across GPUs or change parent ordering to obtain speed.

Review shared community memory, owned jobs, current competition/service limits
and quotas. Resolve and pin one XGBoost version in an isolated execution environment
and prepare its offline wheel. Root .venv has no XGBoost installed. Allow two hours
for dependency repair; verify grouped `rank:pairwise` and tree-prefix prediction
on a synthetic fixture. No library/model search if that fails.

Build a canonical-identity exposure union from EXP004 `_prior_exposures`, all
EXP004 assignments, NP wrapup assignments, EXP009 adaptation assignments and
known EXP008 public-asset fitting memberships. Include other recorded manual
exposure. Read sealed EXP004 membership only for exclusions, never its query
spectra/answers. Record unavailable public-model/MSG fitting memberships as
unknown. Do not claim a fresh C split erases frozen-model exposure.

Select new training/development/confirmation identities outside known exposure,
with targets 8,192/512/512. Choose one available query source per identity by
stable hash, then round-robin source strata, hash-ordering within source. Use
metadata only; freeze membership before examining candidates or scores. If a
source is short, redistribute slots deterministically. Sources are equally
represented as a robustness design, not an estimate of hidden proportions.

Keep at most 16 distinct source-local spectra per query: choose most-peaked views
within each adduct/instrument/energy state, then round-robin states ordered by
stable hash until the cap; ties within state use immutable row ID. Do not combine
laboratories. Preserve energy units and frozen instrument support. Count raw,
duplicate, retained and unsupported views. The local cap does not change G's
arbitrary-view deployment behavior.

The first 128 development identities form the initial analysis set. Timebox manual
error analysis to four active hours; a visually convincing signal is not required
before fitting. Profile 32 of those queries plus 16 largest candidate/view groups
selected by metadata without answers. Estimate total B/reference/G/cache cost,
including confirmation and repairs, with 25% local GPU headroom. Downscale training
to 4,096 then 2,048 only by its frozen hash order, before fitting and independent
of outcomes. If the smallest plan exceeds budget, report a resource blocker.

Require at least 128 development and 128 confirmation identities; reduce target
counts only for documented availability. Fresh NP250 confirmation is unavailable.
Use the old NP250 as a separate exposed diagnostic panel excluded from C fitting.
Report enveda-180 separately as a source/domain proxy, not as fresh NP250. Lack
of fresh NP250 is not a stop condition.

## Reference exclusions and catalog policy

Generate both regimes for every selected identity:

- **R1, independent references allowed:** remove all query-source reference rows
  and exact copies of query spectra across sources. Other-source references for
  the same molecule may remain; report actual reference availability.
- **R2, exact references absent:** apply R1 plus removal of all new development,
  confirmation, old NP250 and sealed EXP004 identities from every spectral asset.
  For training queries also remove the training query identity.

Training R1 also globally excludes new development/confirmation, old NP250 and
sealed EXP004 identities. Thus training self-match handling agrees with its
regime and no new evaluation spectrum supplies training features. R1 evaluation
intentionally permits independently acquired references for the query identity;
it is not an entirely spectrum-unseen claim.

Apply masks before neighbor selection, normalization, top-k truncation and
aggregation in direct and all polarity-specific analogue indexes/caches. Port
EXP003 exclusion semantics into actual B inference. EXP009 negative-mining's
post-retrieval identity filtering alone is insufficient. Prove exclusions with
intentional overlap fixtures and retrieved-identity/content audits.

Candidate membership is separate. Retain independently available COCONUT entries.
For local training-derived structures, apply the existing query-source eligibility
rule identically to B/G/C, snapshot catalog membership before spectral exclusions,
and report source-policy losses separately. Deployment retains B's original
catalog rules. Never inject a labeled answer, or remove an eligible structure
just because its reference spectra were excluded. Local source exclusion is a
proxy limitation, not a proposed deployment change.

Audit known overlap with frozen encoder/ranker/MSG fitting data separately from
C fit exclusion. Unknown exposure stays unknown; do not reconstruct old models.
Confirmation is untouched for C selection, conditional on frozen-base exposure.

## S3: frozen features and caching

Instrument the actual parent without changing candidate order, scores or matching.
Extract the config's fixed ordered features for B's unique top 32. Preserve full
B/G lists and all queries, including failures. Source, identity, regime, answer
formula and label fields are split/evaluation metadata, never model inputs.

Baseline features: B/G ranks, blended B score, difference from B's maximum,
both existing ranker-family scores, candidate direct score, query maximum direct
score and existing fragment score. These retain fingerprint/retrieval evidence;
no producer is retrained. Capture scores before rank normalization where named
as ranker-family scores; pin the candidate-to-array indexing.

Fragmentation features: cosine at each native energy; exact G aggregate; margin
against the best other supported candidate; minimum/maximum/population SD of
state scores; mean within-state view SD. Energy-specific values average views
within state then states. State scores use per-view maximum-energy cosine.
One-element SD is zero. Energy ties choose 10,20,40 order.

Using G's exact one-to-one winning-energy peak assignments, also compute observed
matched-peak fraction, observed matched-intensity fraction, predicted
matched-intensity fraction and observed high-mass matched-intensity fraction.
The first denominator is retained observed peak count. Intensity denominators
use positive RAW intensity after G filtering, not square-root intensity. The
high-mass numerator uses observed m/z >=0.5*observed precursor m/z and its
denominator is ALL retained observed intensity. Zero matches/zero denominators
give zero; retain G's valid-view accounting and never invent support. Average
views within state, then states.

Metadata features: supported-view fraction; log1p retained view/state counts;
positive-view fraction; B's inferred neutral mass. No energy-unit conversion.
Retained state count means distinct adduct/instrument pairs among retained views;
supported-view fraction is G-scored views divided by retained views. The margin
uses the best other G-supported candidate in the shortlist; when none exists,
use the configured singleton value zero (the query then falls back to G).

C support requires at least one G-valid scored view and finite required baseline
and aggregate features. Missing optional energy cosines use NaN plus a mask per
energy. Zero cosine on a usable view is supported. Missing whole model/baseline
assets fail preflight, rather than silently making every query a fallback.

Prediction-cache keys: checkpoint/source/preprocessing hashes, canonical structure,
adduct, instrument and energy. Feature-cache keys additionally include release,
query content/selection, catalog policy, reference-mask hash, regime, B asset
hashes and schema. Changed exclusions invalidate feature caches. Keep one loaded
GLACIER model per worker process and bounded prediction/cache batches.

## S4: one fit, exact development selection

One CPU XGBoost `rank:pairwise` model; parameters in config. This is a pairwise
logistic surrogate, not direct MRR training. Group by identity*regime with binary
official-normalized relevance. Use every supported shortlist candidate, including
natural same-formula hard rivals. No positive injection or easy-negative replacement.

Fit only groups containing a supported positive and a supported negative. Count
omitted groups and keep them in evaluation. Require 256 distinct informative
training identities; otherwise close as insufficient training signal without
opening confirmation. Group weights give sources equal total weight, identities
equal weight within source, divided over each identity's informative regimes;
normalize weights to mean one. Do not interpret these as hidden-domain weights.

Train once to 500 trees. Evaluate prefixes 25,50,...,500 on development through
the complete C algorithm. Choose by mean source-macro MRR across R1/R2: mean
identity MRR per source, then mean nonempty sources, then mean regimes. All
queries remain in the denominator, missing credit zero. Ties within 1e-12 select
fewer trees. Report ordinary identity MRR too. No feature/hyperparameter sweep,
NP-based checkpoint choice, or refit on development/confirmation. Freeze the
chosen prefix, schema, model and config before confirmation.
Pin the configured mean pair-sampling method with eight pairs per candidate and
seeded randomness; it is a single fit, not a sampled-negative model sweep.

## Exact deployed C ordering

1. Obtain full stable unique B ordering and exact G ordering. Operate on B's first
   min(32,N) candidates; G only permutes that same prefix.
2. Locate G positions occupied by C-supported candidates. Keep unsupported
   positions fixed. Sort supported candidates by descending C score, ties by G
   position, and fill those positions. Any supported candidate can reach first
   if the first position is supported.
3. Return G exactly when C is disabled, fewer than two candidates are supported,
   all C scores tie, or any predicted score is nonfinite. A whole-query unusable
   required input returns G with a counted reason. Optional missing features
   follow the fixed schema. Unexpected software exceptions must not be swallowed.
4. Preserve the entire tail after position 32 and G's canonicalization,
   deduplication and output formatting, then emit up to 25. Apply NO subsequent
   75/25 fusion, top-one protection or label-aware route.

Correct structures outside 32 cannot be rescued by this cycle.

## S5–S8: confirmation, deployment and decisions

Evaluate B/G/C on the new confirmation identities once, after freezing C. Report
identity and source-macro MRR@25, Top1/5/25, counts, paired gains/losses and 2,000
identity-bootstrap intervals. Keep both regimes and all views together when
resampling an identity. Report old NP250 and polarity/view/support/rank/same-formula
strata descriptively. Unsupported/failed queries remain in the denominator.

Integrity stops: reference/label leakage, disabled-C parity failure, invalid
output, hash/source mismatch, nonfinite fit, or inability to fit verified limits.
Repair within caps. A scientific no-op is identical top-25 output for C/G on ALL
development queries in both regimes AND all visible-fixture queries. One changed
row avoids that stop. Visible data measure execution, never accuracy.

The only confirmation loss veto is catastrophic: in BOTH R1 and R2, ordinary
identity mean C−G <=−.03 and paired 95% upper bound <0, with at least 256
confirmation identities per regime. Otherwise submit valid C even with small,
uncertain or conflicting proxy gains. No subgroup-superiority veto. +.010 public
gain is an investment target, not a gate or promise. Do not modify C after
confirmation to escape a veto.

Use private assets and an internet-disabled dynamic notebook. Measure full
visible-input timing and host RAM plus large metadata-selected stress groups;
retain zero DataLoader subprocesses and a 512-structure graph cache. Require
measured/projected runtime and RAM <=75% of CURRENT verified service limits.
Do not copy an unverified 75-minute target or assume hidden input size equals
the fixture. Record the scaling envelope and assumptions where hidden size is
unspecified. Verify local/Kaggle scorer parity and exact version/output hashes.

Local ceilings: one H100, 24 allocated GPU-hours, eight CPUs/48 GiB per job,
72 summed CPU-only job-hours, 100 GiB new disk, 5 GiB new downloads. Kaggle: one
scientific arm, three accepted attempts including at most two infrastructure
repairs, four notebook executions, 12 GPU-hours or actual remaining quota.
Repair scientific-output parity must hold; retries do not authorize a new model.

Reuse persistent monitoring with 60-second service polls and state-change logs.
Reconcile ambiguous submissions before retrying. Automatically wait for normal
quota/queue availability; if beyond five working days, persist a resumable external
blocker. Submit the validated version and obtain its numeric score or terminal
failure. Promote only if public score >.357; rounded ties keep G. A public gain
is not proof of private ranking. Preserve local regressions and both artifacts.

## Tests, coverage accounting and completion

Test official scorer parity; canonical/tautomer overlap; deliberate spectral
leakage and exclusion before retrieval truncation; mask-based cache invalidation;
disabled C parity; B rank>=5 promoted first; unsupported positions; ties/fallback;
tail preservation; absent positives; zero denominators; group weights and full-list
checkpoint selection; arbitrary IDs and variable counts. Run the owned suite in
EXP009's test manifest plus EXP010 tests, excluding downloaded upstream tests.
This design task changes no executable code and runs no scientific experiment.

Produce a mutually exclusive error table: invalid query; absent from legitimate
catalog; local-source exclusion; mass-filter loss; outside top32; unsupported
inside top32; supported top32 rank error. Also count successes and reconcile the
whole denominator. Report coverage, shortlist survival and an explicitly oracle
ceiling obtained by promoting the correct supported candidate to its earliest
available supported G position; leave other queries at their actual G credit.
Do not count catalog/source-policy losses as guaranteed deployable improvements.

Write a short report and ledger with B/G/C, score/versions/hashes, budget and
exposure limits. Name one next investment: scale C if it transfers; expand K
if shortlist loss dominates recoverable error; catalog/generation if genuine
absence dominates; or complementary representation if supported-list mistakes
persist without C benefit. Compare domains without guessing hidden mixture.
This decision does not automatically launch another experiment. Update project
pointers, validate and commit; all owned work must be terminal or resumably blocked.
