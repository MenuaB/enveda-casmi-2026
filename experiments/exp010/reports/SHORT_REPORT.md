# EXP010 short decision report

Status: blocked before scientific feature extraction, fit, confirmation or
submission. EXP009 G remains the champion at public MRR@25 **.357**.

## Completed execution evidence

Preflight verified the recorded EXP008 B and EXP009 G notebook hashes and
XGBoost 3.1.3 `rank:pairwise` tree-prefix prediction. The metadata-only frozen
split contains 8,192 training, 512 development and 512 confirmation identities,
outside the recorded 7,665-identity exposure union. Unknown EXP008 fitted-asset
membership remains disclosed as unknown.

The terminal 32-query profile used one H100 for 315 seconds (peak RSS 7.25 GiB)
and loaded the exact parent library (2,539,608 spectra), candidate pool (712,199
structures) and pinned FP weights. This is runtime evidence only; it did not
read outcome identities for selection or generate an accuracy value.

## Blocking result

At B ranker prediction, the exact dynamic feature path emitted 31 columns while
the locally pinned prvsiyan ranker was fitted for 25. Scikit-learn failed with
`X has 31 features, but HistGradientBoostingClassifier is expecting 25 features`.
No feature padding, truncation, ranker replacement, C fit, confirmation read,
Kaggle deployment, or submission was performed.

The required next investment is recovery of the hash-verifiable exact EXP008 v1
ranker attachment and its feature contract. After that, rerun
`sbatch experiments/exp010/scripts/profile_parent.slurm`; byte-level B output
parity is required before implementing reference-safe R1/R2 feature extraction.

Artifacts: [profile failure manifest](../manifests/profile_failure.json) and
[status](../STATUS.md). Local resource use was 0.0875 H100-hours; remaining
EXP010 local GPU budget is 23.9125 hours. There was no Kaggle resource use.
