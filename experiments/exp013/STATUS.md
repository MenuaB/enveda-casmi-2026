# EXP013 status

- 2026-10-04 execution active on branch
  `exp/013-exhaustive-execution-20261004`. Frozen deployable notebook SHA-256
  `0a7bc0b756e4c849866afe87ce6d06dc545a9f9e3ddee0fda89cecd271e5b81b`;
  latest execution commit `9aa78cf`.
- Focused validation: 16 tests passed. Exact 16 regular + 16 largest-window
  stress interface is manifest-pinned. Packaged smoke job 310914 completed in
  16m38s on one H100; all 32 queries were genuinely protected and P/E output
  SHA-256 matched at `7c688809e45370585adb5bf25f840dcac906920f99371e79e39160636c77bda9`.
- Independent CPU exhaustive profile completed after parent-cache job 310915.
  Job 310917 scored 673,833/673,839 rows; six native fingerprint failures were
  explicit, zero calibration failures, 32/32 external lists changed and 206
  new top-25 identities entered. This all-weak intervention is retrieval/cost
  evidence only, not accuracy evidence. The first 13-second CPU attempt 310916
  exposed and repaired a missing standalone popularity environment contract.
- Current owned job: 310927, labelled `.899`/`.900` test-only counterfactual
  replay on the same 32 inputs. It never modifies the deployable notebook.
  No Kaggle version or competition submission has been created.
- Live Kaggle route remains code-only SaveKernel plus
  `competition_submit_code`; the package requests T4 explicitly and has no
  stale Docker pin. Quota remains 24,302.169/21,600 seconds used, but four
  daily submissions are currently eligible. Version-creation eligibility is
  not yet tested because local validation is still in progress.
- Accounted local GPU allocation so far: 0.3286 H100-hours completed (jobs
  310915 and 310914), plus running job 310927. Exact resource totals will be
  reconciled after the full rehearsal. Next: finish counterfactual, launch exact
  full local rehearsal, then push the single validated version and pair-submit.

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
