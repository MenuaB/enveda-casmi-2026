# EXP028 decisions

Numbered; every reading and deviation is written before the score it concerns. No EXP028 score exists at the time of
entries 1–8.

## 2026-11-02 — Part A readings (no score exists)

1. **Eligibility of the FRIGID weights (PLAN A2 rule applied): G-A is allowed.** Source: Zenodo record 19685145
   ("FRIGID: Scaling Diffusion-Based Molecular Generation from Mass Spectra at Training and Inference Time", created
   2026-04-21), licence `cc-by-nc-4.0`, access `open`, one file `frigid_pretrained_checkpoints.tar.gz` (2,804,076,946
   bytes, md5 1059c193b5f3dd7034079076e943389b, verified after download). The archive holds `DLM.ckpt`, `mist_msg.pt`,
   `mist_canopus.pt`, `checkpoints/iceberg/iceberg_{msg,canopus}_model{1,2}.ckpt` (sha256 in `manifests/assets_manifest.json`).
   Rule: open licence (NC allowed) **and** public training code. FRIGID's `scripts/train.py` and
   `configs/fp2mol_pretraining.yaml` are public (code Apache-2.0). Both conditions hold, so G-A is allowed. **Flag:
   non-commercial (CC-BY-NC-4.0).** The release holds **no NGBoost token-length models and no MassSpecGym data files**
   (`token_models/models/` and `data/msg/` are absent from the clone and the archive): both are built here (entries 5, 6).
   The decoder's pretraining corpus is the Hugging Face dataset `datamol-io/safe-gpt` (streamed by `utils_data.py`); the
   tokenizer is `datamol-io/safe-gpt` (Apache-2.0, snapshot 3d5fa0988383e898d5ac5db7cd52bf715bc37061, cached under
   `CASMI_Experiment_028/hf_home`). The pretraining structures cannot be checked against our evaluation identities: G-NPX
   truths may have been seen by the decoder as structures (no spectra), G-ABS truths are absent from PubChem by
   construction and so are the cleaner reach set. GENERATOR.md carries this caveat.
2. **MIST ion vocabulary = FRIGID's `ION_LST` (seven positive ion types).** `FormulaTransformer.adduct_dim` is 8 and
   `ION_LST` holds `[M+H]+, [M+Na]+, [M+K]+, [M-H2O+H]+, [M+NH4]+, [M]+, [M-2H2O+H]+`: the water-loss precursors of the
   hidden-like adducts are native, **negative-mode adducts are not** (`[M-H]-`, `[M+CH2O2-H]-`, `[M-H2O-H]-` have no slot,
   one spare index). No ion type is added: negative-mode spectra are neither trained on nor queried. A molecule with no
   spectrum in `ION_LST` is **unreached** and counts as a miss in every denominator (G-ABS: 29 of 282 spectra are
   negative-mode; G-NPX: 389 of 1,184). The counts of reached molecules go in the generator tables.
3. **Instrument and collision energy.** The plan's "instrument and collision-energy tokens on" reads, in MIST's code, as
   `embed_instrument: true` only: MIST has an instrument embedding (`instrument_embedder`, one-hot over
   `instruments = sorted(set(instrument_to_type.values()))`) and **no collision-energy input**. `embed_instrument: true`
   is the single config change (as PLAN B1 states); no CE token is invented. The instrument map gets one addition
   (`timsTOF` → its own type, besides the harness classes orbitrap / qtof / iontrap / fticr / qqq / unknown), set in the
   data prep, because 1.15 M train spectra are timsTOF and the hidden set is timsTOF only. MIST-ours trains from scratch
   so the wider one-hot is free.
4. **Ranking and pooling (PLAN B4 made exact).** Released code (`benchmark_spec2mol.py` + `generate_with_formula_filter`)
   draws samples until `n_required` **unique** formula-matched molecules (10) or `max_attempts` samples (100), sorts the
   matches by Tanimoto to the **predicted** fingerprint, and evaluates `predictions[:top_k]` (`top_k` is an evaluation
   slice, not a sampling knob). EXP028 keeps those settings per (spectrum, formula-hypothesis) run, pools the runs of a
   molecule, and ranks by **frequency = the number of runs that produced the structure**, ties by hypothesis rank, then
   by the structure's position in the released per-run order (Tanimoto to the predicted fingerprint, descending), then
   by SMILES. For a single run this reproduces the released ranking exactly. Correction to PLAN C2 / risk table: the
   cost knob that replaces "top_k 100 → 50" is **`max_attempts` 100 → 50** (and then `n_required` 10 → 6); the other two
   knobs (hypotheses 2 → 1, spectra 4 → 2) stand, order unchanged.
