# EXP028 generator: data, folds, models, runs, evaluation tables, G1

Every number below is read from a file under `manifests/` or `CASMI_Experiment_028/` by `gen/make_generator_report.py`; denominators are molecules and identities of the full set (unreached = miss).

## 1. Data, exclusions, leakage

- Training index: **1097851 spectra** after the peak-level exclusion (1097931 before; {'0': 986624, '1': 111307} by source 0 = train.parquet, 1 = MassSpecGym train fold), 191977 identities; by ion {'[M+H3N+H]+': 26730, '[M+H]+': 964298, '[M+K]+': 7413, '[M+Na]+': 86837, '[M-H2O+H]+': 11016, '[M]+': 1637}; by instrument {'IonTrap': 4635, 'Orbitrap': 438643, 'QTOF': 139270, 'QqQ': 5316, 'other': 9402, 'timsTOF': 498517}.
- Rows removed before that: not in MIST's positive ion vocabulary 930585, adduct flagged bad 102697, in-source fragments 2808, formula differs from the structure 17205, excluded identity 491800 (train.parquet) + 82783 (MassSpecGym).
- Peak-level exclusion (DECISIONS 9): 80 training rows are the same spectrum as an evaluation spectrum under another structure label; by set {'cat2abs': 68, 'g_abs': 68, 'g_hold': 5, 'g_msg': 7}.
- Exclusion keys: seeds {'ABS': 59, 'CAT2': 112, 'FRIGID_LIST': 8830, 'HOLD_FOLD': 55620, 'MSG_TEST': 3229, 'MSG_VAL': 3495, 'NPX': 250, 'NP_EXAMPLES': 250}; twin-expanded {'ABS': 59, 'CAT2': 112, 'FRIGID_LIST': 9495, 'HOLD_FOLD': 56592, 'MSG_TEST': 3289, 'MSG_VAL': 3537, 'NPX': 267, 'NP_EXAMPLES': 267}; 64548 keys in all.
- Leakage check (read from the written files): all items zero = **True**; failing fixtures fire = **True** ({'C2_fires': True, 'T1_fires': True, 'T2_fires': True, 'T3_fires': True}). Train {'H1_gold_hold_keys_in_index': 0, 'M1_gmsg_keys_in_index': 0, 'T1_rows_key_in_exclusions': 0, 'T1b_rows_shipped_key_in_exclusions': 0, 'T2_identities_equal_eval_truth': {'cat2': 0, 'g_abs': 0, 'g_hold': 0, 'g_msg': 0, 'g_npx': 0}, 'T3_spectra_equal_eval_spectrum': 0, 'T4_msg_test_or_val_rows_in_index': 0}; corpus {'C1_official_key_in_exclusions': 0, 'C1b_plain_key_in_exclusions': 0, 'C2_structures_equal_eval_truth': {'cat2': 0, 'g_abs': 0, 'g_hold': 0, 'g_msg': 0, 'g_npx': 0}, 'structures': 2157318}.
- Decoder corpus: **2157318 structures** {'np': 367807, 'pubchemlite': 316455, 'rand': 1286934, 'train': 186122}; drops {'bad_element': 4867, 'excluded_official_key': 62888, 'excluded_plain_key': 4, 'outside_window_dropped': 136475, 'too_long': 0, 'unconvertible': 0}; sha256 in `manifests/corpus_manifest.json`.

## 2. Evaluation sets

G-ABS 97 molecules / 59 identities / 282 spectra (EXP027 ABS); G-NPX 250 / 1,184; G-MSG 803 MassSpecGym test molecules, one spectrum each (stand-in for FRIGID's unpublished split, DECISIONS 6); G-HOLD 2,000 identities of scaffold fold 0, one spectrum each.

## 3. Models and runs

- **A6a** (released MIST-MSG + FRIGID-base, released benchmark script on G-MSG): not run
- **MIST-ours**: not run.
- **G-B**: not run
- **T4 stage cost** (released weights, Kaggle image): {"molecules": 16, "runs": 78, "mean_run_s": 27.124102564102568, "median_run_s": 25.695, "mean_molecule_s": 132.52375, "mean_spectra_per_molecule": 2.4375, "load_s": 169.6, "peak_gpu_gb": 2.04, "per_stage_s": {"featurise_s": 0.6, "mist_s": 0.9, "dlm_s": 2115.7, "key_s": 3.1}, "settings": "n_required 10, max_attempts 100, batch 16, 2 hypotheses (mass-enumerated), <= 4 spectra", "mean_valid_per_run": 73.24358974358974, "mean_formula_matched_per_run": 9.217948717948717}; fixed stage settings {"max_attempts": 50, "n_required": 10, "hypotheses": 1, "max_spectra": 2, "est_s_per_run": 13.5, "est_stage_h_for_400_molecules": 2.7, "stage_budget_h": 3.0}.

## 4. Decoder selection on G-HOLD (oracle formula, deployed settings)

| set | molecules | reached | top-1 | top-10 | top-25 | identities top-25 | mean Tanimoto of top-1 |
|---|---:|---:|---:|---:|---:|---:|---:|
| G-HOLD, G-A | not run | | | | | | |
| G-HOLD, G-B | not run | | | | | | |

Selected: **gA** (None).

## 5. Reach on the evaluation sets (selected decoder)

| set / reading | molecules | reached | top-1 | top-10 | top-25 | identities top-25 | mean Tanimoto of top-1 |
|---|---:|---:|---:|---:|---:|---:|---:|
| G-ABS, stage hypotheses, deployed | not run | | | | | | |
| G-ABS, oracle formula, deployed | not run | | | | | | |
| G-ABS, stage hypotheses, released-style ceiling | not run | | | | | | |
| G-NPX, stage hypotheses, deployed | not run | | | | | | |
| G-NPX, oracle formula, deployed | not run | | | | | | |
| G-NPX, stage hypotheses, released-style ceiling | not run | | | | | | |
| G-MSG, oracle formula, deployed | not run | | | | | | |
| G-MSG, oracle formula, released-style (FRIGID reports 16.09 % top-1, 18.19 % top-10) | not run | | | | | | |

### By adduct group (molecules; groups: positive_core = a [M+H]+ / [M+Na]+ / [M+NH4]+ / [M+K]+ spectrum; water_loss_only; no_positive_ion = unreached by MIST's ion vocabulary)

| reading | group | n | reached | top-1 | top-10 | top-25 |
|---|---|---:|---:|---:|---:|---:|

## 6. G1

```json
{}
```

## 7. Licences and checkpoint hashes

See `manifests/assets_manifest.json`. Non-commercial flagged: {"non_commercial": ["zenodo_19685145_tarball", "DLM.ckpt", "mist_msg.pt", "mist_canopus.pt", "checkpoints/iceberg/iceberg_msg_model1.ckpt", "checkpoints/iceberg/iceberg_msg_model2.ckpt", "checkpoints/iceberg/iceberg_canopus_model1.ckpt", "checkpoints/iceberg/iceberg_canopus_model2.ckpt", "dlm_inference.ckpt"]}
