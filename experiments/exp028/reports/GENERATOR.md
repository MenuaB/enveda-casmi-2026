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

- **A6a** (released MIST-MSG + FRIGID-base, released `benchmark_spec2mol.py` unmodified; gate |top-1 - 16.09 %| <= 3 points):
  - run 1 (stand-in G-MSG: one spectrum per molecule, my native inputs, MassSpecGym-train token model): 777 spectra, top-1 **9.52 %**, top-10 10.55 % -> fail.
  - run 2 (the one repair, DECISIONS 24: G-MSG-S, 803 spectra uniformly from the 17,556 test spectra, reference inputs, PubChem-auxiliary token model): 779 spectra, top-1 **11.17 %**, top-10 12.45 %; [M+H]+ 14.26 % of 589; [M+Na]+ 1.58 % of 190; MIST fingerprint Tanimoto 0.542 -> **fail** (band 13.09-19.09 %).
  - diagnostic (not a gate): decoder alone with the true fingerprint and formula: 15 of 24 at top-1 (`[M+H]+`).
  - checks: {"checkpoint_alias_keys_identical": "120 of 120 fingerprint_conditioner.cross_attention_layers tensors equal the formula conditioner copy", "featuriser_vs_native_mist": "max |p_native - p_mine| = 0.0 on 8 spectra; formulas equal on 802 of 803 spectra", "reference_subformulae_vs_mine": "791 of 803 identical formula sets, 12 differ in one peak"}
- **MIST-ours**: 28545444 parameters, 201696 steps in 3.3 h, best G-HOLD cosine 0.6558 at step 201696; threshold {"threshold": 0.3, "step": 201696, "hold_cosine": 0.6557829976081848, "tanimoto_by_threshold": {"0.1": 0.37457072734832764, "0.15": 0.4097174406051636, "0.187": 0.42370709776878357, "0.2": 0.4274556338787079, "0.25": 0.43665310740470886, "0.3": 0.4402170181274414, "0.4": 0.4389907419681549}}.
- **G-B**: continuation started (micro-batch 256 hit an out-of-memory error after 22 minutes; repaired to micro-batch 128, 5.84 s per optimiser step, 22,000 steps planned from the 36 H100-h rule, DECISIONS 22-23); **cancelled after about 5,400 steps when A6a failed (8.8 H100-h) and discarded**, no G-B weights exist. Probe record: {"sec_per_step": 5.793381690979004, "steps": 22000, "budget_h": 36}
- **T4 stage cost** (released weights, Kaggle image): {"molecules": 16, "runs": 78, "mean_run_s": 27.124102564102568, "median_run_s": 25.695, "mean_molecule_s": 132.52375, "mean_spectra_per_molecule": 2.4375, "load_s": 169.6, "peak_gpu_gb": 2.04, "per_stage_s": {"featurise_s": 0.6, "mist_s": 0.9, "dlm_s": 2115.7, "key_s": 3.1}, "settings": "n_required 10, max_attempts 100, batch 16, 2 hypotheses (mass-enumerated), <= 4 spectra", "mean_valid_per_run": 73.24358974358974, "mean_formula_matched_per_run": 9.217948717948717}; fixed stage settings {"max_attempts": 50, "n_required": 10, "hypotheses": 1, "max_spectra": 2, "est_s_per_run": 13.5, "est_stage_h_for_400_molecules": 2.7, "stage_budget_h": 3.0}.

## 4. Decoder selection on G-HOLD (oracle formula, deployed settings)

**Not run: A6a failed after its one repair (DECISIONS 25), so MIST-ours was never read for anything and no generator reading below exists.** The tables are kept so that a continuation fills the same cells.

| set | molecules | reached | top-1 | top-10 | top-25 | identities top-25 | mean Tanimoto of top-1 |
|---|---:|---:|---:|---:|---:|---:|---:|
| G-HOLD, G-A | 2000 | 1893 | 57 | 77 | 77 | 77 of 2000 | 0.324 |
| G-HOLD, G-B | 2000 | 1993 | 96 | 152 | 152 | 152 of 2000 | 0.397 |

Selected: **gB** (forced by argument).

