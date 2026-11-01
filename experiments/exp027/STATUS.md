# EXP027 status

- 2026-11-01: planned (`PLAN.md`, `START_AGENT.md`, `HANDOFF_PROMPT.md`); worktree `wt-exp027`, branch
  `exp/027-credited-half-matcher` from 00876bc.
- 2026-11-01 (executing, user said "start Part P"): **S1 submitted 2026-11-01 22:39 UTC, scores pending.** All gates passed at code commit 95d2e79: unit tests, cell replays,
  one full local run of each probe notebook on the 48-slice (H100; stage 179.5 s for 46 molecules), fast-path proof 4/4 for both (`manifests/fastpath_proof_{pt1,pcf}.json`),
  Kaggle commit runs took the fast path with outputs byte-identical to the fixtures. DECISIONS 1-10 were written before any score.
  - P-TOP1: kernel `menoobedrosian/exp027-p-top1` v1, submission **57885720**. P-CAT-FWD: `menoobedrosian/exp027-p-cat-fwd` v1, submission **57885722**.
  - Kaggle GPU quota: 1,840 of 21,600 s used before the pushes (refresh 2026-11-07 00:00 UTC); ledger `CASMI_Experiment_027/ledger.jsonl`.
  - Submissions used: 2 of 8.
  - Reading rules (fixed): H_in = .477 - P-TOP1, H_out = P-CAT-FWD; `scripts/decide.py --top1 X --catfwd Y` writes `manifests/decision.json["P"]` (P1 stop if H_in < .015 and H_out < .008).
    A P-TOP1 of .000 or a P-CAT-FWD of .000 would mean a failed cell (placeholder-first), not a result; the hidden file size and receipt cannot be read (EXP026 DECISIONS 26).
- Q0 note (not yet recorded in `manifests/proxy_leakage.json`): the frozen cells c35 / c36 build the spectral library and the spectrum cache from the mounted
  `competition/train.parquet`, as the plan states. Mounted assets that need a look for held-out spectra: `casmi26-natural-product-knowledge-table/sugar_and_acyl_units/training_observed_losses.parquet`
  and `casmi26-natural-product-panel-benchmark/casmi26-identity-disjoint-validation-folds/spectra_folds.parquet`.
- Open for the user: (1) Kaggle account verification (6 h / week GPU quota vs the standard 30 h); (2) the clean-base trigger from EXP026 (unchanged);
  (3) final picks when the arms are read.
- Next command: read the two scores (`kaggle_ops.py submissions`), then `scripts/decide.py`.
