# EXP006 — audit of historical `.296` versus shared A `.278`

## Decision

Keep **S (EXP003 shared A)** as the recommended baseline. Do not claim that the
historical L system has been reproduced, and do not submit either arm in EXP006.
The matched replay gate requires both original systems; L lacks independently
verifiable fitted-ranker bytes and v2 output predictions.

## Provenance findings

- L is pinned to notebook v2, source commit `ec848716...`, submission 56300153
  and public MRR@25 .296. S is pinned to notebook v4, submission 56516531 and
  .278. Receipts and hashes are in `manifests/baselines.json`.
- The exact checkpoint input named by L has only dataset version 1. That version
  contains only `fp_model_s2.pt` (SHA-256 `d193f7...5147`); nonexistent versions
  2/3 return 404. The source glob therefore loaded one model, not an ensemble.
- The v2 `rank_train.npz` is recovered exactly (142,762 × 25, SHA-256
  `f90adc...f04d`). The notebook fit its ranker in-process with sklearn defaults,
  including automatic early stopping and no random state, and emitted no model.
  S's `author_derived.joblib` instead fixes seed 20260918 and disables early
  stopping. It is not evidence of L byte identity.
- No v2 output CSV/hash was archived. Kaggle CLI accepted `/2` syntactically but
  its output API ignored the version and returned latest v5. The mismatch was
  detected from the v5 log/source behavior and quarantined.
- L's recorded pool had 712,199 structures versus S's normalized 710,435-entry
  asset. Exact historical dataset version attachment beyond the uniquely pinned
  checkpoint/ranker inputs and the effect of later normalization remain
  unresolved differences.

## Controlled local comparison

All arms use the exact frozen S A ranker. L adapter restores verified legacy
view/fusion/fallback semantics while retaining shared source, content and R2
identity exclusions. It is an attribution adapter, not the missing L ranker.
All-view is primary; five anchor-preserving up-to-three-view draws are averaged
within identity before the 5,000-resample bootstrap (seed 20260925).

| Cohort / regime | S MRR | L adapter MRR | L−S (95% descriptive interval) |
| --- | ---: | ---: | ---: |
| broad all-view R1 | .32963 | .32402 | −.00561 [−.02563, +.01260] |
| broad all-view R2 | .29513 | .27830 | −.01683 [−.03782, +.00141] |
| NP all-view R1 | .84263 | .91478 | +.07216 [+.04424, +.10159] |
| NP all-view R2 | .66728 | .73191 | +.06463 [+.03428, +.09576] |
| broad five-draw R2 | .29021 | .28967 | −.00054 [−.01503, +.01311] |
| NP five-draw R2 | .64307 | .69732 | +.05425 [+.02921, +.07902] |

S reproduced the frozen EXP004 cache metrics within `1e-10`. Unsupported cases
remain zero credit. All-view candidate survival for S/L was 93/89 of 256 broad
identities and 249/249 of 250 NP identities. Full Hit@1/25, conditional MRR and
R1/R2 metrics are in `tables/local_metrics.csv`.

### One-component restorations, all-view

| Restoration | broad R2 delta | NP R2 delta | Interpretation |
| --- | ---: | ---: | --- |
| legacy encoder fusion | +.00489 [−.00521, +.01566] | +.02735 [+.00685, +.04815] | NP-positive, broad uncertain |
| legacy all-view state handling | −.01687 [−.03734, +.00075] | +.04909 [+.02279, +.07621] | main domain reversal |
| legacy fallback ordering | .00000 | .00000 | no MRR effect |

The effects are not additive. The view arm changed candidate membership for
32/256 broad and 48/250 NP identities and changed top-1 for 33 broad R2 and 56
NP R2 identities. Encoder fusion kept candidate membership fixed but changed
top-1 for 14 broad R2 and 38 NP R2 identities. The fallback arm changed only two
broad candidate sets/top lists and no reciprocal ranks; it was exactly inert on
NP. Channel and top-25 disagreement counts are in
`tables/local_disagreements.csv`.

## What explains the public gap

No single verified mechanism explains `.296 − .278 = .018`.

- **Excluded:** multiple encoder checkpoints. Both systems used s2 only.
- **Not supported:** fallback ordering; it had zero local MRR effect.
- **Plausible but domain-dependent:** legacy physical-state/view handling and
  encoder fusion. They help reference-rich exposed NP identities but do not
  improve broad all-view R2 and therefore cannot be assigned as the public cause.
- **Unresolved:** exact L ranker realization, original v2 predictions, pool
  normalization/representatives, environment-dependent tie behavior, and the
  hidden cohort mixture. Public scores alone cannot separate these.

## Replay gate and resources

The gate failed before packaging because L has neither recovered fitted bytes nor
an independent v2 output/parity target. The protocol prohibits a substitute L
and prohibits submitting S alone. Result: zero private notebook runs, zero
accepted attempts and zero scores in EXP006.

Jobs 288637, 288713 and 289223 used 8 CPUs, 48 GiB allocation and one H100 each;
the main runs completed in 00:12:33, 02:04:45 and 00:04:59. Total H100 use was
2.371 hours. Including the lightweight watcher and its one-second failed path,
summed scheduled wall time was 4.282 hours. Peak runner RSS was 18.32 GiB,
incremental private disk 0.126 GiB, and Kaggle GPU use zero. See
`manifests/resource_receipt.json`.

EXP004 confirmation identities/spectra were never hydrated. All owned jobs are
terminal and there is no remote Git backup.

## Validation

- The scoped project and EXP006 suite passed: 112 tests and 10 subtests.
- The focused EXP006 suite passed independently: 4 tests.
- Artifact consistency checks confirmed 28 metric rows, 20 paired-comparison
  rows, 16 disagreement rows, an empty job/submission snapshot, and zero replay
  attempts. `sacct` independently confirmed every owned job terminal.
- A repository-wide unscoped pytest discovery was also attempted. It stops at
  collection because EXP004 and EXP006 both use the module basename
  `test_core.py`, and the optional external FRIGID test requires `torch`, which
  is not installed in the lightweight validation environment. This does not
  affect the passing scoped suites above.
