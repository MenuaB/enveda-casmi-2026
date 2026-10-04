# EXP013 status

- 2026-10-04: designed, not executed. Champion EXP012 P .393 verified.
- Mechanism: full fingerprint scoring of the existing PubChem mass window,
  with parent calibration/models/downstream fusion preserved; paired P/E outputs.
- Design evidence: 365/400 interface mass windows exceed 5,000 rows, median
  12,801.5. Unlabeled mechanism evidence, not hidden candidate recall.
- All 400 fixture queries use the protected strong-library branch; test the
  exhaustive worker and weak-library routing separately. Equal fixture outputs
  are expected and do not measure hidden accuracy.
- GPU quota read at design: 24,302.169/21,600 seconds used; reset October 10
  00:00 UTC / 04:00 Asia/Yerevan. This does not block local work or prove
  hidden scoring/new-version submission is unavailable.
- No inference, fits, uploads, jobs, submissions or agents launched. GPU budgets
  unspent: 16 local hours / 16 physical hidden-scoring hours. Zero routine
  Kaggle GPU rehearsal hours.
- Local work can proceed on execution invocation; eventual Kaggle stage depends
  on verified submission-version eligibility, not an assumed October 10 wait.
  Native exhaustive-search cost is not yet profiled.
- Next command: `cat experiments/exp013/START_AGENT.md`.
- Latest design commit: `git log -1 --oneline -- experiments/exp013`.
- Local Git only; no remote backup. Two unrelated untracked Slurm logs untouched.
