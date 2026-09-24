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

## Diagnostics

The fresh-development R2/A failure taxonomy is dominated by answer absence
from the actual mass window (142/256); only 67 identities ranked first. The
one-view D2 check gave R2 MRR@25 of 0.28714 for A and 0.32371 for H2; all-view
was 0.29513 and 0.32479 respectively. Retrospective D1 traces identify
candidate-source eligibility as the largest exposed-cohort failure class
(114/256 development, 188/512 confirmation).

The NP non-regression check is untested because the complete exposure union
left no non-fit NP identities. The optional fixed-candidate isolation
diagnostic was not run because it cannot change the closed selection. Complete
receipts are in `manifests/core_results.json`, `manifests/d1_retrospective.json`,
`manifests/d2_one_view.json`, and `tables/`.

## Resources

Slurm accounted for 2:20:38 job-wall time; no Kaggle GPU time or submission
attempts were used. Local verification passed 110 tests and 10 subtests.
