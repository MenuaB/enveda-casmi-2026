# EXP013 status

- **Complete 2026-10-05: scored tie, no promotion.** E submission 56839183 and
  P-control submission 56856390 both scored `.393`. E therefore failed the
  strict requirement to beat both contemporaneous P-control and archived
  EXP012 P `.393`; retain EXP012. Scientific notebook
  `ae501819...07795a` and packaging-only control twin `f15716d2...32c293` both
  passed exact local and Kaggle component-health validation. Final validation:
  18 focused tests; 197 passed, one skipped and ten subtests in the owned suite.
  No monitor, submission, tuning cycle or EXP014 remains. The report and final
  accounting are in `reports/SHORT_REPORT.md` and `manifests/`.

- **P-control ready for scored release 2026-10-05.** Exact pinned-asset local
  rehearsal job 311882 completed in 58:18 with notebook
  `f15716d2...32c293`: 216/216 frozen assets verified, both native forward
  components healthy, all 400 fixture queries protected, and the required
  `submission.csv` alias exactly matched frozen P-control SHA-256
  `7ec17cf7...9af0ed`. Control version 2 can now be created from this unchanged
  package.

- **Scoring update 2026-10-05:** E submission 56839183 scored `.393`. Kaggle's
  endpoint rejected `submission_parent_control.csv` because this competition
  requires the literal filename `submission.csv`. A packaging-only control twin
  was derived append-only from scientific notebook `ae501819...07795a`; it
  preserves both outputs and aliases frozen P-control to the required filename.
  Control version 1 then failed asset verification because the public popularity
  dataset was revised after E's version was created. The exact 2.6 GiB parent
  asset is now preserved as private dataset
  `menoobedrosian/exp013-pinned-popularity-prior-v1`; control notebook
  `f15716d2...32c293` changes only that mount route and the required output
  alias. A fresh exact local rehearsal precedes control version 2. No
  score-dependent scientific change was made.

- **Reopened 2026-10-04 by explicit user direction.** Scientific settings stay
  frozen. Version 3 passed dependency mount discovery, completed all parent
  work, then exposed a Python 3.13-only `ICE_PKG` initialization-order error
  before forward inference. Zero submissions were spent. Notebook
  `ae501819...07795a` now resolves that package locally inside the dependency
  helper; the exact branch independently installed and imported pinned RDKit
  2025.03.6. Exact full local rehearsal job 311433 completed in 1:13:17 with all
  required components healthy and P/E identical at SHA-256
  `296f2f02...47a658`. Notebook `ae501819...07795a` is cleared for version 4.
  Earlier closure entries below are historical until paired terminal scores are
  available.

- **Closed 2026-10-04: locally validated, unscored platform failure.** EXP012 P
  `.393` / submission 56813229 remains champion; EXP009 G `.357` remains the
  simpler historical fallback. No EXP014 or tuning cycle started.
- Final exact notebook SHA-256:
  `0c8deeef442b9f111796538debba94b97e65237a5fcab04596153f2e553835ea`.
  Exact 400-query local rehearsal job 311164 completed in 1:02:17 with all
  components healthy. All 400 queries were protected and P/E output hashes were
  identical at `4bd117d3...367d08`, as required.
- Independent 32-query exhaustive profile: 673,833/673,839 rows full-scored,
  six explicit native failures, 511,585 outside S0, 12 changed external lists,
  40 added top-25 identities, 122.777 seconds wall. Test-only `.899`/`.900`
  replay exercised E-only ICEBERG/GLACIER and exact protected equality.
- Kaggle kernel 137033730 versions 1 and 2 ended `ERROR` before submission.
  Version 1 exposed Python 3.13 versus the frozen `cp312` forward RDKit wheel.
  The one permitted repair supplied the identical 2025.03.6 `cp313` wheel, but
  version 2 could not find its accepted dataset mount using the frozen path
  pattern. Zero competition submissions and zero hidden-scoring hours.
- Final tests: 17 focused; 196 passed, one skipped and ten subtests in the owned
  suite. Local resources: 3.4708 H100-hours, 12.5895 actual CPU-hours, 7.138 GiB
  private tree and 0.0336 GiB new download.
- Report: `experiments/exp013/reports/SHORT_REPORT.md`. Result and exact failure
  provenance: `experiments/exp013/manifests/`.
