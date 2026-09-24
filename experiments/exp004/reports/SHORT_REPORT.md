# EXP004 short report

The frozen development selection gate failed: no B10/B01/B11 challenger
improved the matched B00 refit by the required +0.005 R2 MRR@25. Confirmation
remained sealed, so no Kaggle package, notebook execution, or submission was
warranted.

On 256 fresh development identities, five-draw three-view R2 MRR@25 was A
0.29021, B00 0.31445, B10 0.31266, B01 0.31400, B11 0.31208, and frozen H2
0.32233. The three challengers beat A but were respectively -0.00179,
-0.00045, and -0.00237 below B00. All-view R2 gave the same decision.

The fresh-development R2/A failure taxonomy is dominated by answer absence
from the actual mass window (142/256); only 67 identities ranked first. The
NP non-regression check is untested because the complete exposure union left
no non-fit NP identities. The core development matrix and full gate receipt
are in `tables/development_matrix.csv` and `manifests/core_results.json`.
