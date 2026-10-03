# EXP011 result review — 2026-10-03

**Retain EXP009 G .357; close EXP011 M .297.** Submission 56778180 completed.
Reviewed execution commit `9b6fbc1`. The saved numeric receipt, notebook SHA,
M output SHA and byte-identical G-control SHA agree. All 34 focused EXP011 and
EXP010 tests passed in this review. No model inference, fit, job or submission
was launched. The review includes CPU reconstruction from saved parent caches.

## What failed

| Evidence | G | M | Difference |
| --- | ---: | ---: | ---: |
| Public MRR@25 | .357 | .297 | -.060 |
| Exposed R1 diagnostic, 256 identities | .7561 | .5710 | -.1851 |
| Exposed R2 diagnostic, same 256 identities | .6790 | .5488 | -.1303 |

The combined 512 query-regime records are 256 unique identities, not 512
independent molecules. M improved 44 and worsened 163 records. It displaced
114 of G's 315 correct first-place answers (36.2%). Coverage@25 changed little,
from 472/512 to 470/512; correct identities were mostly moved down, not missing.

The first-32-only movement replay scored .5682, versus full M .5599 and G .7176.
Restricting the window removes only .0083 of the .1577 combined loss: most damage
comes from the ranking signal/integration inside the old prefix. Deeper movement
rescued two zero-credit answers and lost four. This does not demonstrate that
deeper candidate search is generally useless.

Source slices are informative but not independent confirmation: enveda-180 had
0 improvements/54 worsenings/34 ties, and pluskal_ms2 had 0/43/47. GNPS had
16/12/44, so MIST is not uniformly useless. Source/instrument counts overlap;
do not sum instrument rows or assume hidden data share these proportions.

The executor followed the fixed .40 G/.60 MIST policy. The design gave an
unvalidated signal enough authority to reverse correct G answers. This was a
design risk that materialized, not evidence that the agent failed to execute.
The result rejects this frozen H+-only integration, not every MIST checkpoint,
all pretrained representations, or every possible combination. That distinction
does not justify another weight search or MIST correction submission.

## Reporting qualification: oracle is broader than deployable support

The reported .9267726 oracle is reproduced, but `run_diagnostics.py` moves the
answer through selected formula groups even when a query has no valid H+ view.
Of 120 no-H/fallback records, 52 receive oracle improvements although the arm
must preserve G. Removing only that impossible gain lowers the upper bound to
**.8497036**, still above G .7175749. It remains an optimistic structural bound:
prediction/fingerprint failures and the fixed fusion rule may constrain it further.

Call .9268 the **formula-position structural oracle**, not achievable headroom
for the submitted arm. This reporting issue does not invalidate M's measured
score or require rerunning the experiment. Reconstruction values, input hashes
and test command are saved in `../manifests/result_review_20261003.json`.

The focused checks are not a proof of complete native training-preprocessing
parity. The adapter applies native subformula assignment/test featurization to
parent-prepared views rather than the complete upstream raw-file ingestion path.
No consequential defect in the submitted rank-position arithmetic was found.

## What EXP001–011 collectively support

- EXP001: catalog supply and analogue evidence mattered in that older pipeline.
- EXP002–006: small local rerankers/routers repeatedly failed to establish a
  better competition system; preserve useful infrastructure and close recipes.
- EXP007: never executed; no result to cite.
- EXP008: replacing the complete baseline with a stronger reproducible public
  pipeline reached .341. This was a productive direction.
- EXP009: frozen fragmentation evidence reached .357; adaptation .353.
- EXP010: corrected/refitted scorer .294 despite positive local diagnostics.
- EXP011: frozen MIST .297 with strongly negative local and public evidence.

Do not conclude that local diagnostics never matter: EXP010 showed positive
local results were insufficient; EXP011 shows severe broad regressions remain
useful negative evidence. Future protocols should allow a clear, preregistered
catastrophic-regression stop while still accepting mixed or modest proxy results.

## Next investment recommendation

The public leader remained .471 when checked through the authenticated API on
October 3, a .114 gap from G. Recommend a **stronger complete-baseline reproduction
sprint**, followed by targeted improvements to the reproduced system. Do not
automatically select another isolated model or declare catalog absence the new
bottleneck: this diagnostic has high local candidate coverage and cannot reveal
hidden-test catalog coverage.

Two newly inspected public sources provide concrete leads:

- [Wang v29](https://www.kaggle.com/code/wangpenghua/casmi26-v29-fusion-pop-glmh)
  describes a .415 result using two engines, a broad PubChem candidate channel,
  popularity priors and forward models. The author explicitly says the scored
  version used private popularity arrays and this copy substitutes public arrays,
  with equivalence claimed only from their local check. Thus .415 is **reported,
  not our verified reproduction score**.
- [v4b public notebook](https://www.kaggle.com/code/huseyinemreaksoy/casmi26-sub-v4b-0-409-on-the-public)
  reports .409 and exposes the complete multi-engine/candidate-supply integration.
  Again this is an author claim, not a score measured by us.

Both source notebooks and input manifests downloaded successfully during this
read-only review; their listed input assets were not yet acquired or eligibility-
checked. Next execution should pin one coherent runnable source, verify required
assets/rules/runtime and obtain our own private scored reproduction before making
scientific changes. Prefer v29 if its public dependencies are usable; the .409
source is a concrete fallback, not a second tuning branch. Preserve G throughout.
If reproduction improves G, measure components from that stronger starting point.
No EXP012 design or execution is authorized or launched by this recommendation.
