# EXP023 — what kinds of hidden molecules the class-3 generators reach

Measured 2026-10-24/25 with masked probes on the hidden public split (about 130 molecules; one molecule at rank 1 ≈ .0077; scores rounded to .001). Details and submissions: [SHORT_REPORT.md](SHORT_REPORT.md).
Everything below is inferred from probe scores; no hidden molecule is identified.

## 1. How many

| Generator | Public | Molecules (≈ score ÷ .0077 if all at rank 1; fewer credited molecules at lower ranks give less) |
|---|---:|---|
| V2 reverse-edit NP/pool/train seeds | .010 | 1–2 |
| V3 + PubChem seeds | .010 | 1–2 (the same molecule(s); the two files differ by one byte) |
| V4 genetic search | .009 | 1–2 |
| V5 + second edit | .009 | 1–2 |
| V1 forward edits of R's tops and analogues | .001 | ≤ 1 at a deep rank |

Against about 60 public molecules on which R earns nothing (EXP021) and an elimination argument that put 40–55 of them in "class 3", the generators reach **1–2**. The probes' candidates are novel by construction
(absent from PubChem, COCONUT, the pool, engine 2 and R's lists), so these are answers that no catalogue lists and that a single biosynthetic edit of a known structure reaches. They exist, and they are rare.

## 2. By edit type (hidden attribution)

V2's top 25 filtered to one edit group, the other slots filled with dummies under 157 Da so every rank is kept:

| Group | Edits | Public |
|---|---|---:|
| EDITG1 generic | hydroxylation, O-/N-/C-methylation, hydrogenation, dehydrogenation (±2H) | **.009** |
| EDITG2 decoration | hexose / pentose / deoxyhexose glycosylation, acetyl, malonyl, coumaroyl, galloyl, O-/C-prenyl, sulfate, dehydration, lactonisation | **.001** |
| V2B (edit set v1.1 added) | demethylation, deglycosylation, epoxidation, glucuronidation, caffeoyl / feruloyl esters | .009 (V2: .010) |

.009 + .001 = .010 = V2: the credited answers are **generic one-step neighbours of a known structure** (an extra methyl, hydroxyl or double bond), not glycosides or acyl esters.
This is the same edit mix as the dev-set reach (C3-time, NP / pool / train seeds: dehydrogenation 30, C-methylation 22, hydrogenation 21, hydroxylation 20 of 72 reached; C3-absent: C-methylation 70, hydroxylation 66, dehydrogenation 54, hydrogenation 28 of 176),
and as the COCONUT edit priors (C-methylation .225, hydrogenation .181, dehydrogenation .153, hydroxylation .146). The v1.1 additions add nothing.

## 3. By seed source

| Source | Evidence |
|---|---|
| reverse-edit seeds (universe structures of formula F − Δe from NP databases, the pipeline pool, the train library) | V2 .010 |
| PubChem reverse seeds (top 40 per formula and edit by popularity and f·z) | V3 = V2: nothing extra |
| R's top 10, engine tops, engine-1 analogue structures, forward-edited | V1 .001 |
| genetic search around V1 ∪ V2 seeds, second edits | V4 .009, V5 .009: nothing extra |

The reach comes from the **reverse index**: structures that exist in NP-oriented sources one small edit from the answer. On the dev sets the NP-database-only reach (EXP015's definition) is 11% (C3-time) and 5.5% (C3-absent), the same as EXP015 measured;
the hidden yield is far lower (1–2 of ~130 ≈ 1%) because the hidden molecules are mostly not near such structures, and formulas, adducts and instrument differ from the GNPS-derived dev sets.

## 4. Where the generators did not reach, and where R earns nothing

- **BENCH ABSENT (59 timsTOF molecules, forward-model-clean):** oracle one-edit reach 4/59; V2–V5 had the truth in the pool for 0–1 molecule and ranked none. The hidden set resembles this set (~.01), not the NP-like C3 dev sets (MRR@25 .25–.41).
- **Adducts:** EXP021's P8 gave R .435 on molecules with a core adduct ([M+H]+ / [M−H]−) and .004 on all others; BENCH ABSENT is 63% water-loss-only. Part of "R earns nothing" is a spectrum-handling problem for NH4 / Na / water-loss molecules (EXP020: MRR ≈ .02 for every retrieval variant), not a missing-structure problem.
  Candidate generation does not address it.
- **Detector view:** at quantile .85 the label-free detector selects ~20 of 400 molecules and R earns .015 there; at .92 it selects ~7 and R earns .000. Molecules R probably gets wrong are not where the generator hits are easy to find: a gated insertion at slot 1 on ~7 molecules is worth about .001.

## 5. What this says for the next step

1. Small-edit generation from known structures is not the route to the zero-credit molecules; scaling it (more edits, larger pools, a sampler conditioned on formula and fingerprint) is not supported by a 1–2 molecule signal that v1.1, PubChem seeds, a GA and a second edit did not move.
2. If the zero group is mostly non-core-adduct molecules, work on adduct-aware candidate retrieval and forward models for those spectra is the lever the evidence points to (EXP021 P8, EXP020), ahead of more candidate generation.
3. A tail insertion is almost free but earns about .001; it is not worth shipping on its own.
