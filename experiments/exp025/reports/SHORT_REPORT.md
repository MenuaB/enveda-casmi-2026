# EXP025 — sync to the .477 frontier; fix retrieval for molecules without [M+H]+

**Verdict.** **A0 is the new base; no NOH fix is adopted.** A0 (busyaprime's .477 notebook, packaging-only deviations) scores **.477**, exactly its source's stated score (+.014 over B0 .463): rule A met, A0 is the base and B0 stays the fallback. Part B (committed before any fix) found that for molecules without an [M+H]+ spectrum the truth is lost to **E** (truth in a source and in the formula hypotheses, outside the candidate set the forward models score; 78%), not to neutral-mass arithmetic (W 0), absent truths (S 7.8%) or formulas (F 2.4%). The pre-registered fix (E -> a formula-restricted fingerprint + prior list as a third RRF engine) passes the BENCH half-C acceptance (NH4_WL + NEG_ONLY **+.0192 [+.0084, +.0321]**, HAS_H rows byte-unchanged, no cell harmed) but **loses on the hidden public split: A0N .468 (-.009), A0M .464 (-.013), and the weight variants fall monotonically (W3 0 / .5 / 1 / 2: .477 / .471 / .468 / .461)**. The NOH probe also fails Part D's bound: B0 earns **.075** (16% of its score; BENCH 12%) on these molecules, not <= .005, because the set includes the negative-mode [M-H]- molecules. BENCH acceptance does not transfer for a third-engine fix here (the neural layer that re-scores the final 25 cannot be evaluated on BENCH). Robust = A0; no alternative scores above it.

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
**Kaggle.** `menoobedrosian/exp025-a0` v2 submitted 2026-10-29 14:32 UTC = 57773927: **public .477** (the source's stated score, reproduced exactly; B0 .463).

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

Over all 566 half-C molecules FP gains +.0093 [+.0039, +.0154] (17 of 566 molecules change their MRR). **Mechanism.** The NOH list is a second, fingerprint-based opinion inside the same formula hypotheses. Where the truth is already in B0's list (engine evidence) the NOH list agrees with it and lifts it (20 of 580 molecules: median rank 4.5 → 1.5, ΔRR +7.0);
for 12 molecules it brings the truth into the list (final ranks 6-24, ΔRR +.85), 3 move down (-.28). The gain sits where FPNet works (negative-mode [M-H]-, and a tail of water-loss molecules); NH4_WL's ceiling is +.002 and +.0091 was measured. **Port.** The packaged stage (`stage/noh_stage.py` on B0's dump) reproduces 553 of 580 offline lists exactly and gives identical replay numbers on T and C (a second, disclosed half-C read).
**Acceptance (PLAN rules 1-4 on half C): FP and MIR pass; FPR fails rule 3.** The neural layer of A0 re-scores the final 25 afterwards and cannot be evaluated on BENCH (its checkpoint was trained on every identity of train.parquet).

## Part D — probe, fix arms, decisions

**NOH probe (`exp025-noh-probe` v1, 57771265).** B0's own lists only on the molecules without an [M+H]+ spectrum (placeholder elsewhere): **.075** public (BENCH .037 of .314, 12%). EXP021's "non-core adducts earn .004" excluded [M-H]- molecules, which carry most of this credit. **Part D's bound (<= .005) is not met**, so by the pre-registered rule no NOH fix can become the base on its public score; the fix arms were still measured.

| Arm (all on A0; only molecules without an [M+H]+ spectrum can change; HAS_H rows unchanged by construction) | Submission | Public | vs A0 | Half-C acceptance | Rule D |
|---|---|---:|---:|---|---|
| **A0** | 57773927 | **.477** | | | base (rule A) |
| A0N: NOH-FP, K 25, W3 1.0 | 57777407 | .468 | **-.009** | pass | public < A0 - .003: not adopted |
| A0M: NOH-MIR (+ Mirror forward list), K 25, W3 2.0 | 57780744 | .464 | **-.013** | pass | not adopted |
| A0V1 (variant of A0N, W3 .5) | 57783797 | .471 | -.006 | n/a (variant) | variants never decide |
| A0V2 (variant of A0N, W3 2.0) | 57787313 | .461 | -.016 | n/a (variant) | |

**Reading.** (1) No arm is within .003 of A0 and none shows the +.008 gain that would count as a measured gain; the decision script (`scripts/decide.py` -> `manifests/decision.json`) gives new base = A0. (2) The three FP points are monotone in the third engine's weight (W3 0, .5, 1, 2 -> .477, .471, .468, .461): about -.008 per unit weight. One rank-1 molecule of the ~130 public ones is .0077, so each arm is a one-to-two-molecule loss, but the monotone path across four points is not what a coin-flip gives; the added list displaces right answers on the hidden split. (3) BENCH half C says the opposite (+.0192 on NH4_WL + NEG_ONLY, +.0093 on all 566 half-C molecules). Two differences are not evaluable on BENCH and are the candidates for the disagreement (not tested; no score-based retry was made): the neural layer (trained on every identity of train.parquet, BENCH truths included) re-scores the final 25 after the fix, and the fragment check / merge act on the same lists.
The same pattern was seen in EXP020 on R: FP1 passed its half-C acceptance and then scored .417 against R's .439 on the hidden split (MF1 .415, GF1 .416); it now holds on two bases (R and A0). (4) The Mirror list (A0M) is no better than the fingerprint list at the same weight (.464 vs .461 at W3 2.0).
**Port.** All five arms are the A0 notebook plus text-anchored, AST-checked deviations; the replay of the packaged overlay cells from each rehearsal's own stage dump reproduces the notebook output byte for byte (48 / 48 molecules, fix off and fix on); fast-path proofs 4/4 for every arm; Kaggle commits ok with receipts (`manifests/kaggle_receipt_*.json`).
**Candidates (`docs/FINAL_CANDIDATES.md`).** Robust = **A0** (`exp025-a0` v2, .477). Aggressive: no candidate scored above A0; the best public alternative is A0V1 (.471, -.006), a labelled variant of a rejected fix, and is not recommended for a final slot. B0 (.463) stays the fallback.

## Resources and limits

* **Local compute** (partitions `research` for H100, `research_cpu` for CPU only; no `research8`, no RTX A6000): 12 GPU jobs (three successful 48-molecule rehearsals A0 / A0N / A0M of 37.7 / 38.1 / 39.0 min each, the rest failed starts of under a minute while the local runner was being repaired) = **1.95 H100-h** of the 30 h budget, never more than one H100 at a time; 28 CPU jobs (taxonomy, FPNet remap, replay grid, stage runs, fast-path proofs, asset hashing).
* **Disk:** 27 GB of the 60 GB budget (assets 18 GB, rehearsal runs 6.9 GB, proofs 1.8 GB).
* **Kaggle:** 7 kernel versions (probe v1; A0 v1 failed its commit on a wheel-mount file-set check, fixed once -> v2; A0N, A0M, A0V1, A0V2 v1), **6 competition submissions** (5 on 2026-10-29 UTC, 1 on 2026-10-30; none refused), at most two Kaggle GPU sessions at once, quota read before every push: 6,224 -> 9,204 of 21,600 s used (refresh 2026-10-31 00:00 UTC). Hidden reruns take 4.5-6 h from submission to score.
* **Repairs (one per failure mode, none score-based):** v4g bundle listing (200 of 237 files -> second page fetched, snapshot re-versioned); wheel mounts removed (the bundle carries the wheels); local runner paths / IPython / `find_bundle` symlinks (local-only, never active on Kaggle).
* **Not done:** B0N (B0 + NOH, insurance arm for the case A0 were not adopted) was built but not pushed; the neural-layer interaction of the NOH fix is not measured offline.
