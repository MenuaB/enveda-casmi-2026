# EXP027 Part M: the spectrum-candidate cross-encoder (matcher)

**Verdict: G-R and G-X both fail on the final reading. EXP027 ends at Part M** (plan rule, fixed before any score). The matcher is kept, with the proxy sets, as an asset; no Arm R, Arm X, detector or P-GATE was built or submitted.
Every number below is in `DECISIONS.md` (entry in brackets) and in a file under `manifests/`; the first gate reading was **voided** by a validity check and is listed only as such.

## 1. What was trained

| | |
|---|---|
| Task | score a (spectra of one identity, candidate structure) pair; listwise softmax cross-entropy over 64 candidates (truth + 31 hard negatives, ≤ 8 spectral twins, same-formula randoms, up to 24 wrong-adduct-formula decoys in 30% of instances) + 4 in-batch truths |
| Spectrum side | **M-A**: 4-layer d384 transformer over peak tokens, random init, 18.8 M parameters. **M-B**: DreaMS SSL encoder (EXP016 checkpoint, MIT code) per spectrum + projection, backbone learning rate × 0.1, 107.6 M parameters (95.5 M backbone) |
| Candidate side | 6-layer GINE over the heavy-atom graph, formula / mass / fingerprint / ppm-offset tokens; 4 cross-attention blocks read the spectrum tokens; 11.6 M parameters per pair |
| Training data | competition `train.parquet` only (packed_v1 rows with `source` train*, adduct-flag and in-source-fragment rows dropped): 2,413,994 spectra of 2,539,608, about 272 k identities; MassSpecGym is **not** used; fold 0 of the harness `fold_scaffold` is validation and never trained on |
| Optimiser | AdamW lr 3e-4, warm-up 1,500 steps, cosine to 120,000 steps, batch 16, bf16 autocast, ≤ 8 spectra per instance, validation every 4,000 steps on 1,500 + 1,500 fold-0 instances, patience 6 evaluations |
| Excluded from every training list | the proxy identities (NPX + their harness twin component, CAT2, ABS): pool truths, pool negatives, decoy table, twin lists, trained spectra (the check is recomputed by `matcher/build_manifest.py`, see §6) |

## 2. Runs (all with 0 skipped non-finite steps; EFFICIENT_ATTENTION pinned after the cuDNN-SDPA NaN-gradient fault, DECISIONS 18 / 20)

| run | spectrum side | steps | stopped by | hours | logged score (ties for the truth) | **honest score (ties split, fp32 head), clean / hypothesis / mean** |
|---|---|---|---|---|---|---|
| `mb_c27` (seed 27) | M-B | 120,000 | steps | 6.2 | .5485 | **.3870 / .4330 / .4100** (best checkpoint, step 108,000) |
| `ma_c27` | M-A | 88,000 | patience | 4.4 | .3169 | .2635 / .3192 / .2913 (step 64,000) |
| `mb_c28` (seed 28) | M-B | 120,000 (40,000 + resumed) | steps | 2.7 + 4.4 | .3829 (step 116,000; .3456 at the first stop) | .3413 / .3912 / .3663 (step 116,000) |
| `mb_c27_notwins` (no twin negatives) | M-B | 120,000 (48,000 + resumed) | steps | 2.6 + 4.3 | .4092 (step 108,000; .3860 at the first stop) | .3446 / .4012 / .3729 (step 108,000; not comparable: its validation set has no twin negatives) |

`mb_c27/best.pt` sha256 `3bcbdd1ec91251aef2fc244e57a9e52301a61fceb4303cfb53ba6d90abe0e972`; `ma_c27` `ca0baed2…c8a42`; training code commit `f87976727dca9d809a426e675a6b438dab541941` (recorded in each `train_manifest.json`). The first pair of runs (`ma_s27`, `mb_s27`) was trained on pools that held proxy identities as **negatives** (214 identities in 1,183 pools; 360 decoy rows, DECISIONS 24); they are evidence only and were never eligible for a gate. Cleaning removed 1,297 hard slots and 360 decoy rows and did not move validation (`mb_c27` .548 against the dirty `mb_s27` .542, logged rule).
Checkpoint selection (DECISIONS 22 / 25 / 32): `mb_c27`, validation only, before any proxy number; it leads the other runs by more than the pre-set .02 under both the logged and the honest rule.

## 3. The logged validation scores are tie-inflated (DECISIONS 30 / 31)

The listwise loss is invariant to a common offset. `mb_c27`'s scores sit at a median of −175 with a within-instance standard deviation of 3.7 (clean) / 7.0 (hypothesis); bf16 spacing at 128–256 is 1.0, so the truth shared its exact score with at least one negative in **82% (clean) / 79% (hypothesis)** of the 1,500-instance sets, on average with 4.8 / 3.5 negatives. `train.listwise_loss` ranks the truth with a strict `>`, i.e. counts every such tie as a win.

