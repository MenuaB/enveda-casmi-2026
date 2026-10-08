# EXP016 short report — local model sprint

Completed 2026-10-08 on C2 fold 0. No Kaggle or NIST data/weights were used.
Every fitted component used the fold-disjoint training view and `view.audit()`
passed. Harness v1.1 is tag `casmi_harness-v1.1` at
`23afcbbae5c210f1fb51bd7c62b1a0c4bb9ef75a`.

## Four answers

1. **Does fine-tuned GLACIER beat frozen MassSpecGym GLACIER on same-formula
   isomers?** Slightly, but not enough to justify scaling this arm. On ISO HOST,
   Mirror reached top-1 .612 at counts 3 and .724 at counts 6, versus B4 at
   .576 and .696. The gains were only +.036 and +.028, so the fixed +.10 gate
   failed. Pairwise accuracy did improve to .916/.951.
2. **Does the DreaMS-initialised Judge beat the popularity prior on
   class-2-like molecules?** No on the honest full universe: Judge MRR was
   .039 HOST and .105 EXT, below both B1 (.151/.227) and B3 (.075/.251).
   It was useful only after restricting to the pool universe: .371 HOST and
   .388 EXT, above B1 on both and above B3 on HOST only. The fixed Judge gate
   failed.
3. **How much does the learned prior add?** On the full universe, prior v1
   changed B1 by +.0239 HOST and +.1055 EXT, reaching .174/.332. On the pool
   universe it was effectively flat: -.0072 HOST and +.0025 EXT, reaching
   .172/.317.
4. **What does our combined stack score?** The frozen-top-100 fusion reached
   full-universe MRR .628 HOST and .705 EXT, and pool-universe .618 HOST and
   .671 EXT. The headline HOST improvement over the better of B1 and B3 was
   +.477, so the fusion gate passed.

## C2 results

MRR with structure-bootstrap 95% confidence interval; counts target 3, five
draws, 121 structures per panel. The EXP016 v1.1 rescoring numbers below are
the comparison source of truth.

| Ranker | Full HOST | Full EXT | Pool HOST | Pool EXT |
|---|---:|---:|---:|---:|
| B1 fixed prior | .151 [.099, .208] | .227 [.167, .292] | .180 [.126, .238] | .314 [.254, .380] |
| B3 fingerprint + fixed prior | .075 [.046, .110] | .251 [.194, .314] | .304 [.250, .359] | .509 [.441, .578] |
| A — Mirror | .109 [.070, .148] | .289 [.223, .354] | .447 [.379, .515] | .564 [.493, .631] |
| B — Judge | .039 [.016, .068] | .105 [.067, .145] | .371 [.310, .437] | .388 [.326, .451] |
| C — learned prior | .174 [.130, .226] | .332 [.269, .397] | .172 [.128, .221] | .317 [.258, .375] |
| Fusion LTR | **.628 [.563, .691]** | **.705 [.647, .764]** | **.618 [.559, .680]** | **.671 [.609, .729]** |

B4 is a forward-model ISO baseline and was not defined as a C2 ranker in the
fixed plan. Arms B/C and fusion were not ISO arms. Their required baseline
comparisons therefore appear in C2, while B4 and Arm A are compared below.

Fusion used 500 fold-internal queries, of which 434 had truth in the frozen
learned-prior top-100, and 2,420 frozen evaluation queries. Evaluation
shortlist recall was 94.6694%. A post-run audit found zero internal/evaluation
structure or truth-key overlap, unique query IDs, exact 0/1 label cardinality,
and no duplicate query/candidate keys. On these exact shortlists, raw Mirror
MRR was .569/.561 on full HOST/EXT; the four-iteration LTR was dominated by
Mirror rank, with Judge and prior contributing complementary signal. This
explains why fusion is much stronger than the standalone Arm A result, whose
shortlist was the fixed B1 top-100.

## ISO v1.1 results

Top-1 with 95% confidence interval. The unbiased panel contains 50 HOST and 50
EXT structures; each query has 15 highest-B1 and 15 uniformly sampled
same-formula decoys from the remainder. Panel SHA-256:
`000c42dd8f9c15f9ab2d4addc0fa37273785ce54f15181a3c5b40eb32bb68387`.

| Ranker | Counts | HOST top-1 | EXT top-1 |
|---|---:|---:|---:|
| B1 fixed prior | 3 | .120 [.040, .220] | .220 [.120, .340] |
| B1 fixed prior | 6 | .120 [.040, .220] | .220 [.120, .340] |
| B3 fingerprint + prior | 3 | .280 [.176, .396] | .248 [.140, .368] |
| B3 fingerprint + prior | 6 | .236 [.124, .356] | .264 [.152, .388] |
| B4 frozen MSG GLACIER | 3 | .576 [.472, .680] | .320 [.204, .440] |
| B4 frozen MSG GLACIER | 6 | .696 [.592, .800] | .372 [.248, .500] |
| A — fine-tuned Mirror | 3 | **.612 [.504, .728]** | **.400 [.280, .524]** |
| A — fine-tuned Mirror | 6 | **.724 [.620, .836]** | **.424 [.300, .548]** |

