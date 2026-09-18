# Experiment 002 final report

## Bottom line

Experiment 002 succeeded as a controlled local learning experiment but did
**not** improve the public Kaggle result. The frozen 25-feature reranker passed
every predeclared held-out confirmation gate, yet its two byte-identical Kaggle
outputs both scored **0.265 MRR@25**. That is below the prior EXP001
author-derived public reproduction (0.296) and the EXP001 no-analogue ablation
(0.280). The correct conclusion is not that the trained ranker is a leaderboard
improvement; it is that the clean local result did not transfer to this
leaderboard deployment.

## Question and controlled design

The question was whether a locally trained, spectrum-conditioned reranker could
improve ordering on the existing, fixed P1 candidate catalog. The experiment did
not expand the catalog, fine-tune the encoder, or change mass/analogue retrieval.
It used deterministic, disjoint cohorts of 2,048 training, 256 development, and
512 confirmation identities. Development selected one model; confirmation was
opened only after that selection was frozen.

The selected model was a 25-feature `HistGradientBoostingClassifier` combining
direct-library, mass-shifted analogue, frozen fingerprint-logit, and lightweight
fragment evidence. It was fitted on 33,150 full-list candidate rows: 1,580
positives and 31,570 negatives from 790 trainable identities / 1,580 query
regimes. The fitted artifact is `full_hard_negative.joblib` (SHA-256
`965f1f8005fbe293d86e404ea70abff698a93008218eb2b02fbf84c5a81fec97`).

## Held-out result

Candidate membership was identical in every comparison arm. Of 512 confirmation
identities, 232 answers survived fixed candidate construction; all methods
receive zero credit for the remaining 280, so these are unconditional MRR@25
values.

| Regime | Raw fingerprint F | Author ranker A | Selected trained ranker T | T - F (95% paired CI) | T - A (95% paired CI) |
| --- | ---: | ---: | ---: | ---: | ---: |
| R1 | 0.371140 | 0.427038 | 0.428567 | +0.057427 (+0.041257, +0.076489) | +0.001528 (-0.005849, +0.009014) |
| R2 | 0.371140 | 0.351652 | 0.390111 | +0.018971 (+0.008687, +0.029705) | +0.038459 (+0.024712, +0.052543) |

R2 is the clean identity-held-out regime: every confirmation identity was
excluded from reference spectra. The selected model passed the preregistered R2
gain and paired-confidence gates against both F and A, passed the R1 non-harm
gate, and had the same median full-query runtime as A. Integrity checks found
25 features, no nonfinite matrices, no duplicate candidates, and identical
candidate membership across arms.

Hard-negative mining was *not* independently confirmed as the source of the
gain. It won the frozen development rule (R2 0.332789 versus uniform 0.327691),
but on confirmation its difference from uniform was effectively zero: -0.000805
in R1 and -0.000023 in R2, with confidence intervals crossing zero. The
defensible local claim is about the trained 25-feature reranker, not a reliable
hard-negative advantage.

## Kaggle deployment and result

The notebook used a hash-checked numerical tree export because Kaggle's
scikit-learn version differed from the fitting environment. On held-out feature
rows it matched sklearn probabilities to maximum absolute error
`1.0842021724855044e-19`; it did not fit a model in the notebook.

| Submission | Purpose | Output SHA-256 | Public MRR@25 |
| --- | --- | --- | ---: |
| 56326260 | Frozen trained reranker, notebook v7 | `a79c96c8de74f4984dcf4a90e8c8925a2e077523a60b35fbe127a37a4b82bc71` | 0.265 |
| 56332375 | Compiled-tree runtime control, notebook v1 | same | 0.265 |

Both outputs contain the required 400 rows in sample order, nonempty lists of
at most 25 SMILES, and no `CCO` fallback. Equal output hashes and equal scores
confirm that the compiled tree scorer preserved the deployed result exactly.
They do not validate the local confirmation estimate as a public-score proxy.

## Runtime findings

The compiled scorer was a valid micro-optimization: on a fixed 64-query parity
fixture it reduced tree scoring from 263.28 seconds to 0.131 seconds after a
2.56-second compilation, with exact candidate membership and full rank order
and maximum probability error `1.39e-17`.

It was not an end-to-end optimization. The completed Kaggle control took 3,333
seconds (55m 33s): 309 seconds of setup and about 3,024 seconds processing 400
molecules. The hot path is mass-shifted analogue retrieval over the large
reference library for each query spectrum. The run reported the fingerprint
ensemble on CPU; the requested T4 did not accelerate this CPU/Numba-dominated
path. Comparable public notebooks using the same wide-window analogue-search
architecture completed in roughly 53-65 minutes, so this is expected behavior,
not a failed submission.

Caching the candidate pool could save only about four minutes. Materially faster
direct-library retrieval methods omit analogue propagation and other evidence,
which changes rankings and can change quality. No such shortcut was promoted.

## Interpretation and lessons

1. The local protocol did its job: it produced a genuinely held-out, internally
   positive learning result with fixed candidates and explicit leakage controls.
2. The public result falsified the deployment claim. Relative to the recorded
   EXP001 author reproduction, EXP002 is lower by 0.031 public MRR@25. Do not
   represent the confirmation gain as a leaderboard gain.
3. The discrepancy is plausible evidence of distribution/protocol mismatch. The
   Kaggle dummy test had confident direct-library hits for all 400 molecules,
   whereas R2 deliberately removes every query identity from reference spectra.
   R2 is a clean scientific test, but a poor simulator of a direct-library-heavy
   deployment mix.
4. Coverage remains the central scientific constraint: only 232/512 R2 answers
   were admitted by the pinned catalog. Better ordering cannot recover answers
   absent from the candidate list.
5. The local provider and notebook are not fully adduct-equivalent. A development
   audit found 31 of 254 notebook-supported groups rejected locally because the
   provider required every view to convert; four groups mixed supported and
   unsupported views. Repair and re-evaluate this semantic difference before
   treating future local comparisons as deployment equivalents.
6. Runtime work should be exact-parity engineering or a separately validated
   scientific change. A direct-hit gate may be faster but changes rank semantics.

## Final disposition

Keep the artifacts, manifests, and both submission records as a reproducible
negative-transfer result. Do not replace the stronger recorded EXP001 public
baseline with EXP002. Any follow-on should first make local and notebook adduct
handling semantically identical, then decide whether to study candidate coverage
or a direct-library-specific deployment regime. Do not spend another scored
submission on tree-scoring acceleration alone.

## Reproducibility and limits

The primary immutable records are `manifests/exp002/`, including splits,
training, confirmation evaluation, the experiment ledger, artifact hashes, and
environment freeze. Bulky models, features, logits, and evaluation details are
under `/mnt/weka/mbedrosian/data/enveda-casmi-2026/CASMI_Experiment_002`.
Regression verification completed with `91 passed, 10 subtests passed`.

All local metrics use the documented local identity rule, not an executable
official scorer; a prior audit found a 2.8091% mismatch with the release's
auxiliary `inchikey14` field. The frozen encoder and author ranker also have
unknown public-training exposure. These limitations were recorded rather than
resolved by the final public score.
