# BENCH v1 — design record (frozen before any pipeline result was seen)

Built 2026-10-12 by `scripts/build_bench.py` (job 323742, 4 min CPU), checked by `scripts/run_bench_leakage.py` (job 323753, passed).
Data: `/mnt/weka/mbedrosian/data/enveda-casmi-2026/CASMI_Experiment_019/bench_v1/`. Seed 19, RDKit 2026.03.3. Hashes of `test.parquet`,
`sample_submission.csv` and `labels.parquet` are in `manifests/bench_v1_build.json`. Labels live in `labels.parquet`, never linked into an input root.
Plan: [PLAN.md](PLAN.md). Pre-registered rules: [PREREG.md](PREREG.md).

## What it is

**1,135 molecules, 3,442 spectra, realised mean 3.0326 spectra per molecule** (1–16), formatted exactly like `test.parquet` (same columns and dtypes,
placeholder `sample_submission.csv`). Neutral mass 163.04–1,125.56 Da (host range 157–1,159). The host's ten adducts, matched numerically (harness v1.3).

| Stratum | n | T | C | Mirror-clean | MassSpecGym-seen | Source of the query spectra | Instrument |
|---|---:|---:|---:|---:|---:|---|---|
| **LIB** answer in `train.parquet` | **83** | 42 | 41 | 35 | 47 | MassBank 2026.03 (58), MoNA MSnLib (24), GNPS (1) | Orbitrap 57, QTOF 26 |
| **POOL** not in train, in the pipeline pool (COCONUT / ChEBI / LipidMaps) | **112** | 56 | 56 | 26 | 0 | MassBank 2026.03 | Orbitrap 112 |
| **PUBCHEM** not in train, pool or any NP database; in PubChem | **881** | 441 | 440 | 445 | 0 | Enveda-180 Zenodo (869), MassBank (12) | timsTOF 869, Orbitrap 12 |
| **ABSENT** in no database we hold | **59** | 30 | 29 | 37 | 0 | Enveda-180 Zenodo | timsTOF 59 |

Halves T / C are scaffold-disjoint (generic Murcko scaffold + key-twin components), assigned greedily to balance every stratum and the Mirror-clean counts
(Mirror-clean per half, T/C: LIB 18/17, POOL 11/15, PUBCHEM 224/221, ABSENT 19/18). 1 molecule of GREY_TRAIN and 1 of GREY_NPDB were excluded (ambiguous).
PUBCHEM holds every PubChem-only molecule with a visible-test adduct that survived the filters (428 with `[M+H]+`/`[M-H]-`, 333 with another
visible-test adduct) plus 120 whose drawn spectra are all water-loss adducts (a random sample: 5.4% of such SHADOW molecules were reachable; 687 + 418 existed).
The spectra mix: `[M+H]+` 46.2%, `[M+NH4]+` 20.0%, `[M-H]-` 13.4%, `[M-H2O+H]+` 8.6%, `[M-2H2O+H]+` 4.2%, `[M+Na]+` 3.7%, `[M+CH2O2-H]-` 1.5%, `[M-H2O-H]-` 1.3%,
`[M+K]+` 0.7%, `[M+Cl]-` 0.4%; 2,872 positive / 570 negative spectra.

## The strata are smaller than the plan asked for

The plan targeted ≥150 molecules per stratum "where possible". It was **not** possible for three of four:

- **The licence-clean MoNA / GNPS / MassBank records are almost all already in `train.parquet`.** Ingested into `spectra_v2` (MoNA MSnLib 87,948 records, CASMI
  2012 26, CASMI 2016 622, GNPS-LIBRARY class 1–2 5,158; nothing from `quarantine/`): 152,527 candidate query spectra pass the format filters. Of the 143,319
  that belong to structures in train, **142,684 (99.6%) duplicate a train spectrum**: 75,043 byte-identical, 67,641 more at entropy similarity ≥ .99 to a spectrum
  of the same structure and adduct (the max-merge rule removed nothing further). Only 9,843 spectra survive (Zenodo 6,897, MassBank 2,914, MoNA MSnLib 27, GNPS 5).
  Only **17 of the ~48,000 MoNA/GNPS structures are new** to the harness: the ingest adds LIB candidates and essentially nothing else.