## 5. Reach on the evaluation sets (selected decoder)

| set / reading | molecules | reached | top-1 | top-10 | top-25 | identities top-25 | mean Tanimoto of top-1 |
|---|---:|---:|---:|---:|---:|---:|---:|
| G-ABS, stage hypotheses, deployed | 97 | 90 | 2 | 3 | 3 | 3 of 59 | 0.186 |
| G-ABS, oracle formula, deployed | 97 | 90 | 2 | 3 | 3 | 3 of 59 | 0.196 |
| G-ABS, stage hypotheses, released-style ceiling | 97 | 90 | 3 | 3 | 3 | 3 of 59 | 0.196 |
| G-NPX, stage hypotheses, deployed | 250 | 230 | 12 | 26 | 26 | 26 of 250 | 0.320 |
| G-NPX, oracle formula, deployed | 250 | 230 | 12 | 26 | 26 | 26 of 250 | 0.320 |
| G-NPX, stage hypotheses, released-style ceiling | 250 | 232 | 16 | 30 | 31 | 31 of 250 | 0.327 |
| G-MSG, oracle formula, deployed | 803 | 790 | 3 | 8 | 8 | 8 of 803 | 0.233 |
| G-MSG, oracle formula, released-style (FRIGID reports 16.09 % top-1, 18.19 % top-10) | 803 | 795 | 2 | 7 | 7 | 7 of 803 | 0.235 |

### By adduct group (molecules; groups: positive_core = a [M+H]+ / [M+Na]+ / [M+NH4]+ / [M+K]+ spectrum; water_loss_only; no_positive_ion = unreached by MIST's ion vocabulary)

| reading | group | n | reached | top-1 | top-10 | top-25 |
|---|---|---:|---:|---:|---:|---:|
| G-ABS stage deployed | no_positive_ion | 7 | 0 | 0 | 0 | 0 |
| G-ABS stage deployed | positive_core | 34 | 34 | 2 | 2 | 2 |
| G-ABS stage deployed | water_loss_only | 56 | 56 | 0 | 1 | 1 |
| G-NPX stage deployed | no_positive_ion | 13 | 0 | 0 | 0 | 0 |
| G-NPX stage deployed | positive_core | 232 | 230 | 12 | 26 | 26 |
| G-NPX stage deployed | water_loss_only | 5 | 0 | 0 | 0 | 0 |
| G-ABS oracle deployed | no_positive_ion | 7 | 0 | 0 | 0 | 0 |
| G-ABS oracle deployed | positive_core | 34 | 34 | 2 | 2 | 2 |
| G-ABS oracle deployed | water_loss_only | 56 | 56 | 0 | 1 | 1 |
| G-NPX oracle deployed | no_positive_ion | 13 | 0 | 0 | 0 | 0 |
| G-NPX oracle deployed | positive_core | 232 | 230 | 12 | 26 | 26 |
| G-NPX oracle deployed | water_loss_only | 5 | 0 | 0 | 0 | 0 |

## 6. G1

```json
{
 "chosen_decoder": "gB",
 "selection": "forced by argument",
 "hold_top25_identities": {
  "gA": 77,
  "gB": 152
 },
 "g_abs_top25_identities": 3,
 "g_abs_identities": 59,
 "g_npx_top25": 26,
 "g_npx_n": 250,
 "thresholds": {
  "g_abs": 3,
  "g_npx": 25
 },
 "passed": true,
 "setting": "deployed (max_attempts 50, 1 hypothesis, <= 2 spectra, stage hypotheses)"
}
```

## 7. Licences and checkpoint hashes

See `manifests/assets_manifest.json`. Non-commercial flagged: {"non_commercial": ["zenodo_19685145_tarball", "DLM.ckpt", "mist_msg.pt", "mist_canopus.pt", "checkpoints/iceberg/iceberg_msg_model1.ckpt", "checkpoints/iceberg/iceberg_msg_model2.ckpt", "checkpoints/iceberg/iceberg_canopus_model1.ckpt", "checkpoints/iceberg/iceberg_canopus_model2.ckpt", "dlm_inference.ckpt"]}
