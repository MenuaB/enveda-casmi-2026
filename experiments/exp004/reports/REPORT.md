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

For A on fresh-development R2/all-view, the mutually exclusive first-failure
counts are 20 no usable encoder/view, 1 absent from the full structure pool,
142 absent from the actual mass window, 2 admitted but ranked beyond 25, 24 at
ranks 2--25, and 67 at rank 1. They sum to the complete 256-identity
denominator; see
[`failure_taxonomy_development_r2_a.csv`](../tables/failure_taxonomy_development_r2_a.csv).

The full end-to-end five-draw versus all-view comparison is reported above.
The optional one-view/fixed-candidate diagnostic and retrospective exposed
cohort expansion were not run after the primary factorial selection failed;
they cannot alter the closed selection or justify opening confirmation.

Source balancing was successful: development has 28--29 identities in each of
the nine predeclared sources. It retained 88 one-view identities and 39 with
16 views (with the remaining distribution frozen in `cohorts.json`). The
planned NP safety gate is explicitly untested: after the 4,602-identity prior
exposure union, no non-fit source-metadata NP identity remained.

## Integrity, resources, and limitations

S0 executed the pinned official metric notebook on synthetic list/identity
fixtures; S1 froze 2,048 training, 256 development, and 512 sealed confirmation
identities before predictive outcomes. EXP004 regenerated its feature caches
instead of reusing EXP003 caches with incompatible exclusions.

Slurm jobs 283777, 283782, 284296, 284421, 284465, 284500, 284510, and 284512
used 2:10:56 summed job-wall time, including 1:37:36 for the cancelled
resumable parent and 1:21 for failed setup/summary attempts. The four resumed
draw jobs plus completed consolidation total 0:31:59. Each allocation requested
one H100 and eight CPUs; no Kaggle GPU time, private notebook run, or accepted
submission was used. The failed summary attempt was repaired by importing
`defaultdict`, tested, and rerun unchanged.

These are local, pinned-rule results. They do not establish hidden-test
transfer; target-domain safety remains unavailable, and no public result may be
inferred from this failed local selection gate.
