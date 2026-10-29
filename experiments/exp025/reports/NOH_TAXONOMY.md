# EXP025 Part B — where is the truth lost for molecules without an [M+H]+ spectrum?

Committed before any Part C fix was designed. Diagnosis on EXP024's **B0** BENCH v1 stage dump (1,135 molecules; B0 = `exp024-b0` v1, public .463). BENCH labels are used for
diagnosis only (the B0 pipeline saw the unlabeled test file). Scripts: `scripts/noh_taxonomy.py`, `scripts/noh_fpnet_remap.py`, `scripts/render_taxonomy_md.py`; outputs under
`CASMI_Experiment_025/taxonomy/` and `remap/`. The taxonomy reads all of BENCH (both halves) because it is a diagnosis; every tuning decision in Part C is made on half T only and half C is read once per
candidate (ledger).

## Definitions (mutually exclusive, ordered: a molecule is counted at the first step it fails)

| Step | Test |
|---|---|
| **W** neutral mass | the pipeline's neutral mass of the molecule (median over its spectra: what the PubChem window and the formula hypotheses use) is within 10 ppm of the truth's monoisotopic mass; per-adduct arithmetic tabulated against an independent table |
| **S** source | the truth is in at least one source we use: BENCH strata LIB / POOL (train, pool, COCONUT) / PUBCHEM (the PubChem tier); ABSENT truths are re-checked against ChEBI/LIPID MAPS (98,433 structures) and PubChemLite CC0 (385,760) by mass window and official key |
| **F** formula | the truth's formula is among the EXP020 formula hypotheses (k ≤ 3, `form_sel`: cumulative posterior .95, at most 3) |
| **E** engines | the truth is in the candidate set the forward models score (the E006 window and overflow = ICEBERG / GLACIER inputs); otherwise it is lost between the sources and that set (which engine lists hold it, and how far down the native FPNet + prior would put it) |
| **R** scored list | in the scored candidate set; final B0 rank recorded (1, 2-5, 6-25, beyond 25) |

Groups (EXP024 `part_c.add_groups`): NH4_WL = no [M+H]+, positive mode, with [M+NH4]+ / water loss (416); NEG_ONLY = negative mode only (113); OTHER = the rest without [M+H]+ (51); HAS_H = 555, the control.

## Taxonomy (counts and share of the group; all 1,135 molecules)

| group | W | S | F | E | R | n |
|---|---|---|---|---|---|---|
| NH4_WL | 0 (0.0%) | 39 (9.4%) | 8 (1.9%) | 352 (84.6%) | 17 (4.1%) | 416 |
| NEG_ONLY | 0 (0.0%) | 4 (3.5%) | 4 (3.5%) | 55 (48.7%) | 50 (44.2%) | 113 |
| OTHER | 0 (0.0%) | 2 (3.9%) | 2 (3.9%) | 47 (92.2%) | 0 (0.0%) | 51 |
| NO_H (3 groups) | 0 (0.0%) | 45 (7.8%) | 14 (2.4%) | 454 (78.3%) | 67 (11.6%) | 580 |
| HAS_H | 3 (0.5%) | 14 (2.5%) | 4 (0.7%) | 102 (18.4%) | 432 (77.8%) | 555 |

Half T / half C split of the 580 no-[M+H]+ molecules (diagnostic only):

| half | W | S | F | E | R |
|---|---|---|---|---|---|
| C | 0 | 22 | 7 | 235 | 36 |
| T | 0 | 23 | 7 | 219 | 31 |

**Reading.** The loss is overwhelmingly **E**: 454 of 580 molecules without [M+H]+ (78%) have the truth in a source and in the formula hypotheses but outside the candidate set the forward models score
(NH4_WL 85%, OTHER 92%, NEG_ONLY 49%). **S** is 8% (45 molecules: 39 of them NH4_WL ABSENT truths, found in neither catalogue B0 adds), **F** 2%, **W** 0. The control group differs in kind: HAS_H
reaches the scored list for 78% (432 of 555).

