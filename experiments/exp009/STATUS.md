# EXP009 status

2026-09-27 15:10 UTC — **EXECUTION STARTED; ACQUISITION IN PROGRESS.**

- Branch: `exp/009-learned-fragmentation-20260926`; unrelated untracked Slurm
  logs are preserved.
- EXP008 champion manifest and immutable notebook bytes were verified by read;
  B remains .341 (submission 56576504).
- Official MassSpecGym GLACIER archive is reachable at the README's distinct
  Dropbox link (reported 181,602,669 bytes). The immutable source commit archive
  is 20,590,469 bytes; its first transfer was archived after repeated resets and
  a resumable transfer is active. No NIST weights were selected.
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
- Current monitoring: `ps -fu "$(id -un)" | grep '[w]get.*ms-pred.tar.gz'`.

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
