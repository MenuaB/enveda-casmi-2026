# EXP010 short report

Review update, 2026-10-01: the public score below remains valid, but reproduced
ordering, regime-construction and error-accounting defects qualify the local
interpretation and supersede the proposed unsupported-candidate next investment.
Read [RESULT_REVIEW_20261001.md](RESULT_REVIEW_20261001.md) before continuing.

## Result

- Challenger C: **0.285**, Kaggle submission **56746372**.
- Incumbent G: **0.357**, submission 56675553.
- Decision: retain G. C was −0.072 public, despite valid non-no-op output on
  393/400 visible rows.

## Frozen confirmation

- R1: G 0.6299; C 0.6743; delta +0.0444 (95% [+0.0230, +0.0661]); 449/512 changed.
- R2: G 0.6299; C 0.6743; delta +0.0444 (95% [+0.0230, +0.0661]); 449/512 changed.
- The catastrophic-loss veto did not apply, so the valid C notebook was submitted
  without further model changes.

## Candidate coverage and next investment

- Across development plus confirmation (2,048 query-regimes), losses were: 156
  unsupported-inside-top32, 82 mass-filter losses, 62 outside-top32 and 38 absent
  catalog answers.
- Next investment: a complementary candidate representation/evidence path for the
  156 unsupported top-32 candidates, with an explicit domain-transfer check before
  any scale-up. Expanding C alone is not justified by the public regression.

## Resources and reproducibility

- Local H100 use: **10.53 summed hours** of the authorized 80, including profiles,
  failed extraction repairs, four final extraction shards and four G-order repairs.
- Kaggle: one completed C notebook execution (~67 minutes), one accepted
  submission and one pre-execution notebook-size repair. No quota was spent on
  duplicate scientific submissions.
- Selected prefix: 500 trees; model SHA-256
  `87077bfe7995d9704eeb5b95372c627b2bd967872a67aab9c409c26cfe2b6f6e`.
- Private notebook v1 and its ranker dataset validated successfully before submit.
