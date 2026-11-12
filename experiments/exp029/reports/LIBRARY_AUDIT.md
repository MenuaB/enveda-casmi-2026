# EXP029 Part B: library audit (two spectral libraries and the v80 scorer)

This is the audit PLAN §2 requires before F0 is built. Machine-readable records: [`manifests/library_audit.json`](../manifests/library_audit.json) (files, columns, value counts, the "nist" scan), [`manifests/extlib_upstream.json`](../manifests/extlib_upstream.json) and [`extlib_upstream_allgnps_cos85.json`](../manifests/extlib_upstream_allgnps_cos85.json) (upstream cross-match) and [`manifests/assets_manifest.json`](../manifests/assets_manifest.json) (licences and flags). Scripts: `scripts/audit_libraries.py`, `scripts/extlib_upstream.py`. Everything was read as data; nothing from the downloads was executed or unpickled.

## Verdict

- **Rule B1 (NIST): 0 rows excluded from either library.** No source, library, origin or institution value names NIST as the data's source.
- **Rule B2 (licences):** the MassBank-harmonized library is non-commercial. extlib is what its subtitle says: 98.8% of its rows trace to GNPS (93.4% to one GNPS library, the MULTIPLEX-SYNTHESIS-LIBRARY), MassBank or MoNA. Its CC0 claim holds for the GNPS part (GNPS reference libraries are CC0 by default); about 1% is MassBank / MoNA under its own licences, and 1.2% is unattributed. The v80 scorer was trained on train.parquet only, by a public script.
- **What the overlay loads: 324,884 reference spectra**, 200,724 from extlib and 124,160 from MassBank. These become D9's expected counts.

## takumuhata/casmi26-extlib

- **Files:** 6 files, 0.26 GB. `ext_meta.parquet` (200,724 rows), `ext_mz.npy` / `ext_in.npy` (200,724 × 128, float32, row-aligned with the meta table), `ext_mass.parquet` / `ext_fp_keys.parquet` (144,924 structures), `coconut_index.parquet` (479,721 COCONUT structures, not read by the overlay).
- **No provenance column.** Its meta columns are inchikey14, normalized_smiles, adduct, ionization_mode, instrument_type, precursor_mz and formula. The dataset's subtitle says "External MS2 spectral library (GNPS+MassBank+MoNA) merged"; its description is empty and its licence is CC0-1.0.
- **Overlay rows:** all 200,724 rows have ≥ 3 positive peaks, so all enter the overlay (16,093 sit at the 128-peak cap). 196,837 are positive mode and 3,887 negative. `ext_mass.parquet` has no `exact_mass` column, so the overlay reads it and ignores it.
- **"nist" scan** (every string column of every table): 7 rows, all inside InChIKey14 letter strings (e.g. `JEDGNISTXIZHCI`). In `coconut_index` it matched 13 InChIKeys and 47 compound names (genistein, nistatina…). None names a data source.
- **Upstream cross-match** (`scripts/extlib_upstream.py`). Each row is matched against GNPS, MassBank-harmonized (102,403 spectra with a precursor) and MoNA's MSnLib export (86,138), with |precursor difference| ≤ .02 Da and a cosine over the top 30 peaks.
  - **First run:** GNPS's no-propagated export, 868,735 spectra, cosine ≥ .95. Only 3,278 rows matched, leaving 197,446 (98.4%) unattributed, with best-cosine median .19 (`manifests/extlib_upstream.json`). Those rows were not in train.parquet either: 1,091 extlib rows match a train spectrum (`manifests/extlib_vs_train.json`).
  - **Second run:** GNPS's full export `ALL_GNPS.mgf`, 2,003,814 spectra, propagated and synthesis libraries included.
    - At cosine ≥ .95: 83,477 rows attributed. The rest are near-matches (median best cosine .92).
    - At ≥ .85 (`manifests/extlib_upstream_allgnps_cos85.json`):

  | Upstream (best match, ALL_GNPS, cosine ≥ .85) | Rows | Share |
  |---|---:|---:|
  | GNPS MULTIPLEX-SYNTHESIS-LIBRARY (partitions 1–6) | 187,519 | 93.4% |
  | GNPS, other libraries (REFRAME 3,712, NIH, Tübingen, …) | 8,876 | 4.4% |
  | MassBank (direct + GNPS mirror) | 1,526 | 0.8% |
  | MoNA (direct + GNPS mirror) | 375 | 0.2% |
  | **Unattributed** | **2,428** | **1.2%** |

  - **The bulk:** the MULTIPLEX-SYNTHESIS spectra are LC-ESI-Orbitrap spectra of acyl amides, polyamine conjugates and acylated bile acids, mostly as [M+H]+, [M+NH4]+, [M+Na]+ and [M+H-H2O]+. extlib carries them with slightly different peak processing, hence the near-matches.
  - **GNPS-NIST14-MATCHES:** 126 rows match it at .95 and 258 at .85. That GNPS library's spectra are GNPS user data annotated by matching against NIST14, not NIST reference spectra. By Rule B1's own wording they are kept, and the reading is recorded here. No match names any other NIST library, and train.parquet has none among its `ingest_lib` values.
