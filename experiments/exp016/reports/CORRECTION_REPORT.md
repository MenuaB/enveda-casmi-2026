# EXP016 correction — view-relative spectral availability

Completed 2026-10-10 (Asia/Yerevan) on C2 fold 0. This report supersedes only
the leaked C2/pool/fusion conclusions in `SHORT_REPORT.md`; the original report,
manifest and artifacts remain unchanged. No neural model was trained, no
Kaggle action was taken, and no NIST data or weights were used.

Harness v1.2 is tag `casmi_harness-v1.2` at
`82ae6740e51eb3eb4023ce0887440566692b0dc5`. Scored jobs used commit
`3615d36d8625b8a19710b98c9200f64491fb76af`; all `view.audit()` checks passed.

## Correction

The v1.1 fusion PASS was invalid. Global `has_spectra` identified held-out
query structures and entered prior v1 directly, its top-100 fusion shortlist,
the pool universe, and multi-fragment candidate eligibility. Harness v1.2 maps
only spectra surviving the current regime/fold library mask back to universe
structures. That view-relative mask now controls both pool and multi-fragment
eligibility. Prior v1 drops `has_spectra` from both its ranker and NP-likeness
proxy features (35 to 34 final features).

## Corrected C2 results

MRR with structure-bootstrap 95% CI. B1, B3 and Judge are direct full-window
rankers. Mirror, frozen GLACIER and fusion use corrected prior-v1 top 100 and
therefore cannot recover a truth absent from that shortlist.

| Ranker | Full HOST | Full EXT | Pool HOST | Pool EXT |
|---|---:|---:|---:|---:|
| B1 fixed prior | .151 [.099, .208] | .227 [.167, .292] | .156 [.103, .215] | .273 [.209, .344] |
| B3 fingerprint + fixed prior | .075 [.046, .110] | .251 [.194, .314] | .079 [.046, .116] | .275 [.210, .346] |
| Judge, direct | .039 [.016, .068] | .105 [.067, .145] | .056 [.030, .085] | .211 [.155, .270] |
| Corrected learned prior v1 | .004 [.001, .010] | .004 [.001, .008] | .059 [.029, .094] | .125 [.084, .172] |
| Frozen MSG GLACIER, prior top 100 | .026 [.008, .051] | .018 [.003, .041] | .097 [.060, .137] | .283 [.216, .348] |
| Fine-tuned Mirror, prior top 100 | .033 [.013, .058] | .072 [.035, .111] | .109 [.070, .151] | .332 [.257, .404] |
| Corrected fusion LTR | .024 [.009, .044] | .070 [.035, .108] | .079 [.045, .116] | .316 [.241, .386] |

The learned prior collapsed from the invalid `.174/.332` full HOST/EXT result
to `.004/.004`. Its evaluation top-100 recall fell from 94.7% overall in v1.1
to 27.9% overall in v1.2. Only 24 of 500 fold-internal fusion queries contained
the truth in the corrected top 100, so the requested fusion refit is a
diagnostic with only 24 eligible LTR groups, not a robust deployable model.

## Corrected prior shortlist recall

Recall is measured for the corrected learned-prior ranking before component
reranking. Values are query-draw averages beside the corresponding prior MRR.

| Universe | Panel | MRR | Recall@25 | Recall@100 | Recall@300 |
|---|---|---:|---:|---:|---:|
| Full | HOST | .004 | .041 | .064 | .111 |
| Full | EXT | .004 | .050 | .182 | .360 |
| Pool | HOST | .059 | .202 | .289 | .289 |
| Pool | EXT | .125 | .392 | .579 | .612 |

Mirror is stronger than frozen GLACIER on three of the four C2 columns and
especially on pool EXT, but the full-universe results are bounded by the weak
corrected shortlist. The unchanged unbiased ISO panel remains the appropriate
test of their intrinsic same-formula discrimination.

## PubChem SID depositor-count bias

An exact-match ATT comparison used the global `has_spectra` field only as the
exposure being audited, never as a model or universe feature. Of 277,397
structures with public spectra, 264,871 (95.48%) had at least one no-spectra
control with identical integer PMID and patent counts, across 4,957 matched
strata.

| Quantity | With public spectra | Matched no-spectra counterfactual | Difference |
|---|---:|---:|---:|
| Mean SID count | 11.018 | 6.147 | +4.871 (1.792x) |
| Mean log1p(SID) | 1.705 | 1.304 | +.400 [.397, .403] |

This confirms a substantial residual association between public spectra and
SID counts after PMID/patent matching. It is not a causal estimate, but SID
should be treated as a biased validation feature for class 2.

## Corrected gate verdicts

| Gate | Corrected evidence | Verdict |
|---|---|---|
| Mirror: ISO HOST top-1 >= B4 + .10 | ISO is unaffected: +.036 counts 3, +.028 counts 6 | **FAIL** |
| Judge: full C2 MRR >= B3 + .05 on both panels | .039 < .125 HOST; .105 < .301 EXT | **FAIL** |
| Fusion: full HOST >= max(B1, B3) + .15 = .301 | .024, margin -.276 | **FAIL** |

The original fusion PASS is withdrawn. The ISO Mirror failure and full-window
Judge failure stand.

## Corrected models and resources

| Artifact | Path | SHA-256 |
|---|---|---|
| Corrected prior LTR | `/mnt/weka/mbedrosian/data/enveda-casmi-2026/CASMI_Experiment_016/models/prior_v1_corrected/prior_ltr.txt` | `cc058a2f87ac0ae6367b2bd2b09090e34be7024ff28835cc1f25339f9a37e0c7` |
| Corrected NP proxy | `/mnt/weka/mbedrosian/data/enveda-casmi-2026/CASMI_Experiment_016/models/prior_v1_corrected/np_likeness.txt` | `26d2bc8f8b3719c1e14a3e79a913ae1dd2f3425f4377748e9bbf9334eee49a72` |
| Corrected fusion LTR | `/mnt/weka/mbedrosian/data/enveda-casmi-2026/CASMI_Experiment_016/models/fusion_ltr_corrected.txt` | `19f5da26cf7ad09108211ab9b5d3d6287666fb7f44f21655cc6e2c0cbad8b6d0` |

- Correction GPU use: **0.9069 / 20 H100-hours**; peak **3 / 4 H100s**.
- Cumulative EXP016 GPU use: **66.0244 H100-hours**.
- EXP016 disk after correction: **9,255,095,270 bytes** (9.255 GB decimal),
  an increase of 38,952,085 bytes.
- All jobs completed and all GPU allocations were released.

## Decision

Do not integrate the learned-prior top-100 fusion. Preserve Mirror as the
stronger forward signal, but pair it with a high-recall, leak-free candidate
generator before any further fusion evaluation. Treat all v1.1 pool numbers
and the original fusion PASS as invalid; retain the v1.1 ISO conclusions.
