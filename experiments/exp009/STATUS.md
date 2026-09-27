# EXP009 status

2026-09-27 16:45 UTC — **G V2 QUEUED; T PREPROCESSING COMPLETE.**

- Frozen G version 2 remains queued on Kaggle. Its persistent monitor will
  validate the receipt and exact output before making the submission; the queue
  is not consuming accelerator quota.
- Adaptation preprocessing completed in Slurm job 297809. Of 4,305 supported
  rows / 2,193 identities, MAGMA produced 4,289 trees; 16 rows without a tree
  are retained in the materialization receipt and omitted by the upstream
  dataset implementation. Frozen train/validation availability is 3,823/482
  rows and 1,949/244 identities.
- Exact B negative-mining assets are being transferred. The miner excludes each
  target identity from direct and analog reference search and will run on one
  research-partition H100 after the archive validates. T training remains
  unstarted and cannot begin until the fixed-negative receipt exists.
- T's notebook builder is parameterized for a distinct immutable adapted
  checkpoint dataset while keeping the G integration and K=32 scorer identical.

2026-09-27 16:21 UTC — **G REPAIRED AND FROZEN AT K=32; T PREPROCESSING ACTIVE.**

- Kaggle G version 1 failed before scientific execution because the platform now
  provides torch 2.10 rather than the anticipated 2.6. No submission was made.
  The repair uses torch-native scatter reductions and DGL 2.1 core operations;
  the unused version-coupled GraphBolt/dataloader imports are disabled.
- Slurm H100 profile job 297804 completed: 32 molecules / 96 energy entries in
  1.944 seconds, all finite, 2.04 GiB peak RSS. K=32 is frozen for G and T before
  any public outcome because the one-T4 Kaggle runtime must retain 25% headroom
  within the actual remaining 4.38 accelerator-hours.
- The private runtime dataset is version 2. Kaggle's paginated files API verified
  411 files including the exact checkpoint/source and DGL 2.1 wheel; dataset list
  metadata temporarily reports zero size while processing.
- Adaptation materialization retained 4,305 supported spectra / 2,193 identities
  from the frozen split and explicitly excluded 270 unsupported-adduct spectra.
  MAGMA preprocessing job 297806 is active. Failed setup attempts are preserved
  in Slurm logs; they produced no model or accuracy outcome.
- G version 2 notebook SHA-256:
  `085e5efc200ee3f8b3a36bba10a501d0878e2245e10cab4be6c98cdd41e12940`.
  Next: commit and push this exact repaired version, then let the persistent
  monitor validate and submit it while T preprocessing/training proceeds.

2026-09-27 15:10 UTC — **EXECUTION STARTED; ACQUISITION IN PROGRESS.**

- Branch: `exp/009-learned-fragmentation-20260926`; unrelated untracked Slurm
  logs are preserved.
- EXP008 champion manifest and immutable notebook bytes were verified by read;
  B remains .341 (submission 56576504).
- Official MassSpecGym GLACIER archive and immutable source commit are acquired.
  Checkpoint SHA-256 is
  `5a47cecca707d3abd5a49c7dbac99d100aa2a586d5d4f848f1e8e35140d7db11`
  (181,602,423 bytes); source archive SHA-256 is
  `9051b3296186fba56c76b977e2d63ba4bb4d049c3cc7e6cdd98c8e7417645a1e`.
  No NIST weights were selected. Compatibility execution remains pending.
- Kaggle API: 5 submissions currently allowed; accelerator quota reports
  5,815.30 seconds used of 21,600 seconds, leaving about 4.38 hours before the
  2026-10-03 reset. This remaining quota is below the experiment cap and is the
  operative limit.
- Local scheduler: research H100 partition available; no owned jobs yet.
- Pure G scoring implementation and five consequential tests pass. Acquisition,
  model compatibility, profiling, notebooks, fitting and submissions are not yet
  complete; no accuracy outcome has been read.
- T's structure-grouped split is frozen before fitting: 2,048 train identities
  / 4,064 spectra and 256 validation identities / 511 spectra. It excludes the
  1,018-identity union of exposed NP250, broad256 and sealed EXP004 confirmation
  identities. Only explicit one-value eV spectra with supported instrument
  mapping were retained; NCE was not treated as eV. The first six-second split
  attempt selected zero rows because Arrow list values were NumPy arrays; that
  implementation-only type check was corrected before any split artifact or
  model outcome existed.
- Budget used so far: 0 local H100-hours, 0 new Kaggle executions, 0 accepted
  EXP009 submissions; download currently under 0.02 GiB completed.
- Exact split reproduction:
  `.venv/bin/python experiments/exp009/scripts/run.py --stage freeze-split`.
- Exact resume after acquisition:
  `.venv/bin/python experiments/exp009/scripts/run.py --stage acquire`.
- Environment setup is active. Current monitoring:
  `ps -fu "$(id -un)" | grep '[u]v pip install.*torch==2.6.0'`.

- Current measured champion: EXP008 public reproduction .341, submission 56576504.
- Planned arms: frozen GLACIER evidence G; same integration with adapted weights T.
- Read-only source/community review complete. Actual checkpoint acquisition,
  compatibility, source patches, runner and notebook implementation remain undone.
- Jobs, model downloads, fits, predictions and submissions started here: none.
- Experiment budget entirely unused. Actual account quota must be rechecked.
- Validation: JSON parsing, local links, design consistency and diff whitespace;
  no executable changes or new accuracy claims.
- Next: invoke `START_AGENT.md`; first implement acquisition/profile and source
  manifest. No experimental runner command exists yet.
- Planning revision: `git log -1 --oneline -- experiments/exp009`.
- Local Git only; no remote backup configured. Unrelated Slurm logs preserved.
