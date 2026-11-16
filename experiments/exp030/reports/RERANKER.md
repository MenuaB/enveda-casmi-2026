# R1 — our reranker of the chain's own candidates (EXP030 Part C)

<!-- RESULTS -->

## How it was built (fixed before the reading; DECISIONS 6–8)

### Strata and their data

| Stratum | Molecules (identities) | Stands for (hidden class, EXP021) | Base lists from |
|---|---:|---|---|
| NPX | 250 (250) | TRAIN: the truth has library spectra | EXP027 `q4_npx` frozen-pipeline files + a real CPU replay of every later stage of F0 |
| CAT2 | 224 (112; BENCH + SHADOW twins) | OTHER: catalogue answer, weak library | EXP027 `q4_cat2abs` + the same replay |
| NIT | 400 (400) | PUBCHEM: structure absent from train | Enveda-180 not-in-train structures (`build_nit.py`); F0's frozen pipeline on a Kaggle T4 (`exp030-nit`, never submitted) + the same replay |
| ABS | 97 (59) | no credit possible | bystanders in the CAT2 replay; reported, never gated |

- **Replay** (`replay_base.py`): F0's packaged notebook from the frozen pipeline's saved outputs onward, with one line replaced (`PIPELINE_DONE = True`) and the neural device
  set to CPU; the two neural passes, their z-average, the outside candidates, the consensus, the fragment check, the v8 mass prior, the final layer, the rank-1 rule and the
  overlay all run for real. **Validity:** started from F0's T4 rehearsal files it reproduces that run's `neural_ours.parquet` (max |Δ| 2.4e-6) and every list byte for byte.
- **N-1c** (when Rule N adopts it) is applied after the replay by the audited copy, inside each twin-free half (CAT2 + ABS: BENCH and SHADOW separately), exactly as the N1
  cell acts on the same list; the N-1c neighbour score of every row uses the same network.
- **The overlay** acts after R1 in the notebook, so every list (base and R1) is scored after it. Its reference libraries contain the CAT2 query spectra themselves (220 of 224
  queries matched at cosine 1.0); held-out identities are removed from its references for CAT2 + ABS and NIT (DECISIONS 8), and the overlay is emulated exactly from the
  full record of its qualifying references. NPX keeps its references (other-library spectra of training identities, by NPX's definition).
- **NIT caveat:** the Enveda-180 release's not-in-train structures are a drug-like screening library (median mass 324, 1 % NP-like, 0 % in COCONUT, 97 % in PubChem).

### Features (`manifests/feature_list.json`, frozen before any fit)

46 columns from the plan's groups: neural score / cosine / fingerprint / spread / ok; ICEBERG, GLACIER; log ranks (baseline, main, pre-fusion, engine 2, PubChem, outsider source);
outsider source; candidate count; inside flag and log position; mass error against the chain's timsTOF centre (ppm, distance, the chain's penalty); the chain's popularity /
spectral-library / natural-product priors; the fragment check's per-molecule margins; library match and its < .7 / < .9 flags; precursor m/z; spectra count; adduct group;
within-molecule z-scores and the neural rank. Plus the N-1c neighbour score and its z when the network stage is in the base. No SMILES, fingerprint, structure key, id or
label-derived column. Every feature is computable at the stage's position in the hidden run: the table was built from F0's real T4 files with 0 missing columns.

### Model search (PLAN 3.2, fixed)

- Rows: the list handed to the stage (25) and the candidates scored just outside it; target = candidate key equals truth key.
- Model settings: logistic regression (L2, C .01 / .1 / 1, class weights balanced per molecule), LightGBM LambdaRank (200 trees, learning rate .05, 7 / 15 leaves, 20 per
  leaf); seed 30.
- Use of the score: z(−log position) + α z(score) with α .25 / .5 / 1 / 2, or the score alone; where the library match is < .7, < .9 or everywhere; over the 25 or the 25 +
  outside candidates. 5 × 5 × 3 × 2 = 150 configurations; "no stage" always allowed.
- Nested identity-grouped 5-fold cross-validation (StratifiedGroupKFold by truth key, stratified by stratum). Inner folds pick the configuration with the largest composite
  C = .16 Δ_NPX + .31 Δ_CAT2 + .13 Δ_NIT among those with every stratum's inner Δ ≥ −.005. The outer out-of-fold lists are the gate reading, read once.
- The stage (`r1_stage.py`) evaluates LightGBM trees in numpy (equal to LightGBM's prediction), so no library version enters the hidden run; ties keep the incoming order.

### Gates (PLAN 3.3)

| Gate | Bar |
|---|---|
| G1 | C ≥ +.008 and its 95 % lower bound > 0 (2,000 bootstrap draws over identities within strata) |
| G2 | NPX, CAT2, NIT each: Δ ≥ −.005 and lower bound ≥ −.020 |
| G3 | each stratum: ≤ 2 % of the base's rank-1 answers lose rank 1 |
| G4 | truth tied with another candidate in < 1 % of the gated molecules; MRR quoted tie-split |
| G5 | 0 identities split across folds; the notebook stage reproduces the training table (≤ 1e-6) and the lists on a stratum sample given the same model |

### Reproduce

From the repo root (`wt-exp030`), harness Python for data, notebook Python for training:

1. `build_nit.py --out CASMI_Experiment_030/nit/v1 --receipt experiments/exp030/manifests/nit_manifest.json` (Enveda-180 Zenodo 21346580 via the harness store).
2. F0's frozen pipeline on NIT: `build_nit_kernel.py`, kernel `exp030-nit` (or any GPU runner of F0's notebook with the NIT spectra as the competition test).
3. `replay_base.py --record-overlay` per set (NPX, CAT2 + ABS from EXP027's run directories; NIT from step 2), then `overlay_refs.py` per set.
4. `assemble_strata.py --lam <Rule N's LAM or none> --out DATA`.
5. `train_reranker.py --data DATA --features experiments/exp030/manifests/feature_list.json --out OUT --manifests experiments/exp030/manifests`.
6. `check_g5.py` on NPX and CAT2-BENCH, then `read_gates.py`.
