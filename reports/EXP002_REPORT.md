# Experiment 002 report

## Result

Experiment 002 trained and froze a real spectrum-conditioned 25-feature hard-negative HGB reranker on the fixed P1 catalog. The held-out confirmation gate passed, so exactly one Kaggle Code Competition submission was made. Its ID is `56326260`; it was pending public scoring when this report was written.

## Clean held-out evidence

The confirmation cohort contained 512 identities, of which 232 answers survived candidate construction in every arm.

| Regime | Raw F MRR@25 | Author A MRR@25 | Frozen trained T MRR@25 | T-F paired delta (95% CI) | T-A paired delta (95% CI) |
| --- | ---: | ---: | ---: | ---: | ---: |
| R1 | 0.371140 | 0.427038 | 0.428567 | +0.057427 (0.041257, 0.076489) | +0.001528 (-0.005849, 0.009014) |
| R2 | 0.371140 | 0.351652 | 0.390111 | +0.018971 (0.008687, 0.029705) | +0.038459 (0.024712, 0.052543) |

All predefined gates passed: R2 gains versus raw and author each exceed +0.010 with positive paired lower bounds; R1 author comparison lower bound exceeds -0.010; runtime ratio versus author is 0.999998; feature dimensions are 25; no nonfinite matrices or duplicate candidates were admitted.

The exact deployed fitted model is `full_hard_negative.joblib`, SHA-256 `965f1f8005fbe293d86e404ea70abff698a93008218eb2b02fbf84c5a81fec97`. It used 33,150 full-list-derived candidate rows (1,580 positives, 31,570 wrong admitted-candidate negatives) from 790 training identities. No confirmation labels were used for fitting or refitting.

## Deployment evidence

Private notebook version 7 completed successfully. Its output contains 400 rows in sample-submission order, no duplicate IDs, nonempty candidate lists of at most 25 SMILES, and no fallback `CCO` rows. The CSV SHA-256 is `a79c96c8de74f4984dcf4a90e8c8925a2e077523a60b35fbe127a37a4b82bc71`.

Kaggle's base scikit-learn version differed from the fitted environment. The final notebook therefore hash-checks the exact joblib artifact and uses a compact numerical export of its trees. On fixed held-out feature rows that export matches sklearn probability outputs to maximum absolute error `1.0842021724855044e-19`; it does not fit a model in the notebook.

## Limits

The candidate catalog remains the central coverage constraint: only 232/512 confirmation answers were present, and missing answers correctly received zero credit. Local R1/R2 source exclusions are validation controls; deployment uses all permitted public training references. The author ranker and frozen fingerprint encoder may have unknown public-training exposure. The pending/public leaderboard result is not evidence of private-leaderboard generalization.

## Resources and audit

The full training feature shards were CPU-only jobs (16 shards, 1:37--2:50 each); development evaluation was CPU-only and took 1:58:47. Eight CPU-only confirmation shards completed in 21--30 minutes each. The confirmation encoder job requested an H100 and completed in 30 seconds. No A6000 allocation was used. Repository tests passed: 91 tests and 10 subtests.

Relevant immutable records are in `manifests/exp002/`; bulky features, models, encoder logits and evaluations are under `/mnt/weka/mbedrosian/data/enveda-casmi-2026/CASMI_Experiment_002`.
