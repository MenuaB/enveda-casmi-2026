# EXP010 status

2026-10-02 — **CORRECTION v1 TERMINAL.** The corrected C submission **56770298**
scored **.294**. It repaired ordering, reference masking and polarity aggregation,
but remains below EXP009 G **.357**; retain G and close this scorer recipe. See
[correction report](correction_v1/REPORT.md).

2026-10-01 — **TERMINAL.** C scored **0.285** on Kaggle submission **56746372**.
EXP009 G at .357 / submission 56675553 remains the champion.

2026-10-01 review: ordering and held-out R1 masking defects were reproduced;
the 156 unsupported-record bottleneck is misleading. The
[result review](reports/RESULT_REVIEW_20261001.md) supersedes the next-investment
recommendation below. Correction is recommended, not executed; no new jobs,
fits or submissions were started by the review.

- One scientific C arm was trained, frozen, deployed and scored; no duplicate
  submissions were made.
- Frozen confirmation improved locally (+0.0444 MRR in R1 and R2), but did not
  transfer publicly. Promotion decision: retain G.
- The next investment is complementary evidence for unsupported top-32 candidates,
  with an explicit transfer check before scale-up.
- Local H100 use was 10.53 summed hours of the authorized 80; Kaggle used one
  completed notebook execution and one accepted submission.
- Report: [SHORT_REPORT.md](reports/SHORT_REPORT.md). Terminal provenance and the
  numeric score are in [live_c_v1.json](manifests/live_c_v1.json).
