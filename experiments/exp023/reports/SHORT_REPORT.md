# EXP023 — class-3 candidate generation, scored on the hidden set by masked probes

**Verdict.** Small-edit generation from known structures reaches about **one to two of the ~130 public molecules** (probe scores V2/V3 **.010**, V4/V5 **.009**), not the 40–55 the plan's elimination argument allowed for.
The credit comes from generic edits (hydroxylation, methylation, ±2H) on reverse-edit seeds from NP databases, the pipeline pool and the train library; decorations, PubChem seeds, a genetic search, a second edit and the v1.1 edit set add nothing measurable.
Rule 1 is formally met (best probe ≥ .008) but the signal is one molecule; rule 3 finds no winner (V2 = V3, V4 = V5 within rounding), so the simpler **V2** is the generator. **No integration clears rule 2 (public ≥ R + .008):**
I-TAIL scored **.440** (R .439), a tail insertion cannot be worth more than about .001, and the I-GATE (slot 1 on the ~7 detector-selected molecules) scored the same **.440**. **R (`exp019-r` v1, public .439) stays the base**; I-TAIL is listed as the "aggressive" option (≥ R, fails the margin).
Profile of what the generators reach: [CLASS3_PROFILE.md](CLASS3_PROFILE.md).

## Hidden public scores (about 130 public molecules; one molecule at rank 1 ≈ .0077; rounded to .001)

| Probe | What the submission holds | Submission | Public | submission.csv bytes |
|---|---|---:|---:|---:|
| V1 FWD-R | forward edits of R's top 10, engine tops 20, analogues (round 1, valid) | 57505246 | **.001** | 22,793 |
| V2 REV-NP | reverse-edit seeds from NP databases / pool / train library, 1 forward edit (round 1b) | 57593691 | **.010** | 521,413 |
| V3 REV-ALL | V2 + PubChem reverse seeds | 57593697 | **.010** | 521,412 |
| V4 GA | formula-constrained mutation / crossover over V1 ∪ V2 seeds, Mirror fitness (300 + 2 × 60) | 57593704 | **.009** | 439,301 |
| V5 UNION-2 | V1 ∪ V2 plus a second edit on the top 50 | 57593710 | **.009** | 459,206 |
| EDITG1 | V2's top 25 keeping only generic edits (hydroxylation, O/N/C-methylation, ±2H); other slots dummies under 157 Da | 57624859 | **.009** | 440,246 |
| EDITG2 | V2's top 25 keeping only decorations (glycosyl, acyl, prenyl, sulfate, dehydration, lactone) | 57625001 | **.001** | 107,836 |
| V2B | V2 with edit set v1.1 | 57624977 | **.009** | 444,637 |
| DISP | R's lists only where the label-free detector flags R (quantile .85); placeholder elsewhere | 57593725 | **.015** | 32,115 |
| DISP2 | the same at quantile .92 | 57624852 | **.000** | 14,973 |
| I-TAIL | R's slots 1–15, V2's novel candidates in slots 16–25 | 57625424 | **.440** | 543,805 |
| I-GATE | I-TAIL plus V2's best candidate in slot 1 on the ~7 molecules DISP2 selects | 57645829 | **.440** | 543,653 |

A probe submits only novel generated candidates (official key not in the universe, R's lists or the engines' lists) or the placeholder `C`, so its score is credit that R does not earn. A row's size tells whether the generation stage reached it: R's own hidden submissions are 562 KB, probe files 22–540 KB.

## Round 1 failed for V2–V5, and why that matters

