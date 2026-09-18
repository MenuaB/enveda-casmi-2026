# Experiment 002 status

## Wrap-up profiler repair, 2026-09-18

- Repaired the failed profiler scaffold before any profiling measurement: generated
  runtime code now explicitly selects only notebook code cells, validates those
  cell types, and compiles the generated module before import. The dummy test
  path is resolved from the data manifest rather than inferred from the train
  release directory.
- The compile-only check completed from the pinned `e169831` notebook at
  `/mnt/weka/mbedrosian/data/enveda-casmi-2026/CASMI_Experiment_002/wrapup/compile-local-3937028/`.
  It loaded the portable scorer definitions only; it did not run pool construction,
  reference loading, query inference, a Kaggle notebook, or a submission.
- Candidate-pool cache provenance now includes the baseline notebook, train-release,
  deployed COCONUT fingerprint/mass/metadata/bit-index, and model-environment hashes.
- CPU profile job 271930 completed in 6:03 (8 allocated CPUs; maximum RSS
  23.75 GiB). It built the 712,199-entry candidate pool in 182 s, loaded the
  reference data in 12.3 s, and profiled 16 deterministic dummy query groups.
  Stage totals were direct 8.43 s, analogue 63.69 s, fragmentation 8.01 s,
  encoder 1.62 s, feature construction 0.20 s, and portable HGB scoring
  70.81 s. This is runtime evidence only, not accuracy evidence.
- A compiled portable HGB scorer was then checked on the same fixture (job
  271933, 1:46, 8 CPUs): baseline scoring took 78.84 s and compiled scoring
  took 0.0422 s after a 2.04 s compile. Candidate membership and complete rank
  order matched exactly for every query; maximum probability difference was
  1.39e-17. This remains a local acceleration control, not a notebook change.
- The configured 64-query fixture completed in job 271934 (16:21, 8 CPUs;
  maximum RSS 23.02 GiB). Preserved-stage totals were direct 8.75 s, analogue
  445.17 s, fragmentation 43.94 s, CPU encoder 104.53 s, feature construction
  2.99 s, and portable HGB scoring 323.97 s. The profile fixture SHA-256 is
  `8b6cac42f4084e7dd4c10c90eee48382dee365a6a10404b52b11f1cd0159e999`.
- The compiled scorer then passed the required 64-query parity check in job
  271937 (4:42, 8 CPUs; maximum RSS 0.93 GiB): 263.28 s preserved scorer versus
  0.131 s compiled scorer after a 2.56 s compile; exact candidate membership
  and complete rank order for all 64 queries; maximum probability difference
  1.39e-17. The acceleration is reproducibly validated locally, but no new
  notebook, Kaggle execution, or submission has been created.
- Development-only adduct audit job 271944 completed in 24 seconds (8 CPUs;
  maximum RSS 2.09 GiB). Of 256 development groups / 1,538 views, 254 groups
  were notebook-supported but only 223 would be accepted by the local provider:
  **31 groups** are rejected because the local provider requires every view to
  convert. Four groups contain a mixture of notebook-supported and unsupported
  views. The dummy test fixture is exclusively timsTOF and contains seven
  adducts, all present in its rows: [M+H]+ (959), [M-H]- (193),
  [M+CH2O2-H]- (31), [M+Na]+ (22), [M+NH4]+ (4), [M+Cl]- (2), [M+K]+ (2).
  This is a measured semantic mismatch, not a validated leaderboard fix.

## Preregistered scored submission 2 — compiled output-preserving control

- Question/comparator: measure whether compiling only the portable HGB traversal
  improves visible execution time relative to `menoobedrosian/exp002-p1-frozen-trained-reranker`
  version 7 / submission 56326260 (public MRR@25 0.265), without changing model,
  candidates, features or rank semantics.
- Artifact: private notebook `menoobedrosian/exp002-wrap-up-compiled-frozen-reranker`,
  source SHA-256 `8bd170c1ca33e2adb889d69fb3c2a6e8161f51e94a3f88147d722afe5d5e1b7a`,
  metadata SHA-256 `32e4a58c1dd290e8e305c98b4b0a729ff90dfda9ec4613b878bfe4fba23043d0`.
  It preserves model SHA-256 `965f1f8005fbe293d86e404ea70abff698a93008218eb2b02fbf84c5a81fec97`.
- Engineering gate: compiled-versus-preserved 64-query fixture has exact candidate
  membership/ranks and maximum probability difference 1.39e-17. It requests the
  verified CLI accelerator ID `NvidiaTeslaT4`; expected stop conditions are absent
  CUDA availability, asset/hash failure, schema failure, or invalid submission CSV.