Mirror pairwise accuracy was .916 [.879, .949] HOST and .762 [.681, .833]
EXT at counts 3; at counts 6 it was .951 [.924, .974] HOST and .786
[.702, .863] EXT. By polarity, HOST top-1 was .641 positive/.337 negative at
counts 3 and .706 positive/.380 negative at counts 6. EXT top-1 was .395/.326
and .425/.341 respectively. The negative-mode intervals are wide because the
panel has fewer negative observations.

## Fixed gate verdicts

| Gate | Threshold | Result | Verdict |
|---|---:|---:|---|
| Mirror | ISO HOST top-1 at least B4 + .10 | +.036 (counts 3), +.028 (counts 6) | **FAIL** |
| Judge | Full C2 MRR at least B3 + .05 on both panels | HOST -.036 vs B3; EXT -.146 vs B3 | **FAIL** |
| Fusion | Full C2 HOST MRR at least max(B1, B3) + .15 = .301 | .628, improvement +.477 | **PASS** |

## User-requested failed-gate retries

No Kaggle submissions were made: the experiment rules prohibit Kaggle use.
One controlled continuation was run for each failed arm, with the original
results and artifacts left unchanged.

- Mirror retry 1 continued the original best checkpoint at LR 5e-6 and seed
  17. Validation loss reached .3582 versus .3597 originally, but improvement
  flattened after two complete epochs, so the run was stopped rather than
  spending about 14 further H100-hours. ISO HOST top-1 was .608 [.508, .708]
  at counts 3 and .700 [.592, .808] at counts 6, both below the original
  .612/.724 and only +.032/+.004 over B4. Full C2 MRR was .111 HOST and .307
  EXT; pool MRR was .469 HOST and .573 EXT. The Mirror gate still failed.
- Judge retry 1 continued for three epochs at half learning rates and seed 17,
  then used the fixed-prior top-100 shortlist. Validation retrieval improved
  from .815 to .859. Full C2 MRR improved to .063 [.035, .094] HOST and .150
  [.107, .197] EXT; pool MRR was .296 [.238, .357] HOST and .431 [.367, .499]
  EXT. Both full results remained below the .125/.301 gate thresholds, so the
  Judge gate still failed.

## Models and provenance

| Artifact | Path | SHA-256 |
|---|---|---|
| Mirror best | `/mnt/weka/mbedrosian/data/enveda-casmi-2026/CASMI_Experiment_016/models/mirror/best.ckpt` | `7dbf47c4a1839a8e275b45b4a6fdc24840ecaeed038767b9ed5443344d0090b4` |
| Judge best | `/mnt/weka/mbedrosian/data/enveda-casmi-2026/CASMI_Experiment_016/models/judge/best.pt` | `c76ed55f998fb93dba2fdaf6260da5f9176c448ce6e6d324ac5f6b4201cb0225` |
| Mirror retry 1 | `/mnt/weka/mbedrosian/data/enveda-casmi-2026/CASMI_Experiment_016/models/mirror_retry1/best.ckpt` | `e9c51a2d16634099f922cc4d62e8c753dada316614619d110ecd70c533ce690a` |
| Judge retry 1 | `/mnt/weka/mbedrosian/data/enveda-casmi-2026/CASMI_Experiment_016/models/judge_retry1/best.pt` | `02bcb943c1284a08c2e37ef682ed5ea7cd429d20935fbf74a55b887cb68f6aa7` |
| Prior v1 | `/mnt/weka/mbedrosian/data/enveda-casmi-2026/CASMI_Experiment_016/models/prior_v1/prior_ltr.txt` | `6472064057dbf1563441284506355eed0ff3af5bb98bf2561b3d5e0cc79f9b8b` |
| NP-likeness proxy | `/mnt/weka/mbedrosian/data/enveda-casmi-2026/CASMI_Experiment_016/models/prior_v1/np_likeness.txt` | `c45fa28b9888b0924bd223dbc4ec8b6df234ba068cd8bae0c76dc387c6672568` |
| Fusion LTR | `/mnt/weka/mbedrosian/data/enveda-casmi-2026/CASMI_Experiment_016/models/fusion_ltr.txt` | `63904004cc6f17481cf5102bca7d96b192daf37a711c159feec2709bc52167ce` |

Mirror started from the MassSpecGym GLACIER checkpoint
`5a47cecca707d3abd5a49c7dbac99d100aa2a586d5d4f848f1e8e35140d7db11`.
Judge started from the DreaMS self-supervised checkpoint
`4b73da583a4b4e4abef4bb3ab496dc12f716ed484ea0e4066ad45d6952856fef`.
No DreaMS NIST20 head was loaded.

## Resources

- H100 use: **65.1175 GPU-hours / 150**, calculated as allocated H100 count
  times Slurm elapsed time for every completed, failed and cancelled allocation.
- Peak concurrency: **8 / 8 H100s**.
- Disk: **9,216,143,185 bytes**, or 9.216 GB decimal / 8.583 GiB, against 250 GB.
- The retry allocations added 20.4319 H100-hours: four H100s for 4:36:35
  on Mirror, four for 18:35 on Judge, and 45:15 across their evaluations.
  All GPU allocations are released and no jobs remain queued or running.

## Decision

Do not scale the standalone Mirror or Judge arms from these results. Preserve
the learned-prior shortlist plus Mirror-rank fusion path for champion
integration and validate the unexpectedly large fusion gain on additional
folds before treating .628/.705 as a generalization estimate beyond fold 0.