## W — neutral-mass arithmetic: not a failure

Every no-[M+H]+ molecule's median neutral mass is within 10 ppm of its truth (0 of 580 are W). The pipeline's adduct constants equal an independent table to ≤ .001 ppm for all ten adducts in BENCH
(max |difference| per adduct in the table), and no spectrum that misses by more than 10 ppm has another adduct of the table that would explain it (0 label-error candidates). The only W rows are three **HAS_H**
molecules (m_cb21ea, m_7cf472, m_b59184) whose spectra sit 2,500-4,100 ppm from the labelled truth (a BENCH data issue, not arithmetic; HAS_H is outside the fix).

| adduct | n_spectra | n_molecules | pipe_within10 | pipe_median_ppm | pipe_p95_abs_ppm | indep_within10 | pipe_minus_indep_max_abs_ppm | n_miss | miss_explained_by_other_adduct |
|---|---|---|---|---|---|---|---|---|---|
| [M+H]+ | 1590 | 555 | 0.996 | 1.541 | 3.588 | 0.996 | 0.000 | 6 | 0 |
| [M+NH4]+ | 688 | 261 | 1.000 | 2.450 | 3.716 | 1.000 | 0.000 | 0 | 0 |
| [M-H]- | 460 | 193 | 0.993 | 0.017 | 1.982 | 0.993 | 0.000 | 3 | 0 |
| [M-H2O+H]+ | 296 | 108 | 1.000 | 2.411 | 4.689 | 1.000 | 0.000 | 0 | 0 |
| [M-2H2O+H]+ | 146 | 51 | 1.000 | 2.271 | 3.962 | 1.000 | 0.000 | 0 | 0 |
| [M+Na]+ | 127 | 45 | 1.000 | 2.029 | 3.601 | 1.000 | 0.000 | 0 | 0 |
| [M+CH2O2-H]- | 51 | 27 | 1.000 | 0.368 | 4.768 | 1.000 | 0.000 | 0 | 0 |
| [M-H2O-H]- | 46 | 28 | 1.000 | 0.749 | 4.467 | 1.000 | 0.000 | 0 | 0 |
| [M+K]+ | 25 | 11 | 1.000 | -1.424 | 4.391 | 1.000 | 0.001 | 0 | 0 |
| [M+Cl]- | 13 | 8 | 1.000 | -0.549 | 4.041 | 1.000 | 0.000 | 0 | 0 |

(`pipe_within10` is the share of spectra whose pipeline neutral mass is within 10 ppm of the truth; the 9 misses are six [M+H]+ and three [M-H]- spectra of the three HAS_H molecules above.)

## S — the truth is absent from every source

45 of 580 (7.8%): NH4_WL 39 (9.4%), NEG_ONLY 4, OTHER 2. All are BENCH-ABSENT (not in the pool, COCONUT or the PubChem tier) and none is in ChEBI/LIPID MAPS or PubChemLite (0 of 59 ABSENT truths in either catalogue).
Nothing to fix by retrieval; this is the class-3 problem closed by EXP023 (generators reach 1-2 hidden molecules).

## F — formula hypotheses

| group | k_le3_selected | top1 | top5 | in_hypotheses |
|---|---|---|---|---|
| NH4_WL | 97.8% | 90.1% | 99.8% | 100.0% |
| NEG_ONLY | 96.5% | 90.3% | 99.1% | 100.0% |
| OTHER | 96.1% | 80.4% | 100.0% | 100.0% |
| HAS_H | 98.7% | 92.6% | 99.1% | 99.5% |

The truth's formula is among the first five hypotheses for 99-100% of molecules and among the selected k ≤ 3 for 96-98%: F loses 14 of 580 (2.4%; NH4_WL 8, NEG_ONLY 4, OTHER 2). Widening k to 5 would recover at most
the molecules with the truth at rank 4-5 (a handful) and would multiply the candidate count; below the 25% threshold of the pre-fixed mapping.

