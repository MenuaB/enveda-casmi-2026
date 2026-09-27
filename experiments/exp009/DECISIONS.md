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

