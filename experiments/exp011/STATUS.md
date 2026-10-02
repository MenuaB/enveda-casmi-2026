# EXP011 status

- 2026-10-02: execution active on `exp/011-mist-execution-20261002`.
- Champion remains EXP009 G .357. EXP010 corrected .294 is closed.
- Implemented the frozen formula grouping, native MIST preprocessing/inference,
  Morgan4096 cosine scoring, .40/.60 RRF and full group fallbacks. Focused
  EXP011/EXP010 tests pass (32 tests).
- Preflight strictly loaded all 25,836,964 checkpoint parameters at pinned MIST
  source revision `16b4438`; output and native fingerprint dimensions are 4096.
  Current Kaggle state permits notebook submissions and reports four submissions
  available today. See `manifests/preflight.json`.
- GPU use: 0 / 12 hours. Execution CPU core-hour use remains below 1 / 128.
  Added downloads are the 13 MiB source clone and small compatibility packages;
  the 1.7 GiB benchmark bundle was not downloaded.
- Running jobs: none. Local Git only; no remote backup configured. The two
  unrelated root Slurm logs remain untracked and untouched.
- Exact next command after the implementation commit:
  `sbatch experiments/exp011/scripts/profile.slurm`.