- This is the first of at most two additional scored submissions. It does not
  resolve or conceal the separately recorded adduct semantic difference.
- Kaggle accepted version 1 and started it with the requested `NvidiaTeslaT4`
  accelerator. The server-issued notebook URL/slug, rather than the pre-push
  metadata slug, is the canonical identity for subsequent status/output/submit
  commands.
- Kaggle version 1 completed successfully in 3,333 seconds. It produced the
  expected 400-row, two-column output with no missing values; its SHA-256 is
  `a79c96c8de74f4984dcf4a90e8c8925a2e077523a60b35fbe127a37a4b82bc71`, exactly
  matching frozen v7. The unaccelerated CPU fingerprint ensemble was reported
  in the logs, and the remaining elapsed time was dominated by query-level
  analogue retrieval, not the compiled scorer.
- Submission **56332375** was created from this exact notebook version at
  2026-09-18T14:22:29Z with the preregistered control description. It completed
  with public MRR@25 **0.265**, exactly matching submission 56326260 as expected
  from the identical output hash. Required local tests: `91 passed, 10 subtests
  passed`.

## Wrap-up handoff, 2026-09-18

- Original submission 56326260 is now COMPLETE, public score **0.265**; the
  pending statements below are the historical status at original handoff.
- The user authorized runtime/parity wrap-up and additional scientific
  submissions, then requested instructions for another agent instead of further
  execution in this task. See `docs/EXP002_WRAPUP_HANDOFF.md` for the full brief.
- Branch: `exp/002-wrapup-runtime-parity-20260918`. Protocol commit `9aa076d`;
  initial profiler scaffold commit `9328430`.
- Profiler job 271926 failed after 6 seconds on 8 CPUs, before any measurements:
  Markdown cell 16 was incorrectly included in generated Python. No wrap-up job
  remains running. No additional Kaggle run or submission was made.
- Next action: repair/compile the notebook-definition extraction, verify input
  paths and cache provenance, commit, then run
  `sbatch scripts/slurm_exp002_wrapup.sh --stage profile`.
- Extension caps: 4 local GPU-hours, 12 local job-hours, 4 Kaggle GPU-hours,
  10 GiB extra artifacts, and at most two additional scored submissions. Only
  the failed 6-second CPU allocation has been consumed so far.

## Original completion record

- Historical status at original completion: local work was complete and the
  original Kaggle submission awaited scoring. The final scored outcomes are
  recorded above.
- Scope honoured: fixed existing P1 catalog; no P0/P1/P2 catalog study, no encoder fine-tuning, and no use of the RTX A6000. The frozen-encoder logits stages used H100 allocations; feature construction, model fitting and evaluations used CPU-only Slurm jobs.
- Split: 2,048 training, 256 development and 512 confirmation identities. Confirmation was opened only after the development selection was frozen.
- Model: a real 25-feature `HistGradientBoostingClassifier` hard-negative reranker, saved at `/mnt/weka/mbedrosian/data/enveda-casmi-2026/CASMI_Experiment_002/models/full_hard_negative.joblib` (SHA-256 `965f1f8005fbe293d86e404ea70abff698a93008218eb2b02fbf84c5a81fec97`). It trained on 33,150 rows: 1,580 positives and 31,570 negatives from 790 identities / 1,580 query regimes.
- Development selected hard-negative. Confirmation passed every predefined integrity, R1, R2, paired-confidence and runtime gate. On confirmation R2 it achieved MRR@25 0.390111 versus 0.371140 raw fingerprint and 0.351652 author-derived; paired deltas were +0.018971 (95% lower 0.008687) and +0.038459 (lower 0.024712), respectively. Candidate-answer survival was 232/512.
- Deployment package: private Kaggle notebook `menoobedrosian/exp002-p1-frozen-trained-reranker`, version 7, completed. The 400-row output matched the sample ID order/schema, has 1--25 nonempty SMILES per row, zero `CCO` fallbacks, and SHA-256 `a79c96c8de74f4984dcf4a90e8c8925a2e077523a60b35fbe127a37a4b82bc71`. Its portable numerical HGB scorer was verified locally against the fitted sklearn model to maximum absolute probability error `1.0842021724855044e-19`.
- Original submission: ID `56326260`, created 2026-09-18 09:10:24 UTC; final
  public MRR@25 **0.265**. The later compiled control is a byte-identical output
  and also scored 0.265; it is recorded above rather than treated as a second
  model result.
- Verification: `91 passed, 10 subtests passed` with `.venv/bin/python -m pytest -q tests`.

See `reports/EXP002_REPORT.md` and `manifests/exp002/` for exact gate evidence and hashes.