The first submission of V2–V5 (2026-10-22) scored **.439 each**, R's own score, with 562 KB files: the four hidden runs ended with R's lists in `submission.csv`; the stage output never reached the file. No result was drawn from them. Cause (not proven, hidden logs are not visible):
the stage was the memory peak. A full local run at 400 molecules under a 29 GB cap peaked at 26.3 GB (R alone 16.0 GB); the stage alone peaked at 16.9 GB with 24-molecule runner groups and 12.7 GB with groups of 8 and 2 workers (+22% time).
Fix, shipped in round 1b: groups of 8, 2 runner workers, an all-placeholder `submission.csv` written before the stage (a probe can no longer carry R's lists), progress breadcrumbs, a 6.4 h run cap (the longest hidden run known to complete). All four reran cleanly (6.2–6.5 h).
Before that, local rehearsals caught two other failures that would have cost whole hidden runs: a tuple-indexing error in the stage cell, and Kaggle silently decompressing `*.gz` uploads (the NP model now ships as `publicnp.model.bin`; `scripts/verify_kaggle_dataset.py` compares stored files with the manifest).

## Part A — machinery

`stage/genlib.py` (formula arithmetic round-tripping 431,793 universe formulas; edit set v1.0 = `casmi_harness/edits.py` verbatim, v1.1 additions; sanity filter; official-key novelty filter; reverse-edit seeds; GA operators; scorer), `stage/gen_stage.py` (standalone, fail open), `stage/integrate.py`, `stage/detector_features.py`.
16 unit tests pass: edit set equals the harness, formula deltas of every v1.0/v1.1 edit on a 12-molecule panel, the novelty filter (universe, R-list, tautomer, duplicate and unparseable cases), fail-open (a hung worker costs its molecule, not the stage), NP model loading, the NP floor, the integration rules.
Edit priors from 30,000 sampled NP-database structures (COCONUT 2026 / LOTUS / NPAtlas): C-methylation .225, hydrogenation .181, dehydrogenation .153, hydroxylation .146, O-methylation .065, O-demethylation .061 (`manifests/edit_prior.json`).
Scorer fixed on the dev sets: Mirror 1.0, f·z 4.0, edit prior 0.5, GLACIER 0 (it lowered dev MRR@25 by .01–.02), NP prior 0 (the truth's median rank percentile in its pool was .58: no signal); NP-likeness floor −3.0; 400 novel candidates per molecule (plan: ~1,000; T4 timing).
T4 stage test (Kaggle, 24 dev molecules, Python 3.13, 4 vCPU): V2 ~10 s per molecule once files are cached, V4 ~30 s with three generations (cut to two).

## Part B — dev sets (engineering and weights only)

| Set | n | Note |
|---|---:|---|
| BENCH ABSENT | 59 | timsTOF, forward-model-clean |
| C3-time (EXP015) | 228 of 350 | train-library sources, NP-like; the rest lack usable host-adduct spectra |
| C3-absent (EXP015) | 344 of 350 | same |

**The C3 sets come from `train.parquet` sources**: the deployed FPNet, Mirror and engines have seen them (Mirror-seen 44% and 33%). Dev runs therefore hid each truth from engine 1 (simulated absence), deleted truth and key twins from every list, and removed them (and, for C3-time, every post-cutoff structure) from seeds and the novelty universe.
Engine 2 and R's fusion still saw the truths before deletion, so neighbours of the truth keep some boost; the f·z optimum sits at the grid edge for the same reason. The f·z weight was anchored on EXP020's clean-BENCH plateau (2–6 × Mirror), not on the dev edge.
One-edit reach ceiling with the true formula and no scorer: BENCH ABSENT 4/59 (2 NP seeds, 2 PubChem), C3-time 96/228 (NP databases only 26 = 11%, as EXP015), C3-absent 195/344 (NP databases only 19 = 5.5%, as EXP015): the pool and train library supply most of the dev reach (GNPS series).
MRR@25 with the fixed weights, V1 / V2 / V3 / V4 / V5: C3-time .19 / .25 / .26 / .22 / .31; C3-absent .17 / .38 / .39 / .34 / .41; BENCH ABSENT .002 / 0 / 0 / .003 / 0. The hidden set behaved like BENCH ABSENT (~.01), not like the C3 sets.

## Part D — integration

- **Detector** (label-free: lib_max, engine agreement, forward-model fit, PubChem-channel summary): cross-validated AUC .84 on BENCH + dev (.80 on BENCH alone). At the operating point selecting R's credit ≤ 5% on BENCH it covers 30% of misses on BENCH + dev but 19% on BENCH alone: the EXP022 gate (30% at ≤ 5%) is met only with the dev sets.
- **Displacement probes:** at quantile .85 R earns .015 on the selected molecules (above the .01 bar for high-slot insertion); at .92 it earns .000 on ~7 molecules.
- **Arithmetic of insertion:** a generator worth .010 in slots 16–25 is worth about .0005–.001 (I-TAIL measured +.001); in slot 2 or 1 on ~7 selected molecules about .004–.008 per hit with a small chance a hit is among them.
- **Rule 2** needs public ≥ R + .008: not reachable. I-TAIL (.440) is ≥ R and goes to `docs/FINAL_CANDIDATES.md` as the aggressive option, within rounding of R.

## Decision rules, applied

| Rule | Result |
|---|---|
| 1. best round-1 probe ≥ .008, else one more round, else stop | V2/V3 .010 ≥ .008 (about one molecule); round 2 run for attribution and v1.1; no further rounds: nothing distinguishable at one molecule of signal |
| 2. adopt only if public ≥ R + .008, BENCH LIB/POOL top-1 change ≤ 1%, dev gain > 0 | not met: I-TAIL .440, I-GATE .440; R stays the base |
| 3. a variant wins by whole molecules | no winner (.010/.010/.009/.009); V2 chosen for cost |

## Resources and rules kept

Local: 21.7 H100-hours (budget ~30; at most 4 GPUs at once), ~22 CPU-core-hours, 29 GB under `CASMI_Experiment_023/` (limit 100). Kaggle: 18 kernel versions (incl. a T4 stage test, V5's errored commit retried once) and 16 competition submissions over 2026-10-22, 10-24, 10-25 and 10-26 (none refused);
GPU quota used this week 4,175 of 21,600 s (9,182 s in the week of round 1). Quota was read before every push (`ledger.jsonl`). No visible ID or structure was used as a prediction (the visible dump only fed placeholder fast-commit fixtures); FOAM-style GA code was written here, no FRIGID weights and no NIST data were used.
Several long stretches (up to ~25 h) in which the session sat idle waiting for input cost the 2026-10-23 submission day; nothing was lost beyond time.

## Limits

About 130 public molecules, scores rounded to .001: the whole generator signal is one to two molecules; no per-molecule attribution beyond the edit-group split exists, and the hidden-run logs are not visible. The dev sets overstate reach (train-library neighbours, leaked forward models).
The V4/V5 files are smaller than V2's (the stage budget ended before every molecule was reached), so their .009 may understate them. The memory cause of round 1 is likely, not proven.
