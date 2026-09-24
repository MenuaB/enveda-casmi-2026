# EXP003 short report

## Purpose

EXP003 tested whether a project-trained reranker could beat the shared author
baseline when local evaluation and Kaggle used the same inference pipeline. It
also targeted the analogue-retrieval bottleneck without changing candidate
semantics.

## What changed

- Replaced separate local and notebook inference implementations with a shared,
  hash-pinned path for candidate generation, features, ranking, and model use.
- Added an exact eligibility index. On the 64-query engineering control it was
  43.61x faster (2,269.46 s to 52.04 s) with identical candidates, features,
  and ranks. The full 400-group fixture ran in 732.42 s, below the 1,200 s
  target, with exact output preservation.
- Fit and evaluated one preregistered project reranker, H2, while retaining the
  frozen author-derived model A as the matched control.
- Rebuilt Kaggle packaging to process supplied rows dynamically. Earlier
  fixture-ID encoder caches worked only on visible rows and failed on hidden
  scoring inputs; the final notebooks compute encoder values from the actual
  rows and reproduce local ranked output exactly.

## Results

| Evaluation | A: author control | H2: project reranker | Result |
| --- | ---: | ---: | --- |
| Local sealed confirmation, R2 MRR@25 | 0.35175 | 0.38484 | H2 +0.03309; paired 95% CI +0.01895 to +0.04779 |
| Kaggle public score | 0.278 | 0.271 | A +0.007 |

H2 was better on the untouched local confirmation set, but its advantage did
not transfer to Kaggle’s hidden public data. Hidden labels are unavailable, so
the cause of that reversal cannot be identified from this experiment.

## Final decision

EXP003 is complete. The shared path corrected 31 measured semantic differences
and met its runtime target. For public deployment, retain A because it achieved
the higher Kaggle score. Treat the local-to-public mismatch as the starting
question for a future, separately preregistered experiment; no additional model
tuning is part of EXP003.

## Reproducibility and deployment lesson

Both final Kaggle submissions completed and scored: A ref `56516531`, H2 ref
`56516507`. Detailed stage evidence is in `EXP003_REPORT.md`; safeguards
learned from the failed deployments are in `docs/EXP003_DEPLOYMENT_LESSONS.md`.
