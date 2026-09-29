# EXP009 execution decisions

## 2026-09-27 — acquisition and quota preflight

- Use the upstream commit archive for revision
  `708148c2a8eb0c32120644436fefd2fe90cd2214`. A filtered Git clone stalled
  before checkout; the exact incomplete transport is retained privately and the
  immutable archive is the bounded repair.
- Download only the official README's MassSpecGym GLACIER folder. The Dropbox
  response names `GLACIER_checkpoint.zip` and reports 181,602,669 bytes. Adjacent
  NIST checkpoints remain excluded.
- Treat Kaggle's live remaining 4.38 GPU-hours as the deployment cap even though
  EXP009's nominal cap is 12 hours. Five daily submissions are available.
- Implement the scorer as pure local functions before touching the deployment
  notebook so charged peak matching, missing evidence and supported-subsequence
  fusion can be verified independently.
- Keep shortlist K=64 unless the required local runtime pilot demonstrates that
  25% deployment headroom is unavailable; any reduction will be recorded before
  either G or T is submitted.

## 2026-09-27 — adaptation split freeze

- Use the existing documented-rule identity field and freeze validation by
  SHA-256 fraction with seed 41 before fitting.
- Exclude the full exposed broad development cohort, exposed NP cohort, and
  sealed EXP004 confirmation identity list without opening confirmation answers.
- Retain only records whose released energy unit is exactly `eV` and contains
  one numeric energy. NCE and unknown units are excluded rather than treated as
  equivalent. Explicitly map timsTOF/TOF names to the checkpoint's QTOF family;
  retain Orbitrap and IT-FT families only where the acquisition label supports
  that mapping. Unknown instruments are excluded rather than silently mapped.

## 2026-09-29 — final selection

- Promote pretrained G version 4, submission 56675553, at .357. It improves the
  frozen B reference by .016 and exceeds adapted T by .004.
- Preserve T version 2 at .353 as evidence that the bounded full-model
  competition adaptation retained most of G's gain but did not improve it.
- Close the phase. Do not sweep the fixed fusion weight or repeat the same
  adaptation recipe. Any later adaptation must use a fresh molecule-disjoint
  evaluation and a materially different, more conservative or ranking-aware fit.
