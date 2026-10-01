# EXP010 result review — correct the interpretation before the next investment

Reviewed 2026-10-01 at execution revision `eacbb5c`. C's public **.285** is a
real failed submission, −.072 versus G **.357**. Keep G. The conclusion that the
next model should target 156 unsupported candidates is not supported by the
saved accounting. Two reproduced implementation defects prevent treating this
as a clean test of the intended EXP010 algorithm and validation regimes.

Evidence hashes and aggregate checks are in the
[review receipt](../manifests/result_review_20261001.json). This review reads
existing outcomes, runs CPU-only arithmetic and a saved-prediction replay. It
does not modify production code, fit a model, start GPU work or submit anything.

## 1. C scores are mapped into incorrectly ordered positions

In [c_order](../casmi_exp010/scoring.py), candidates follow B order, while their
destination positions are taken from G. Those positions are not sorted before
descending C scores are assigned. Therefore C's best candidate need not occupy
the earliest supported position. Ties also follow B rather than G order.

Reproduction with every candidate supported:

```
B = [a, b, c]; G = [b, a, c]
C scores: a=0, b=1, c=2
Actual:   [b, c, a]
Intended: [c, b, a]
```

The exact defective source is embedded in the deployed notebook. This is not
merely an unused local helper. Existing tests do not exercise a genuine B/G
relative-order reversal among the supported candidates.

A post-hoc replay of the existing final model's development predictions, with
only position assignment and G tie-breaking corrected, changes R2 MRR from
.709495 to .732609 on 512 identities; 75 identities change credit and 26 change
top-1 correctness. No weights were changed. This proves material local impact,
not a public gain or fresh confirmation. Do not tune against this replay.

## 2. Evaluated R1 and R2 are duplicate feature sets

[Extraction](../scripts/extract_features.py) groups queries by source, mixing
training/development/confirmation. It chooses the reference mask using only
`sub.cohort.iloc[0]`. Replaying input row-group order shows that first cohort is
training in all 36 shard/source groups. Consequently, held-out identities are
excluded from R1 as well as R2 for the evaluated cohorts.

Saved evidence verifies the consequence:

| Cohort | Identities | Identical G-order pairs | Candidate feature pairs | Different features |
| --- | ---: | ---: | ---: | ---: |
| Development | 512 | 512 | 11,673 | 0 |
| Confirmation | 512 | 512 | 11,867 | 0 |

The reported +.0444 twice is one evaluation behavior repeated under two labels.
It does not establish transfer across reference-present/reference-absent cases.
This is excessive exclusion in the held-out R1 path, not evidence of held-out
labels leaking into C. It nevertheless removes a critical test that EXP004/006
showed mattered. The combined bootstrap also treats regime rows as independent;
future reporting must cluster by identity.

## 3. The reported bottleneck and oracle are miscomputed

The 156 unsupported entries are query-regime records, representing **78 unique
answer identities**, not 156 distinct missing candidate structures. Of those,
**21 are already G top-1 and 77 are in G's top 25**. They are support limitations,
not uniformly failed identifications. Only 57 are not already first under G.

Conversely, `error_bucket` calls any positive C reciprocal rank a success.
That hides ranks 2–25 from ranking-loss accounting. In the same 1,024 unique
development/confirmation identities, **319 supported top-32 answers are not G
top-1**, including **315 at ranks 2–25**. These are diagnostic counts, not a
claim about hidden distribution, but they contradict the rationale for choosing
unsupported cases as the dominant next investment.

The stored supposed oracle is .616020, below G's .645755. The implementation
omits G credit for unsupported/other branches and fails to improve many
rank-2–25 cases. A ceiling that preserves G outside eligible positions cannot
be lower than G. Recompute using actual earliest supported positions and retain
actual G credit in every ineligible case.

## Other constraints on scientific interpretation

- The local pool is built from the full training library, with
  `local_source_excluded=False` hard-coded. It does not implement the plan's
  held-out-source eligibility for training-only structures. Thus these coverage
  counts cannot directly replace the source-excluded EXP001–005 evidence or
  establish truly absent-structure performance. This is catalog-policy mismatch,
  distinct from reference-spectrum leakage.
- The hand-copied local `restricted_channels` concatenates separate positive/
  negative top-analogue lists. The parent takes a combined maximum/deduplicated,
  sorted top-k. Mixed-polarity queries can therefore have different parent features
  locally and in deployment. A repaired run needs feature-level parent parity,
  including mixed-polarity and independent-reference fixtures.
- The executed fit used 2,048 selected training identities, of which 1,540 were
  informative, not the original 8,192 target. Scaling is not the first remedy
  for a mismatched ranking/evaluation contract.
- No fresh NP250 confirmation was available by design; no separate executed
  NP250 B/G/C diagnostic is established in the reviewed receipts. Unknown frozen
  model fitting exposure remains unknown.

## What the full experiment history now supports

EXP001's catalog effect remains relevant. EXP002/003 already demonstrated that
local trained-ranker gains can reverse publicly; EXP004–006 showed strong
domain/reference sensitivity. EXP008's stronger whole pipeline and EXP009's
pretrained fragmentation remain the measured advances. EXP010 does not justify
more blind ranker scaling, but its defects also prevent rejecting the intended
scorer on this one deployment.

## Next action: one bounded correction of EXP010

1. Correct supported-position ordering/ties, per-cohort reference masks and
   mixed-polarity parent semantics. Use one feature builder locally and in
   deployment; add fixtures that would have caught these specific failures.
2. Recompute bottlenecks per unique identity and reciprocal-rank loss. Separate
   reference availability, natural catalog membership and source-policy effects.
   Reuse valid GLACIER predictions; invalidate only reference-dependent features
   and affected downstream artifacts.
3. First replay frozen C weights after the ordering correction. Evaluate actual
   independent-reference and NP diagnostic cases before deciding whether a
   corrected training pass is needed. Already opened confirmation is exposed;
   any newly tuned/fitted model needs a new untouched holdout.
4. Freeze one repaired artifact and obtain at most one new scored comparison
   within a separately recorded correction budget. Do not sweep models, weights
   or checkpoints against public feedback. Retain the failed .285 artifact and G.

Target a one-to-two-day correction, not an open-ended audit. If a clean corrected
challenger still loses, close this scorer recipe. Then choose complementary
evidence or candidate recovery from the corrected error decomposition, using G
as the parent. No new model family is justified specifically by the old 156 count.