## E — engines: how far is the truth from the scored list?

| group | n_E | in_any_engine_list | in_engine1_top25 | in_engine2_top40 | in_pubchem_top25 | fp_prior_top500 | fp_prior_top25 | median_rank_in_hypothesis_set | hypothesis_set_median |
|---|---|---|---|---|---|---|---|---|---|
| NH4_WL | 352 | 1 | 0 | 0 | 1 | 15.1% | 1.4% | 2810 | 10658 |
| NEG_ONLY | 55 | 11 | 11 | 11 | 0 | 61.8% | 29.1% | 117 | 4335 |
| OTHER | 47 | 0 | 0 | 0 | 0 | 21.3% | 0.0% | 1884 | 9138 |
| HAS_H | 102 | 63 | 40 | 40 | 23 | 88.2% | 69.6% | 3 | 3005 |

("in any engine list" = engine 1 top 25, engine 2 top 40, PubChem channel top 25. "FP + prior" = the PubChem channel's score shape z(f.z) + .15 · log-count prior with native-adduct FPNet logits, ranked over all
candidates of the k ≤ 3 hypothesised formulas, the set the NOH list would preselect from.)

NH4_WL: **one** of 352 E truths is in any engine list; the truth sits at median rank 2,810 of a 10.7k-candidate hypothesis set and only 15% reach the top 500 (the N_max the NOH list would use), 1.4% the
top 25. OTHER is the same shape (21% top 500, none in the top 25). **NEG_ONLY is different**: the negative-mode core adduct is informative (median rank 117, 62% in the top 500, 29% in the top 25) but only 11 of
55 E truths are in any engine list, none from the PubChem channel.

Stand-alone ceiling of an FP + prior ordered list for the E molecules (truth entering at its own rank, capped at 25, ignoring fusion dilution and the other lists):

| group | n | B0_MRR | standalone_FPprior_gain_on_E | E_in_top25 | E_in_top500 |
|---|---|---|---|---|---|
| NH4_WL | 416 | 0.009 | 0.002 | 5 | 53 |
| NEG_ONLY | 113 | 0.340 | 0.068 | 16 | 34 |
| OTHER | 51 | 0.000 | 0.000 | 0 | 10 |
| HAS_H | 555 | 0.566 | 0.080 | 71 | 90 |

NH4_WL could gain at most **+.002 MRR** over its 416 molecules (B0 earns .009 there); OTHER nothing; NEG_ONLY up to **+.068** over its 113. HAS_H (outside the fix) shows what a working fingerprint looks like
(+.080 on its 102 E molecules).

## R — the scored list

| group | R | final_rank_1 | rank_2_5 | rank_6_25 | beyond_25 |
|---|---|---|---|---|---|
| NH4_WL | 17 | 2 | 5 | 3 | 7 |
| NEG_ONLY | 50 | 22 | 13 | 6 | 9 |
| OTHER | 0 | 0 | 0 | 0 | 0 |
| HAS_H | 432 | 202 | 170 | 49 | 11 |

B0 MRR by group (BENCH): NH4_WL .0094, NEG_ONLY .340, OTHER .000, HAS_H .566.

## Why: FPNet on native vs relabelled spectra

