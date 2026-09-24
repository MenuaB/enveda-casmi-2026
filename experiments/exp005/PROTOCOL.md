# EXP005 protocol: frozen-ranker routing from observable reference evidence

Version 1.0, designed 2026-09-24. Configuration: [exp005.yaml](configs/exp005.yaml).
Motivation and measured evidence: [EXP004 review](reports/EXP004_REVIEW.md).
No EXP005 predictive outcomes have been inspected at protocol creation.

## 1. Questions and scope

Can a label-free query-level route preserve A's NP/reference-rich performance
while retaining useful H2 gains on broad reference-poor queries? Does support
for A's top candidate distinguish these cases better than any positive direct
evidence? Independently, how do candidate provenance and view count affect the
interpretation of those measurements?

This is one routing experiment with two related policy alternatives. They are
not independent factors, and no factorial independence claim is made. Candidate
provenance accounting and count stress tests do not change the model comparison.
No fitting, blending probabilities, new evidence features, threshold sweeps,
encoder changes, mass-window changes, pool expansion, or extra scientific arms.

## 2. Frozen arms and inference contract

Use the EXP003 pinned A and H2 model bytes and the existing 25-column provider,
encoder, pool, canonicalization and direct/analogue retrieval semantics. Pin
every dependency in an EXP005 resolved manifest before evaluating a router.

| Arm | Per-query output |
| --- | --- |
| A | Existing A ranking; operational baseline |
| H2 | Existing H2 ranking; unconditional replacement control |
| G_any | A if any admitted candidate has direct score > 0; otherwise H2 |
| G_top | A if A's top-ranked candidate has direct score > 0; otherwise H2 |

Direct score is **column 0**, raw `direct_library`, from the full admitted
candidate matrix, not a rank/z-score, reference count, known answer flag, or
regime label. Determine A's top candidate using its actual frozen scores and
descending-score/ascending-canonical-identity tie order. Both routes emit the
chosen expert's entire unchanged ranked list. The threshold is exactly zero;
do not optimize it or introduce an epsilon/confidence cutoff from outcomes.
G_any and G_top are identical when all direct scores are zero. An empty list
stays empty; unsupported cases receive zero credit. Nonfinite features fail the
integrity check, not an outcome-dependent fallback. Never select a route using
R1/R2, source, true identity, formula, reference-answer membership, or labels.

The reference score can be positive for a wrong candidate. Report such false
support post hoc; never treat positive direct evidence as proof of R1 or identity.
The two expert outputs share candidate membership. All candidate-relative
features are computed before routing and before top-25 truncation.

## 3. Cohorts and cache boundaries

**Retrospective screen:** all 256 EXP004 development and 250 exposed non-fit NP
identities, using their frozen all-view and five three-view feature records.
Validate provenance, hashes, model bytes and exclusion manifests before reuse.
Reproduce A/H2 aggregate metrics within 1e-10 before claiming router results.
These cohorts motivated the design; all results on them are exploratory.

**Fresh development:** 512 new canonical identities. **Fresh confirmation:** a
different 512 new identities, sealed until one router is selected. Exclude every
prior evaluation/manual inspection identity, all project-fit identities, the
NP cohort, and the entire EXP004 sealed confirmation assignment from both new
cohorts. Audit the complete exposure union; do not rely on the stale 4,602 count.
Sample by metadata only with EXP004's nine-source quota/assignment algorithm,
new hash namespace and seed. Do not enrich using candidate survival, direct
support, labels, or performance. Freeze both assignments before fresh prediction.
If 1,024 eligible identities cannot be obtained, stop fresh execution with an
availability audit; do not quietly reuse exposed identities as fresh.

EXP004's sealed 512 remain unused. Reading their keys for exclusion is allowed;
do not hydrate them for prediction, inspect outcomes, or repurpose their split.
Public checkpoint training exposure remains unknown; report this limitation.

Keep source/ion/physical-state grouping and max-16 raw-view behavior pinned.
Primary is **all compatible views under that inherited cap**, matching deployment.
For fresh queries, first run the shared physical-state eligibility filter on
the capped raw list. Stress test is five fixed up-to-three-view draws from
those eligible views, retaining the all-view anchor, sampling the other views
without replacement and restoring original order before provider calls. Use
seed 20260925 and identity/draw/content keys. The actual realized compatible
count can be below three. Retrospective draws remain exactly those saved in
EXP004; record this distinction rather than silently resampling historical data.
Recompute every spectrum-dependent channel for each
distinct view set; reuse exact duplicate sets only with identical input hashes.

Fresh R1 reference exclusion: query source, content copies, and EXP004 sealed
confirmation identities. Fresh R2 additionally excludes the union of EXP005
development/confirmation, NP diagnostic, and exposed EXP004 development identities
from every direct/analogue reference path. Candidate-source filtering stays
unchanged and is separate from spectral exclusion. No training is performed.
Historical diagnostic caches retain their original exclusion contracts; never
substitute those caches for a newly specified reference/view configuration.
Cache keys include pool/model/provider/input/exclusion/view/schema hashes.

