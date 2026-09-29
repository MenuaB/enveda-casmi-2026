# EXP010 status

2026-09-30 — **EXECUTION ACTIVE; frozen-parent profile running.**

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
- Job `302587` is the only owned active job: one H100, 8 CPUs, 48 GiB, 2-hour
  limit. It runs the exact frozen EXP009 G notebook bytes on the first 32
  lexicographic frozen development identities only to measure B/G runtime and
  memory. It reads no answers and reports no score. Monitor with
  `squeue -j 302587` and inspect
  `/mnt/weka/mbedrosian/data/enveda-casmi-2026/CASMI_Experiment_010/runs/profile-302587.out`.
- Design validation: JSON/schema invariants, all local documentation links,
  referenced manifest paths and exact parent notebook/checkpoint hashes passed.
  No executable code changed; pytest and predictive runs were not needed here.
- Budget used: no completed GPU allocation, no fit, no C predictions and no
  Kaggle execution/submission. Execution ceilings are in config.json.
- Execution prerequisites: isolated XGBoost environment, reference-safe B feature
  extraction, frozen cohorts and measured cost. Configuration is a specification,
  not an implemented runner.
- No design blocker. Fresh NP250 confirmation is unavailable by prior audit;
  use it as exposed diagnostics, not as a reason to halt the fresh broad split.
- Exact next command at Git root after profile terminal state:
  `sacct -j 302587 --format=JobID,State,Elapsed,MaxRSS%20 -P; cat /mnt/weka/mbedrosian/data/enveda-casmi-2026/CASMI_Experiment_010/runs/profile-302587.out`.
- EXP001–009 stay closed; EXP004 confirmation stays sealed.
- Local Git only; no remote backup configured. Unrelated Slurm logs preserved.
