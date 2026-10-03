# EXP011 — frozen MIST isomer reranking

## Terminal result

- Incumbent EXP009 G: **0.357** (submission 56675553, private notebook v4).
- EXP011 M: **0.297** (submission 56778180, private notebook v3).
- Decision: **retain G and close this frozen MIST integration recipe**.

## What ran

M preserved G's complete candidate generation and ordered list. It examined the
first 256 unique candidates, derived neutral formulae from those candidates, and
reranked only same-formula groups. At most 16 groups and four genuine `[M+H]+`
views were used per query. The pinned MSG MIST model predicted continuous
Morgan4096 fingerprints after native 20 ppm, 0.001 intensity-floor, top-50-peak
subformula assignment. Candidate similarity was cosine, followed by fixed
within-group reciprocal-rank fusion (`0.40 G / 0.60 MIST`, `k=10`). Group members
were returned to their sorted original G positions; every invalid or unsupported
case fell back to G.

The model checkpoint SHA-256 is
`59562ea6b41fdef0202a69b4a30dedcbc6a4ae5bb13d91ccd229c0407a832e35`.
The native MIST source is revision
`16b44380097c658f36a4e6043a63988f47abf9ce`; its deployment archive SHA-256 is
`b521e00ca3823073a1634a992ea8c37421687ae9cdcadd6fd0b0c1650e343f15`.

## Exposed diagnostic evidence

October 3 review: the .9268 oracle below is a formula-position structural bound;
it also moves answers on no-H-view queries. Enforcing the arm's H-view support
reduces the bound to .8497 before other failure/fusion constraints. See the
[independent result analysis](RESULT_REVIEW_20261003.md). Measured G/M scores
and the closeout decision are unchanged.

The fixed diagnostic contained 256 exposed EXP010 correction-v1 development
identities and both independently masked regimes, for 512 full-denominator rows.

| Regime | G MRR@25 | M MRR@25 | Delta | Paired identity-bootstrap 95% interval |
| --- | ---: | ---: | ---: | ---: |
| R1 | 0.7561 | 0.5710 | -0.1851 | [-0.2317, -0.1424] |
| R2 | 0.6790 | 0.5488 | -0.1303 | [-0.1771, -0.0861] |
| Combined | 0.7176 | 0.5599 | -0.1577 | [-0.2031, -0.1150] |

Combined H@1 was 0.6152/0.4434 and coverage@25 was 0.9219/0.9180 for
G/M. Source-macro MRR was 0.7115/0.5624. M improved 44, tied 305 and
worsened 163 rows. It rescued two answers from zero and improved 42 already
inside the top 25, while four answers fell to zero and 159 worsened within the
top 25. The local-only first-32 movement replay reached 0.5682, so the 256-prefix
extension explained little of the loss.

M changed 368 rows and 202 top candidates. Of 512 rows, 120 negative/no-H-view
rows fell back unchanged. Among supported positive rows, M improved 44, tied
185 and worsened 163. The diagnostic within-formula oracle increased G from
0.7176 to 0.9268 MRR@25 (coverage 0.9453, H@1 0.9160), showing that movable
same-formula headroom exists but that this frozen MIST ranking did not realize it.

## Integrity and deployment

The checkpoint loaded all 25,836,964 parameters strictly and emitted native
4096-dimensional predictions. Disabled-adapter complete-order parity with G
passed. Owned tests cover formula leakage, cache separation, sorted noncontiguous
destinations, deep rescue, native fingerprints, view fallbacks, corrected R1/R2
masks, output uniqueness and packaged/local parity.

The private offline runtime asset is
`menoobedrosian/exp011-mist-msg-runtime`. The private notebook is
`menoobedrosian/exp011-m-frozen-mist-isomer-ranking`. Version 1 failed after
the complete G parent run because Kaggle had expanded the uploaded MIST source
archive and the notebook expected the original archive filename. Version 2
used a nonexistent namespace-package marker. Version 3 located the same pinned
source through `src/mist/models/__init__.py`; the scientific contract did not
change. Its SHA-256 is
`f34f0c61756f3632b979604c31d7ff297b2d4813fb5f25d815dd408b2411c6b2`.
Its exact G-control output matched SHA-256
`5a0d3866028ba24b7fad07cc63d69c8b824d74b687a2fff361b068669d649754`.
M output SHA-256 is
`5b7b60a3dd116ff4b8c737d37cc8e3310291f37e8416bf3fa61bb9c3e7355173`;
it changed 361/400 interface rows and 249 top candidates. Thirty-three rows
inherited G's repeated trailing `CCO` filler where the parent had fewer than 25
real candidates; M introduced no new duplicate positions.

## Resources and limitations

Local H100 allocation totaled 49 seconds (0.0136 GPU-hours): two early adapter
failures and one successful 26-second profile. The full diagnostic completed on
eight CPUs in 310 seconds. Two H100 jobs were canceled before allocation. One
41-second RTX allocation failed before CUDA, preprocessing or inference and
created no scientific artifact. Total allocated local CPU use was under 0.9
core-hours. The 1.7 GiB benchmark bundle was not downloaded; added source and
compatibility downloads stayed far below the 20 GiB cap. Kaggle consumption is
recorded separately in the terminal resource manifest: three notebook executions
used about 2.75 GPU-hours, including the two late packaging failures; v3 completed
in 57.2 minutes. The scoring job took about 1.19 hours wall time.

This experiment cannot recover absent catalog structures, change formula
allocation, use candidates after position 256, or score negative/non-protonated
views. Its local cohort was already exposed, query-source-only catalog membership
can inflate local coverage, and frozen-model pretraining overlap is unknown.
Neither a rounded public score nor these local diagnostics establish private-set
performance.

## Decision

M lost to G by 0.060 public MRR@25, consistent with the strongly negative local
diagnostic. Retain EXP009 G, submission 56675553, as champion. Preserve M as
negative evidence, do not tune this formula-rank fusion from its public score,
and prioritize candidate supply or a different representation/integration rather
than extending this frozen H+-only MIST recipe.
