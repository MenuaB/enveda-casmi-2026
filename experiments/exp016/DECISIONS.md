# EXP016 decisions

## D-001 — fold and artifact isolation

All training and reported evaluation are on C2 fold 0, as requested. Every
fitted component must call `H.view("C2", 0).audit()` before selecting rows and
may use only `view.train_spectra_mask()`. EXP016 writes to
`/mnt/weka/mbedrosian/data/enveda-casmi-2026/CASMI_Experiment_016`; immutable
EXP015 data products are referenced or symlinked, never overwritten.

## D-002 — ISO v1.1 decoys

For each query, select 15 highest-B1-score same-formula decoys, then sample 15
additional same-formula decoys uniformly without replacement from the
remainder using the panel seed. This removes B2/B3 self-selection bias while
keeping half the panel deliberately difficult for the fixed prior. The panel
is rebuilt for fold 0 only and every baseline is rescored on exactly that
frozen panel.

## D-003 — resource accounting

GPU-hours are allocated H100 count multiplied by Slurm elapsed time, including
failed jobs. Disk is the apparent size under the EXP016 large-artifact root.
Jobs will not be submitted if their requested time could carry cumulative use
past 150 H100-hours, and artifacts will be checked before each new stage.

## D-004 — model environments and checkpoint provenance

Arm A uses only the MassSpecGym GLACIER checkpoint inherited from EXP009.
Arm B uses only the DreaMS self-supervised checkpoint from Zenodo 10997887;
no NIST20 head is loaded. The cloned EXP016 environment pins
`pytorch-lightning==2.5.6`, required only to instantiate the upstream DreaMS
class. The first Judge allocation failed before model construction because
that import was absent. A second allocation exposed that the copied `torchrun`
entry point retained EXP015's interpreter in its shebang. Both failures are
counted in GPU usage; the repaired launcher is the explicit EXP016 interpreter
plus `-m torch.distributed.run`, and the same prescribed run was requeued only
after 97.95M-parameter checkpoint-load and end-to-end forward smoke tests.

The repaired launcher reached the first CUDA forward pass and exposed an
upstream DreaMS/Lightning interaction: its private normalizer constructed a
constant using a stale `LightningModule.device` value when DreaMS was moved as
a child module. EXP016 overrides only that helper so device and dtype come
from the input spectrum. A one-batch CUDA forward/backward smoke test is a
hard dependency of the final training allocation.

The first fully running training attempt produced a non-finite loss. A scan of
the frozen fold-disjoint training set found 1,683 of 1,571,325 selected spectra
with missing precursor m/z (peak arrays and intensities were finite). The
single prescribed Judge was resumed after making spectrum construction use
the highest retained fragment m/z only for these invalid precursor values,
adding an explicit non-finite-loss abort, and passing an exact CUDA
forward/backward smoke on an affected real spectrum. No examples were added,
removed, or moved across folds.

## D-005 — fusion freeze and post-run audit

Fusion was fitted once on the pre-frozen learned-prior top-100 candidate table:
500 fold-internal queries (434 with the truth in the shortlist) and 2,420 fold-0
evaluation queries. Evaluation shortlist recall was 94.6694%. No candidate or
feature set was changed after observing an arm result.

Because the fusion uplift was unusually large, a read-only post-run audit
checked all 2,920 query rows. Query IDs were unique; fold-internal and fold-0
evaluation sets shared zero structure indices and zero truth keys; label counts
exactly matched `truth_in_shortlist`; and there were no duplicate query/candidate
keys. On the exact frozen evaluation shortlists, Mirror alone had raw MRR
.569/.561 (full HOST/EXT), explaining most of the fusion gain; LightGBM gain
importance was dominated by `mirror_rank01`. Judge and prior supplied
complementary features. The four-iteration fusion model was not retrained or
tuned after this audit.

## D-006 — user-requested retry after the frozen result

After the original report and manifest were committed, the user requested one
more try at the failed gates. Original checkpoints, manifests, metrics and gate
verdicts remain immutable. Mirror retry 1 is a four-epoch continuation from the
best EXP016 Mirror checkpoint at one-quarter the learning rate. Judge retry 1
is a three-epoch continuation from the best EXP016 Judge checkpoint at half the
backbone/head learning rates and uses a fixed-prior top-100 inference shortlist
instead of 1,000. Each retry uses seed 17 and writes to a separate model and
manifest path. They are retries of the two existing arms, not new arms, and no
Kaggle or NIST use is introduced.

Mirror retry 1 was stopped after two complete continuation epochs. Its best
validation loss improved only .0015 relative to the original checkpoint
(.3597 to .3582), and the second continuation epoch improved only .00036 over
the first. The frozen ISO evaluation then remained .068/.096 below the fixed
counts-3/6 gate thresholds. Continuing for the two originally budgeted epochs
was therefore not a credible gate rescue and would have consumed about 14 more
H100-hours. The saved best epoch was still evaluated on both ISO and C2.

## D-007 — v1.2 correction for global spectral-availability leakage

The 2026-10-09 result review invalidated the original fusion PASS because the
universe-level `has_spectra` field reveals held-out query structures. The
original report, result manifest, models and v1.1 artifacts remain immutable.
Harness v1.2 instead maps only spectra surviving the audited regime/fold
library mask back into the universe. That view-relative mask is the sole
spectral-availability input to the pool universe and multi-fragment candidate
rule. Prior v1 drops `has_spectra` entirely, including from its NP-likeness
proxy. All corrected models, tables, scores and manifests use separate
`*_corrected` paths. Neural checkpoints are frozen; only the explicitly
requested LightGBM prior and fusion models are refitted.

The correction confirmed the leak: corrected prior v1 fell to .004/.004 full
HOST/EXT and its recall@100 fell to .064/.182. Only 24/500 fold-internal
queries retained the truth in the top 100, so the refitted fusion is diagnostic
rather than deployable. Corrected fusion scored .024/.070 full and .079/.316
pool; its headline gate fails and the original PASS is withdrawn. The matched
SID analysis also found 11.02 versus 6.15 mean SIDs (1.79x) for spectra-bearing
structures versus exact PMID/patent-count controls, so SID remains a softer
validation bias even after removal of the direct leak.
