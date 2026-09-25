# EXP006 status

2026-09-25: **complete — audit and controlled comparisons finished; public
replay correctly gated out**.

- Branch: `exp/006-baseline-audit-plan-20260925`.
- The historical EXP001 v2 checkpoint attachment has one version containing
  only `fp_model_s2.pt` (SHA-256 `d193f7...5147`). The notebook glob loaded one
  checkpoint, not an ensemble.
- The v2 notebook/source, exact rank-training archive, and public-score receipt
  were recovered. Its fitted in-process ranker and original v2 predictions/CSV
  were not archived. A version-qualified Kaggle output request returned latest
  v5 and was detected and quarantined rather than relabelled.
- Frozen controlled comparisons completed on all 256 broad and 250 exposed NP
  identities, using all views plus five anchor-preserving up-to-three-view
  draws. S reproduced frozen reference metrics within `1e-10`.
- With the fixed shared-A ranker, L adapter R2 changed broad all-view MRR by
  -0.01683 and NP all-view MRR by +0.06463. Legacy view/state handling was the
  main NP-local effect; encoder fusion was smaller; fallback ordering had zero
  MRR effect. These domain-dependent adapters do not reproduce the public gap.
- The locked two-arm replay failed its provenance/parity gate because exact L
  ranker bytes and an independent v2 output target are unavailable. No bundle
  was created, no one-arm fallback was used, and no private run or submission
  occurred.
- EXP004 confirmation remained sealed throughout.
- Jobs 288637, 288713, 288750, 288762, and 289223 are terminal. Resource use:
  2.371 H100-hours, 4.282 summed scheduled wall-hours, 18.32 GiB peak runner
  RSS, 0.126 GiB incremental private disk, zero Kaggle GPU-hours, and zero
  submissions.
- Recommendation: retain S / EXP003 shared A as the baseline. Treat the NP
  view/state result only as a lead for a new preregistered experiment.
- Final evidence: `reports/REPORT.md`, `reports/SHORT_REPORT.md`,
  `manifests/resource_receipt.json`, and the local comparison/disagreement
  tables.
- Validation passed for the scoped project plus EXP006 suite (112 tests and 10
  subtests) and for the focused EXP006 suite (4 tests); artifact consistency,
  syntax, and whitespace checks also passed. Unscoped repository discovery is
  blocked by duplicate historical test-module basenames and missing optional
  external `torch`, as recorded in the full report.
- No jobs are running and no Git remote backup is configured.