Engine 1's FPNet (A + B, the PubChem channel's logits) on the native spectra against the same spectra relabelled as [M+H]+ / [M-H]- (**relabel**: label only; **shift**: label and precursor m/z moved by the
adduct mass difference, neutral mass kept, EXP020's remap). PUBCHEM-stratum molecules whose truth is in the EXP020 formula-restricted candidate set; AUROC = how well the fingerprint-bit logit vector orders the truth's
own fingerprint bits; rank = the truth's rank over all candidates of its hypothesised formulas by f.z.

| group | n | AUROC_native | AUROC_relabel | AUROC_shift | median_rank_native | median_rank_relabel | median_rank_shift | top500_native | top500_relabel | top500_shift | median_candidates |
|---|---|---|---|---|---|---|---|---|---|---|---|
| HAS_H | 380 | 0.913 | 0.913 | 0.913 | 1 | 1 | 1 | 96.8% | 96.8% | 96.8% | 5795 |
| NEG_ONLY | 65 | 0.878 | 0.878 | 0.875 | 61 | 62 | 60 | 66.2% | 63.1% | 64.6% | 5214 |
| NH4_WL | 369 | 0.859 | 0.855 | 0.854 | 2845 | 3319 | 3347 | 18.2% | 14.9% | 14.9% | 10234 |
| OTHER | 47 | 0.854 | 0.841 | 0.841 | 2081 | 2638 | 2684 | 21.3% | 21.3% | 21.3% | 9138 |

Paired change of the truth's rank from native to relabelled (all molecules with the truth in the candidate set; mean log10 rank ratio, 95% bootstrap CI; > 0 = worse):

| group | arm | n | mean_log10_rank_ratio | lo | hi |
|---|---|---|---|---|---|
| HAS_H | relabel | 534 | 0.000 | 0.000 | 0.001 |
| HAS_H | shift | 534 | 0.000 | 0.000 | 0.000 |
| NEG_ONLY | relabel | 105 | 0.054 | -0.018 | 0.138 |
| NEG_ONLY | shift | 105 | 0.042 | -0.003 | 0.091 |
| NH4_WL | relabel | 369 | 0.087 | 0.035 | 0.138 |
| NH4_WL | shift | 369 | 0.085 | 0.035 | 0.133 |
| OTHER | relabel | 47 | 0.043 | -0.071 | 0.157 |
| OTHER | shift | 47 | 0.058 | -0.062 | 0.178 |

NH4_WL by adduct (PUBCHEM, native): 

| nh4 | n | auroc | median_rank | top500 |
|---|---|---|---|---|
| water-loss only | 120 | 0.860 | 2130.500 | 30.0% |
| [M+NH4]+ present | 249 | 0.859 | 2956.000 | 12.4% |

**Reading.** FPNet is **not adduct-blind**: on NH4 / water-loss spectra its logits still carry the truth's fingerprint (AUROC .859 against .913 on [M+H]+ spectra of the same stratum and mass range), and relabelling the
spectrum as [M+H]+ does not help (the truth's rank gets worse: log10 ratio +.087 [+.035, +.138] for NH4_WL, +.054 for NEG_ONLY, n.s.; the logit vectors correlate only .81 with the native ones). The input is not
"wrong" in a way relabelling repairs; the model is a little less accurate on protonation-free adducts and isomer ranking is unforgiving (median rank 1 → 2,845 for an AUROC drop of .05). Replicates EXP020's half-T finding
(`manifests/adduct_remap_negative.json`) on all of BENCH and all three non-[M+H]+ groups.

## What this means for Part C (mapping fixed in PLAN.md)

| Failure | Share of the 580 | Mapping | Consequence |
|---|---:|---|---|
| W | 0% | bug fix everywhere | nothing to fix (no arithmetic error, no label error) |
| S | 7.8% | report | 45 molecules, reported; class 3 (EXP023) |
| F | 2.4% | widen k, then E | below 25%; not pursued as a separate step |
| **E** | **78.3%** | **NOH list as a third RRF engine, no-[M+H]+ molecules only** | go, with the ceilings above |

The fix the taxonomy calls for is the NOH list. It cannot be large: NH4_WL, the biggest group (72% of the no-[M+H]+ molecules), has a ceiling of about +.002 MRR because FPNet's fingerprint ranking is weak there for
reasons relabelling does not repair; the room is in NEG_ONLY (negative-mode core adducts) and a small tail of NH4_WL. EXP021 measured that R's hidden credit on molecules without a core adduct is about .004, so
the downside of a NOH-only change is bounded by about one public molecule whatever happens, and so is its upside.