5. **NGBoost token-length model (released: absent).** Trained here on SAFE token counts of the A5 corpus formulas
   (features Br C Cl F H I N O P S; the released scripts' feature set), fixed hyper-parameters, no Optuna search
   (record them in `manifests/token_model.json`); `sigma_lambda` 3.0 (the released benchmark default). For A6a the same
   model class is trained on MassSpecGym **train** structures only, so that the sanity run uses nothing from the test fold.
6. **G-MSG definition.** FRIGID's `data/msg/split.tsv` (803 test spectra in its comment) is not published. G-MSG here =
   **803 MassSpecGym test-fold molecules sampled with seed 28, one spectrum each** (the molecule's first spectrum in file
   order; ties none), `fold == test` of `MassSpecGym1.5.tsv` (17,556 test spectra, 3,170 test SMILES, 2,998 first-block
   keys). This is a stand-in for FRIGID's split, not the same set: the A6a comparison (within 3 points of 16.09 %) is read
   with that caveat and with the binomial standard error (~1.3 points at n = 803).
7. **G-HOLD folds.** `casmi_harness.design.assign_folds` is deterministic (no seed argument; hashed tie-breaks), and the
   harness structure table `CASMI_Experiment_015/harness_v1/structures.parquet` already stores its result as
   `fold_scaffold` (278,091 structures, five folds of ~55.6 k, twins in one fold). G-HOLD uses `fold_scaffold == 0`,
   minus the A3 exclusions; seed 28 only fixes the 2,000-spectrum sample. Row alignment: `packed_v1/meta.parquet` has the
   train rows as `spec_id = train:<row>` with `official_key`, harmonised `adduct`, `instrument_class`, `ce_ev` and the
   flags `flag_adduct_bad / flag_isf / flag_dup_conflict` (training excludes `flag_adduct_bad`).
8. **Clarification of a plan number.** PLAN B1's "train.parquet holds 33 such spectra" is the **timsTOF** count: by the
   harmonised adduct of `packed_v1/meta.parquet` (train rows only) timsTOF holds 24 `[M-H2O+H]+` and 8 `[M-2H2O+H]+`
   (32). Over all instruments train.parquet holds 21,682 `[M-H2O+H]+` and 3,439 `[M-2H2O+H]+` (Orbitrap 14,344 + 1,912,
   QTOF 4,429 + 1,058, other classes the rest), so the encoder does see water-loss precursors, just not on the hidden
   instrument. The reach by adduct group is reported; no gate or threshold changes. Train rows' shipped and harmonised
   adducts agree.

## 2026-11-02 — Part A findings and repairs (no EXP028 score exists)

9. **Peak-level exclusion added to the training index (repair of one failure mode found by the file-based check).** The first run of
   `prep/check_leakage.py` read T1 / T2 / T4 / H1 / M1 = 0 and the fixture fired, but **T3 (training spectra whose cleaned, scale-free peak signature equals an
   evaluation spectrum's) read 80**: training rows that are the same spectrum as an evaluation query but carry a **different structure label**, so identity
   exclusion cannot see them. Traced one case: G-ABS spectrum `s_4de4b495` (`[M+NH4]+`, precursor 320.23396, CE 20,40,60, truth C18H26N2O2) is the same 549 peaks
   as four train.parquet rows of library `enveda-180` labelled `[M+H]+` C18H29N3O2 (truth formula + NH3: the same precursor mass read under another adduct
   hypothesis). Repair (`prep/finalize_train_index.py`): every training row whose signature equals an evaluation spectrum (G-ABS, G-NPX, G-MSG, G-HOLD and the whole
   EXP027 CAT2 / ABS fixture) is removed; `train_index_final.parquet` is the index used by training; `shard_pos` maps its rows to the subformula shards.
   Result (`manifests/peak_overlap.json`): **80 of 1,097,931 rows dropped** (68 for G-ABS, i.e. 40 of the 97 G-ABS query molecules have at least one spectrum
   duplicated in train.parquet under another structure; 5 G-HOLD; 7 G-MSG), 33 training identities involved, 72 of the 80 timsTOF. The check is re-read on the
   final index and must read 0 for every item, with a T3 fixture added. Note for the record, not for EXP028 to act on: EXP027's `proxy_leakage.json` T2 reports
   0 peak-list matches for CAT2 / ABS in train.parquet because it compares the m/z and intensity lists exactly; the two copies of the spectrum above differ by at most
   5e-5 in m/z and 5e-8 in relative intensity (float32 rounding between the releases), so an exact comparison misses them while a rounded signature finds them. A0's
   spectral library, built from the mounted train.parquet, holds these 68 G-ABS spectra under the other structure (library similarity ~1.0 against a different molecule).
