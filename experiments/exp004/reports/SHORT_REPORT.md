# EXP004 short report

## Outcome

EXP004 is complete. The frozen development selection gate failed: no
B10/B01/B11 challenger improved the matched B00 refit by the required +0.005
R2 MRR@25. Confirmation therefore stayed sealed, and no Kaggle package,
notebook execution, competition submission, or public score was warranted.

## Factorial result

On 256 fresh development identities, five-draw three-view R2 MRR@25 was A
0.29021, B00 0.31445, B10 0.31266, B01 0.31400, B11 0.31208, and frozen H2
0.32233. The selectable arms beat A but were -0.00179 (B10), -0.00045 (B01),
and -0.00237 (B11) below B00. All-view R2 gave the same decision.

## Corrected diagnostics

The former 142/256 “mass-window absence” attribution was wrong: all 142 are
answer exclusions under the frozen candidate-source rule. There are 6 true
mass-window misses and 14 true encoder/view failures; A has 67 rank-1 hits.
The correction does not affect any score, model, gate, or selection decision.

All 250 canonical `enveda-np-examples` identities were previously exposed but
have zero overlap with the project training assignment, so they were eligible
for a strictly diagnostic frozen-model evaluation. Three-view R2 MRR@25 was A
0.64307, B00 0.61095, B10 0.60667, B01 0.61219, B11 0.61610, H2 0.65268.

Primary paired factorial effects (five three-view R2; 5,000 identity bootstrap
resamples) are all near zero: average mining -0.00185 [-0.00457, 0.00023],
average agreement -0.00051 [-0.00648, 0.00466], and interaction -0.00013
[-0.00554, 0.00454]. Complete receipts are in `manifests/wrapup/` and
`tables/wrapup/`.

## Resources

Wrap-up used 1:27:18 job-wall (1:24:20 H100 and 2:58 CPU), within its 2-H100
hour and 8-wall-hour caps. No Kaggle use or submission occurred.
