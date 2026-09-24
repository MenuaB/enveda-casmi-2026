# Experiment 003 status

Status: **local gates and static Kaggle parity complete; both scientific scoring runs failed unscored and require a dynamic-input deployment repair**.

- Started: 2026-09-21 (Asia/Yerevan); development and one-time confirmation outcomes opened under the frozen protocol.
- Branch: `exp/003-shared-inference-20260921` from handoff commit `b19a550`.
- Resource use: one H100 encoder pass (2m16s), a 16s dummy pass, and private
  T4 Kaggle parity executions. The code-competition scoring runs failed before
  score generation because the submitted notebooks used a static encoder cache.
- Preflight: no running user jobs; all five historical submissions complete;
  24 TiB Weka free; pinned encoder and A/H2/U2 model hashes verified.
- Repository: no remote is configured, so local commits are not remotely backed up.
- Preserved unrelated files: `slurm-271403.out`, `slurm-271452.out`.
- Verified inputs: release files, encoder, A/H2/U2, and the 710,435-identity
  deduplicated P1 candidate pool passed their integrity checks.
- Semantic audit: all ten adduct round trips passed. The EXP002 31/254 group
  mismatch is addressed by aligned per-view filtering and fixed-ion-state fusion.
- Frozen cohorts: original 2,048 EXP002 training identities; fresh 256 development
  and 512 confirmation identities after a 3,834-identity prior-exposure union.
  No source-metadata NP identities remained after exposure exclusion, so the
  preregistered broader source/instrument-stratified cohorts are primary.
- GPU encoder: completed on one H100 in 2m16s; 2,088/2,304 groups retained a
  usable shared encoder representation. Dummy encoder: 400/400 groups, 1.61s.
- Engineering parity: the optimized exact index preserved membership, all feature
  values, and full rank order for all 64 fixture queries (maximum feature error
  0). It measured 31 historical-versus-shared semantic changes and reduced the
  2,269.46-second reference path to 52.04 seconds (43.61x).
- A provenance-only shard-completion error was corrected in `715f1a7`; no failed
  shard is eligible for downstream use. Scheduler account/partition provenance is
  pinned in `c8afb5d`.
- Development outcome: all gates selected H2, the frozen hard-negative model.
  On the 256 untouched development identities, H2 reached R2 MRR@25 0.35130
  versus A 0.29729 and F 0.32312; confirmation was still sealed at selection.
- The repaired full 400-group runtime benchmark passed the 1,200-second indexed
  target in 732.42 seconds, preserving exact candidate membership, features, and
  ranks. Its end-to-end speedup was 1.06x because non-indexed feature work
  dominates this full fixture; the 64-query eligibility control remains 43.61x.
- Sealed confirmation selected H2 as T and passed every frozen gate on 512
  identities: R2 MRR@25 T 0.38484, A 0.35175, F 0.35418; T-A +0.03309
  (95% paired CI +0.01895 to +0.04779) and T-F +0.03066 (+0.01864 to
  +0.04500). R1 T-A was +0.00114 (-0.00881 to +0.01093). Submission is now
  permitted by the local protocol; the later exact Kaggle parity and submission
  records below complete the public-comparison procedure.
- The initial runtime-array variable failure is preserved in the ledger; the
  corrected rerun and all confirmation stages completed cleanly.
- Private, non-submitting A/H2 Kaggle notebooks and their P0/shared-semantics
  asset dataset are built locally. They hash-check the attached shared source,
  require CUDA, reject missing/empty candidate output rather than padding, and
  remain push-blocked until fixture parity is recorded.
- H2 notebook version 1 (`menoobedrosian/exp003-shared-h2-reranker`) failed
  safely because the pinned container exposed CPU-only Torch despite the T4
  allocation request. Version 2 and the first cached execution both completed
  the deployment loop (the cached job wrote its CSV after all 400 groups), but
  each then failed in an inherited EXP002-only diagnostics cell referencing an
  undefined variable. Neither artifact is accepted for parity or submission.
