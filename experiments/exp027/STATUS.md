# EXP027 status

- 2026-11-01: planned (`PLAN.md`, `START_AGENT.md`, `HANDOFF_PROMPT.md`); worktree `wt-exp027`, branch
  `exp/027-credited-half-matcher` from 00876bc.
- 2026-11-01 (executing, user said "start Part P"): Part P built, **no scored run yet, no Kaggle version, no submission**.
  - Code: `stage/probe_rows.py` (row writers), `tests/test_probe_rows.py` (5 tests pass), `scripts/build_probe.py` (PT1 = P-TOP1, PCF = P-CAT-FWD,
    derived from A0's package), `scripts/replay_probe_cell.py`, `scripts/decide.py` (P1-P3, boundary cases dry-run), `scripts/run_proofs.sh`, Kaggle/slurm
    scripts copied from EXP026 with paths retargeted. Decisions 1-8 in `DECISIONS.md`, written before any score.
  - Notebooks built at commit 8c38585: `CASMI_Experiment_027/package/{pt1,pcf}_v0`. P-CAT-FWD stage = EXP026's `nc_stage.py` byte-for-byte.
  - Rehearsals queued (cluster is busy; GPU estimate 2026-11-02 04:40 UTC): job 372481 (P-TOP1 cell replayed on a CPU node, copy of the EXP026 48-slice run),
    job 372478 (both cells replayed on an H100). Next: full local run of each probe notebook (48-slice input roots `inputs/mini48_{pt1,pcf}` are built),
    fast-path proof 4/4, then create the two private fixture datasets, push, read the quota, submit S1.
  - Kaggle quota read 2026-11-01 20:41 UTC: 1,840 of 21,600 s used (refresh 2026-11-07 00:00 UTC).
- Q0 note (not yet recorded in `manifests/proxy_leakage.json`): the frozen cells c35 / c36 build the spectral library and the spectrum cache from the mounted
  `competition/train.parquet`, as the plan states. Mounted assets that need a look for held-out spectra: `casmi26-natural-product-knowledge-table/sugar_and_acyl_units/training_observed_losses.parquet`
  and `casmi26-natural-product-panel-benchmark/casmi26-identity-disjoint-validation-folds/spectra_folds.parquet`.
- Open for the user: (1) Kaggle account verification (6 h / week GPU quota vs the standard 30 h); (2) the clean-base trigger from EXP026 (unchanged);
  (3) final picks when the arms are read.
- Next command: wait for jobs 372481 / 372478, read `replay_receipt_*.json` in `runs/replay48*`.
