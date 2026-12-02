---
name: exp030-plan-state
description: "EXP030 FINISHED 2026-11-16: N1b (F0 + N-1c at LAM .35) public .492 = new base (F0 .487 fallback, A0 third); N1 .488; V1 verbatim .099 (Rule V confirms); R1 not built (G3 fails on CAT2 6/151); 3 of 6 submissions; wt-exp030 commit 9605266"
metadata:
  node_type: memory
  type: project
  originSessionId: db70c9ff-f10e-47c9-94e0-a3c0276fa85d
  modified: 2026-11-16T12:54:47.859Z
---

EXP030 executed 2026-11-16 in one session (worktree `wt-exp030`, branch `exp/030-network-refresh-own-reranker-20261115`, last commit 9605266). Follows [[exp029-plan-state]]. Report `experiments/exp030/reports/SHORT_REPORT.md`, decisions `DECISIONS.md` 1–12, `manifests/result.json`. Data `CASMI_Experiment_030/` (1.3 GB).

**Results:** N1 (F0 + public N-1c cell, LAM .25) .488 (58422179); **N1b (LAM .35) .492 (58422208) = base by Rule N** (gap exactly .004, not a tie); F0 fallback, A0 third. V1 = mathleteutd ".492" page verbatim with its published logistic reranker: **.099** (58422548; strata predicted ~.19) → Rule V confirms. R1 (our LightGBM/logit reranker, nested CV on NPX/CAT2/NIT): OOF +.017/+.070/+.160, C +.045, but **G3 fails on CAT2** (6 of 151 base rank-1 lost, bar 2 %) → not built. End survey: ours .492 rank 384 / 5,386. Kaggle quota 10,680 / 21,600 s (refresh 11-21).

**Reusable findings (any future local measurement of this chain):**
- The extlib / MassBank-harmonized overlay libraries contain the CAT2 query spectra (220/224 at cosine 1.0): remove held-out identities from overlay refs (`overlay_refs.py` + `assemble_strata.py`).
- The fragment check (`parallax_physical.finite`) does float() on one-element arrays: NumPy 2.5 on our nodes raises, Kaggle's converts → different lists. `replay_base.py` has a replay-only shim; with it the CPU replay reproduces a Kaggle T4 run byte for byte.
- The chain's priors (pool_popularity spectral-library / NP flags, popularity) separate proxy truths by construction (NPX/CAT2 truths have deposited spectra; Enveda-180 not-in-train truths have popularity 0); a reranker learning them may not transfer.
- NIT = 400 Enveda-180 not-in-train structures (a drug-like screening library, not NPs); F0 base MRR .393 there; run via private kernel `exp030-nit` (mirror-input trick).

**Open for the user:** select N1b + F0 by hand (Kaggle default would take N1b + N1); host 11-16: weights need training code (reads on the chain's third-party weights); team merge 12-07; account verification. Feedback rules applied: [[feedback-preflight-watchers-submit-gate]], [[feedback-run-the-defining-measurement-first]], [[feedback-survey-frontier-regularly]].