- The notebook builder now replaces that diagnostics cell with an EXP003
  physical-state summary and avoids the unsafe post-CUDA process fork used by
  the fragment cache. Local job `277970` completed the label-free shared H2
  dummy CSV in 887.76 seconds. Cached H2 notebook version 2 completed on a T4
  in 2,512 seconds and emitted a valid 400-row CSV, but exact rank parity failed
  for 389 rows. It is excluded from submission. The retained candidate-count
  distribution was identical, isolating the error to inherited rank-feature tie
  handling. The builder now overrides it with the stable shared 25-feature
  implementation; version 3 still failed exact parity for 390 rows (although
  all top-1 outputs matched). The builder is now refactored to attach and hash
  the exact local provider/reference source package plus audited row metadata,
  and to use the frozen sklearn H2 model directly rather than the inherited
  retrieval/portable path. This private asset update and one fresh
  non-submitting parity run are required before any scientific submission.
  Version 4 stopped before scoring because its source-manifest verifier lacked
  an import; version 5 repairs that isolated setup error and remains strictly
  non-submitting. Version 5 completed in 1,472 seconds but Kaggle's sklearn
  1.6 loader differed from the model's serialized 1.9 runtime, so its 388-row
  mismatch is excluded. The next package uses the already validated, label-free
  H100 dummy encoder cache and the portable frozen-model export, with exact
  runtime interface/cache-hash validation.
- Cached H2 notebook version 6 completed and passed the fail-closed deployment
  gate: all 400 molecule IDs were in exact order and every ranked SMILES list
  matched the local shared-path CSV byte-for-byte (SHA-256
  `892f548f9d17faa34a7d4bf06d5127aca074719216239521b3615d08bf8002dd`).
  The first authorized scientific scoring attempt, Kaggle ref `56488808`
  (frozen H2, kernel version 6), failed unscored. The submission UI reports
  “Notebook Threw Exception”; the prior static cache only covered the visible
  400-ID interface and cannot cover hidden scoring rows.
  A direct-file request was rejected
  by the code-competition API before submission creation; the accepted request
  used the verified kernel/version route. The preregistered A comparator remains
  fixed and will not be altered by this public result. Its local shared-path CSV
  completed in 761.94 seconds (SHA-256
  `cfa3dfe35783253a33e4c5d958937d5ee639dd02a78f6e5291c58c081414a1fd`);
  its first non-submitting notebook run stopped before scoring because the
  pre-existing Kaggle model attachment lacked the frozen author model. The
  exact verified model was added to the private deployment asset dataset. Its
  second non-submitting run completed but incorrectly reused H2's inherited
  portable-model payload, yielding H2's CSV and failing A parity for 396 rows.
  That artifact is excluded. The rebuilt package now regenerates the portable
  payload from the hash-checked frozen model separately for each arm; a fresh A
  parity run passed at version 3: all 400 ranked SMILES lists matched local A
  byte-for-byte (SHA-256
  `cfa3dfe35783253a33e4c5d958937d5ee639dd02a78f6e5291c58c081414a1fd`).
  The second preregistered scientific scoring attempt, Kaggle ref `56499331`
  (frozen A, kernel version 3), failed for the same reason and is unscored.
  As with H2, Kaggle rejected a full
  local path before submission creation; the successful request used the
  verified kernel output filename and version.
- The repaired dynamic deployments completed exact visible-fixture parity: H2
  version 9 and A version 4 each regenerated encoder logits from supplied rows
  in global batches instead of relying on a fixed ID cache. Both
  preregistered scoring submissions completed successfully: H2 ref `56516507`
  scored 0.271, and A ref `56516531` scored 0.278. H2 is 0.007 below the
  matched shared-path author control on the public score; this descriptive
  outcome provides no paired hidden-score interval.
