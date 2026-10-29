# EXP025 — sync to the .477 frontier; fix retrieval for molecules without [M+H]+

**Verdict.** <<VERDICT>>

## Part A — the .477 frontier (arm A0)

**Selection (recorded before any score, `manifests/source_selection.json`, commit 7699e24).** Candidates: `busyaprime/lb-0-477-two-0-472-fixes-merged-the-right-way` and `alexchilton/casmi26-lb-0-477-0-472-weights-fragment-check` (both read 2026-10-29), plus the notebooks the score-sorted
kernel list put at the top (heliosli's .478 page, kunaldesale2408, youyouwou, rajrajak99, romantamrazov). Order: static leak audit (AST + string scan, nothing executed, 8 notebooks, the decoded frozen pipeline and 8 pinned modules: no hard-coded molecule or spectrum ids, no InChIKey or SMILES literals, no id-to-structure table; the only id use is the run-size switch) →
assets and licences → pullable scored version → packaging fit. **Selected: busyaprime's notebook** (sha256 `ef88fe15...`); alexchilton's code cells are byte-identical. heliosli's .478 page fails (two private datasets; alexchilton measured .468 for it); kunaldesale2408 / youyouwou / rajrajak99 are threshold retunes of the same code (neural weight .8, tail rescue, duplicate-identity refill)
and are not selected (no retuning of public thresholds). The Kaggle API pulls only the latest version and gives no public score; every score in the record is as stated in the notebooks' own text. What it changes relative to B0 (frozen 0.465 pipeline with a richer PubChem channel, a neural reciprocal-rank layer at weight .25 / .75, an untrained fragment check, a merge that keeps only its leader moves):
[`reports/A0_DIFF_VS_B0.md`](A0_DIFF_VS_B0.md). New non-commercial assets are flagged there (v4g bundle CC-BY-NC-SA; "other" licences; the neural checkpoint's training provenance is the author's statement, consistent with our train.parquet hash).

**A0 = the source plus packaging-only deviations** (`scripts/build_a0.py`; every anchor asserted, every wrapped cell AST-checked): D1 integrity layer (587 mounted files / 19.1 GB of six private pinned snapshots verified by size and sha256, file sets must match, fail closed);
D3 uniform full-input execution on a canonically ordered copy of the test file (the source's 12-molecule commit smoke becomes its own hidden-rerun behaviour) and the visible-fixture fast path with a commit-time ICEBERG / GLACIER smoke; D4 engine 2, the PubChem channel and the main engine fail closed with stage receipts;
D5 a stage receipt written inside the frozen process and the driver's final receipt; D6 pipeline cells under the fast-path switch; D7 (local rehearsals only) literal /kaggle paths inside the base64 blob rewritten at run time. The fast-path fixture is the host's sample_submission.csv (the source's own `fast` commit mode writes it too): the commit's output is never scored.
**Two asset findings.** The first listing page of the v4g bundle held 200 of its 237 files: the 25 missing files the pipeline's manifest check needs (v4b weights, fragnet tables, COCONUT fingerprints, wheels; 1.9 GB) were fetched and the snapshot re-versioned; the 12 files of `hengck23-dreams-enveda-casmi26/` and three `pubchem_tier__*` copies (14.1 GB) are not read by any code path of the pinned pipeline and stay out.
Kaggle flattens a dataset made of a single folder on upload (only the checkpoint snapshot): its manifest rows are mapped accordingly.
**Rehearsals.** 48-molecule BENCH slice on an H100: full path 2,260 s, receipt ok (ICE / GLACIER healthy, N1 13 of 13, neural 48 of 48, outside candidates ok, fragment check applied: 18 rows changed, merge applied); fast-path proof 4/4 scenarios on CPU; Kaggle commit (Python 3.13.15, 587 assets / 19.1 GB verified in the notebook, forward smoke ok, 306 s of quota).
Port parity (`manifests/parity_a0_a0n_mini.json`): the replay of the packaged overlay cells from the run's own stage dump reproduces the frozen pipeline's output byte for byte with the fix off on A0 and with the NOH lists on A0N (48 / 48 molecules each).
**Kaggle.** `menoobedrosian/exp025-a0` v2 submitted 2026-10-29 14:32 UTC = 57773927: public <<A0>>.

## Part B — where the truth is lost for molecules without [M+H]+ (committed before any fix: `reports/NOH_TAXONOMY.md`, commit b0faa71)

B0's BENCH v1 dump (1,135 molecules), labels for diagnosis only. W / S / F / E / R, ordered and exclusive, for the 580 molecules without [M+H]+ (HAS_H, 555, as the control):

| Group | n | W | S | F | E | R |
|---|---:|---:|---:|---:|---:|---:|
| NH4_WL | 416 | 0 | 39 (9.4%) | 8 (1.9%) | **352 (84.6%)** | 17 (4.1%) |
| NEG_ONLY | 113 | 0 | 4 (3.5%) | 4 (3.5%) | **55 (48.7%)** | 50 (44.2%) |
| OTHER | 51 | 0 | 2 (3.9%) | 2 (3.9%) | **47 (92.2%)** | 0 |
| all no-[M+H]+ | 580 | 0 | 45 (7.8%) | 14 (2.4%) | **454 (78.3%)** | 67 (11.6%) |
| HAS_H (control) | 555 | 3 (0.5%) | 14 (2.5%) | 4 (0.7%) | 102 (18.4%) | 432 (77.8%) |

**W: not a failure** (the pipeline's neutral-mass arithmetic equals an independent adduct table to .001 ppm for all ten adducts; no label error; the three W rows are HAS_H molecules whose spectra are 2,500-4,100 ppm from the labelled truth). **S: 45 absent truths** (39 NH4_WL; none in ChEBI/LIPID MAPS or PubChemLite): class 3, nothing to fix by retrieval.
**F: 2.4%**: the truth's formula is among the first five hypotheses for 99-100% of molecules. **E dominates (78%)**: the truth is in a source and in the formula hypotheses but outside the candidate set the forward models score; for NH4_WL one of 352 truths is in any engine list and the native FPNet + prior ranks it at median 2,810 of 10.7k candidates (15% in the top 500, the N_max a NOH list would use);
NEG_ONLY is informative (62% in the top 500, 29% in the top 25) but only 11 of 55 are in any engine list. **FPNet native vs relabelled** (PUBCHEM stratum, truth in the candidate set): the model is **not adduct-blind** (AUROC of the logits against the truth's own fingerprint .859 on NH4 / water-loss spectra vs .913 on [M+H]+) and **relabelling does not help**
(the truth's rank gets worse: log10 ratio +.087 [+.035, +.138] for NH4_WL; shifting the precursor too: +.085); the model is a little less accurate on protonation-free adducts and isomer ranking is unforgiving (median rank 1 → 2,845). Stand-alone ceiling of an FP + prior list for the E molecules: **+.002 MRR over NH4_WL, +.068 over NEG_ONLY, 0 over OTHER**.

## Part C — the fix the taxonomy calls for (E → NOH list; plan frozen before any result: `manifests/c_plan.json`)

W: nothing to fix. S: reported. F: below the 25% threshold. **E → the NOH list as a third reciprocal-rank engine for molecules without [M+H]+ only** (EXP020's frozen settings: formula hypotheses k ≤ 3, two-step preselection to N_max 500, final = z(forward) + .5 z(prior) + 4 z(fingerprint)),
replayed on B0's dump through the packaged cells (the metric-identity fusion and the E006 overlay take a third list at weight W3 / (3 + rank); fix-off replay byte-identical to EXP024's). Tuned on half T over 24 settings (families FP: fingerprint + prior; MIR: + the Mirror on native adducts; FPR: + FPNet on the relabelled spectra; K in {10, 25}; W3 in {.5, 1, 1.5, 2}); selection frozen before any half-C read (`manifests/frozen_T.json`):
FP K25 W3 1.0, MIR K25 W3 2.0, FPR K25 W3 .5. Half C, one ledgered read each (`manifests/c_ledger.jsonl`; paired contrasts vs B0, 10,000 bootstrap resamples):

| Candidate | NH4_WL + NEG_ONLY | NH4_WL | NEG_ONLY | HAS_H | harm | rule 3 (cluster CI lower bound > 0) |
|---|---|---|---|---|---|---|
| **FP** (all 272 molecules) | **+.0192 [+.0084, +.0321]**, cluster +.0085 | +.0091 [+.0004, +.0200] | +.0558 [+.0197, +.0995] | 0 of 266 rows changed | none (cells n ≥ 8) | **pass** |
| **MIR** (Mirror-clean 151 / all 272) | **+.0204 [+.0033, +.0396]**, cluster +.0068 / +.0113 [+.0021, +.0218] | +.0206 [+.0055, +.0400] | +.0189 [-.0492, +.0871] | 0 changed | none | **pass** |
| FPR (variant) | +.0053 [-.0045, +.0155] | +.0037 | +.0109 | 0 changed | none | fails |

Over all 566 half-C molecules FP gains +.0093 [+.0039, +.0154] (17 lists changed in rank of 566). **Mechanism.** The NOH list is a second, fingerprint-based opinion inside the same formula hypotheses. Where the truth is already in B0's list (engine evidence) the NOH list agrees with it and lifts it (20 of 580 molecules: median rank 4.5 → 1.5, ΔRR +7.0);
for 12 molecules it brings the truth into the list (final ranks 6-24, ΔRR +.85), 3 move down (-.28). The gain sits where FPNet works (negative-mode [M-H]-, and a tail of water-loss molecules); NH4_WL's ceiling is +.002 and +.0091 was measured. **Port.** The packaged stage (`stage/noh_stage.py` on B0's dump) reproduces 553 of 580 offline lists exactly and gives identical replay numbers on T and C (a second, disclosed half-C read).
**Acceptance (PLAN rules 1-4 on half C): FP and MIR pass; FPR fails rule 3.** The neural layer of A0 re-scores the final 25 afterwards and cannot be evaluated on BENCH (its checkpoint was trained on every identity of train.parquet).

## Part D — probe, fix arms, decisions

<<PART_D>>

## Resources and limits

<<RESOURCES>>
