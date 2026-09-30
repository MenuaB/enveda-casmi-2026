# EXP010 status

2026-09-30 — **ACTIVE; corrected frozen B/G profile running.**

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
- All owned profile jobs are terminal. Jobs `302587` and `302589` failed before
  model loading due to local harness ABI/setup repairs. Job `302591` reached
  the parent input interface but exposed missing private-asset binding. The
  final job `302593` loaded the frozen 2,539,608-spectrum library, 712,199
  candidate pool, both pinned FP weights, and reached the ranker prediction
  call after 315 seconds on one H100 (peak RSS 7.25 GiB).
- Terminal blocker: the locally pinned public ranker training asset is
  25-feature, but the exact EXP008 dynamic B path produced a 31-feature matrix
  at the `prvsiyan` ranker call. Scikit-learn rejected it rather than silently
  padding/truncating: `X has 31 features, but HistGradientBoostingClassifier
  is expecting 25 features`. The saved output parity required by PLAN S3 has
  therefore not been established. It is not valid to fit C from these outputs
  or substitute a legacy ranker.
- Design validation: JSON/schema invariants, all local documentation links,
  referenced manifest paths and exact parent notebook/checkpoint hashes passed.
  No executable code changed; pytest and predictive runs were not needed here.
- Budget used: 0.0875 local H100-hours across four terminal profile attempts;
  no C fit, C predictions, Kaggle execution, or Kaggle submission. GPU budget
  remaining: 23.9125 of 24 local H100-hours. Execution ceilings remain in
  config.json.
- Execution prerequisites: isolated XGBoost environment, reference-safe B feature
  extraction, frozen cohorts and measured cost. Configuration is a specification,
  not an implemented runner.
- No design blocker. Fresh NP250 confirmation is unavailable by prior audit;
  use it as exposed diagnostics, not as a reason to halt the fresh broad split.
- Exact unblock/resume procedure: obtain the two exact EXP008 v1 ranker assets
  (including the 31-column ranker feature contract) from the private Kaggle
  notebook attachment or an archived, hash-verifiable local copy; record their
  SHA-256 values in a new manifest; rerun the frozen 32-query profile with
  `sbatch experiments/exp010/scripts/profile_parent.slurm`; require byte-level
  B output parity before adding the R1/R2 feature extractor. Do not change
  ranker dimensionality, pad features, or use the EXP009 adaptation asset as a
  substitute.
- EXP001–009 stay closed; EXP004 confirmation stays sealed.
- Local Git only; no remote backup configured. Unrelated Slurm logs preserved.

## Resumption update — 2026-09-30

- The apparent 25-versus-31 ranker blocker was a local profile-harness lookup
  error: it resolved an old same-named EXP001 `rank_train.npz` first. EXP009's
  archived B asset is present, hash-verified, and has the required 31 columns.
  The earlier terminal profile remains preserved as an invalidated harness run,
  not scientific evidence.
- Job `303265` is running the corrected 32-query profile on one H100 (8 CPUs,
  48 GiB, two-hour cap). It pins the archived B assets and the EXP009 GLACIER
  source/dependency runtime. Monitor with `squeue -j 303265` and
  `tail -f /mnt/weka/mbedrosian/data/enveda-casmi-2026/CASMI_Experiment_010/runs/profile-303265.out`.
- No C model, confirmation score, Kaggle execution, or new submission exists.
