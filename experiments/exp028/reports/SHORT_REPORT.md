# EXP028 — de novo generation on A0: ended at Part A (the sanity gate failed after its one repair)

**Verdict.** EXP028 stops before any generator number was produced: the released FRIGID pipeline (released MIST-MSG + FRIGID-base, the released `benchmark_spec2mol.py` unmodified) does **not** meet the fixed sanity gate
(top-1 within 3 points of FRIGID's 16.09 % on MassSpecGym) in our environment, neither on my stand-in set (**9.52 %**, 777 spectra) nor after the plan's one repair (**11.17 %**, 779 spectra, band 13.09–19.09 %).
So MIST-ours was never trained or read, **G1 is not evaluated, no P-GEN was built, nothing was submitted to the competition, and no base or candidate changes (A0 .477 stays the base).**
What the run did establish: the decoder and the environment work (true fingerprint + formula: **15 of 24** `[M+H]+` molecules at top-1); the loss is in the MIST fingerprints and/or an unpublished FRIGID test subset
(`[M+H]+` 14.26 % of 589, `[M+Na]+` 1.58 % of 190); and a generator stage on the Kaggle T4 costs **27.1 s per (spectrum, hypothesis) run**, which fixes any future stage at 50 attempts, one hypothesis, two spectra per molecule (about 2.7 h for 400 molecules).

## What was measured

| Item | Number | Receipt |
|---|---|---|
| A6a run 1: G-MSG (803 test molecules, one spectrum each; 777 pass the benchmark's atom filter) | top-1 **9.52 %** (74), top-10 10.55 %; `[M+H]+` 74 / 729, `[M+Na]+` 0 / 48 | `manifests/a6a.json`, `a6a/gate.json`, DECISIONS 24 |
| A6a run 2 (the one repair): G-MSG-S, 803 spectra uniformly from the 17,556 test spectra, reference preprocessed inputs, PubChem-auxiliary token model | top-1 **11.17 %** (87 of 779, SE 1.13), top-10 12.45 %; `[M+H]+` **14.26 %** (84 / 589), `[M+Na]+` 1.58 % (3 / 190); MIST fingerprint Tanimoto 0.542 | `a6a2/gate.json`, DECISIONS 25 |
| Gate (fixed before any run) | band 13.09–19.09 %: **fail by 1.9 points**; FRIGID reports 16.09 % / 18.19 % | PLAN A6a |
| Decoder only, true fingerprint and formula, 24 `[M+H]+` spectra | 15 top-1, 15 top-10 | `a6a.json` |
| Checks | checkpoint complete (120 dropped keys are identical aliases); featuriser = native MIST (max prediction difference 0.0 on 8 spectra; formulas equal on 802 of 803); reference subformula files = mine on 791 of 803 | DECISIONS 24 |
| Kaggle T4 stage test (released weights, image Python 3.13.15 / torch 2.11 / numpy 2.1.3, vendored cp313 wheels) | 27.1 s per run (78 runs, 16 molecules), 132.5 s per molecule at the released settings (14.7 h for ~400 molecules); fp16 impossible (the decoder forces fp32; fp16 logits non-finite) | `manifests/t4_timing.json`, DECISIONS 16–18 |
| Formula hypotheses (EXP020 scorer on A0's proxy dumps), truth formula in the first / first two | G-ABS 81 / 95 of 97; G-NPX 241 / 249 of 250 | `manifests/hypothesis_recall.json` |
| G-B (continued decoder) | 5.84 s per optimiser step at micro-batch 128 (OOM at 256); cancelled at about 5,400 of 22,000 steps when A6a failed, discarded | DECISIONS 22–25 |

## Findings that matter beyond EXP028

1. **Spectra in train.parquet under another structure.** The file-based leakage check found 80 training rows byte-identical (to float32 rounding) in peaks to evaluation spectra but labelled with a different structure; **68 of them are G-ABS spectra
   (40 of the 97 G-ABS molecules)**: e.g. a `[M+NH4]+` spectrum of C18H26N2O2 is in train.parquet as the `[M+H]+` spectrum of C18H29N3O2 (the same precursor mass under another adduct reading). EXP027's exact-equality peak check missed them,
   and A0's spectral library, built from train.parquet, holds those G-ABS spectra under the wrong structure. (DECISIONS 9; `manifests/peak_overlap.json`.)
2. **The released FRIGID number depends on unpublished choices**: the NGBoost token-length models and the data split are not in the release, the decoder's saved training config shows no exclusion file, and its test comment (803 samples)
   does not match the 17,556-spectrum test fold. Our best reproduction is 14.3 % on `[M+H]+` spectra and 11.2 % overall (20 % of the test spectra are `[M+Na]+`, 1.6 %).
3. **Compute reality on this cluster:** all 56 H100s of `research` were allocated for a day (213 queued jobs); the repaired A6a ran on `research_cpu` in 51 shards because no GPU slot was free under the shared cap.

## Resources and rules kept

H100: 10.95 h (A6a 1.7 h, G-B 0.5 h + 8.8 h) of 180; CPU about 1,450 core-hours (scheduler tally; 51 CPU shards dominate); disk 16 GB of 40 (32 GB peak) under `CASMI_Experiment_028/`.
Kaggle: private dataset `exp028-gen-assets` (3 versions), kernels `exp028-env-probe` (CPU), `exp028-t4-test` (3 versions), `exp028-t4-profile` (1); about 4,000 s of the weekly GPU quota; **no competition submission**; ledger `CASMI_Experiment_028/ledger.jsonl`.
No visible test ID or structure was used as a prediction or a truth (the visible spectra only timed the stage); no NIST data or weights, no SIRIUS (MIST's `assign_subforms`), no v4g bundle, FPNet logits, ranker features or sanpier model; labels read only for training index, scoring
and the oracle diagnostic. Licences: FRIGID weights CC-BY-NC-4.0 (non-commercial, flagged), MassSpecGym preprocessing MIT, safe-gpt tokenizer Apache-2.0 (`manifests/assets_manifest.json`, `assets_addendum.json`).
Rules honoured: gates and settings fixed in DECISIONS before each reading (25 entries); one repair for each failure mode (featuriser rounding, G-B memory, MIST batch, A6a); no score-based retry; J2 started before the gate was read (disclosed, decision 24).

## Recommendation, and what is the user's to decide

- Nothing to change in the picks: **A0 stays the base** (`docs/FINAL_CANDIDATES.md`).
- The gate is a reproduction test against a number whose evaluation set is unpublished; the evidence says the pipeline works. **If the user lifts the gate** (their call; the plan's odds were ~35 % for G1, ~10 % for a base change), the chains are ready:
  `scripts/chain_j1b.sh` (MIST-ours, threshold, G-A on G-HOLD; about 25 H100-h) and `chain_j2.sh` (G-B, decoder selection by code, the one read of G-ABS / G-NPX / G-MSG, G1 by code; about 40 H100-h), then Part C
  (`stage/gen028_stage.py` rehearsed on CPU, `scripts/build_pgen.py` written, not run). Expect a day of queue per chain while the cluster is full.
- The ABS-spectra finding (1) is worth a look by EXP027 / the base owners regardless: it says some hidden-like spectra may sit in train.parquet under a different structure, which A0's library search will rank first.
