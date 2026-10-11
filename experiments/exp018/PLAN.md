# EXP018 — a shadow hidden test for the champion, then close the public gap

Designed 2026-10-11. One experiment, two parts. Part A builds a local test
that can evaluate the **whole champion pipeline** honestly. Part B uses it to
choose which public-frontier changes to submit.

## Why

- **Champion:** EXP017 F3 at .434 (F1 .433); about rank 360 of 3,033.
  - The leader is at .484. Public-notebook clusters sit at .440 (132 teams)
    and .438 (79).
  - The newest public sources include
    `canqiang/casmi26-e006-window-40-ice-fallback-true`,
    `samanyu1808/casmi26-iceberg-where-glacier-is-blind-lb-0-438` and
    `alexchilton/casmi26-public-lineage-0-34-to-0-44`.
- **We still pick changes with single public submissions** on ~130
  molecules (SE ±.016). The EXP015 harness can't evaluate the champion: its
  engines were trained on all of `train.parquet`, so every harness query
  leaks into them. EXP017's stage dumps come from the visible fixture, which
  is all library-protected, so they say nothing about class 2.
- **A leak-free source exists.** Structures absent from `train.parquet` were
  never seen by the public engines, the spectral library or the pool's
  spectra. EXP015's spectra store already has:
  - 14,341 Enveda-180 Zenodo spectra, on the **test instrument** (timsTOF),
    of 816 structures not in train;
  - MassBank 2026.03 records, part of which are structures not in train.
  Running the champion on these as a hidden-like test gives a labelled,
  leak-free score for the whole pipeline.

## Part A — SHADOW v1 and a calibration check

### A1. Build SHADOW v1

- **Molecules:** official keys absent from `train.parquet`'s official-key set
  (and their key twins), neutral mass 157–1,159 Da, at least one spectrum in
  the ten test adduct types.
  - Sources: Enveda-180 Zenodo (all eligible) plus MassBank 2026.03.
    Prefer NP-like structures; take all of them, then fill.
  - Target 800–1,200 molecules. Record counts per source, the NP-like
    share, and polarity mix.
- **Format:** exactly like the competition's `test.parquet` and
  `sample_submission.csv`, with spectra grouped per structure under a
  synthetic `molecule_id`. Draw spectra per molecule to test-like counts
  (mean ~3; record the realised mean). Keep labels in a separate file the
  pipeline never sees.
- **Strata per molecule:**
  - where the truth lives: train pool / COCONUT-only / PubChem-only /
    absent (class-3-like);
  - source (Zenodo timsTOF vs MassBank); NP-like or not; polarity.
- **Split:** two fixed halves, S1 for tuning and S2 for confirmation, by
  scaffold.
- Leakage tests: no SHADOW key in `train.parquet`, the pool's
  spectra-bearing set, or any engine training manifest we can see.

### A2. Calibrate against the leaderboard

Run three systems locally on SHADOW, each one full pipeline run on H100,
saving stage dumps:

| System | Public score |
|---|---|
| EXP013 P-control | .393 |
| EXP017 F1 | .433 |
| EXP017 F3 | .434 |

Report MRR overall and per stratum, with paired bootstrap CIs for F1 − P
and F3 − F1.

- **Pass:** SHADOW puts P below F1 by a clear margin (paired 95% CI above
  zero), matching the public +.040. Then SHADOW becomes our selection
  instrument for the champion.
- **Fail:** report it and fall back to public-only selection for Part B.

A2 also gives the **first measurement of what Mirror adds on real
catalog-only molecules** (F3 − F1 per stratum, polarity especially).

### A3. Fusion replay tool (CPU)

From the stage dumps (engine-1 list, engine-2 list, PubChem proposals,
GLACIER/Mirror/ICEBERG scores, lib_max, S/pop), rebuild the final ranking
offline. Prove it reproduces each system's SHADOW output exactly. Then
any fusion, gate, promotion or re-rank setting can be scored on SHADOW
without GPU.

## Part B — close the public gap, chosen on SHADOW

### B1. Port candidates

Pull and hash the current sources of the three notebooks above. Diff each
against our F3 and list every scientific change. Port onto F3:

- **G1:** the .440-cluster delta (e.g. ICEBERG fallback where GLACIER or
  Mirror is blind, a window-40 change, whatever the diff shows). Where it
  overlaps Mirror's negative-mode coverage, keep both options as replay
  settings.
- **G2:** G1 plus the PubChem join (top 50 PubChem-only proposals into
  engine 1's LightGBM when lib_max < 0.7). This needs one GPU pipeline run
  because it changes engine-1 inputs.

### B2. Select on SHADOW

- Settings expressible in replay are screened on S1, CPU only. Settings
  that change engine inputs need a GPU run.
- A candidate is eligible to submit only if it beats F3 on S1 and the gain
  holds on S2 (paired, same direction, S2 gain ≥ +.005).
- At most **two** submissions. If A2 failed calibration, submit G1 and G2
  directly and use the public rule: adopt if ≥ F3 − .005.

### B3. Decision rule (fixed now)

The new champion is the submitted arm with the highest public score,
provided it's ≥ F3 − .005 and its SHADOW S2 gain is positive. Otherwise F3
stays.

## Budget

| Resource | Amount |
|---|---|
| Local H100 | ~30 GPU-hours (≈4–6 full pipeline runs on ~1,000 molecules plus repairs); at most 4 GPUs at once |
| CPU | SHADOW build, replay, bootstrap |
| Disk | ~60 GB under `CASMI_Experiment_018/` (stage dumps ≈5–10 GB per run) |
| Kaggle | at most 3 new versions (fast path, ~270 s each); at most 2 submissions |
| Repairs | 1 implementation repair; no score-based retries |

## Out of scope

New model training; changes to Mirror; class-3 generation; anything keyed to
the visible test IDs.
