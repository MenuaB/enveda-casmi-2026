# Experiment 003 report

Status: **in progress — selection frozen; confirmation remains unopened.**

This report is a compact, auditable record of the frozen shared-inference
experiment. It will be completed only from saved stage artifacts; no result in
this document may change selection, thresholds, cohorts, or model bytes.

## Protocol and reproducibility

- Frozen protocol: `docs/EXP003_PROTOCOL.md`
- Configuration: `configs/exp003.yaml`
- Stage ledger: `manifests/exp003/experiment_ledger.jsonl`
- Branch: `exp/003-shared-inference-20260921`
- Pinned candidate pool: 710,435 deduplicated identities, 6,930 fingerprint bits.
- Cohorts: 2,048 inherited EXP002 training identities; 256 fresh development
  identities; 512 fresh confirmation identities. The confirmation cohort excluded
  all 3,834 known previously exposed query identities.

The candidate pipeline uses the same source eligibility, mass filtering,
candidate membership, feature ordering, and deterministic scored-identity
tie-break for every model. The semantic repair filters invalid views together
with aligned metadata and permits fusion only inside the primary view's
polarity/adduct/instrument state.

## Shared-path and engineering checks

The 64-query exact control compared the original exact reference implementation
with the integer-coded indexed implementation. Candidate membership, all feature
values, and complete rank order matched exactly (maximum absolute feature error
0). The optimized path took 52.04 seconds compared with 2,269.46 seconds for
the reference path: 43.61x faster. The control also recorded 31 queries where
the corrected shared semantics differ from the historical implementation.

The full 400-group runtime benchmark is running separately. It must still prove
exact membership, features, and ranks and record the full-fixture time before
any deployment or Kaggle conclusion.

## Development evaluation and frozen selection

Development used 256 untouched identities under both preregistered regimes. The
candidate answer survived for 111/256 identities in every arm; unsupported and
absent answers remain in the denominator.

| Arm | R1 MRR@25 | R2 MRR@25 |
| --- | ---: | ---: |
| F | 0.32312 | 0.32312 |
| A | 0.40320 | 0.29729 |
| H2 | 0.40481 | 0.35130 |
| U2 | 0.40815 | 0.34995 |
| U3 | 0.40882 | 0.34480 |

H2 passed all prespecified development checks. Its R2 gain was +0.05402 versus
A (paired 95% bootstrap interval +0.03209 to +0.07722) and +0.02818 versus F
(+0.01361 to +0.04440); its R1 difference versus A was +0.00160
(-0.00925 to +0.01261). U3 also passed the development eligibility checks, but
H2 had the higher R2 MRR, so the immutable selection is H2. Selection artifact:
`manifests/exp003/selection.json`.

The new U3 diagnostic was fitted only on regenerated shared-path training
features: 832 trainable identities, 1,664 trainable query/regime pairs, 35,044
weighted rows (1,664 positives and 33,380 negatives). It was not selected.

## Confirmation, deployment, and public comparison

Confirmation is not reported here until the saved one-time evaluation completes.
It will compare the selected H2 model with A and F on the 512 untouched
identities and apply the frozen paired-bootstrap gates. No refit, threshold
change, or cohort change is allowed.

Only after confirmation and full-runtime integrity checks pass may the
preregistered shared-path A and H2 Kaggle artifacts be packaged and submitted.
At most two scientific submissions are permitted. Public leaderboard scores, if
obtained, will be descriptive comparisons rather than evidence for retuning.

## Reproduction commands

```bash
.venv/bin/python -m pytest -q tests
.uv-analogue/bin/python -m casmi_exp003.run --stage development --config configs/exp003.yaml
.uv-analogue/bin/python -m casmi_exp003.run --stage confirmation --config configs/exp003.yaml
```

Slurm job IDs, hashes, failures, and terminal outcomes are retained in the
append-only ledger. There is no configured Git remote, so commits are local-only.