- **Licence reading (B2):** CC0 claimed; 98% is GNPS (CC0 by default), about 1% is MassBank / MoNA under its own CC licences, and 1.2% is unattributed. It is flagged like the v4g bundle for the eligibility review. DECISIONS 3 first read "98.4% unattributable"; DECISIONS 7 corrects that reading.

## samartalwar/casmi-2026-spectral-library-massbankharmonized

- **Files:** 3 files, 0.05 GB. `spectra.parquet` has 139,744 rows and 24 columns, with full per-record attribution (source, source_institution, license, authors, publication, copyright). The other two are `structures_with_fingerprints.parquet` (20,204) and `spectra_preview.csv`.
- **Source and institutions:** `source` is "MassBank" for all 139,744 rows, across 60 contributing institutions (BAFG 20,658, Athens_Univ 5,633, …).
- **Per-record licences:** CC BY 49,317; CC BY-NC-SA 32,754; CC BY-SA 21,630; dl-de/by-2-0 20,658; CC BY-NC 8,434; CC0 6,951. That makes **41,188 non-commercial records** (29.5%). The dataset itself is CC-BY-NC-SA-4.0.
- **`is_casmi_subset`:** 648 rows (the expected 648). The overlay drops them.
- **Overlay rows:** 124,160 after the overlay's own filters (not a CASMI subset, SMILES present, ≥ 3 positive peaks; 14,988 rows have fewer).
- **"nist" scan** (17 string columns): 28 rows inside InChIKeys, 198 compound names (genistein family), and 12 rows of one publication with the author "Nistor, C.". None names a data source.

## v80 scorer: output of popwenman/casmi26-scorer-train-v80 (last run 2026-11-05 16:19 UTC)

- **Inputs:** `data_audit.json` names one source, `/kaggle/input/competitions/enveda-CASMI26-molecule-id-mass-spectra/train.parquet`. It records sha256 `9423f90e...`, **equal to our train.parquet**, with 2,539,608 input rows, 2,430,327 accepted spectra and 273,833 molecules. `config_used.json` has `external_paths: []` and `epochs: 80`.
- **Training:** `training_result.json` records early stopping at epoch 56 (best epoch 52, diagnostic MRR@25 .660 on a random 10% molecular holdout), then a refit on all data for 52 epochs. The log never mentions test.parquet, NIST, MassBank, GNPS or MoNA.
- **The checkpoint F0 uses:** `casmi_spectrum_model_ours_v80/final_model.pt`, sha256 `c08d2101...`.
- **`kit_staged/`:** a copy of sanpier's public kit. Its final_model.pt (`44436b2d...`), model.py, features.py and config.json match the public pins.
- **Provenance:** better than sanpier's own checkpoint (whose training is the author's statement). It meets the organiser's "third-party weights need the training code" literally: the kit's `train.py` and `prepare.py` are in the output.

## Packaging notes (Part C)

- **Snapshots:** the private snapshots `exp029-extlib`, `exp029-massbank` and `exp029-scorer-v80` are file-for-file copies (D8 removes 0 rows). The exception is v80, which leaves out four `kit_staged/__pycache__/*.pyc` files: Kaggle dropped them on the first upload, and no code path reads them (`MANIFEST.json` records the exclusion).
- **Duplicate-bundle fallback:** the v80 output's `kit_staged/` makes the source's `find_bundle` see two matching public bundles. The source then falls back to the bundle whose path contains `casmi-spectrum-model-v1`, and F0 mounts the same tree, so it takes the same path.
