# EXP011 status

- 2026-10-02: execution active on `exp/011-mist-execution-20261002`.
- Champion remains EXP009 G .357. EXP010 corrected .294 is closed.
- Implemented the frozen formula grouping, native MIST preprocessing/inference,
  Morgan4096 cosine scoring, .40/.60 RRF and full group fallbacks. Focused
  EXP011/EXP010 tests pass (34 tests).
- Preflight strictly loaded all 25,836,964 checkpoint parameters at pinned MIST
  source revision `16b4438`; output and native fingerprint dimensions are 4096.
  Current Kaggle state permits notebook submissions and reports four submissions
  available today. See `manifests/preflight.json`.
- Profile job 308174 completed in 26 seconds with 1.76 GiB peak RAM. Its 48
  exposed identities were non-no-op but locally negative: G/M MRR@25
  0.5815/0.4739, paired delta -0.1075 [95% -0.2017, -0.0181]. Per protocol,
  this does not gate the first frozen scored challenger.
- Full exposed diagnostic job 308183 completed on CPU in 5m10s with 4.63 GiB
  peak RAM. Across 256 identities/512 R1+R2 rows, G/M MRR@25 is
  0.7176/0.5599 (delta -0.1577, identity-bootstrap 95% [-0.2031, -0.1150]).
  M changed 368 rows and is a valid non-no-op. The within-formula oracle is
  0.9268; the local-only top-32 M arm is 0.5682. Proceed to the first scored M
  unchanged, as required by the frozen early-score rule.
- Accounted H100 use is under 0.02 / 12 hours including two pre-inference repair
  failures. Execution CPU core-hour use remains below 1 / 128.
  Added downloads are the 13 MiB source clone and small compatibility packages;
  the 1.7 GiB benchmark bundle was not downloaded.
- Running jobs: none. Private runtime dataset
  `menoobedrosian/exp011-mist-msg-runtime` is uploaded and ready. Local Git only;
  no remote backup configured. The two
  unrelated root Slurm logs remain untracked and untouched.
- Exact next command after the diagnostic commit:
  `.venv/bin/python experiments/exp011/scripts/monitor_deployment.py --push`.
