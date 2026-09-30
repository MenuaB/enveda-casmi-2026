# EXP010 short decision report

Status: closed under EXP010's frozen 24-H100-hour local budget before scientific
feature extraction, fit, confirmation or submission. EXP009 G remains champion
at public MRR@25 **.357**.

## Completed execution evidence

Preflight verified the recorded EXP008 B and EXP009 G notebook hashes and
XGBoost 3.1.3 `rank:pairwise` tree-prefix prediction. The metadata-only frozen
split contains 8,192 training, 512 development and 512 confirmation identities,
outside the recorded 7,665-identity exposure union. Unknown EXP008 fitted-asset
membership remains disclosed as unknown.

The initial 32-query profile (job `303265`) completed the exact B/G parent in
998 seconds (peak RSS 6.32 GiB); it retained 234 views and produced normal G
changes (25 rows, one rank-one). The required maximum-view stress profile (job
`303442`) completed 16 metadata-selected queries / 256 views in 960 seconds
(peak RSS 12.80 GiB). Both used the frozen 2,539,608-spectrum library, 712,199
candidate pool, 31-column archived B ranker, pinned fingerprint weights and
GLACIER checkpoint. B-control parity changed zero rows. This is runtime evidence
only; profile selection did not read outcome identities or generate accuracy.

## Blocking result

The earlier 25/31-column error was a local basename collision, now preserved as
an invalidated harness failure. The corrected asset passed end-to-end. The
blocking result is instead the plan's explicit S2 resource stop: even the
smallest permitted 2,048/512/512 cohort in R1/R2 is 6,144 parent
query-regimes. The low-view measured rate projects 30.467 H100-hours plus one
cold start, or **38.084 hours with mandatory 25% headroom**. The stress envelope
is 76.927 hours. Only 23.054 H100-hours remain after all profiles, so fitting C
would violate the committed budget.

No C feature cache, fit, confirmation score, Kaggle deployment, submission or
terminal score exists. Resumption requires an explicit expanded local-GPU budget
and a revised committed plan; restart at reference-safe R1/R2 feature extraction
without changing the frozen cohort or B/G parent.

Artifacts: [profile completion manifest](../manifests/profile_completion.json),
[preserved invalidated failure](../manifests/profile_failure.json) and
[status](../STATUS.md). Local resource use was 0.9458 H100-hours; 23.0542 hours
remain. There was no Kaggle resource use.