| `mb_c27`, 1,500 + 1,500 instances | clean | hypothesis | mean |
|---|---|---|---|
| ties for the truth (the logged rule) | .5225 | .5745 | .5485 |
| bf16, ties split | .3755 | .4206 | .3981 |
| bf16, ties against the truth | .2914 | .3291 | .3103 |
| fp32 network | .2716 | .3240 | .2978 |
| **final Linear in fp32 (`head_mode = fp32_last`, used for the gates)** | **.3870** | **.4330** | **.4100** |

Full fp32 inference is worse than bf16 (the network was trained in bf16; scores differ by a median of 4.2). Resolving only the output (`fp32_last`, chosen on validation by a rule written beforehand; `fp32_all` is within .0003) gives the honest value. **Every validation number in the training logs of every run is the optimistic reading** and is labelled as such; the lesson for any new ranker: report the share of instances where the truth ties with a negative and quote the tie-split MRR.

## 4. Validity checks of the inference path (DECISIONS 26 – 33; no proxy set touched)

| check | result |
|---|---|
| `train.evaluate` on `best.pt` at batch 16, full sets | .52248 / .57449, exactly the logged values (checkpoint is the logged one) |
| batch dependence (first 300, batch 1 / 4 / 16) | clean .517 / .510 / .523, hypothesis .567 / .562 / .573; by number of spectra, batch 1 against 16 differ by ≤ .008: **none** |
| parity v1 (bf16, ties against the truth) | **failed** its rule: rank identity 91% / 92%, MRR .29 / .33 against the logged .52 / .57 (the rank rule, not the model) |
| parity v2 (`fp32_last`, `Scorer` reorders spectra) | **failed**: rank identity 94.3% / 93.7% (< 97%), MRR agree (|Δ| ≤ .005) |
| parity v3 (`fp32_last`, spectra in the training order) | **passes**: truth rank identical 100% / 99.7%, MRR .3884 / .3884 and .4307 / .4313, largest score difference .033 / .049 |
| order sensitivity (default `Scorer` order against training order) | rank identity 100% / 99% (1 spectrum), 98% / 100% (2), 93% / 96% (3), 85% / 80% (4+); MRR .3840 / .4325 against .3884 / .4307 |

