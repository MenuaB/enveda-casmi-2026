# EXP028 status

- 2026-11-02: planned (`PLAN.md`, `START_AGENT.md`, `HANDOFF_PROMPT.md`); worktree `wt-exp028`, branch
  `exp/028-denovo-generation` from `exp/027-credited-half-matcher` at f879767. No code, no GPU job, no Kaggle version, no
  submission yet. Runs in parallel with EXP027 (executing in `wt-exp027`; four H100 matcher runs on 2026-11-02, so EXP028's
  first GPU slot opens when two of them end).
- Facts the plan rests on, checked today: FRIGID (code Apache-2.0 per README; MDLM over SAFE strings conditioned on a
  MIST 4096-bit fingerprint and the formula; README: NPLIB1 top-1 19.80 %, MassSpecGym 16.09 % with known formula; DiffMS
  8.34 % / 2.30 %; 6.6 s per spectrum) is cloned at `external_v2/code/FRIGID` without checkpoints; MIST's peak-formula step
  is `assign_subforms` (enumeration, no SIRIUS); ms-pred, DiffMS, FOAM, DreaMS code on disk; EXP027's ABS set = 59
  identities absent from every source, 97 spectra, hidden-like adducts (water-loss precursors 190 of 282), mass 250–408 Da;
  NPX = 250 natural products with 1,184 Enveda-instrument spectra; EXP027's `exclusion_keys.json` lists CAT2 112 / ABS 59 /
  NPX 250; EXP020's formula hypotheses hold the truth for .98 of BENCH PUBCHEM; MassSpecGym 1.5 on disk (231,104 rows,
  `fold` column); COCONUT 2026, LOTUS, NPAtlas on disk.
- Decisions pre-fixed so the executor never waits: FRIGID weights not open or not downloadable → G-B from scratch; G1
  fails → stop before any Kaggle action; H_gen < .015 → no arm; EXP027's P-GATE not read by Nov 28 → own copy; adoption at
  public ≥ .485 only. The compliant base is renamed EXP029.
- Open for the user (none blocks the executor): Kaggle account verification (6 h / week GPU quota); final picks when the
  arms are read (recommendation in `docs/FINAL_CANDIDATES.md`).
- Next command for the executing agent: read `START_AGENT.md`, then Part A (environment, assets, exclusions, evaluation
  sets, corpus) and the A6 sanity run on G-MSG.
