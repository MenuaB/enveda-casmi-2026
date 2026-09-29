# EXP010 design decisions — 2026-09-29

- Train one frozen-evidence ranker; G .357 succeeded, full-model T .353 did not
  improve it. New evidence distinguishes this from the earlier generic rankers.
- Replace G fusion inside supported positions; preserve unsupported positions
  and the tail. This removes the baseline-rank barrier without changing catalogs.
- Use one regularized pairwise tree model with development-selected tree count.
  A listwise MRR implementation is unnecessary for this first full challenger;
  selection still measures exact deployed full-list MRR.
- Use new identity partitions and explicit R1/R2 reference masks. Frozen-model
  exposure remains disclosed. NP250 stays exposed diagnostic evidence because
  fresh membership is unavailable; no impossible fresh-NP gate.
- Use source/regime balancing as a robustness design, never an inferred hidden
  mixture. Mixed proxy results do not automatically prevent a valid submission.
- Use one explicit catastrophic-loss veto; +.010 is an investment target only.
- Allow 24 local GPU-hours with cost-driven cohort downscaling; avoid a tiny
  pilot-only fit while retaining bounded compute and early submission.
- Keep K32 for the first controlled comparison. Coverage accounting determines
  whether expanded scoring or catalog recovery deserves the next investment.
- This task prepared documents/configuration only. No model/result was generated.

## Execution decision — 2026-09-30

- Closed before C fitting under the S3 hash/source/parity stop. A 32-query
  metadata-only frozen-parent runtime profile reached the exact dynamic B
  ranker interface, but its local 25-column ranker asset rejected the exact
  31-column dynamic feature matrix. Neither feature padding nor an alternate
  ranker preserves the frozen B contract, so no synthetic parity or C feature
  cache is acceptable.
- Preserve EXP009 G .357. No confirmation labels were opened, no C model was
  fitted, and no Kaggle notebook/version/submission was created.
- Next dependency is archival rather than modelling: recover the exact EXP008
  v1 ranker attachment(s), including their feature-dimension provenance and
  hashes, then restart from the profile harness. Candidate coverage has not
  been measured in this cycle because the B shortlist itself was not validly
  available.