- **LIB = 83.** Only 83 train structures have a non-duplicate spectrum. MassSpecGym structures were kept (47 of the 83) and flagged `msg_seen`; excluding them leaves 36.
- **POOL = 112 and ABSENT = 59 are everything the clean sources hold** (EXP018's pre-selection counts: 112 / 59 / 1,867 over Zenodo + MassBank).
  Per half that is 56 / 56 and 30 / 29 molecules: the half-C intervals for these strata will be wide.
- A spectrum-level hold-out from train (query spectra removed from the library) would give more LIB molecules but leaks: the engines were trained on those exact
  spectra. Rejected.

## Confounds the reader must keep in mind

- **Stratum and instrument are confounded.** POOL is all MassBank Orbitrap, LIB mostly MassBank/MoNA Orbitrap/QTOF, PUBCHEM and ABSENT are Enveda-180 timsTOF.
  A stratum effect is also a source/instrument effect. The per-molecule instrument, adduct group, polarity and NP-likeness are recorded in `strata.parquet`.
- **The visible `test.parquet` is not a picture of the hidden set.** Diagnostics (`manifests/realism_probe*.json`): **all 1,213 visible-test spectra are
  byte-identical to `train/enveda-180` spectra** (399 of 400 molecules map to exactly one train structure). The visible file is therefore a sample drawn from the
  training data (a format fixture), and its "mean 3.03 spectra, timsTOF, no water-loss adducts" says nothing about the hidden test. BENCH follows the host's
  stated spec (ten adducts including the water-loss types, both polarities, 1–16 spectra, 157–1,159 Da) and EXP018's draw convention (core adducts first,
  mean matched to 3.03), not the visible file's composition.
- **Many PUBCHEM / ABSENT spectra have a near-identical spectrum in train under another label**: entropy similarity ≥ .99 within 0.01 Da of the precursor and the same
  polarity for 60.9% of PUBCHEM spectra and 68.0% of ABSENT spectra (0.0% of POOL, 0.8% of LIB). That is a decoy, not an identity leak (the answer structure is not
  in train), and it is not the same as the pipeline's `lib_max` (which gates on neutral mass and adduct): in EXP018's SHADOW run only 22 of 1,200 molecules reached
  `lib_max ≥ .9`. Whether the hidden set has this property is unknown.
- **No class-weighted headline.** The shares of the hidden classes are unknown.

## Differences from PLAN.md

| Plan | Done | Why |
|---|---|---|
| ≥150 molecules per stratum | LIB 83, POOL 112, ABSENT 59, PUBCHEM 881 | the data (above) |
| drop query spectra that duplicate train: byte-identical, or same structure + adduct + CE with entropy ≥ .99 | byte-identical, or same structure + adduct (CE ignored) at ≥ .99, or ≥ .99 to the max-merge of that structure+adduct's train spectra | CE ignored drops a superset; MSnLib records are merges of per-energy spectra |
| high-resolution only (not in the plan) | timsTOF, Orbitrap, QTOF only | ion-trap / QqQ / unknown instruments are outside the forward models' tokens |
| GNPS: all licence-clean records | GNPS Library_Class 1–2 only (5,158 of 16,159) | classes 3+ are putative annotations: unreliable labels for a benchmark |
| harness `TEST_LIKE` = host's ten adducts | done, tag `casmi_harness-v1.3`; b2 keeps the v1.2 list (`LEGACY_TEST_LIKE_V12`) so its frozen feature layout does not move | |
| "rebuild the flags in a new versioned directory" | `harness_v1.3/structures.parquet` over `packed_v2`; per-spectrum flags are computed by `spectrum_flags` (numeric adduct match, stale in-source-fragment flag waived for the two water-loss adducts) | the stored v1.2 flag stays in the shards; the v1.3 rule is applied at read time |

## Leakage report (`manifests/leakage_report.json`, passed)

Format identical to the visible file; molecule/spectrum IDs disjoint from the visible test; halves partition the molecules and share no scaffold; non-LIB truths
overlap none of train official keys, shipped InChIKey14, pool-train keys, MassSpecGym keys, plain-key14 under either convention, or train twin components; all 83 LIB
truths are train official keys; every stratum membership **recomputed** from the raw identity sets agrees with the build; 0 byte-identical train spectra; 0 spectra with
a same-structure train spectrum at entropy ≥ .99 (LIB: median .62, 90th percentile .94, maximum .9897); the deliberate-overlap test (planting one BENCH
identity in a forbidden set) makes the checker fail, as it must.

## Not covered

The training sets of the public FPNet / ranker checkpoints beyond `train.parquet`, and of GLACIER / ICEBERG beyond MassSpecGym, are not checkable.
