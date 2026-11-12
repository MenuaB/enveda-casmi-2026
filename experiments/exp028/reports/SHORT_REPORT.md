# EXP028 — de novo generation on A0 (FRIGID-style generator): built, read once, dead (P-GEN public .000)

**Verdict.** The generator was built, selected by pre-registered rules, passed its one read (G1, 3 of 59 and 26 of 250 identities, both at the bar; the "0 of 59 after the novelty filter" reading of DECISIONS 48 was circular and is withdrawn in DECISIONS 49), and was then measured where it matters: the P-GEN probe (the generator's first 25 novel structures per molecule, A0's rows removed,
run on the Kaggle T4 inside the competition's hidden rerun) scored **.000 on the public split** (submission 58243602, 2026-11-12). The pre-registered rule C4 (< .008 dead, .008-.015 no arm, >= .015 build Arm G) fires:
**the generator is dead, Arm G is not built, no base or candidate changes, A0 (public .477) stays the base.** 1 of the 3 allowed EXP028 submissions was used.

## What was built (all by rule, fixed before the numbers existed; DECISIONS 27-36)

Encoder **EE** = mean of E1 (MIST re-trained on our index) and E2 (DreaMS-initialised fingerprint model), threshold .3; decoder **G-B** (FRIGID's masked-diffusion SAFE decoder, continued 22,000 steps); fusion **pool**, ranked by sample
frequency; Mirror re-rank weight **0** (it did not help). Formula hypotheses from EXP020's scorer. Choices hash f0c4f88f814a6d77 (`variants/READ_LOCK`). Deployed stage: 50 attempts, 1 hypothesis, <= 2 spectra per molecule.

| Step | Number | Receipt |
|---|---|---|
| A6a sanity gate (released FRIGID on MassSpecGym), repaired once | 11.17 % top-1 vs 16.09 %: failed; the user lifted the gate | DECISIONS 24-27 |
| Selection set G-HOLD (2,000 identities), EE + G-A / EE + G-B, top-25 | 77 (3.85 %) / **152 (7.6 %)** | DECISIONS 33 |
| The one read at the deployed settings, top-25 identities | G-ABS **3 of 59**, G-NPX **26 of 250**, G-MSG (oracle formula) 8 of 803 | `manifests/generator_eval.json`, DECISIONS 35 |
| G1 (fixed thresholds 3 and 25) | passed by margins of 0 and 1 identity; the 3 G-ABS hits are real novel reach (the "universe member" reading of DECISIONS 48 was circular: every ABS truth is in the index through its public spectrum only, DECISIONS 49); all 26 G-NPX hits are A0 hits | DECISIONS 35, 48, 49 |
| Released-style ceiling (more attempts), top-25 | G-ABS 3 of 59, G-NPX 31 of 250, G-MSG 7 of 803 | `reports/GENERATOR.md` §5, DECISIONS 42 |
| Kaggle T4 stage (final assets, EE, fp32) | 46 s per hidden-like molecule, no errors; peak GPU memory 2.4 GB; about 235 of ~400 hidden molecules (59 %) fit in the 3 h stage budget, weakest A0 first | `manifests/t4_timing_ee.json`, DECISIONS 37 |
| Full local run of the P-GEN notebook (48-molecule slice, H100) | stage 43 of 48 reached, 5 without a usable spectrum, 0 failed open, 606 novel candidates, 0 A0 keys in the output; PSS peak 11.5 GB of 29 | DECISIONS 45 |
| **P-GEN on the hidden rerun** | **public .000** (< .0005); wall time about 8 h | DECISIONS 46-47, ledger `score_read` |

## Reading of .000 (corrected 2026-11-12, DECISIONS 48 and 49)

The probe credits a generated structure that is correct and not already a catalogue entry (A0's rows and the universe index removed). DECISIONS 48 read the generator as 0 of 59 novel identities on G-ABS because the three G1 hits are universe members; that reading is circular and is withdrawn in DECISIONS 49: every one of the 59 ABS identities is in the universe index, through the `has_spectra` source alone (the EXP015 spectra store includes the Enveda-180 Zenodo structures; `manifests/abs_universe_membership.json`: 59 of 59 present, flags NEUTRAL|SPECTRA only, no PubChem CID, no COCONUT or NP bit; the index holds 15,482 such catalogue-free rows). The filter removes every ABS truth by construction, so the honest local reach is **3 of 59 (5.1 %)**: positive_core 2 of 34, water_loss_only 1 of 56, no_positive_ion 0 of 7.
**P-GEN's .000 is nevertheless a fair reading on the hidden split.** The hidden molecules are unpublished (the host's launch article), so a hidden truth carries no public spectrum and cannot be removed by the filter; and the stage ran (wall time 7 h 52 min to 8 h 02 min against about 4.5 h for A0 alone). The two numbers were never in tension: at the plan's own figures (5 % reach, at most ~45 absent public molecules, 59 % stage coverage, mean reciprocal rank .7 on hits) the expected reading is about 1.3 hits and H_gen about .007, with P(0 hits) about .26. The G1 bar therefore could not imply H_gen >= .015: Arm G was unreachable from a pass at the bar, a design error of the PLAN. The "~45 absent public molecules" of PLAN §0 was never measured (CI-038 counts credit classes, not absent molecules); the hidden evidence on novel structures is EXP023's probes (.010, 1-2 molecules) and this probe (.000). Hidden-rerun receipts still do not exist (the cell fails open); nothing needs them now.
**The de novo line is closed on two probes:** expected credit on the public split at most about .01 against an adoption bar of .485.

## Process findings

1. **Three local-only defects each cost one H100 queue wait (5-7 h)**: a `size-only` pinned hash and a merge-cell variable renamed by a global replace (DECISIONS 35, 38); the runner's `PYTHONPATH` overlay leaking into the 3.13 stage and a CPU-only torch in the stage interpreter (DECISIONS 40, 43). None touched the Kaggle path. Fixes kept in `scripts/`: `presubmit_gen.py` (push and submit gates, 17 checks incl. a static undefined-name check), `kaggle_ops.py submit --receipt`, `watch_job.sh`, `stage_py.sh`, the CUDA assert at job start. (User feedback 2026-11-10; DECISIONS 36.)
2. **Spectra in train.parquet under another structure**: 80 training rows are byte-identical in peaks (to float32 rounding) to evaluation spectra with another label, 68 of them G-ABS (40 of the 97 molecules); A0's library, built from train.parquet, holds those spectra under the wrong structure (DECISIONS 9). Worth a look by the base owners regardless.
3. **The released FRIGID number depends on unpublished choices** (token-length models, the test subset); our best reproduction is 14.3 % top-1 on `[M+H]+` spectra and 11.2 % overall.
4. **Compute reality:** `research` GPU queue waits were 6-34 h per job; `research_cpu` occasionally stalled for hours. EXP028 used 76.2 H100-hours of its 180, about 161 wall-hours on `research_cpu`, Kaggle GPU quota 1,712 of 21,600 s in the last week.

5. **The `has_spectra` leak again** (`docs/HANDOFF_THROUGH_EXP025.md` §8): index membership is not catalogue membership. A novelty filter must exclude by catalogue flag (PubChem / COCONUT / NP), never by presence in the universe, and a probe's credit definition must be compared with the local set's membership (source flags) before a gate is read; the expected probe reading at the gate bar must be derived before the gate is set (DECISIONS 49).

## Rules kept

Gates and settings fixed in DECISIONS before each reading (47 entries); one read of G-ABS / G-NPX / G-MSG per configuration (choices hash locked); no score-based retry; H_gen thresholds applied as written; the A6a failure and its lifting by the user stay on record.
No visible test ID or structure used as a prediction or truth; no NIST data, no SIRIUS (MIST's `assign_subforms`), no v4g bundle, FPNet logits, ranker features or sanpier model. Licences: FRIGID weights CC-BY-NC-4.0 (non-commercial, flagged),
MassSpecGym preprocessing MIT, safe-gpt tokenizer Apache-2.0 (`manifests/assets_manifest.json`). No credentials were printed or committed. Ledger: `CASMI_Experiment_028/ledger.jsonl`.

## Recommendation, and what is the user's to decide

- **Nothing changes in the picks: A0 stays the base** (`docs/FINAL_CANDIDATES.md`; I do not select). EXP028 produced no candidate.
- The two unused EXP028 submissions need no use; no canary is needed (DECISIONS 48).
- **The de novo line is closed on two probes** (EXP023 .010, EXP028 .000): at most about .01 of public credit against an adoption bar of .485; the last month should not go to it (DECISIONS 49).
- Final picks, Kaggle account verification and the Dec 7 team merge remain the user's.
