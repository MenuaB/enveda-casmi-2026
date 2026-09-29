# EXP010 handoff — GLACIER-aware candidate scorer

Status: **planned; not started**. This is the next development-cycle handoff,
not authorization to launch work during the EXP001--EXP009 closeout.

## Objective

Improve the .357 EXP009 G pipeline by learning how much to trust its **actual
candidate-level spectrum matches**. Keep the candidate set, EXP008 parent and
pretrained GLACIER checkpoint frozen. Use multiview evidence to score candidates,
not to choose a global fusion weight.

Frozen parent:

- EXP009 G notebook version 4, submission 56675553, public MRR@25 .357;
- notebook SHA-256
  `c2706d05988cf063c47ecc1bef977ca58e8ec3a96a305cb6220e70d41d6484aa`;
- output SHA-256
  `5a0d3866028ba24b7fad07cc63d69c8b824d74b687a2fff361b068669d649754`;
- pretrained checkpoint SHA-256
  `5a47cecca707d3abd5a49c7dbac99d100aa2a586d5d4f848f1e8e35140d7db11`.

Read first: [`../../reports/PROJECT_SUMMARY_THROUGH_EXP009.md`](../../reports/PROJECT_SUMMARY_THROUGH_EXP009.md),
[`../exp009/reports/SHORT_REPORT.md`](../exp009/reports/SHORT_REPORT.md), and
[`../exp007/reports/EXP006_REVIEW.md`](../exp007/reports/EXP006_REVIEW.md).

## First four active hours: error analysis

1. Reconcile Git, owned jobs and the three frozen hashes. Do not reconstruct an
   old notebook or alter the champion.
2. Create a new molecule-identity split registry. Training, development and
   confirmation identities must be disjoint from one another. Exclude every
   prior confirmation identity and every identity exposed during feature or
   threshold design. EXP004 confirmation remains sealed.
3. Run frozen B and G over one bounded labelled analysis cohort and save complete
   candidate lists, not only top choices. Report answer presence before mass
   filtering, after filtering and in top 32; B/G reciprocal rank; and paired
   deltas with intervals. Missing answers score zero.
4. For B/G-discordant queries, inspect only features available at inference:
   per-view and per-energy cosine, matched-peak and matched-intensity fractions,
   score margin, high/low-mass match, state consistency, view variance,
   consensus count, direct/analogue/fragment support and frozen B ranks/scores.
   Keep acquisition metadata separate from evidence aggregation.
5. Write a short error table: where G wins, where it loses, which signals differ,
   and how much oracle headroom exists with the same candidates. If there are too
   few informative candidate-present errors or no repeatable observable signal,
   stop before fitting and report that result.

This phase fills EXP009's missing labelled B/G/T diagnostic gap. T is a retained
comparison, not a new adaptation target.

## Candidate scorer

Freeze predicted spectra and candidate pools before fitting. Build one compact
candidate-level table from the features above. Start with a simple regularized
linear or shallow boosted scorer; use one ranking objective and one fixed feature
set. Optimize candidates within each query, with emphasis on same-formula hard
rivals, but score the complete list for evaluation.

Use three strict partitions:

- **training:** fit model parameters only;
- **development:** choose the feature set, model family and stopping point;
- **confirmation:** open once for the frozen scorer and compare B, G and the new
  scorer C over every query.

Primary evidence is paired full-list C−G MRR@25 with missing answers set to zero.
Also report hit rates and strata by candidate presence, B/G disagreement,
adduct/polarity, number of views, energy availability and baseline rank. Do not
select on a favourable subset.

This differs from the failed historical rankers. EXP002 learned from generic
fingerprint and retrieval features, then failed publicly. EXP004 changed
negative preferences and agreement summaries. EXP005 routed between complete
rankers using thresholds. EXP010 instead models the residual error of the
already successful .357 system from frozen GLACIER's peak-level match quality
and cross-view consistency. It neither changes GLACIER weights nor searches a
new global B/G fusion coefficient.

## Limits and decision points

- Initial analysis: four active hours, CPU first; at most one GPU if frozen
  predictions cannot be reused.
- First local cycle: at most eight H100-hours and 24 active wall-clock hours.
- Reuse one loaded GLACIER model and cached predictions. Scorer inference must
  add no more than 10 minutes and 2 GiB host memory to the champion notebook;
  target total Kaggle runtime below 75 minutes, leaving wide room under the
  nine-hour limit.
- Keep shortlist K=32, GLACIER checkpoint, peak tolerance, energy set and B
  assets fixed. No fusion-weight sweep and no full-model adaptation.
- Stop after the one frozen confirmation read. A useful local screen is at least
  +.005 paired MRR over G with no broad critical-stratum collapse; report the
  interval and counts rather than treating the threshold as proof.
- Prepare an early submission within 36 active hours if C is reproducible,
  changes predictions for a substantive set of rows, passes integrity checks
  and does not show material confirmation harm. Make one scientific submission,
  then diagnose transfer before any follow-up. Do not tune to repeated public
  scores.

## Separate coverage priority

Maintain a parallel accounting table for answers absent from the source
catalogue, lost by mass filtering and dropped before top 32. Do **not** add
candidates or generated structures in this scorer experiment. G can only rerank
what B supplies. Genuinely absent-structure recovery is a separate strategic
project and remains high priority because EXP001 measured a large catalogue
effect.

## Required handoff artifacts

Return the split manifest, frozen parent hashes, feature schema, labelled B/G/T
diagnostic table, scorer configuration, complete local comparison, runtime
profile, notebook/output hashes if submitted, receipt, and a short decision:
promote, revise once for a named mechanism, or close. Preserve failures and do
not relabel plans as measurements.
