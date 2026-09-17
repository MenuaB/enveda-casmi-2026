# Experiment 002 execution record

## Current result: restricted pilot only, not a completed EXP002 result

Execution started from `d30dd2f` on branch `exp/002-p1-ranker-20260917`.
All immutable release and audit inputs were rehashed successfully. A new
identity-disjoint split contains 2,048 training, 256 development, and 512
sealed confirmation identities after excluding 1,018 historical selected query
identities. The fixed P1 catalog has 710,435 deduplicated identities and
retains the exact 436,389-entry deployed COCONUT asset; no P2 data was added.

The new isolated runner saved real CPU HGB pilot models:

| Arm | Trainable identities | Positive rows | Negative rows | Model SHA-256 |
| --- | ---: | ---: | ---: | --- |
| U uniform | 33 | 33 | 489 | `6ba614fffa3cd3defd5c56afe2999564e267604ed31ea42f339ccf5c8b49d1b6` |
| H hard negative | 33 | 33 | 489 | `4be0e3d923ac7960307b32ac46e6b37a4f9696cc2ba11a80c84b81010c8eb10c` |

On the frozen 64-identity development smoke subset, candidate-answer survival
was 13/64. Overall MRR@25 was 0.05590049 for raw fingerprint F, 0.05556942
for U, and 0.05759783 for H.

These numbers are not a scientific ranking comparison and do not open
confirmation. The pilot provider populated only frozen-fingerprint-relative
positions of the 25-column schema using a deterministic engineering proxy;
direct-library, analogue, fragmentation, actual frozen-encoder inference, and
the required R1/R2 spectral exclusion implementation are absent. Therefore the
selection gate fails closed, no model is frozen for deployment, no Kaggle
package was produced, and no submission was made.

Artifacts are in
`/mnt/weka/mbedrosian/data/enveda-casmi-2026/CASMI_Experiment_002/{splits,features,models,evaluations}`;
the tracked manifests are `manifests/exp002/{inputs_verified,splits,assets,feature_schema,training,pilot_evaluation}.json`.

No Slurm/GPU allocation, external download, Kaggle dataset/notebook run, or
competition submission was consumed. The repository-owned suite passed: 88
tests and 10 subtests.
