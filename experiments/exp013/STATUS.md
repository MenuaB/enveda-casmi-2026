# EXP013 status

- **Reopened 2026-10-04 by explicit user direction.** The prior repair cap is
  superseded for a packaging-only mount-discovery fix; scientific settings stay
  frozen. Notebook SHA-256 is now `b63ca4ac...47d8be`. Its exact CPython 3.13
  dependency branch found, hash-verified, installed and imported RDKit
  2025.03.6 locally. Exact full local rehearsal job 311283 completed in 1:33:46:
  all 400 queries protected, all required components healthy, P/E identical at
  SHA-256 `296f2f02...47a658`. The same notebook is cleared for a new Kaggle
  version. The earlier closure below is historical until this run reaches paired
  terminal scores or a new terminal failure.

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
