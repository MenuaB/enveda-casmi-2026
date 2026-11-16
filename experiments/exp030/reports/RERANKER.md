# R1 — our reranker of the chain's own candidates (EXP030 Part C)

**Verdict: R1 is not built.** The gates were read once, on the outer out-of-fold lists. G1, G2, G4 and G5 pass, but **G3 fails on CAT2**: of the 151 CAT2 queries
the base answers at rank 1, 6 lose rank 1 (4.0 %, bar ≤ 2 %). By PLAN 3.3, any failing gate means no R1, and nothing is refitted after the reading
(DECISIONS 11).

## The reading (base = N1b after Rule N: N-1c at `LAM` .35, then the overlay; 48 features)

| Stratum | Molecules (identities) | Base MRR | R1 out-of-fold | Δ [95 %] | Gained / lost | Base rank-1 lost |
|---|---:|---:|---:|---:|---:|---:|
| NPX | 250 (250) | .9385 | .9554 | +.0169 [+.0069, +.0283] | 13 / 3 | 0 of 225 |
| CAT2 | 224 (112) | .8065 | .8765 | +.0700 [+.0353, +.1046] | 46 / 9 | **6 of 151 (4.0 %)** |
| NIT | 400 (400) | .3933 | .5530 | +.1597 [+.1335, +.1858] | 141 / 5 | 2 of 118 (1.7 %) |
| ABS | 97 (59) | 0 | 0 | 0 | 0 / 0 | — |

| Gate | Reading | Result |
|---|---|---|
| G1 | C = .16 Δ_NPX + .31 Δ_CAT2 + .13 Δ_NIT = **+.0452** [+.0340, +.0569]; equal weights +.0822 | pass |
| G2 | every stratum Δ > 0, lower bounds +.0069 / +.0353 / +.1335 | pass |
| G3 | NPX 0 %, **CAT2 4.0 %**, NIT 1.7 % | **fail** |
| G4 | 0 ties in 874 gated molecules (tie-split MRR = MRR) | pass |
| G5 | 0 identities split across folds; the generated notebook cell reproduces the training table (max \|Δ\| 0.0) and every list on NPX (250) and CAT2-BENCH (171) | pass |

- **Selection.** All five outer folds chose LightGBM LambdaRank (7 or 15 leaves), using the score alone, everywhere, over the 25 plus the outside candidates; inner
  C .046–.050. The full-data choice (what would have shipped) is logistic C = 1 with the same use.
- **The G3 failures.** 6 CAT2 queries on 5 identities (one identity in both halves) fall from rank 1 to rank 2.

## What the gain rests on (descriptive; `manifests/r1_diagnostics.json`; no refit)

- **The model's main inputs.** The fold model's split gain sits mostly on the chain's own ranks: position 43 %, pre-fusion rank 26 %, baseline rank 5 %, neural cosine
  5 %, PubChem rank 4 %. The shipped logistic model weighs PubChem rank, outsider source rank, PubChem source, the natural-product flag, the mass penalty, the neural
  cosine, popularity and the spectral-library flag.
- **The chain's priors separate the proxies' truths for reasons that come from how the proxies were built:**

  | Stratum | Truth has the spectral-library flag | Other rows | Truth natural-product flag | Other rows | Truth popularity (mean) | Other rows |
  |---|---:|---:|---:|---:|---:|---:|
  | NPX | 87.6 % | 6.1 % | 99.6 % | 38.5 % | 12.7 | 1.6 |
  | CAT2 | 86.6 % | 1.6 % | 100 % | 28.8 % | 3.1 | 0.7 |
  | NIT | 0 % | 2.3 % | 0 % | 15.8 % | 0 | 1.1 |

  NPX and CAT2 truths are structures with deposited spectra: NPX by definition, CAT2 because its query spectra come from public libraries. NIT truths are absent
  from the popularity table altogether. A hidden molecule of the OTHER or PUBCHEM class need not share either pattern. So even the strata that pass would not show
  that the gain transfers. The gate that failed is the rank-1 safety bar, which exists for exactly this risk: on the hidden split, 91 % of the credit is at rank 1
  (EXP021).
- **Context: V1 scored .099** with the published logistic reranker (fitted on one not-in-train set, where truths sit outside the list). The hidden split
  punished it even more than the strata predicted (−.39 against −.30).

## What the measurement cost and found on the way

- **The overlay's libraries contain the CAT2 query spectra.** 220 of 224 queries matched at cosine 1.0, and F0's CAT2 MRR is .94 with them against .80 without. Held-out
  identities were removed from the overlay's references for every reading (DECISIONS 8). Any later use of CAT2 with this chain must do the same.
- **The fragment check depends on the NumPy version.** It reads collision energies with `float()` on one-element arrays. Kaggle's NumPy converts them, NumPy 2.5 raises,
  and then the spectrum selection changes; on NIT, 18 of 400 lists differed. A replay-only shim reproduces the Kaggle run byte for byte (DECISIONS 9). Any local
  replay of this chain needs it.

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
