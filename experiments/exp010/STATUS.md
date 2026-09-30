# EXP010 status

2026-09-30 — **ACTIVE; resource ceiling expanded by explicit user instruction.**

- Parent: EXP009 G .357, submission 56675553, v4.
- Scope: one learned candidate scorer; fixed B candidates and GLACIER weights.
- Entry: [START_AGENT.md](START_AGENT.md), [PLAN.md](PLAN.md),
  [config.json](config.json), [SOURCES.md](SOURCES.md).
- Source revision for design: `45415f5`. The subsequent design commit is shown
  by `git log -1 -- experiments/exp010`.
- Execution commit chain: `c29413c`, `f663adf`, `7c50963`; the source/model
  hashes in both parent champion manifests passed preflight. XGBoost 3.1.3 is
  installed in project-local `.uv-exp010` (with a 3.13 ABI bridge to the
  already-pinned RDKit 2026.03.3 only for controller stages).
- Metadata-only cohort lock: 8,192 training, 512 development and 512
  confirmation identities. Recorded exposure union: 7,665 identities. The
  unknown EXP008 public fitted-asset memberships remain explicitly unknown.
- The apparent 25-versus-31 ranker failure in job `302593` was a basename-lookup
  error in the local harness, not a parent defect. The exact archived EXP008 B
  asset (`rank_train.npz`, SHA-256 `41ccec87…15f57f8`) has 31 columns and was
  explicitly pinned. The historical failed job remains in
  `manifests/profile_failure.json` as invalidated infrastructure evidence.
- Corrected exact-parent profiles completed on one H100: job `303265` processed
  32 metadata-selected development queries / 234 retained views in 998 seconds
  (peak RSS 6.32 GiB); job `303442` processed the 16 largest metadata view groups
  / 256 retained views in 960 seconds (peak RSS 12.80 GiB). Both loaded the
  2,539,608-spectrum library, 712,199 candidate pool, archived B rankers and
  frozen GLACIER checkpoint; B control changed zero rows and G produced normal
  non-no-op changes. Receipts and hashes are in
  `manifests/profile_completion.json`.
- The original PLAN S2 resource stop remains valid evidence: the smallest plan
  exceeded its former 24-H100-hour cap. On 2026-09-30 the user explicitly
  authorized an amendment to 80 summed H100-hours, up to four independent H100
  shards, and 60 wall-hours per job. The amended plan is committed before any
  predictive feature outcome. Shards must remain identity/regime-disjoint and
  merge under one frozen cache receipt before the one C fit.
- Under the original ceiling, PLAN S2 mandated a resource stop because
  The smallest frozen workload is 2,048 training + 512 development + 512
  confirmation identities in both R1/R2 regimes: 6,144 parent query-regimes.
  The lower measured marginal rate projects 30.467 H100-hours plus only one
  cold start; with the required 25% headroom that is 38.084 hours. The
  maximum-view stress envelope is 76.927 hours. This already exceeds the
  23.054 H100-hours remaining from the fixed 24-hour budget.
- No C feature extraction, fit, confirmation-label read, deployment, Kaggle
  notebook execution, submission or score has occurred. EXP009 G .357
  (submission 56675553) remains champion while execution resumes at
  reference-safe R1/R2 feature extraction. Do not reopen EXP001–009 or replace
  B/G assets.
- EXP001–009 stay closed; EXP004 confirmation stays sealed.
- Local Git only; no remote backup configured. Unrelated Slurm logs preserved.
