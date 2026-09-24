# Experiment 003 report

Status: **local gates passed; static Kaggle parity completed, but both
scientific scoring runs failed unscored and need dynamic-input deployment repair.**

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

The full 400-group runtime benchmark completed with exact membership, features,
and ranks. Its indexed feature/retrieval pass took 732.42 seconds (12.21
minutes), below the preregistered 1,200-second target; the matching reference
pass took 776.98 seconds, an end-to-end 1.06x speedup. The accumulated cold
setup time across its eight resumable shards was 2,048.27 seconds. Thus the
exact index is a large eligibility-retrieval improvement in isolation, while
the full fixture is dominated by other exact feature work. No approximate
candidate reduction was introduced.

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

The one-time confirmation evaluated selected H2 (T), A, and F on 512 untouched
identities. Candidate survival was 231/512 in every arm and unsupported or
absent answers remain in the score denominator.

| Arm | R1 MRR@25 | R2 MRR@25 |
| --- | ---: | ---: |
| F | 0.35418 | 0.35418 |
| A | 0.40883 | 0.35175 |
| T = H2 | 0.40997 | 0.38484 |

T's R2 gain was +0.03309 versus A (paired 95% bootstrap interval +0.01895 to
+0.04779) and +0.03066 versus F (+0.01864 to +0.04500). Its R1 difference
versus A was +0.00114 (-0.00881 to +0.01093). All frozen confirmation and
integrity gates passed, so the local protocol permits the preregistered public
comparison. No refit, threshold change, or cohort change occurred after the
development lock.

The private Kaggle deployment checks passed exactly for both static visible-test
artifacts: version 6 of H2 and version 3 of A each produced all 400 rows in the
required order and matched their corresponding local ranked-SMILES CSV
byte-for-byte. Those checks were insufficient for the code competition: both
notebooks embedded a static 400-ID encoder-logit cache. The scoring interface
uses hidden rows, which triggered the cache-coverage failure. Kaggle’s
submission UI reports “Notebook Threw Exception” for H2 ref `56488808` and A
ref `56499331`; neither has a score and neither is a valid public comparison.
The repair dynamically calculated encoder logits from supplied scoring rows in
the same global batches as local inference. H2 version 9 and A version 4 each
repeated exact 400-row local-versus-notebook parity before resubmission. The
new scoring submissions completed: H2 ref `56516507` scored 0.271 and A ref
`56516531` scored 0.278. The complete submission/provenance record, including
rejected API requests that created no server entry, is
`manifests/exp003/kaggle_submissions.jsonl`.

## Final decision

Shared inference fixed 31 measured historical semantic discrepancies and the
exact indexed implementation met the runtime target. On fresh local evidence,
the frozen project H2 model beat the shared author control in R2 confirmation by
+0.03309 MRR@25 (95% paired interval +0.01895 to +0.04779). The dynamically
corrected public comparison transferred in the opposite direction: H2 scored
0.271 and the shared-path author control scored 0.278, a descriptive H2-minus-A
difference of -0.007. No hidden labels or paired public interval are available,
so this does not explain the reversal. EXP003 therefore retains the stronger
shared author baseline for public deployment and records the local-to-public
domain/exposure mismatch as the remaining uncertainty.

## Reproduction commands

```bash
.venv/bin/python -m pytest -q tests
.uv-analogue/bin/python -m casmi_exp003.run --stage development --config configs/exp003.yaml
.uv-analogue/bin/python -m casmi_exp003.run --stage confirmation --config configs/exp003.yaml
```

Slurm job IDs, hashes, failures, and terminal outcomes are retained in the
append-only ledger. There is no configured Git remote, so commits are local-only.
