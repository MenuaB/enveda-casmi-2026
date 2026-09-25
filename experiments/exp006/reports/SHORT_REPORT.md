# EXP006 short report

The historical `.296` notebook did **not** run a checkpoint ensemble. Its exact
attached checkpoint dataset has one version and one file, `fp_model_s2.pt`, the
same checkpoint used by shared A. The provisional checkpoint-count explanation
is therefore closed.

The local result is domain-dependent. With the frozen S A ranker in every arm,
the combined L evaluation adapter lost **−.01683** broad all-view R2 MRR@25
(95% descriptive interval **[−.03782, +.00141]**) but gained **+.06463** on NP
R2 (**[+.03428, +.09576]**). Legacy all-view physical-state handling produced
most of the NP effect (+.04909); legacy encoder fusion added +.02735 by itself.
Fallback-before-source-filter ordering changed no MRR in either cohort. The
five-draw diagnostic preserved the reversal: broad R2 −.00054, NP R2 +.05425.

This does not reproduce or explain the historical public +.018. L's fitted
in-notebook ranker bytes and v2 prediction CSV were never archived; its fit used
automatic early stopping with no random seed. Kaggle's version-qualified output
command silently returned latest v5, which was detected and not relabelled v2.
Without an independent L parity target, the two-arm replay gate failed and no
notebook was packaged or submitted.

Recommendation: retain **S / shared A** as the baseline. It is byte-pinned,
dynamic-input validated, and more stable on the broad cohort. The NP-local view
result is a strong lead for a future preregistered fresh experiment, not a basis
to promote L or a restoration arm.

Resources: 2.371 H100-hours, 4.282 summed scheduled job-wall-hours, 18.32 GiB
peak runner RSS, 0.126 GiB incremental private disk, zero Kaggle GPU-hours and
zero submissions. EXP004 confirmation remained sealed.
