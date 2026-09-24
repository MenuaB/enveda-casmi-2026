# EXP004 review and the next scientific question

Reviewed 2026-09-24 against completed revision `4875f19`. This review adds paired
summaries of existing predictions, not new predictions, fitting, or selection.
Input hashes and bootstrap details: [snapshot](../manifests/design_input_snapshot.json).

## What the factorial actually established

On 256 fresh broad-source identities, mean five-draw three-view R2 MRR@25 was:

| A | H2 | B00 matched refit | B10 mining | B01 agreement | B11 both |
| --- | --- | --- | --- | --- | --- |
| .29021 | .32233 | .31445 | .31266 | .31400 | .31208 |

The new factors did not improve B00. Average mining effect was −.00185
[−.00457, .00023], agreement −.00051 [−.00648, .00466], and interaction −.00013
[−.00554, .00454]. These descriptive intervals do not establish equivalence or
rule out every alternative mining/feature scheme. Only 6–9 identities changed
MRR in each simple R2 contrast, with 247–250 ties out of 256. No challenger
passed the frozen gate; no confirmation or submission was warranted.

Source: [core results](../../exp004/manifests/core_results.json) and
[factorial contrasts](../../exp004/tables/wrapup/factorial_effects.csv).

## Most broad-cohort zeroes are not mass failures

Corrected all-view A accounting is 142 source exclusions, six true mass-window
misses, 14 unsupported encoder/view cases, one full-pool absence, two ranks
beyond 25, 24 ranks 2–25, and 67 rank-1 hits. These sum to 256. Only 93/256
answers reach ranking, limiting the observable overall gain from any reranker.
Four mass misses exceed 30 ppm; two lie within fallback but eligible tight-window
decoys prevent fallback. This does not justify widening every window.

Code inspection explains the source rule: COCONUT candidates carry `sources=None`
and are always eligible; additional training-derived structures must have a
source other than the query source. Deployment supplies `__hidden_deployment__`,
which does not match the real training sources. This differs from local
leave-source-out evaluation, where allowing query-source-only structures would
expose structures supplied by that held-out source. Disabling the restriction
is not an established repair and does not yield 142 recoverable deployment hits.
Reference-spectrum exclusion is a separate operation.

Sources: [corrected counts](../../exp004/tables/wrapup/failure_taxonomy.csv),
`casmi_exp003/run.py::_candidate_pool`, `casmi_exp003/shared.py::source_eligible`,
`casmi_exp003/provider.py::features_for_query`, and the deployment call in
`casmi_exp003/run.py` using the hidden-source sentinel.

## NP results reveal a much stronger failure than the short report highlights

All 250 NP identities are outside project fitting but previously exposed.
They are descriptive target-domain evidence, not fresh confirmation. Public
encoder/A training exposure remains unknown. R1 allows other-source reference
spectra; R2 removes evaluation identities from reference spectra. These are
benchmark regimes, not observable hidden-test class labels.

| NP setting | A | H2 | B00 | H2 − A, descriptive paired 95% interval |
| --- | --- | --- | --- | --- |
| All views, R1 | .84263 | .56108 | .63516 | −.28154 [−.32639, −.23798] |
| Three views, R1 | .82305 | .55025 | .62151 | −.27280 [−.31554, −.23165] |
| All views, R2 | .66728 | .66186 | .62593 | −.00543 [−.04608, .03546] |
| Three views, R2 | .64307 | .65268 | .61095 | +.00961 [−.02763, .04800] |

H2 loses to A on 127 NP identities and wins on five in all-view R1. B00 also
loses substantially in that setting. The broad-cohort R1 safety check did not
detect this domain-specific loss. H2's small NP R2 advantage is count-policy
dependent and uncertain; it is not established superiority. The NP R1 result
is consistent with weaker use of direct reference evidence, but does not prove
that mechanism. EXP005 must measure route behavior and false direct matches.

Source: [NP results](../../exp004/manifests/wrapup/np_results.json) and
[paired review](../tables/exp004_np_paired_review.csv). Review calculation:
join saved `np_predictions.json` by canonical identity and regime, average draws
0–4 within identity, subtract A, then resample 250 identity indices 5,000 times
using NumPy `default_rng(20260925)`; take percentiles 2.5/97.5. Use the same
indices across contrasts. Intervals are exploratory without multiplicity
adjustment. All-view calculations use only the `all` predictions.

## Decision

Retain A as operational baseline. Stop this particular mining/agreement branch.
Test whether observable direct-library evidence can retain A's reference-backed
ranking while using H2 for queries without that support. Compare two explicit
routing policies rather than fitting another ranker or guessing hidden-class
weights. Neither routing policy has been evaluated during this design task.

Use all compatible views as the next primary endpoint because that is the
deployment policy; retain five three-view draws as a prespecified stress test.
This change is prospective, not a reinterpretation of EXP004's primary result.
Keep the source-policy audit descriptive and do not expand candidates in the
same comparison. A new independent model factor would obscure this question.

The completed NP diagnostic supersedes the full EXP004 report's residual claim
that target-domain safety is entirely unavailable: exposed evidence now exists;
fresh independent NP confirmation does not. The frozen failed gate remains valid.