The matcher is mildly order-sensitive (a spectrum-index embedding is added to each spectrum's tokens, and the training order is random): ranks of multi-spectrum queries move, the mean MRR does not. This adds noise to every proxy reading of queries with several spectra.

## 5. Gates (fixed in PLAN M5 before any score)

**Final reading** (DECISIONS 34; `mb_c27/best.pt`, `fp32_last`, production spectrum order; `manifests/gate_final_mb_c27_fp32_last_{cat2abs,npx}.json`). F(w) = reciprocal-rank fusion 1/(60+rank_A0) + w/(60+rank_matcher) over A0's 25; w chosen once on CAT2 = .5.

| G-R | A0 MRR@25 | matcher-only | F(.5) Δ [95% identity-cluster CI] | F(1) Δ | F(2) Δ | needs |
|---|---|---|---|---|---|---|
| CAT2 (224 q, 112 identities) | .7756 | .3385 | **−.1621** [−.2129, −.1124] | −.2288 | −.3082 | ≥ +.020, interval > 0 |
| CAT2 SHADOW / BENCH | .7838 / .7675 | .3548 / .3221 | −.1588 / −.1655 | | | |
| core adduct group (the only group ≥ 20 queries) | | | −.1621, significantly worse | | | none significantly worse |
| NPX (250 q) | .9428 | .1531 | **−.2866** [−.3290, −.2450] | −.4652 | −.6363 | ≥ −.010 |
| ABS (97 q) | 0 | 0 | 0 (A0 has no truth in its 25) | | | |

| G-X (truth in CAT set) | queries | matcher over CAT set | Mirror over CAT set | matcher − Mirror [CI] | needs |
|---|---|---|---|---|---|
| CAT2 | 224 | **.6354** | .8242 | **−.1887** [−.2585, −.1226] | ≥ .25 and ≥ Mirror + .05 |
| NPX | 243 | **.1686** | .8417 | −.6731 [−.7164, −.6235] | same |

**Both gates fail on every line**, in both instrument halves, for every weight, in the same direction. The first reading (bf16 head, ties broken by input order; CAT2 −.1430, NPX −.2599, G-X CAT2 −.1769, NPX .1750 against .8417) is **void as measured** (DECISIONS 28): ties favoured the matcher through A0's input order. It points the same way and is not used.

**Replication** (DECISIONS 25 / 35 / 37): the seed repeat `mb_c28` and the no-twins ablation were resumed to the full 120,000 steps with the patience rule off (a recorded deviation; 0 skipped steps; logged scores .3829 and .4092, tie-inflated like all logs) and scored once each on the proxy sets as a replication check (final `best.pt`, `fp32_last`, production order; read 2026-11-03).

| run (final step) | CAT2, matcher alone | G-R CAT2, Δ at w .5 [CI] (w 1 / w 2) | G-R NPX, Δ [CI] | G-X CAT2, matcher vs Mirror .8242 | G-X NPX, matcher vs Mirror .8417 | honest validation, clean / hyp / mean |
|---|---|---|---|---|---|---|
| `mb_c27` (108,000), the gate checkpoint | .3385 | −.1621 [−.2129, −.1124] (−.2288 / −.3082) | −.2866 [−.3290, −.2450] | .6354 (−.1887) | .1686 (−.6731) | .3870 / .4330 / .4100 |
| `mb_c28` (116,000) | .2674 | −.1582 [−.2112, −.1072] (−.2533 / −.3597) | −.3032 [−.3413, −.2624] | .6211 (−.2030 [−.2668, −.1363]) | .1721 (−.6696 [−.7123, −.6208]) | .3413 / .3912 / .3663 |
| `mb_c27_notwins` (108,000) | .2675 | −.1829 [−.2420, −.1265] (−.2600 / −.3595) | −.3306 [−.3701, −.2932] | .6141 (−.2100 [−.2794, −.1418]) | .1521 (−.6896 [−.7310, −.6445]) | .3446 / .4012 / .3729 (no twin negatives in its validation set: not comparable) |

**Both replicates fail G-R and G-X on every line, in the same direction and about the same size as the gate checkpoint** (core adduct group significantly worse in both; every weight worse than A0). Neither would have passed a gate, so the verdict carries no seed-dependence risk. Under the reporting rule of decision 35 the replicates sit within seed variance of `mb_c27` on the proxy (G-R −.158 / −.183 against −.162; G-X .621 / .614 against .635), and their honest validation scores at the final checkpoints (.366 / .373) remain below `mb_c27`'s .410 by more than the .02 margin of decision 22, so the choice of `mb_c27` holds at the end of training too. The no-twins run is not read as a result about twin negatives: it is one training history and one seed. The bf16 head's tie share differs by run (clean / hyp: `mb_c28` .30 / .23, `mb_c27_notwins` .59 / .49, `mb_c27` .82 / .79), so the logged validation numbers are inflated by different amounts, as found in §3.

## 6. Reproducibility, licences

`manifests/matcher_manifest.json` (`matcher/build_manifest.py`): per-run training script and git SHA, arguments and seed, data-manifest sha256s, checkpoint sha256 against the training-recorded hash, steps / hours / skipped steps / stop reason, and a **leakage check recomputed from the runs' actual input directories**: pool truths, pool negatives, decoy table, twin lists and trained-spectrum identities against the excluded proxy keys (0 in each for the four clean runs; the two dirty-input runs fail it, as they should). The peak-level check of the proxy queries against `train.parquet` is T2 of `manifests/proxy_leakage.json` (0 signature candidates, 0 exact matches).
Licences: `train.parquet` is competition data (competition rules); the EXP020 candidate universe is CC0 / CC BY (PubChem, COCONUT, LOTUS, NPAtlas, ChEBI, LIPID MAPS as recorded in its manifest); DreaMS code MIT (Copyright 2024 Roman Bushuiev), SSL weights `ssl_model.ckpt` sha256 recorded in the manifest, host-allowed and in the CI register; no NIST data or weights; our code is this repository.

## 7. Limits of this result

- A single gate checkpoint from one seed; the repeat and the ablation are replication checks of unequal training history (see §5). Seed variance of the validation score at matched steps was large (about .1 between `mb_c27` and `mb_c28` at 24–40 k steps, logged rule).
- The proxy has 112 CAT2 identities (224 queries), 80% Orbitrap while the hidden set is timsTOF only (the SHADOW half agrees: −.159); CAT2 has one adduct group, so the per-adduct harm check had a single group; truth is in A0's 25 for every CAT2 query, so any Arm R gain would have been an upper bound; NPX is easy for A0 (.943) and can only show harm.
- Hypothesis-formula decoys stand in for the EXP020 formula model; MassSpecGym was not used.
- Spectrum-order sensitivity and bf16 numerics (§3, §4) are properties of this model; the readings are of the model as trained, with the output head resolved.
- The result concerns this model and budget (6.2 H100-hours for the gate run; 49.0 H100-hours spent in all on Part P rehearsals, the proxy runs, Part M, the checks and the five replication jobs (0.54 h) (`sacct`, 48 `exp027` GPU jobs, 2.4 h of it in cancelled or failed jobs; the budget was 110)), not the class of method.