## 4. Diagnostics obtained alongside the comparison

1. Reconcile the complete stage-ordered failure taxonomy per cohort/regime,
   preserving zero-credit unsupported and answer-absent identities. Show pool
   absence, candidate-source exclusion, chosen-window miss, rank >25, ranks
   2–25, and rank 1. Show both full-cohort MRR and answer-admitted conditional
   MRR with their denominators; only full-cohort MRR controls promotion.
2. Document the COCONUT/external versus training-only candidate source policy
   and actual hidden-deployment sentinel. On retrospective metadata only,
   optionally rerun candidate construction with source filtering disabled to
   count survival changes and new decoys. Re-run tight/fallback selection rather
   than retaining the old window. Label it a potentially leaky counterfactual;
   do not score it, use it for selection, or deploy it.
3. For each router report A/H2 route fractions, disagreements, wins/losses versus
   each expert, and post-hoc wrong-candidate direct support. An oracle choosing
   the better A/H2 per query is an explicitly labelled complementarity ceiling,
   never an inference arm or a selectable result. Keep all queries in counts.
4. Report all-view and three-view results separately for R1/R2, source, ion and
   admitted-answer strata. Minimum descriptive stratum size 30. Never infer
   hidden class proportions or create source-weighted deployment scores.

## 5. Frozen gates and one-time selection

All thresholds are absolute MRR@25 differences. They are prospective practical
screens, not power guarantees or claims of NP independence.

**S1 retrospective feasibility:** a router may proceed to fresh development only
if, versus A, its NP R1 and R2 losses are each <=.010 under both all-view and
three-view policies, and its EXP004 all-view broad R2 gain is >=.005 with broad
R1 loss <=.010. Evaluate both routers once; preserve every result. If neither
qualifies, finish diagnostics and stop without fresh inference or submissions.
NP checks are a descriptive veto against the observed failure, not validation.

**S3 fresh development:** among S1 survivors require all-view R2 gain >=.010
versus A, all-view R2 loss <=.005 versus H2, and all-view R1 loss <=.010 versus A.
Three-view R1 and R2 losses versus A must each be <=.010. Require matched median
end-to-end runtime <=1.20 times A and the S1 NP gates above. Choose the eligible
router with greatest all-view R2 MRR; if differences are <=.002 prefer G_any
(the more conservative A route). No eligible router means confirmation sealed.
Commit selection and all scientific/deployment hashes before confirmation.

**S4 fresh confirmation:** evaluate selected router, A and H2 only, once on all
512 identities and both count policies. Every following condition is required:

- All-view R2 selected-minus-A point gain >=.010 and paired two-sided 95%
  bootstrap lower bound >0.
- All-view R1 selected-minus-A paired 95% lower bound >−.010.
- All-view R2 selected-minus-H2 paired 95% lower bound >−.010.
- Three-view R1/R2 selected-minus-A point losses each <=.010.
- Full integrity, runtime and deployment parity checks pass.

Bootstrap 5,000 times by canonical identity using seed 20260925; share resamples
across arms/regimes/policies and average five draws within identity first.
Development and NP intervals are descriptive. Confirmation requires simultaneous
success of all specified tests (an intersection of requirements); do not claim
unadjusted significance for a menu of additional subgroup contrasts. Do not
test the rejected router on confirmation or reopen selection after a failure.

## 6. Deployment, limits and stopping

If S4 passes, freeze A and selected all-view bundles together, perform dynamic
new-ID/changed-content tests and exact local/private-notebook output parity,
then make the authorized matched Kaggle comparison. Historical A .278 and H2
.271 are context, not a substitute for the new paired A control. No post-score
adjustments; monitor both submission IDs to a terminal outcome and numeric score.
Scores compare deployment behavior, not establish fresh independent NP efficacy.

Local ceiling: one allocated H100, 8 H100-hours, 32 summed job-wall-hours, eight
aggregate CPU workers, 48 GiB/job, 25 GiB incremental disk, 2 GiB downloads.
Profile 64 exposed queries before fresh work; account for both regimes, six
view policies, all cohorts and failures. Drop only the optional source-policy
counterfactual when needed. If core cannot fit, report the constraint and finish
independent analysis; do not shrink cohorts or relax gates after viewing scores.

Kaggle ceiling: two scored arms, four accepted attempts total (two per arm;
retry only a verified unscored infrastructure failure), four non-submitting
private notebook runs, six aggregate GPU-hours. A6000 is excluded locally.
No purchases, new accounts/terms, public artifact publication, or remote push.

Required final outputs: full/short reports, score/interval/route/taxonomy/count
tables, exclusions/cohort/model/selection/integrity manifests, job/resource and
submission receipts, updated shared community memory, and local commits. A
completed negative result is a valid outcome. All EXP004 artifacts stay frozen.
