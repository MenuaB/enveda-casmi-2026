# SHADOW v1 — design record (frozen before any pipeline ran on it)

Built 2026-10-11 by `scripts/build_shadow.py` (job 321573), checked by `scripts/run_leakage_checks.py` (job 321574).
Data: `/mnt/weka/mbedrosian/data/enveda-casmi-2026/CASMI_Experiment_018/shadow_v1/`. Seed 18, RDKit 2026.03.3.
Hashes of `test.parquet`, `sample_submission.csv` and `labels.parquet` are in `manifests/shadow_v1_build.json`.

## What it is

1,200 molecules (3,639 spectra, realised mean **3.0325** per molecule, the same as the visible test's 1,213/400),
formatted exactly like `test.parquet` / `sample_submission.csv` (same columns, dtypes, placeholder row). Molecule and
spectrum IDs are hashes of the structure/spectrum (`m_xxxxxx`, `s_xxxxxxxx`), checked disjoint from the visible test.
File order is shuffled by hash. Labels live in `labels.parquet` (truth key + SMILES) next to the test file, never in an
input root. `base_peak_intensity` is NaN (the spectra store keeps only max-normalised peaks; no stage reads the column).

Eligibility: official key (tautomer-canonical InChIKey14, RDKit 2026.03.3) absent from every train identity we can see
(train official keys, shipped `inchikey14`, `casmi26-v2-pool/train_structs` key/rawkey/inchikey14, key-twin
components), neutral mass 157–1,159 Da, at least one query-ok spectrum (usable, not ISF, ≥3 peaks) in the ten
TEST_LIKE adducts, and no byte-identical peak list in `train.parquet`. Sources: Enveda-180 Zenodo (timsTOF) and
MassBank 2026.03 (CC0/BY/BY-SA records only).

| | Eligible | Selected |
|---|---:|---:|
| Enveda-180 Zenodo | 1,611 | 1,066 |
| MassBank 2026.03 | 134 | 134 |
| Total | 1,745 | **1,200** |

1,745 > 1,200, so the cap thinned it: every NP-like (149) and every Mirror-clean molecule kept, then a fill that
prefers molecules with a visible-test adduct (326 added). NP-like share is 12.4%. MassSpecGym overlap with eligible
keys: 0 of 28,895 keys.

## Strata (columns of `strata.parquet`)

| Axis | Values (molecules) |
|---|---|
| Where the truth lives (pipeline's own candidate sources) | pool/COCONUT 113 · PubChem-only 1,055 · absent (class-3-like) 32 · train-pool 0 by construction |
| Source | Zenodo timsTOF 1,066 · MassBank 134 |
| NP-like | yes 149 · no 1,051 (NP-database member: 120) |
| Polarity of the drawn spectra | positive 1,021 · negative 85 · both 94 |
| Adduct group | core ([M+H]+ or [M-H]-) 498 · other visible-test adducts 295 · only non-visible TEST_LIKE adducts (mostly [M-H2O+H]+) 407 |
| Mirror seen | seen 435 · **clean 765** |
| Half | S1 609 · S2 591 (clean: S1 374, S2 391) |

"Pool/COCONUT" = in the v2 pool's non-train entries or the COCONUT/ChEBI-LipidMaps candidate sets under the pool's
key convention or the official key. "PubChem-only" = not that, but in the PubChem 2026 universe. The plan's "train
pool" stratum is empty because SHADOW excludes train identities.

## Halves

S1 (tuning) and S2 (confirmation): connected components of generic Murcko scaffold and key-twin links, assigned
greedily to balance molecules and Mirror-clean molecules. No scaffold appears in both halves (checked).

## The Mirror leak, and what SHADOW therefore cannot claim

The Mirror in F3 (EXP016 `best.ckpt`) was fine-tuned on a 500k-spectrum subset (`CASMI_Experiment_016/arm_a/subset.parquet`)
drawn from every harness source except fold 0, including Enveda-180 Zenodo and MassBank spectra. **435 of the 1,200
SHADOW molecules (36%) are in that subset**; their spectra were Mirror training data. They are flagged
`mirror_seen`. P and F1 contain no Mirror, so for them all 1,200 are clean. Anything about F3 or about a change
that interacts with the Mirror is read on the 765 `mirror_seen == False` molecules (S1: 374, S2: 391); seen-molecule
results are reported next to them as a measure of the leak, never as evidence for the Mirror.

The clean set is not representative of the whole: 398 of its 765 molecules are in the non-visible-adduct group,
only 40 are NP-like and only 52 have a negative-mode spectrum (30 negative, 22 both). Mirror claims by polarity
rest on those few.

## Deviations from PLAN.md and what is not covered

- Spectra are drawn in tiers (core adducts first, then other visible-test adducts, then the rest), because the
  visible test never shows [M-H2O+H]+, [M]+ or [M+C2H4O2-H]- but the host's ten types are unknown (EXP015 D-004).
  The realised adduct mix is still unlike the visible test's ([M+H]+ 37% vs 79%; [M-H2O+H]+ 31% vs 0%;
  [M+NH4]+ 17% vs 0.3%); `adduct_group` lets any subset be isolated. Two earlier builds (ten adducts with weighted
  draws: 46% of molecules with no visible-test adduct; visible-test seven only: 904 molecules, 367 Mirror-clean)
  were rejected before any pipeline ran and are kept under `shadow_v1_REJECTED_*` as part of the record.
- SHADOW has no class-1 molecules (library-protected truth), so its scores are class-2/3 scores. The leaderboard mixes
  classes, and the public score on the ~130 scored molecules has an SE of about ±.016.
- Not checkable: the training sets of the public FPNet/ranker checkpoints beyond `train.parquet` and of the GLACIER/
  ICEBERG MassSpecGym checkpoints (MassSpecGym overlap is 0 by official key).
- 152 spectra of non-train structures were dropped because they are byte-identical to a train spectrum.
