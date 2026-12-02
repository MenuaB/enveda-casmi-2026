---
name: exp025-sync-and-noh-state
description: "EXP025 FINISHED 2026-10-30 — A0 = busyaprime .477 notebook reproduced = new base; NOH third-engine fix passes BENCH but loses publicly; worktree, job/submission ids, what is left"
metadata:
  node_type: memory
  type: project
  originSessionId: 83962f8a-8160-433e-b63a-70147356f768
  modified: 2026-10-30T01:01:25.172Z
---

EXP025 worktree `/mnt/weka/mbedrosian/code/enveda-casmi-2026/wt-exp025` (branch `exp/025-sync-and-noh-retrieval-20261029`, from exp/024). Data `/mnt/weka/mbedrosian/data/enveda-casmi-2026/CASMI_Experiment_025/`. Status log `experiments/exp025/STATUS.md`.

**Public scores (Kaggle):** A0 .477 (57773927, `menoobedrosian/exp025-a0` v2) = new base (rule A: >= .470), B0 .463 = fallback; NOH probe .075 (57771265: B0's credit on molecules without [M+H]+, 16% of its score; Part D bound <= .005 fails); A0N (NOH-FP K25 W3 1.0) .468; A0M (NOH-MIR W3 2.0) .464; A0V1 (W3 .5) .471 (57783797), A0V2 (W3 2.0) .461 (57787313): FP-arm dose-response W3 0/.5/1/2 = .477/.471/.468/.461.

**Why:** BENCH half C said NOH-FP +.0192 [+.0084, +.0321] on NH4_WL + NEG_ONLY (HAS_H byte-unchanged, no harm), yet the hidden public score fell -.009 / -.013 (about 1-2 molecules). BENCH cannot evaluate the neural layer (checkpoint trained on all train.parquet identities, incl. BENCH truths), so BENCH acceptance does not transfer. Taxonomy (committed before any fix): 78% of no-[M+H]+ losses are "E" (truth in a source and the formula hypotheses but outside the candidate set the forward models score), W 0, S 7.8%, F 2.4%.

**How to apply:** build on A0, not B0; do not retry NOH-style third engines without a hidden-like instrument that includes the neural layer; one Kaggle hidden rerun of A0 takes ~4.5 h submission-to-score, commit with fast path ~5-15 min, quota 9,204 of 21.6k s used (refresh 2026-10-31 00:00 UTC); 6 submissions used; B0N insurance arm built but never pushed; all docs/report/result.json written. Related: [[exp024-frontier-refresh-state]], [[exp020-mirror-first-state]], [[cluster-and-env-notes]].
