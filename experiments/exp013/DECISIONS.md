# EXP013 decisions — 2026-10-04

- Keep the successful .393 full pipeline and test one upstream search limit.
  Do not credit individual EXP012 components without causal evidence or reopen
  the failed EXP010/011 scorers. Whole-system upgrades in EXP008/012 worked.
- Enumerate full native fingerprints across the existing 10-ppm mass window.
  No natural-product filter, new catalog or extra learned score is needed.
- Preserve S0's mean/std to hold existing candidate scores fixed relative to
  popularity. Preserve raw-score gate formulas; record switches caused by newly
  discovered candidates rather than freezing away that legitimate effect.
- Share a runtime and emit an untouched parent control. Archived H100/T4 output
  differences were mainly beyond first place, but matter for MRR@25 and attribution.
- Use two predeclared scored outputs from one notebook version. No score-driven
  source switching, blend selection or tuning after the first score.
- Protect strong-library outputs. All 400 visible fixture queries take that
  branch, so unchanged visible outputs are expected and cannot disprove the
  hidden weak-library hypothesis. Use isolated enumeration and counterfactual
  routing tests with no accuracy claims, never a production metadata override.
- Stop on a measured resource limitation rather than relabeling a larger partial
  shortlist as exhaustive. CPU fingerprint work must not monopolize idle GPUs.
- User correction: all development, profiling and full rehearsals run locally.
  Zero routine Kaggle GPU rehearsal hours. Keep Kaggle only for required release
  execution and hidden scoring. Notebook quota does not impose a local-work
  wait or prove scoring unavailable; verify new GPU-version eligibility.
  Save exact release errors/resume state if blocked, without idling local work.

## Execution closure — 2026-10-04

- The exhaustive worker passed exact enumeration and the weak-route replay, but
  the paired public comparison is unscored. Do not infer hidden accuracy from
  retrieval additions or the all-protected visible fixture.
- Kaggle version 1 detected Python 3.13 incompatibility with the frozen `cp312`
  RDKit 2025.03.6 wheel. The single permitted repair retained RDKit 2025.03.6
  via a hash-pinned `cp313` wheel and changed no science.
- Kaggle accepted the repair dependency source, but version 2's hard-coded
  mount glob found no wheel. A broader mount-discovery change would require a
  third version/second implementation repair and is outside the protocol.
- Close EXP013 with zero submissions and no numeric scores. Retain EXP012 P
  `.393`; do not start EXP014 or reopen EXP010/011 tuning.

## Final scored closure — 2026-10-05

- Explicit user direction reopened execution beyond the earlier closure. The
  scientific notebook stayed frozen while dependency discovery and output-name
  packaging were repaired and revalidated locally.
- E submission 56839183 scored `.393`; P-control submission 56856390 also
  scored `.393`. E did not strictly beat either control or archived EXP012 P,
  so retain EXP012 P `.393` and close EXP013 without promotion.
- Kaggle accepted only `submission.csv`, requiring a packaging-only control
  twin derived from the same scientific source. Record this departure from the
  planned same-version pairing; do not misstate it as a scientific change.
- No score-based retry, extra scientific arm, tuning cycle or EXP014 follows.
