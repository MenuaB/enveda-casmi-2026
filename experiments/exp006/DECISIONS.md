# EXP006 decisions

## 2026-09-25 — close the checkpoint-ensemble lead

The exact v2 metadata attaches `prvsiyan/casmi26-fp-model-best`. Kaggle exposes
only dataset version 1; its sole file is `fp_model_s2.pt`, hash-identical to the
local pinned checkpoint. Requests for versions 2 and 3 return 404. Therefore the
v2 glob resolved one checkpoint. No encoder-count restoration arm is permitted;
the verified fusion difference is tested instead.

## 2026-09-25 — do not call the later author model the historical L ranker

The v2 notebook fit `rank_train.npz` at runtime with automatic early stopping
and no random state, then emitted only a CSV. The later `author_derived.joblib`
disabled early stopping and fixed seed 20260918. It is the pinned S ranker and a
safe common ranker for local attribution, but not byte evidence for L. L's local
adapter is explicitly named and the matched public replay gate fails closed.

## 2026-09-25 — freeze three independent restorations

Before opening new outcomes, select legacy encoder fusion, legacy all-view
physical-state admission, and legacy fallback-before-source-filter ordering.
Each starts from S and keeps S A ranker bytes fixed. Only S and the combined
L-labelled evaluation adapter receive five-draw diagnostics; restoration-arm
stress runs are omitted under the preregistered optional-work rule.

2026-09-25, before execution:

- Investigate the historical baseline gap before another ranking intervention.
  EXP004/005 negative results remain closed.
- Code-level checkpoint discovery differs, but actual execution membership is
  unverified. Require runtime/immutable-asset evidence before an ensemble claim.
- Separate native deployment replay from local exclusion-controlled adapters.
  Do not restore held-out-answer leakage to recreate a historical code path.
- Freeze at most three source-driven one-component restorations; keep shared A
  fixed, with no combined-arm or threshold search. Report untested interactions.
- Only two named historical baselines can be submitted. Their replay requires
  provenance, local diagnostics and parity, not a local superiority result.
  New restoration variants require a future fresh validation protocol.
- Permit at most one deterministic historical ranker reconstruction if its
  frozen artifact cannot be recovered; require exact archived inputs and parity.
- The current task writes instructions only. No experiment jobs are launched.
