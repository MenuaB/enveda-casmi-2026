# SHADOW v1 — design record (frozen before any pipeline result was seen)

Built 2026-10-11 by `scripts/build_shadow.py` (job 321656), checked by `scripts/run_leakage_checks.py` (job 321665).
Data: `/mnt/weka/mbedrosian/data/enveda-casmi-2026/CASMI_Experiment_018/shadow_v1/`. Seed 18, RDKit 2026.03.3.
Hashes of `test.parquet`, `sample_submission.csv` and `labels.parquet` are in `manifests/shadow_v1_build.json`.

## What it is

1,200 molecules, 3,638 spectra, realised mean **3.0317** spectra per molecule (the visible test: 1,213/400),
formatted exactly like `test.parquet` / `sample_submission.csv` (same columns, dtypes, placeholder row). Molecule and
spectrum IDs are hashes of the structure/spectrum (`m_xxxxxx`, `s_xxxxxxxx`), checked disjoint from the visible test.
File order is shuffled by hash. Labels live in `labels.parquet` (truth key + SMILES) next to the test file and are never
linked into an input root. `base_peak_intensity` is NaN (the spectra store keeps only max-normalised peaks; no stage reads it).

Eligibility: official key (tautomer-canonical InChIKey14, RDKit 2026.03.3) absent from every train identity we can see
(train official keys, shipped `inchikey14`, `casmi26-v2-pool/train_structs` key/rawkey/inchikey14, key-twin components),
neutral mass 157–1,159 Da, at least one usable spectrum with ≥3 peaks and a finite `precursor_mz` in **the host's ten adducts**, no
byte-identical peak list in `train.parquet`, and **processable by the champion pipeline**: engine 2 skips a molecule with a NaN
precursor or no pool structure within ±30 ppm (checked at ±20 ppm against COCONUT + ChEBI/LipidMaps + train masses), and the
notebook then fails closed, so the hidden test cannot contain one. 2,341 MassBank store spectra (all QqQ, a few Orbitrap) have no
precursor m/z and one Orbitrap molecule has an empty pool window; none is in SHADOW. Sources: Enveda-180 Zenodo
(timsTOF) and MassBank 2026.03 (CC0/BY/BY-SA records only).

| | Eligible | In SHADOW |
|---|---:|---:|
| Enveda-180 Zenodo | 1,913 | 1,075 |
| MassBank 2026.03 | 125 | 125 |
| Total | 2,038 | **1,200** |

2,038 > 1,200, so the cap thinned it: every NP-like molecule (143) and every Mirror-clean molecule (1,075) kept, then a
fill (21). MassSpecGym overlap with eligible keys: 0 of 28,895 keys. NP-like share 11.9% (NP-database member 113).

## The adduct list

The host's ten adducts, as quoted by several public notebooks (`docs/NOTEBOOK_SURVEY_20261006.md` c11; secondary source,
not checked against the host page): `[M+H]+ [M+NH4]+ [M-H2O+H]+ [M-2H2O+H]+ [M+Na]+ [M+K]+ [M-H]- [M-H2O-H]-
[M+CH2O2-H]- [M+Cl]-`; "the three water-loss adducts appear only in the hidden set". EXP015's guess (D-004) had `[M]+` and
`[M+C2H4O2-H]-` instead of `[M-2H2O+H]+` and `[M-H2O-H]-`, so the harness had flagged those two as in-source fragments;
SHADOW waives that flag for them and matches adducts numerically (Zenodo spells `[M-2H2O+H]+` as `[M-H4O2+H]+`).
Spectra are drawn in tiers (core `[M+H]+`/`[M-H]-` first, then other adducts the visible test shows, then the water-loss
adducts), but 56% of SHADOW's spectra are water-loss adducts: unlike the visible test (which has none), like the hidden set.

## Strata (columns of `strata.parquet`)

| Axis | Values (molecules) |
|---|---|
| Where the truth lives (the pipeline's own candidate sources) | pool/COCONUT 112 · PubChem-only 1,050 · absent (class-3-like) 38 · train-pool 0 by construction |
| Source | Zenodo timsTOF 1,075 · MassBank 125 |
| NP-like | yes 143 · no 1,057 |
| Polarity of the drawn spectra | positive 953 · negative 96 · both 151 |
| Adduct group | core (`[M+H]+` or `[M-H]-`) 323 · other visible-test adducts 157 · water-loss only 720 |
| Mirror seen | seen 125 · **clean 1,075** |
| Half | S1 595 · S2 605 (clean: S1 543, S2 532) |

"Pool/COCONUT" = in the v2 pool's non-train entries or the COCONUT/ChEBI-LipidMaps candidate sets under the pool's key
convention or the official key; "PubChem-only" = not that, but in the PubChem 2026 universe. The plan's "train pool"
stratum is empty because SHADOW excludes train identities.

## Halves

S1 (tuning) and S2 (confirmation): connected components of generic Murcko scaffold and key-twin links, assigned greedily to
balance molecules and Mirror-clean molecules. No scaffold appears in both halves (checked).

## The Mirror leak, and what SHADOW cannot claim

The Mirror in F3 (EXP016 `best.ckpt`) was fine-tuned on a 500k-spectrum subset (`CASMI_Experiment_016/arm_a/subset.parquet`)
drawn from every harness source except fold 0, including Enveda-180 Zenodo and MassBank spectra. **963 of the 2,038 eligible
molecules (47%) are in that subset**. SHADOW keeps 125 of them (all NP-like ones plus a fill) and flags them
`mirror_seen`. P and F1 contain no Mirror, so for them all 1,200 are clean. Anything about F3, or about a change that
interacts with the Mirror, is read on the 1,075 `mirror_seen == False` molecules (S1 543, S2 532); seen-molecule results are
reported next to them only as a measure of the leak.

The clean set is not representative of the whole: 712 of its 1,075 molecules are water-loss-only, 39 are NP-like, 175 have a
negative-mode spectrum (70 negative, 105 both), 37 are class-3-like.

## Deviations from PLAN.md and what is not covered

- The adduct list is the host's ten (above), not EXP015's guess, which the plan inherited.
- SHADOW has no class-1 molecules (library-protected truth), so its scores are class-2/3 scores. The leaderboard mixes
  classes, and the public score on the ~130 scored molecules has an SE of about ±.016.
- Not checkable: the training sets of the public FPNet/ranker checkpoints beyond `train.parquet`, and of the GLACIER/ICEBERG
  MassSpecGym checkpoints beyond the MassSpecGym overlap (0 by official key).
- Four earlier builds were rejected before any pipeline result existed and are kept in `CASMI_Experiment_018/ABORTED/`:
  (1) the EXP015 ten-adduct guess with weighted draws (46% of molecules with no visible-test adduct); (2) the seven visible-test
  adducts only (904 molecules, 367 Mirror-clean); (3) the EXP015 guess with tiered draws (1,200 molecules, 765 Mirror-clean): three
  full runs were started and cancelled about 12 minutes in, on finding the host's adduct list; (4) the host's ten adducts, which
  contained 7 MassBank molecules with a NaN precursor m/z and one with an empty pool window. Runs on build 4 (P, F1, F3) failed
  closed after 46 minutes in engine 2's completeness check ("engine 2 incomplete", 8 molecules) and a fourth (G2J) was cancelled;
  no score of any kind was computed from them.
