# EXP004 report — validation sensitivity and controlled reranking

## Decision

No candidate met the frozen development gate, so EXP004 stops before S5.
Confirmation was not hydrated, no deployment parity work was started, and no
competition submission was made. This is the protocol-defined outcome, not a
negative public-score result.

The selection receipt is
[`core_results.json`](../manifests/core_results.json). It uses the pinned host
scorer semantics from S0, the source-balanced 256-identity development cohort,
and per-identity means over the five frozen anchor-preserving three-view draws.

## Development matrix

| Policy | Regime | A | B00 | B10 | B01 | B11 | H2 |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Five three-view draws | R1 | 0.32209 | 0.33600 | 0.33505 | 0.33485 | 0.33444 | 0.33067 |
| Five three-view draws | R2 | 0.29021 | 0.31445 | 0.31266 | 0.31400 | 0.31208 | 0.32233 |
| All available views | R2 | 0.29513 | 0.31974 | 0.31722 | 0.31890 | 0.31500 | 0.32479 |

The compact machine-readable matrix, including F and all-view R1, is
[`development_matrix.csv`](../tables/development_matrix.csv). Each cell has
256 identities; unsupported cases retain zero credit.

All B10/B01/B11 arms passed their point comparison with A and the R1/all-view
safety checks, but failed the required R2 gain versus B00: B10 -0.00179, B01
-0.00045, B11 -0.00237. Therefore there is no selected challenger. H2 is a
frozen anchor, not a candidate for selection under this protocol.

## Failure and view diagnostics

### Wrap-up correction

The original 142 “actual mass-window absence” count omitted the candidate-source
eligibility check. Recomputing only classification from the frozen all-view
records/model bytes gives 142 answer exclusions by candidate source, 6 true
mass-window misses, 14 true encoder/view failures, 1 full-pool absence, 2 ranks
beyond 25, 24 ranks 2--25, and 67 rank-1 hits. These exhaustive buckets sum to
256. No score, model, threshold, or selection artifact changed. See
[`failure_taxonomy.csv`](../tables/wrapup/failure_taxonomy.csv) and
[`failure_bucket_transitions.csv`](../tables/wrapup/failure_bucket_transitions.csv).

The full end-to-end count result is in
[`d2_view_count_a_h2.csv`](../tables/d2_view_count_a_h2.csv). For R2, A moves
from 0.28714 (one anchor view) to 0.29021 (five three-view draws) to 0.29513
(all views); H2 is 0.32371, 0.32233, and 0.32479 respectively. Sixteen
identities had no usable anchor view; the other 240 realized one retained view.
The optional fixed-all-view-candidate isolation diagnostic was not run because
it cannot alter the closed selection.

Retrospective exposed EXP003 traces now have complete R2 A/H2 taxonomies across
their 256 development and 512 confirmation identities; see
[`retrospective_failure_taxonomy_r2.csv`](../tables/retrospective_failure_taxonomy_r2.csv).
Candidate-source eligibility is the dominant failure class (114/256 development
and 188/512 confirmation for both arms). A same-formula-removal oracle has been
recorded only as post-hoc headroom in `d1_retrospective.json`; it never enters
training, selection, or deployment.

Source balancing was successful: development has 28--29 identities in each of
the nine predeclared sources. It retained 88 one-view identities and 39 with
16 views (with the remaining distribution frozen in `cohorts.json`).

### Exposed, non-fit NP diagnostic and factorial uncertainty

The prior-exposure union was not a fit-membership test. An independent audit
found 250 usable `enveda-np-examples` identities, all prior-exposed but with
zero project-training overlap. Frozen-model diagnostic five-three-view R2
MRR@25 was A 0.64307, B00 0.61095, B10 0.60667, B01 0.61219, B11 0.61610,
H2 0.65268. It is not confirmation or a new selection result; no confirmation
spectrum was hydrated. See [`np_overlap.csv`](../tables/wrapup/np_overlap.csv)
and [`np_metrics.csv`](../tables/wrapup/np_metrics.csv).

Paired 5,000-resample identity bootstraps on frozen fresh development records
give five-three-view R2 average mining -0.00185 [-0.00457, 0.00023], average
agreement -0.00051 [-0.00648, 0.00466], and interaction -0.00013
[-0.00554, 0.00454]. These descriptive intervals do not prove equivalence or
support a causal/generalization claim. Full contrasts: [`factorial_effects.csv`](../tables/wrapup/factorial_effects.csv).

## Integrity, resources, and limitations

S0 executed the pinned official metric notebook on synthetic list/identity
fixtures; S1 froze 2,048 training, 256 development, and 512 sealed confirmation
identities before predictive outcomes. EXP004 regenerated its feature caches
instead of reusing EXP003 caches with incompatible exclusions.

Slurm jobs 283777, 283782, 284296, 284421, 284465, 284500, 284510, and 284512
used 2:20:38 summed job-wall time, including 1:37:36 for the cancelled
resumable parent and 1:30 for failed setup/summary/diagnostic attempts. The four resumed
draw jobs plus completed consolidation total 0:31:59. GPU allocations requested
one H100 and eight CPUs; retrospective jobs used the CPU partition. No Kaggle
GPU time, private notebook run, or accepted submission was used. The failed summary attempt was repaired by importing
`defaultdict`, tested, and rerun unchanged.

The wrap-up used 1:27:18 job-wall (1:24:20 one H100, 2:58 CPU), within its
2-H100-hour/8-wall-hour caps. These are local, pinned-rule results. They do not establish hidden-test
transfer; target-domain safety remains unavailable, and no public result may be
inferred from this failed local selection gate.
