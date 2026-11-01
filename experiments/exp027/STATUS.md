# EXP027 status

- 2026-11-01: planned (`PLAN.md`, `START_AGENT.md`, `HANDOFF_PROMPT.md`); worktree `wt-exp027`, branch
  `exp/027-credited-half-matcher` from 00876bc. No code, no GPU job, no Kaggle version, no submission yet.
- Facts the plan rests on, checked today: A0 builds its spectral library from the mounted train.parquet at run time (EXP025
  audit cells c35 / c36), so the class-1 proxy can be library-clean; all 250 `enveda-np-examples` molecules have spectra in
  other train libraries; SHADOW has 112 COCONUT-member core-adduct molecules absent from train; BENCH POOL has 112; MassSpecGym
  (MIT) and the DreaMS SSL checkpoint are already on disk; a forward-model order over the same-formula catalogue set has never
  been probed for core-adduct molecules.
- Open for the user: (1) Kaggle account verification (6 h / week GPU quota vs the standard 30 h); (2) the clean-base trigger
  from EXP026 (unchanged); (3) final picks when the arms are read.
- Next command for the executing agent: read `START_AGENT.md`, then build P-TOP1 and P-CAT-FWD (Part P) and submit S1.
