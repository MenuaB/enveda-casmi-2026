# Experiment 001 execution status

2026-11-17: **EXP031 started: fast hidden readings on N1b** (`experiments/exp031/LEDGER.md`).
- User order: lower the bar for our own ideas, use the five daily submissions on fast and simple ideas, the hidden set judges; no plan document, no local proxy gate. The leak rule and the NIST rule stay.
- One variant = N1b (.492) with one change (`scripts/variants.py`). What still runs before a push protects the slot and the GPU quota: a 48-molecule CPU replay (about 1 minute), the fast-path proof (about 4 minutes), `scripts/gate.py`.
- Day 1 variants: OV3 and OV70 (library overlay), NT5 (network edge threshold), R1 and R1S (the EXP030 reranker, never submitted before, as fitted and blended).
- The replay caught one defect before it cost a slot: the reranker stage read "module text differs" (an artefact of the replay's path substitution; `scripts/replay_var.py`).
- Reading rule: ≥ .500 goes into the stack; .493–.499 is kept for a combined reading; ≤ .492 is dropped. Pick 1 stays the plain chain.

2026-11-16: **EXP030 complete: the base moves to .492 (N1b); R1 not built.**
- **N1b** = F0 + the public test-set network cell at `LAM` .35 (`exp030-n1b` v1 / 58422208): **public .492**. N1 (`LAM` .25) .488. Rule N: **N1b is the base, F0 (.487) the fallback, A0 third.**
- **V1** (the ".492" page verbatim, with its published logistic reranker): **.099**; Rule V confirms our strata instrument (it predicted about .19).
- **R1** (our reranker of the chain's candidates, nested CV on NPX / CAT2 / NIT): out of fold +.017 / +.070 / +.160, composite +.045, but **G3 fails on CAT2** (6 of 151 rank-1 answers lost, bar 2 %) → not built.
- Found and fixed on the way: the extlib / MassBank overlay libraries hold the CAT2 query spectra (held-out identities removed for evaluation); the fragment check differs under NumPy 2.5 (replay-only shim reproduces the Kaggle run).
- End survey 12:51 UTC: ours **.492, rank 384 of 5,386**; rank 1 .549; 28 teams ≥ .500. Submissions 3 of 6; Kaggle GPU 10,680 of 21,600 s (refresh 11-21).
- **For the user:** select **N1b + F0** by hand (Kaggle's default would take N1b + N1); host statement 11-16: weights need training code (reads on the chain's third-party weights); team merge 12-07; account verification.

2026-11-15: **EXP030 planned** (`experiments/exp030/PLAN.md`, branch `exp/030-network-refresh-own-reranker-20261115`, worktree `wt-exp030`; not started).
- Survey 15:56 UTC: rank 1 .549, 26 teams ≥ .500, rank 100 .492, 992 teams ≥ .487; ours .487, rank 892 of 5,331. The public chain added a test-set network rerank cell (.488, one cell on F0's source) and a page claims .492 for its weight at .35.
- Part B: N1 (F0 + that cell, weight .25), N1b (.35), V1 (the ".492" notebook verbatim, as an instrument check: its published logistic reranker collapses on our proxies, NPX .943 → .324, CAT2 .776 → .073).
- Part C: R1, our own reranker of the chain's candidates, on the strata NPX / CAT2 / NIT with weights .16 / .31 / .13 and gates G1–G5; adopted only if all pass.

2026-11-13: **EXP029 complete: the base moves to .487.**
- **F0** is alexchilton's .487 chain (A0's frozen pipeline + extlib / MassBank-harmonized rank-1 overlay + popwenman's v80 scorer + timsTOF mass prior + final layer) on A0's packaging.
  - It scores **.487** (`exp029-f0` v1 / 58286255): the same as the source, A0 +.010; hidden run 5.02–5.10 h.
  - Rule F reads "reproduced". **F0 is the base, A0 (.477) the fallback, B0 (.463) third; MIRROR-W2 is retired.**
- **The two ".500" claims fail verbatim** (measurements, never candidates): ozertuu `0-500-casmi26-dual-neural-physical-isomer` .465, wenbodai `casmi26-apex-0500-probe` .487, against a bar of .497. F1 is not built, and there is no aggressive pick.
- **Audit:**
  - Rule B1 excludes 0 NIST rows (258 extlib rows match GNPS-NIST14-MATCHES and are kept by B1's wording).
  - extlib: 98.8% attributed to GNPS / MassBank / MoNA, with no build code.
  - MassBank-harmonized: CC-BY-NC-SA-4.0, 41,188 NC records.
  - v80: trained on train.parquet only.
- **Overlay:** it matched 0 of the 400 visible molecules (the source's own run too). On the 48-molecule replay it fires 10 of 10.
- **End survey (08:10 UTC):** ours .487 is rank 711 of 5,215; rank 1 .541; 15 teams ≥ .500; 761 ≥ .487.
- **New host statements (forum API, read-only):** intermediates must be reproducible (11-04, 11-11), and one reproducible pick keeps a team in the prize review (11-04).
- **Resources:** 3 of 5 submissions; 0 H100-h (the queue held for days; the rehearsal ran on a Kaggle T4); 11 GB; Kaggle GPU quota 11,754 of 21,600 s (refresh 2026-11-14).
- Reports: [SHORT_REPORT](../experiments/exp029/reports/SHORT_REPORT.md), [LIBRARY_AUDIT](../experiments/exp029/reports/LIBRARY_AUDIT.md), [F0_DIFF_VS_A0](../experiments/exp029/reports/F0_DIFF_VS_A0.md), [result](../experiments/exp029/manifests/result.json), [DECISIONS](../experiments/exp029/DECISIONS.md).
- **Next:** nothing is scheduled. Open for the user: final picks (recommendation in `docs/FINAL_CANDIDATES.md`), the clean-second-pick trigger (unchanged), Kaggle account verification, and the Dec 7 team merge.

2026-11-12: **EXP028 finished (P-GEN public .000 → generator dead, A0 .477 stays the base; the "0 of 59 novel" audit withdrawn as circular in DECISIONS 49, honest reach 3 of 59; data 22 GB after cleanup) and EXP029 planned, not started.** First frontier survey since Oct 29 (Kaggle API): 5,177 teams, top .540, 14 teams ≥ .500, 675 ≥ .487; our best .478 (MIRROR-W2) is about rank 1,400. The .487 notebook (`alexchilton/casmi26-lb-0-487-peaks-to-structures-scorer`, 221 votes, run Nov 10) is guhongbin's v589 code (Gold Apex V22 + timsTOF mass prior + ozertuu's external-library rank-1 overlay over `takumuhata/casmi26-extlib` and samartalwar's MassBank-harmonized library) with popwenman's 80-epoch scorer attached. **EXP029** = reproduce that chain on our packaging (EXP024/EXP025 protocol) after a licence / NIST audit of the two libraries (rule F: base if public ≥ .480), then verify at most two ".500" page claims by verbatim runs (a claim counts only if ≥ claim − .003 on our account). Branch `exp/029-frontier-refresh-20261112` (worktree `wt-exp029`, from exp/028 with exp/027 merged at f49949c). Plan `experiments/exp029/PLAN.md`; brief `START_AGENT.md`; paste-ready `HANDOFF_PROMPT.md`. **Next:** start the executing session from `HANDOFF_PROMPT.md`.

2026-11-03: **EXP028 ended at Part A: the sanity gate failed after its one repair.** Released MIST-MSG + FRIGID-base with the released benchmark script reads top-1 9.52 % (stand-in set), then 11.17 % (779 spectra uniformly from the MassSpecGym test fold, reference inputs, FRIGID's token-length recipe) against 16.09 % reported (band 13.09-19.09 %): `[M+H]+` 14.26 %, `[M+Na]+` 1.58 %; the decoder with the true fingerprint returns the truth for 15 of 24 `[M+H]+` molecules, so the environment works and the loss is in the fingerprints and/or an unpublished test subset. MIST-ours was never read, **G1 not evaluated, no P-GEN, no submission; A0 (.477) stays the base.** Also measured: a Kaggle T4 stage costs 27 s per (spectrum, hypothesis) run (fixed stage settings: 50 attempts, 1 hypothesis, 2 spectra, ~2.7 h for 400 molecules); **80 train.parquet rows are the same spectrum as evaluation spectra under another structure (68 G-ABS spectra, 40 of 97 molecules; EXP027's exact peak check missed them; A0's library holds them under the wrong structure).** Resources: 10.95 H100-h, ~1,450 CPU core-hours, 16 GB, no submissions, ~4,000 s of Kaggle GPU quota. Reports: [SHORT_REPORT](../experiments/exp028/reports/SHORT_REPORT.md), [GENERATOR](../experiments/exp028/reports/GENERATOR.md), [DECISIONS](../experiments/exp028/DECISIONS.md) (1-25), [result](../experiments/exp028/manifests/result.json). **Open for the user:** lift the A6a gate and run the prepared chains (~65 H100-h, plan odds ~10 % for a base change), or leave EXP028 closed; review the ABS-spectra finding with EXP027.
2026-11-03: **EXP027 complete: no arm beats A0; A0 (public .477) stays the base, B0 (.463) the fallback. EXP027 ends at Part M: the matcher fails both gates.** Part P (S1, read 2026-11-02): P-TOP1 **.440**, P-CAT-FWD **.013**, so H_in = .477 - .440 = **.037** (the credit A0 earns at ranks 2-25 of its own list) and H_out = **.013** (credit outside A0's 25 from the catalogue tier through the Mirror); P1 does not fire, Arm R and Arm X eligible. Part Q: proxy CAT2 (112 identities, 224 queries) / ABS (59, 97) / NPX (250) accepted as hidden-like (A0 on CAT2 .776, rank-1 share of credit .858, weak band .978, headroom .110, parity with the official scorer exact), leakage clear.
Part M: cross-encoder of one identity's spectra (DreaMS SSL encoder, M-B 107.6 M parameters; M-A random-init 18.8 M) with a GINE candidate graph, trained on `train.parquet` only (6.2 H100-h for the gate run). Pools first held 214 proxy identities as negatives (found by the manifest leakage check before any gate was read; cleaned, all runs retrained). **Final gate reading** (`mb_c27`, output Linear in fp32): G-R CAT2 fusion delta **-.162** [-.213, -.112] (needed +.020), NPX **-.287** (floor -.010); G-X CAT2 matcher **.635** against the Mirror's **.824** (needed Mirror + .05), NPX **.169** against .842; seed repeat `mb_c28` CAT2 -.158 / .621. A first reading (-.143 / -.177) was **voided** by a pre-declared validity check: the training logs' validation MRR is tie-inflated (scores near -175 with spread 3.7 in bf16; the truth shared its score with a negative in 82% of instances; logged .548, honest **.410**), fixed by resolving the output head in fp32 and re-checked (rank identity 100% / 99.7% with spectra in the training order; the model is mildly order-sensitive through a spectrum-position embedding).
Part F: **MIRROR-W2 on A0 scored .478** (`exp027-a0-mw2` v1 / 57921943; +.001 over A0, not resolvable): aggressive-pick candidate by the pre-set rule, never the base.
Resources: 49.0 H100-h of 110, 39 GB, 3 competition submissions of 8, Kaggle GPU quota 7,251 of 21,600 s (refresh 2026-11-07), none refused. Reports: [SHORT_REPORT](../experiments/exp027/reports/SHORT_REPORT.md), [MATCHER](../experiments/exp027/reports/MATCHER.md), [PROXY_PROFILE](../experiments/exp027/reports/PROXY_PROFILE.md), [result](../experiments/exp027/manifests/result.json), [DECISIONS](../experiments/exp027/DECISIONS.md).
**Next:** nothing is scheduled; the plan's S2 / S3 and reserve belonged to arms that do not exist. Open for the user: final picks, the clean-base trigger (unchanged), Kaggle account verification (6 h/week GPU quota against 30 h), whether any further matcher work is worth the GPU.

2026-11-01 (later): **EXP027 planned, not started** (branch `exp/027-credited-half-matcher`, worktree `wt-exp027`). After EXP026 closed the no-core, network and collision levers, EXP027 goes after the credited half: two exact probes on A0 (P-TOP1 = in-list headroom H_in; P-CAT-FWD = Mirror-ordered same-formula catalogue set beyond A0's 25, never probed for core-adduct molecules, fall-back reads .000), a hidden-like proxy on Enveda's instrument (NPX: the 250 enveda-np-examples with their Enveda spectra removed from a filtered train.parquet mount — A0 builds its library from the mounted file at run time; CAT2: 112 SHADOW COCONUT members + 112 BENCH POOL, clean of every A0 component), a spectrum–candidate cross-encoder trained on train.parquet + MassSpecGym with same-formula and spectral-twin negatives (≤ 4 runs, ≤ 100 H100-h), and two arms: Arm R reorders A0's 25, Arm X replaces rows only where a label-free detector flags and a P-GATE probe bounds displacement at ≤ .004. Rules fixed: P1 stop if H_in < .015 and H_out < .008; G-R CAT2 Δ ≥ +.020 (CI > 0); G-X retrieval MRR@25 ≥ .25; adopt at ≥ .485 with the proxy's sign. ≤ 8 submissions, Nov 2–29. Fillers: MIRROR-W2 on A0; the user to check the Kaggle quota (6 h/week vs 30 h). **Next:** an executing agent starts from `experiments/exp027/HANDOFF_PROMPT.md`.

2026-11-01: **EXP026 complete: no lever beats A0; A0 (.477) stays the base, B0 (.463) the fallback.** Part A0 (SHADOW pre-test): MIR MRR@25 at catalogue set size 100 = .088 (CI .062-.116, n = 264) < .10, so NC-RET was demoted and Parts C and D ran first. Part D1 (DISTINCT, BENCH): dMRR@25 -.0009, fails. Part C (SIB network): no tau_c passes (best tau .9: BENCH edge precision .393 vs .6; visible connected share .125 vs .10), SIB stopped. Part A: NC stage (formula hypotheses, catalogue tier CAT, Mirror, 20 NC slots + A0's top 5) built, A6 rehearsals passed (500 NC molecules in 1,522 s on an H100, 10.8 GiB, 0 failed open). Hidden probes (public): P-NC-A0 v2 .007, P-NC-MIR .007, P-NC-FPM .007 -> **B1 (kill) fires: NC-RET dead**; the first P-NC-A0 (NameError cell, fail-open) scored .477 and is not a reading.
Reading limit: a hidden rerun gives no file size or receipt, so "NC rows earn the same as A0's rows (.007, about one public molecule)" and "the NC stage fell back" give the same scores; a local label-free overlap check says a working stage usually changes A0's hits, so a fall-back cannot be excluded. No score-based retry. Optional one-submission diagnostic is the user's call.
Resources: ~3.6 H100-h of 26, 8.1 GB, 4 kernel versions, 4 competition submissions, Kaggle GPU quota 1,840 of 21,600 s (refresh 2026-11-07). Reports: [SHORT_REPORT](../experiments/exp026/reports/SHORT_REPORT.md), [SHADOW_PRETEST](../experiments/exp026/reports/SHADOW_PRETEST.md), [D1_DISTINCT](../experiments/exp026/reports/D1_DISTINCT.md), [SIB_CALIBRATION](../experiments/exp026/reports/SIB_CALIBRATION.md), [result](../experiments/exp026/manifests/result.json), [DECISIONS](../experiments/exp026/DECISIONS.md).
**Next (EXP027, both gates failed -> Ideas 5-7):** MIRROR-W2 on A0 (weight-0 parity, aggressive pick only), CONSENSUS (BENCH reorder gate), XENC only if CONSENSUS shows headroom. Open for the user: clean-base trigger, forum question 752297, SIB gate specification, the optional diagnostic, final picks.

2026-10-30 (later): **EXP026 planned, not started** (branch `exp/026-unique-approach-plan`, worktree `wt-exp026`). `docs/EXP026_IDEAS.md` ranks 11 approaches; the pick is NC-RET (catalogue-restricted, native-adduct Mirror retrieval for molecules with no [M+H]+ and no [M-H]-, which earn .004 on the hidden split) gated by three masked probes, with SIB (sibling propagation over a network of the hidden spectra) and DISTINCT (rank-1 collisions) on the same probe machinery; rules in `experiments/exp026/PLAN.md`. New facts: train has no water-loss adducts (the hidden set has them); catalogue same-formula sets for NP formulas have a median of 40 structures vs 875 in PubChem; the host said on Oct 27 that the public chain's v3 / fpnet-full1 weights are not eligible without training code and non-reproducible submissions may be removed from the leaderboard; Kaggle staff said test IDs do not overlap train or the dummy file (leak dead). Open for the user: a compliant final pick; the cross-molecule rule question (thread 752297). **Next:** an executing agent starts from `experiments/exp026/START_AGENT.md`.

2026-10-30: **EXP025 complete: the base moves to the .477 public frontier. A0, busyaprime's `lb-0-477-two-0-472-fixes-merged-the-right-way` notebook reproduced with packaging-only deviations, scores .477 (B0 .463): new base, B0 is the fallback. The pre-registered fix for molecules without [M+H]+ (a third RRF engine) passes the BENCH half-C acceptance but loses publicly (A0N .468, A0M .464; weight variants .471 / .461); no NOH fix is adopted, and the NOH probe shows these molecules carry .075 (16%) of B0's score.**
Part A: source chosen and recorded before any score (static leak audit of eight notebooks, assets and licences, pullable version, packaging fit); A0 = the notebook with D1 integrity layer (587 mounted files / 19.1 GB of six private pinned snapshots, size + sha256, fail closed), uniform full-input execution, fail-closed engine 2 / PubChem / main engine, stage receipts, fast path. The v4g bundle's listing was paged at 200 of 237 files (fetched, re-versioned). Rehearsal 48 molecules (H100) ok; fast-path proof 4/4; Kaggle commit ok; hidden score .477.
Part B (committed before any fix, `NOH_TAXONOMY.md`): 580 BENCH molecules without [M+H]+: W 0, S 7.8%, F 2.4%, **E 78%** (truth in a source and the formula hypotheses, outside the candidate set the forward models score), R 11.6%; FPNet not adduct-blind (AUROC .859 vs .913), relabelling worsens the truth's rank. Part C: NOH list as a third engine for no-[M+H]+ only, tuned on half T, one ledgered half-C read each: FP +.0192 [+.0084, +.0321] (passes), MIR passes, FPR fails.
Part D: NOH probe **.075** (bound <= .005 fails: [M-H]- molecules carry most of it); A0N .468 (-.009), A0M .464 (-.013), variants A0V1 .471 (W3 .5), A0V2 .461 (W3 2.0): loss grows with the weight; by the pre-registered rules none is adopted.
Resources: 1.95 H100-h (partitions `research` / `research_cpu`), 27 GB, 7 kernel versions, 6 submissions (none refused), GPU quota 6,224 -> 9,204 of 21,600 s (refresh 2026-10-31). Reports: [SHORT_REPORT](../experiments/exp025/reports/SHORT_REPORT.md), [NOH_TAXONOMY](../experiments/exp025/reports/NOH_TAXONOMY.md), [result](../experiments/exp025/manifests/result.json).
**Next:** fuse new ideas into A0 (not B0 or R); judge any third engine by a hidden probe including the neural layer; the 130-odd public molecules make a one-molecule move .0077.

2026-10-27: **EXP024 complete: the base moves to the public frontier. B0, a faithful reproduction of ahmedberatozer v22 (packaging-only deviations), scored .463 (R .439): new base, R is the fallback. The EXP016 Mirror where GLACIER is blind (B1 .466, B2 .467) is not adopted: BENCH shows a significant POOL loss on all molecules (-.0125, five negative-mode lists) and a +.002 overall change.**
Part A: the three candidate sources were pulled and hashed (versioned pulls return 403, so only ahmedberatozer's single version was exactly pinnable; dmitriigluzdov's and flexonafft's latest are not v16 / v47); static leak audit found no hard-coded ids or structures in any; selection recorded before any score. B0: 205 mounted assets verified (13.4 GB), engine 2 / PubChem channel / main engine fail closed, fast path proven (4/4), hidden run ~4.0 h on Python 3.13.15.
Part B/C: arms B1 (Mirror in the GLACIER slot of the joint ICEBERG re-rank), B2 (+z(Mirror) to B0's re-scorers), weight variants .5 / 2.0 (public .464 / .471: rising with the weight while the BENCH POOL loss also grows; variants never decide); Mirror parity bit-identical to the accepted packaged runs; 29 GB rehearsals on a hidden-like slice pass (tree peak ~10 GB). BENCH v1: HAS_H lists unchanged, B1 / B2 +.0021 / +.0024 MRR [-.0007, +.0051], POOL -.0125 (all molecules; five negative-mode lists), PUBCHEM +.0032 / +.0036; the truth is among the scored candidates for only 65 of 498 Mirror-eligible molecules (retrieval-limited). The BENCH Mirror stage was skipped by its own run cap and re-run offline; every arm rebuilt by a replay validated byte-for-byte.
Resources: ~23 H100-h, 14 GB, 5 kernel versions, 5 submissions (57669743 B0 .463, 57675568 B1 .466, 57677454 B2 .467, 57680589 B1W05 .464, 57682979 B1W20 .471), GPU quota 6,224 of 21,600 s (refresh 2026-10-31). Reports: [SHORT_REPORT](../experiments/exp024/reports/SHORT_REPORT.md), [PART_C_TABLES](../experiments/exp024/reports/part_c/PART_C_TABLES.md), [result](../experiments/exp024/manifests/result.json), [FINAL_CANDIDATES](FINAL_CANDIDATES.md).
**Next:** fuse new ideas into B0 (not R); the evidence points at candidate retrieval for no-[M+H]+ (NH4 / water-loss, negative-mode) molecules, not at forward re-scoring.

2026-10-25: **EXP023 complete: small-edit class-3 generation reaches 1-2 of ~130 public molecules (V2/V3 .010, V4/V5 .009); no integration clears the +.008 rule; R stays the base (I-TAIL .440 is the aggressive option; I-GATE .440).**
Probes (hidden public split, each submits only novel candidates or the placeholder): V1 forward edits .001, V2 reverse-edit NP/pool/train seeds .010, V3 + PubChem seeds .010, V4 GA .009, V5 + second edit .009; V2 split by edit type: generic edits (hydroxyl, methyl, +-2H) .009, decorations .001; edit set v1.1 .009.
Detector (label-free "R is wrong", CV AUC .84): displacement probes R .015 at q .85, .000 at q .92; I-TAIL .440 (R .439). Round 1's first V2-V5 submissions (.439 each) held R's own lists (stage output never reached the file, most likely memory); fixed (groups of 8, 2 workers, placeholder-first) and rerun cleanly.
Resources: 21.7 H100-h, 29 GB, 16 competition submissions, quota 4,175 s this week (refresh 2026-10-31). Reports: [SHORT_REPORT](../experiments/exp023/reports/SHORT_REPORT.md), [CLASS3_PROFILE](../experiments/exp023/reports/CLASS3_PROFILE.md), [result](../experiments/exp023/manifests/result.json).
**Next:** the evidence points at spectrum handling for non-core-adduct molecules (R .435 on core adducts, .004 on the rest) before more candidate generation.

2026-10-21: **EXP022 complete: R's missing answers are not in R's deeper lists. Five deep probes (R's final 25 removed) scored D1 catalogue 1-25 .001, D2 catalogue 26-50 .000, D3 generated .000, D4 PubChem past 25 .002, D5 catalogue on lib_max < .7 .000; no pre-registered rule fires -> EXP023 = new candidates (class 3 / de novo / new sources) behind a no-displacement gate.**
Part A: the observation stage builds the deep orders without changing R; byte-identical on the 48-molecule BENCH slice at every stage; on visible R itself is not run-to-run reproducible (2/400 rows between two plain R runs), the stages the observation touches are identical; cell 25 adds 83 s (visible) / 796 s (BENCH) and < 0.6 GB.
Part B (BENCH v1, committed before any score): R lists every LIB and POOL truth, so BENCH has no deep catalogue credit (it predicted D1 = D2 = D3 = D5 = 0, D4 ~ .001; the hidden set agrees) and cannot select a catalogue re-ranker. R stays the base.
Resources: 7.6 H100-h, 5.6 GB, 5 Kaggle versions, 5 submissions (2026-10-21 00:03 UTC, none refused), 3,556 s of GPU quota (5,419 of 21,600 used; refresh 2026-10-24); no repairs. No jobs or pending submissions remain.
**Next:** EXP023 Step 0 (CPU, <= 2 days): an absent-answer instrument (>= 150 identity-disjoint molecules whose answer is in no source we use) and a label-free "R is wrong" detector; gates in [DEEP_PROFILE.md](../experiments/exp022/reports/DEEP_PROFILE.md) Section 4.
See the [report](../experiments/exp022/reports/SHORT_REPORT.md) and the [result manifest](../experiments/exp022/manifests/result.json).

2026-10-20: **EXP021 complete: the hidden split's makeup measured. The control (stage off) scored .439 = R, so the EXP020 drops were real harm of the third engine; R's .439 is 33% training identities, 55% catalogue structures without training spectra, 8% PubChem-only, 3% generated; 91% is rank 1; 67% comes from weak-library molecules.**
Control: the EXP020 FP1 notebook with `MF_W3 = 0` (cells 0 and 18 differ) scored **.439** (57392316); packaging and environment are neutral. Eight probes (masks on R's own final lists, one kernel each, differing only in the probe constant):
P1 TRAIN **.146**, P2 PUBCHEM **.036**, P3 OTHER **.241**, P4 GEN **.015** (sum .438 vs R .439: closure holds, tolerance +-.003), P5 TOP1 **.401** (R - P5 = .038), P6 LIB-HI **.023**, P7 LIB-MID **.122** (weak band lib_max < .7 = **.294**),
P8 CORE-ADDUCT **.435** (other adducts .004). About half of the ~130 hidden public molecules earn nothing from R (38-64 by composition, ~62 by rank). BENCH v1 credits PubChem-only answers 5-7x more than the hidden set earns from them; no BENCH
stratum is a hidden-like weak-library catalogue-answer class (POOL, the nearest, had 15 clean half-C molecules, and the FP1 loss of -.022 sits inside its CI). Decision table (fixed beforehand): weak band >= .10 triggered; non-core adducts triggered numerically
(model-dependent); PubChem <= .02, R - TOP1 >= .06, GEN ~ 0 not triggered. **Recommended next: EXP022, weak-library catalogue-answer (OTHER-class) ranking, instrument first; no more PubChem expansion.** R stays the base.
Resources: 1.9 H100-h, 6.8 GB, 9 Kaggle versions, 9 submissions (5 + 4 over 2026-10-19/20, none refused), 1,864 s of GPU quota (refresh 2026-10-24); one repair (ghost-kernel 409 after "Maximum batch GPU session count of 2 reached."). No jobs or pending submissions remain.
See [HIDDEN_PROFILE.md](../experiments/exp021/reports/HIDDEN_PROFILE.md), the [report](../experiments/exp021/reports/SHORT_REPORT.md) and the [result manifest](../experiments/exp021/manifests/result.json).

2026-10-13: **EXP020 executed: formula-restricted candidate lists as a third fusion engine pass half C (FP1 accepted; MF1 fails one rule), but all three hidden runs score below the guard (.415-.417 vs .439): R stays the base.**
Part A (formula hypotheses, label-free score fixed on half T, a first version leaked via the harness `has_spectra` flag and was rebuilt): truth-formula recall .982 at posterior .99 (k = 1: .917). Part B: Mirror runner v2 (worker-pool
featurisation, bit-identical to v1 at batch 32, 1.9x faster); Mirror scored 272 clean half-T molecules x 10k candidates x every spectrum; truth in the preselected top N: .63 @1k, .77 @3k, .96 @10k. Part C (replay): I1 ~0, I2 +.04 to +.09
PUBCHEM but LIB -.09, **I3 (lib_max < .7) + I2 (w 1.5) +.051 [+.031, +.075], LIB 0**; ablation: the same list without forward evidence gives +.045, so the Mirror itself adds ~+.007. Acceptance on half C (once per candidate, Mirror-clean):
**FP** (no Mirror stage) PUBCHEM +.0389 [+.0213, +.0586], LIB 0, no harm -> **passes all numeric rules**; **MF** (Mirror-first) +.0590 [+.0356, +.0836] but LIB -.0176 (one list of 17) -> fails rule 3. The gain is in core-adduct molecules; NH4 / water-loss
molecules (~50% of BENCH-PUBCHEM) stay at MRR ~.02 for everything, adduct re-labelling does not help. Part D: hidden-run limit **9 h** (GPU notebook); Kaggle T4: ~220-270 Mirror predictions/s, stage 14 s/molecule at N 500 (~1.6 h for 400; FP-first ~0.9 h);
fail-open tested; notebooks rehearsed on 48 molecules and reproduced exactly by the replay. Submitted on the fast path: **FP1 57150200** (accepted), **MF1 57150345** and **GF1 57151100** (labelled variants). Public: FP1 0.417, MF1 0.415, GF1 0.416 (R .439); guard >= .419. R stays the base (nothing from EXP020 enters the submission).
Resources: ~11 H100-h, 17 GB, 6 Kaggle kernel versions (3 candidates + 3 benchmark/check kernels), 3 submissions, 3,694 s of GPU quota used this week (refresh 2026-10-17 00:00 UTC). See the [report](../experiments/exp020/reports/SHORT_REPORT.md), [FINAL_CANDIDATES.md](FINAL_CANDIDATES.md) and
[result manifest](../experiments/exp020/manifests/result.json).

2026-10-13: **EXP019 complete: BENCH v1 built; R (G1 minus the library gate) is the new base; R and R+U2 both scored .439 (= G1).**
BENCH v1 (1,135 molecules: LIB 83, POOL 112, PUBCHEM 881, ABSENT 59; halves T/C by scaffold; leakage tests pass) replaced SHADOW as the selection instrument; the plan's >=150
per stratum was impossible (99.6% of licence-clean MoNA/GNPS/MassBank spectra of train structures duplicate a train spectrum; ABSENT scores 0 for every system). The replay
reproduces G1 and P exactly (1,135/1,135) and the F1-vs-P sanity check passes. Audit on half T: removing the library gate raises PUBCHEM (+.0096) and hurts nothing, V18 promotion
is mixed (PUBCHEM +.035, POOL -.029), ICEBERG fallback / metric fusion / safe tail are exact no-ops on BENCH. **R** passes the pre-registered rule on half C (PUBCHEM +.0042, 95% CI
+.0015 to +.0078, no stratum worse). **R+U2** passes it on the Mirror-clean molecules (PUBCHEM +.0105) but POOL is -.0299 on all molecules (CI excludes 0). U1 failed half T.
Submitted on the fast path: R 57114944 and R+U2 57116194, **both .439** (guard >= .419 passed; no public discrimination). R becomes the base on BENCH evidence; R+U2 is not adopted. U2's hidden
run took ~2.4 h longer than R's (~6.4 h vs ~4.0 h), about its stage budgets. BENCH does not price R's effect on library-confident molecules (11/400 visible top-1s change).
Resources: 18.4 H100-h, 4.6 GB, 2 Kaggle versions, 2 submissions, 0 repairs, 510 s of Kaggle quota (refresh 2026-10-17 00:00 UTC). See the
[report](../experiments/exp019/reports/SHORT_REPORT.md), [FINAL_CANDIDATES.md](FINAL_CANDIDATES.md), [BENCH_V1.md](../experiments/exp019/BENCH_V1.md) and the
[result manifest](../experiments/exp019/manifests/result.json). Next: read the two public scores against the guard; if R passes, it is the new base; test ICEBERG-after-fusion
(local PUBCHEM +.02, public evidence opposite) before more components.

2026-10-12: **EXP018 complete: SHADOW fails calibration; G1 .439 adopted (new base `exp018-g1` v1), the PubChem join G2 .423 not.**
SHADOW v1 (1,200 molecules absent from every train identity, 1,075 Mirror-clean, S1/S2 by scaffold, leakage tests pass) puts
F1 only +.0055 above P (95% CI -.0018 to +.0129) against the public +.040, so it was not used to choose submissions. G1 (F3 +
the public frontier delta: window 80, ICEBERG fallback, metric fusion, safe tail; submission 57082723) scored .439, +.005
over F3 and inside the public noise; it meets the rule (>= F3 - .005). G2 (G1 + the PubChem join; 57084212) scored .423: SHADOW
had said +.035, the local gain did not transfer. The Mirror helps where GLACIER is blind (water-loss adducts +.0059, negative
mode +.0246) and costs a little on pool/COCONUT truths. The replay tool reproduces P, F1, F3 and G2J on SHADOW exactly.
Resources: 19.3 H100-h, 9.2 GB, 2 new Kaggle versions, 2 submissions, 1,516.8 s of quota (refresh 2026-10-17 00:00 UTC).
No jobs or pending submissions remain. See the [report](../experiments/exp018/reports/SHORT_REPORT.md), the
[result manifest](../experiments/exp018/manifests/result.json) and [SHADOW_V1.md](../experiments/exp018/SHADOW_V1.md).
Next: do not stack the join as built; rebuild a SHADOW variant with class-1 and pool-answer molecules at the leaderboard's
shares before trusting it, and raise PubChem-only candidate recall.

2026-10-11: **EXP017 complete: F1 .433 promoted, F3 .434 adopted; new champion base is
`exp017-f3` v2 (previous best .393).** F1 (ICEBERG off on the base list and after fusion,
GLACIER on [M+H]+, V18 promotion ported verbatim) scored .433 (submission 57047363); F3 (F1 with
the EXP016 Mirror on its 8 trained adducts, incl. [M-H]-) scored .434 (57055215). Rules: F1 >= .405
promotes; F3 >= F1 - .005 adopts. The +.001 is not evidence that Mirror helps on the public split,
and the champion's GLACIER used a LinSATNet stand-in that real LinSATNet disagrees with (14/64
predictions), so F1 vs F3 is confounded. Step 0: the fast-commit guard hashed a notebook-re-serialised
parquet (bytes depend on pandas/pyarrow), so A-TRAIN, B and C ran the full path; fixed and proven
locally, and on Kaggle D-TOP1 committed in 6.5 min for 270.85 s of quota. EXP014: only A-TRAIN
.126 scored; B, C, D, E were rejected at scoring with a RAM error (cause not established; no repair
fits the caps). Resources: 5.00 local H100-h, 1,092.7 s of Kaggle quota, 5 new versions (4 + the
one repair), 6 of 6 submissions. No jobs or pending submissions remain. Quota refreshes 2026-10-17
00:00 UTC. See the [report](../experiments/exp017/reports/SHORT_REPORT.md), the
[result manifest](../experiments/exp017/manifests/result.json) and the
[EXP014 report](../experiments/exp014/reports/SHORT_REPORT.md). AGENTS.md's "Where things stand"
(2026-10-06) is historical: the champion base is now F3. Next: PubChem join on the F3 base.

2026-10-07: **EXP014 paused on the Kaggle GPU quota; resume after the
2026-10-10 00:00 UTC refresh.** Local tests, the fast path, and the exact H100
full rehearsal passed; the unmasked P-control byte-matched EXP013. A-TRAIN was
submitted as 56893243 and is scoring. B-PUBCHEM and C-GEN kernel v1 commits are
running but were not submitted. Kaggle then returned `versionNumber: null` for
D-TOP1; the exact client failure was `TypeError: int() argument must be a
string, a bytes-like object or a real number, not 'NoneType'`, and the status
endpoint returned `404 Client Error: Not Found for url:
https://api.kaggle.com/v1/kernels.KernelsApiService/GetKernelSessionStatus`.
Quota was 77,649.955217 s used plus 43,184.125891 s reserved of 21,600 s.
E-LIBGATE was not attempted. The full receipt is in
[`kaggle_quota_blocker.json`](../experiments/exp014/manifests/kaggle_quota_blocker.json).
No CPU fallback, quota purchase, account switch, retry, or extra arm was used.
Next: after refresh, resume D-TOP1 and E-LIBGATE, validate the existing B/C
versions, submit the remaining probes, and finish EXP014 reporting.

2026-10-07: **EXP015 complete: chapter-2 foundation built; `casmi_harness-v1.0` tagged** on
`exp/015-foundation-harness-20261007` (worktree `../wt-exp015`). Spectra store, 94.5M-structure
universe, scaffold-disjoint harness (C1/C2/C3-time/C3-del, HOST/EXT/ISO), baselines B0-B4 and the
class-3 reachability study are done; no Kaggle activity. Headline: library search 0.90 on C1 and
0.00 on C2; the best local C2 baseline is only 0.12 (HOST) / 0.25 (EXT) MRR; C3-del overstates
reach 2-6x against genuinely new structures. See [the report](../experiments/exp015/reports/SHORT_REPORT.md)
and [HARNESS_READY](../experiments/exp015/HARNESS_READY.md). EXP017/018 start from the harness.
No jobs running.

2026-10-06: **Chapter 1 is closed; EXP014 attribution probes are in progress.**
The working rules were rewritten in [AGENTS.md](../AGENTS.md); the exact prior
copy is archived at [AGENTS_THROUGH_EXP013.md](archive/AGENTS_THROUGH_EXP013.md).
Live Kaggle GPU quota is 64,834.907 s used of 21,600 s, with 0 s reserved and
refresh at 2026-10-10 00:00 UTC. This over-quota state may block a new GPU
version; if Kaggle refuses one, preserve the exact error and resume the five
probes after the refresh, with no CPU fallback, purchase or account switch.
Next: implement and locally rehearse the five EXP014 masks, commit the exact
packages, then attempt the authorized GPU fast-commit path.

2026-10-06: retrospective documentation handoff completed through EXP013.
[Read the consolidated review](RESEARCH_HANDOFF_THROUGH_EXP013.md) for problem,
data, all 13 experiments, community insights and a copyable review prompt.
Saved COMPLETE receipts confirm E/control .393/.393; three deployed notebook
hashes were rechecked. Retain EXP012 .393. No new inference, fit, GPU job,
submission or worker launched; no new compute budget spent. EXP013's final
ledger records no remaining owned work; this review did not poll live jobs.
No blocker for independent review. Next: read the handoff; EXP014 is not started.
Latest documentation commit: `git log -1 --oneline -- docs/RESEARCH_HANDOFF_THROUGH_EXP013.md`.
Local Git only, no remote backup. Earlier dated instructions are historical.

2026-10-05: **EXP013 complete: P-control `.393`, exhaustive E `.393`; retain
EXP012 P `.393`.** Submissions 56856390 and 56839183 both completed. Exhaustive
same-window retrieval changed weak-route candidate lists in independent tests
but produced zero measured leaderboard uplift. The platform required a
packaging-only control twin because code submissions only accept
`submission.csv`; both packages pin the same scientific notebook, and all
component-health checks passed. [Final report](../experiments/exp013/reports/SHORT_REPORT.md).
No monitor, submission, next tuning cycle or EXP014 remains. Earlier entries
below are historical.

2026-10-04: **EXP013 closed locally validated but unscored; EXP012 P .393
remains champion.** The exhaustive worker full-scored 673,833/673,839 native
rows in the 32-query profile, with six explicit failures, and changed weak-route
retrieval without changing protected rows. The exact 400-query notebook passed
locally. Kaggle versions 1 and 2 both failed before submission: Python 3.13 first
invalidated the frozen `cp312` RDKit wheel, then the one permitted `cp313` repair
was not discovered at its hard-coded dataset mount. No P/E scores exist, no
scientific submission was spent, and no accuracy conclusion follows. See the
[terminal report](../experiments/exp013/reports/SHORT_REPORT.md) and
[project summary](../reports/PROJECT_SUMMARY_THROUGH_EXP013.md). No jobs,
monitors, pending submissions or next experiment remain. Earlier entries below
are historical.

2026-10-04 compute-policy correction: all EXP013 development and full rehearsals
use our GPUs/CPUs. No routine Kaggle GPU rehearsal. Only hidden scoring and
minimal required submission packaging belong on Kaggle. Notebook quota is not
a local-work dependency; new GPU-version eligibility remains to be verified.
The earlier October 10 waiting instruction is superseded. No jobs launched.

2026-10-04 review/design: EXP012 .393 score and artifacts verified; ten focused
tests pass. It is champion (+.036 over G). [Whole history](../reports/PROJECT_SUMMARY_THROUGH_EXP012.md).
[EXP013 plan](../experiments/exp013/PLAN.md) tests exhaustive full-fingerprint
PubChem search with paired P/E outputs, retaining the champion models/fusion.
All 400 fixture rows have strong library support; no-op fixture output is not
a veto. No new inference/jobs/submissions. GPU budgets unspent: 16 local and
16 physical Kaggle hours, subject to live quota. Quota exhausted; reported reset
October 10 at 00:00 UTC. Next on invocation: `cat experiments/exp013/START_AGENT.md`.
Latest commit: `git log -1 --oneline -- experiments/exp013`. Local Git only.

2026-10-04: **EXP012 P scored .393; promote it over G .357.** Submission
56813229 used exact validated notebook version 4 (SHA `1133d843...0d145`). All
216 assets and all seven stages passed; ICEBERG covered 371/371 and GLACIER
366/366 supported molecules on CUDA. The +.036 improvement clears promotion
but not the .400 substantial target. See the
[terminal report](../experiments/exp012/reports/SHORT_REPORT.md) and
[result manifest](../experiments/exp012/manifests/result.json). No jobs,
monitors, pending submissions or next experiment remain. Earlier entries below
are historical.

2026-10-03 EXP012 design: [instructions](../experiments/exp012/PLAN.md) and
[execution handoff](../experiments/exp012/START_AGENT.md) are ready. Primary is
the pinned public v29 complete pipeline; the .409 source is a pre-score
engineering fallback. All 14 metadata/file listings accessible (14.31 GiB);
model binaries/inference remain unverified. No jobs/uploads/submissions launched.
GPU budgets unspent: 12 local hours, 24 Kaggle allocation-hours. G .357 retained.
Next on execution invocation: `cat experiments/exp012/START_AGENT.md`.
Latest design commit: `git log -1 --oneline -- experiments/exp012`.
Local Git only; no remote backup. Earlier dated entries are history.

2026-10-03: EXP011 .297 result independently reviewed; retain G .357.
[Analysis](../experiments/exp011/reports/RESULT_REVIEW_20261003.md) confirms
114/315 G top-1 answers displaced locally and qualifies oracle support.
34 tests pass; no new inference/jobs/submissions. Existing experiment budgets
unchanged. Next recommendation is a stronger full-pipeline reproduction; newly
inspected sources report .409–.415 but are not independently reproduced.
No EXP012 launched. Next read: `cat experiments/exp011/reports/RESULT_REVIEW_20261003.md`.
Latest review commit: `git log -1 --oneline -- experiments/exp011`.

2026-10-02: **EXP011 M scored .297; G .357 remains champion.** Submission
56778180 used private notebook v3 after two pre-submission packaging failures.
The exact G control matched, M changed 361/400 interface rows, and the exposed
full diagnostic was also strongly negative. Close this frozen MIST formula-rank
recipe; do not tune to the score. See the [terminal report](../experiments/exp011/reports/SHORT_REPORT.md)
and [result manifest](../experiments/exp011/manifests/result.json). No EXP011
jobs, monitors or pending submissions remain. Local Git only; no remote backup.

2026-10-02: **EXP010 corrected C scored .294; G .357 remains champion.**
Close the EXP010 scorer recipe; fresh local gains did not transfer publicly.
See the [correction report](../experiments/exp010/correction_v1/REPORT.md).
[EXP011](../experiments/exp011/PLAN.md) now defines one frozen MSG MIST
challenger, formula-safe isomer ranking within G's first 256 candidates and
an early scored test. [Execution handoff](../experiments/exp011/START_AGENT.md).
Planning used zero GPU-hours; one .0963 GiB checkpoint was downloaded and
metadata-inspected. No new runs or submissions; no jobs remain from this design.
Native execution compatibility is the next check. Execution cap: 12 GPU-hours,
currently unspent. Latest plan commit: `git log -1 --oneline -- experiments/exp011`.
Next on invocation: `cat experiments/exp011/START_AGENT.md`. Local Git only;
no remote backup configured. Earlier continuation notes below are historical.

2026-10-01: EXP010 C completed and scored **.285** (submission 56746372);
G **.357** remains champion. The [result review](../experiments/exp010/reports/RESULT_REVIEW_20261001.md)
reproduces ranking-position and R1 mask defects and corrects the interpretation
of unsupported counts. Recommend a bounded EXP010 correction before a new model
investment. No correction run was launched. The September 30 resource stop below
is historical and was superseded by the subsequent authorized execution.

2026-09-30 EXP010 execution update: **closed by its explicit local resource
stop; G .357 retained.** The apparent 25/31-column B-ranker issue was a local
basename lookup error and is preserved as invalidated infrastructure evidence.
Two corrected frozen B/G profiles completed (32 standard queries and 16
maximum-view stress queries), using the exact 31-column archived B asset and
GLACIER parent. The smallest permitted R1/R2 workload projects to 38.084
H100-hours with required headroom while 23.054 remain in the fixed 24-hour
budget. Therefore no C extraction/fit, confirmation read, Kaggle execution or
submission was allowed. See [EXP010's report](../experiments/exp010/reports/SHORT_REPORT.md)
and [profile receipt](../experiments/exp010/manifests/profile_completion.json).
This supersedes the following planning-only note.

2026-09-29 design update: **EXP010 ready for implementation, not executed.**
The [plan](../experiments/exp010/PLAN.md), [configuration](../experiments/exp010/config.json)
and [execution handoff](../experiments/exp010/START_AGENT.md) define one learned
candidate scorer replacing G's fusion within supported top-32 positions. Explicit
R1/R2 exclusions, new C splits, exposed NP diagnostics, one fit, confirmation and
bounded private submission are specified. No new jobs, fits or submissions;
design budget used zero. EXP009 G .357 remains champion. Exact next inspection:
`cat experiments/exp010/START_AGENT.md`. Routine progress belongs in EXP010 status.

Current continuation (2026-09-29): **EXP001--EXP009 are closed.** Pretrained MSG GLACIER G
scored **.357** (submission 56675553), improving the frozen .341 EXP008 baseline
by .016. Competition-adapted T scored .353 (submission 56672232), so adaptation
did not improve on G. G notebook version 4 is the working champion. EXP007 was
never executed and is superseded; its multiview idea remains backlog evidence,
not a result. No jobs, monitors or pending submissions remain. See the
[project summary](../reports/PROJECT_SUMMARY_THROUGH_EXP009.md),
[champion manifest](../experiments/exp009/manifests/champion.json), and
[next-cycle handoff](../experiments/exp010/START_AGENT.md). Local Git only; no
remote backup is configured. Earlier entries below are historical.

Previous continuation (2026-09-26, 11:05 UTC): **EXP008 complete.** Public
reproduction scored .341 (new best; prior .296), legacy adapter .293 and A .278.
All three submissions completed; no jobs, pending scores or blockers remain.
EXP007 is paused. See [short report](../experiments/exp008/reports/SHORT_REPORT.md)
and [working baseline](../experiments/exp008/manifests/champion.json).
Local GPU use: 0.3167 H100-hours; Kaggle quota used: 1.62 hours, within the
12-hour sprint cap. Two daily submission slots remain. Latest commit:
`git log -1 --oneline -- experiments/exp008`. Next action: read the report and
baseline manifest; no further runs are launched. Earlier entries are historical.

Current continuation (2026-09-26): EXP006 is complete at `c06589e`; no historical
replay was eligible. EXP007 is planned on `exp/007-multiview-plan-20260926`, with
no new experiment jobs or GPU use. See [EXP006 analysis](../experiments/exp007/reports/EXP006_REVIEW.md)
and [EXP007 status](../experiments/exp007/STATUS.md). Planning budgets are unspent;
there is no planning blocker. Next action: read `experiments/exp007/START_AGENT.md`.
Latest planning commit: `git log -1 --oneline -- experiments/exp007`.
The dated entries below are historical, not active execution instructions.

Current continuation (2026-09-25): EXP006 baseline reconstruction instructions
are ready on branch `exp/006-baseline-audit-plan-20260925`; no execution started.
See [EXP006 status](../experiments/exp006/STATUS.md) and
[agent prompt](../experiments/exp006/START_AGENT.md). No jobs or GPU allocation
were used for this instructions task; budgets are unspent, with no planning
blocker. Next action: read that prompt and reconcile Git/jobs before execution.
Latest planning commit: `git log -1 --oneline -- experiments/exp006`.

Current project state (2026-09-25): EXP005 completed with neither router passing
its retrospective gate; no fresh inference or submissions followed. See
[project summary through EXP005](../reports/PROJECT_SUMMARY_THROUGH_EXP005.md)
and [EXP005 status](../experiments/exp005/STATUS.md). Reviewed execution revision:
`b7c943f`. This reporting task launched no jobs and used no GPU allocation;
experiment budgets are unchanged. No reporting blocker remains. Next read:
`cat reports/PROJECT_SUMMARY_THROUGH_EXP005.md`. No next experiment is launched
by this summary. The EXP001 record below remains historical and is not rewritten.

Status: **complete — learned fingerprint/reranker bridge extension completed; no submission made**.

## Learned-ranker bridge evaluation (2026-09-17)

- Scope change: user explicitly authorized one public Kaggle submission to obtain the server-side leaderboard metric. This is a performance check only; the published scoring formula is the operative local contract, and executable parity is not a required workstream.
- Submission artifact built and validated: 400 molecules / 1,213 interface spectra, exactly 25 slots per molecule, SHA-256 `f31bf3e83d301ddf228e553c3a154d7f801c209520c6ce45179bb13232b6acd6`. Kaggle uploaded its bytes but rejected both CreateSubmission requests with HTTP 400 and issued no submission ID or score. Current public competition metadata explains why: this is a Code Competition and submissions must be made through a committed Kaggle Notebook, with internet disabled and output named `submission.csv`. The direct API route is invalid; this is not evidence that agents are prohibited.

- Operating rule going forward: the published normalization plus molecule-level MRR@25 formula is the experiment’s score contract. Do not spend time seeking an executable official scorer or describe its absence as a blocker; only record normalization edge-case uncertainty when it materially changes an implementation decision.
- GPU compatibility job `269906` completed on one H100 (6 s, 0.0017 GPU-hours). It loaded the pinned public fingerprint checkpoint (`nbits=6930`, `d=512`, `layers=6`) and performed a CUDA transfer. It did not fit, predict, or submit. Manifest: `manifests/analogue_gpu_smoke.json`.
- The public candidate asset’s supplied keys disagreed with local normalization for 3/20 stratified sample molecules. The preserved COCONUT-only attempt therefore did not promote a score; the completed learned run uses the validated P0 identities instead.
- Correct submission route prepared: private Kaggle notebook `menoobedrosian/exp001-public-analogue-reproduction`, internet disabled, attached competition/public assets, output `submission.csv`; it is a pinned reproduction baseline, not a claim of independently developed full analogue ranking.
- Correct-route upload attempt: `kaggle kernels push -p kaggle_submission --accelerator GPU -t 32400` returned HTTP 403 from `SaveKernel`; no kernel was created or run. The configured Kaggle access can read data/leaderboard but lacks notebook-write permission. Required external resolution: enable notebook creation/commit for this account/API credential, then push this committed directory and submit its completed `submission.csv`.
- Exact GPU command retained for reproduction: `sbatch scripts/slurm_analogue_bridge.sh`; jobs `269909` and `269910` were cancelled before allocation, then the completed bounded CPU fallback used `OMP_NUM_THREADS=8 OPENBLAS_NUM_THREADS=8 MKL_NUM_THREADS=8 .uv-analogue/bin/python -m casmi_exp001.run --stage analogue --cohort bridge --config configs/exp001.yaml --workers 8`.
- Preserved unsuccessful run `analogue-20260917T063645Z-fade8c8e`: the COCONUT-only public packed-fingerprint asset yielded only 4 candidate-supported bridge-development identities, below the 10-positive fit floor. It produced no accuracy metric and no fitted reranker; its terminal record remains in the ledger. The implementation is being extended to the public notebook's documented COCONUT + source-excluded training-structure pool.
- Preserved unsuccessful run `analogue-20260917T064207Z-1183ebb4`: P0 cache construction completed (237.6 MB packed fingerprints and 3.5 MB metadata on private Weka), model/reranker execution reached bootstrap reporting, then failed on a `dict[str, QueryScore]` type mismatch. No metric was promoted; a one-line call-site repair will reuse the cache.
- Completed learned bridge run `analogue-20260917T064432Z-2e658929` after reusing the Weka P0 fingerprint cache: fit 125 identity-disjoint bridge-development molecules (108 candidate-supported) and evaluated 125 bridge-confirmation molecules. The raw public pretrained fingerprint dot-product ranked MRR@25 0.5155 (bootstrap 95% 0.4455–0.5844), H@1 0.3600; the local four-feature HistGradientBoosting reranker gave 0.5130 (0.4434–0.5827). Paired reranker minus raw delta −0.0025 (95% −0.0246 to +0.0199; 20/26/79 improved/worsened/tied). P0 source-excluded candidate survival was 108/125 = 86.4% (bootstrap 95% 80.0–92.0%). This is a local formula evaluation of a public checkpoint, not leaderboard evidence or full public-notebook parity.

## Authorized extension plan (2026-09-17T00:00:00Z)

- Scope change: user authorized public downloads, cloned repositories, public checkpoints, and executable-scorer/parity work needed to finish unresolved Exp001 acquisition/reproduction gaps.
- Boundaries retained: do not submit to Kaggle until a trained reranker and its required training work are complete; do not start a new trained model in this diagnostic extension; keep all downloaded data/checkpoints under the private project-specific Weka storage root.
- Planned order: (1) capture current official file/rule/evaluation facts; (2) obtain and pin the public analogue baseline source plus dependency/license facts; (3) implement and test the published normalization/MRR formula directly; (4) obtain an eligible pinned P1 structural asset only if its size/license fit the project limits, then run P0/P1 accounting; (5) re-audit released generator repositories/checkpoints and run only bounded inference when an executable compatible path exists; (6) update reports, ledger, and commits.
- Resolved in this extension: a pinned P1 asset was acquired and evaluated. Remaining blockers: no full analogue/library/fragmentation ranker reproduction and no runnable generator path. A downloadable scorer executable is not a blocker.

- Last updated UTC: 2026-09-16T19:50:58Z
- Current stage: learned bridge extension committed and reports/status reconciled. R3/generator recovery and a full analogue/library/fragmentation reranker remain intentionally unrun.
- Latest committed milestone: `fd5d54c repro: verify fresh frozen smoke result`; final report artifacts and this completion update are staged for the final local handoff commit.
- Data mode: full official release pinned: 2,539,608 train rows, SHA-256 `9423f90ec08b941a9646b535bf0606183e86ff0c5a297978f5a70693d41bcd98`, stored only on private Weka.
- GPU-hours consumed / cap: 0.0017 / 12 (one 6-second H100 checkpoint/CUDA compatibility smoke); learned bridge fit/evaluation used CPU only.
- Incremental disk and download use: 2.83 GiB official train plus 4.7 MiB interface artifacts on Weka / 20 GiB transfer cap; 39 TiB Weka free.
- Running job IDs: no Slurm allocation, active transfer, baseline, multiview, report, or validation process. Fresh smoke reproduction `baseline-20260916T194505Z-f3c2a357` completed in 54.31 s with parent peak RSS 3.23 GiB, reusing the validated full sparse index cached on private Weka.
- Historical blockers: no authorization blocker. The scorer-compatibility caveat remains; the P1 asset is now acquired and evaluated in the post-handoff extension. Development multiview selected V1 mechanically; both confirmation baseline and the only allowed V1−V0 multiview comparison passed independent accounting. No deployable fusion gain is supported. The B2 raw-structure defect is resolved: it now uses the canonical tautomer field, reports 2,759 raw-field versus 119 canonical-field conflicts, and the repaired run passed independent output validation. The original B2 smoke values remain preserved and superseded rather than deleted.
- Reproduction commands: exact saved executable/arguments for every stage are in `reports/EXP001_DECISION.md` and `reports/EXP001_FULL_REPORT.md`; CPU-heavy scored runs used `OMP_NUM_THREADS=8 OPENBLAS_NUM_THREADS=8 MKL_NUM_THREADS=8` and `--workers 8`.

## Repaired smoke update (2026-09-16T18:03:06Z)

- Repaired smoke run `baseline-20260916T180203Z-d2e5f054` used commit `7e1c635`, all 64 frozen identities, R1/R2, and cap 200. It reused the exact validated Weka sparse index, completed in 63.75 seconds with parent peak RSS 3.16 GiB and no GPU.
- Candidate catalog provenance is now 274,195 identities, 333,946 source memberships, 2,759 raw-normalized-SMILES conflict identities, and 119 canonical-tautomer-SMILES conflict identities. Only the latter remain structurally unsupported for B2; P0 membership, mass arithmetic, and R1/R2 spectral exclusions are unchanged.
- Independent read-only accounting validation passed: six aggregate rows, 128 query-level records, 64 records per regime, exact MRR equals coverage times conditional-MRR decomposition, no unreachable ranks, and all R2 B1 scores marked zero by construction.
- Measured documented-rule local MRR for repaired B2 is 0.1087 (R1) and 0.0330 (R2); P0 answer coverage remains 16 / 64 (25.0%). R1 B0/B1 are 0.0938/0.1731. This repaired smoke result is screening-only and does not select a premise or validate an executable official scorer. The original B2 smoke run remains preserved as superseded evidence.

## Development baseline update (2026-09-16T18:14:10Z)

- Development baseline `baseline-20260916T180648Z-9af9fa5c` evaluated 256 frozen identities under R1/R2 and caps 200/1000 (12 aggregate rows, 1,024 query-setting records, 12 paired bootstrap comparisons). It reused the validated Weka index, finished in 441.50 seconds with 3.18 GiB parent peak RSS, and used no GPU.
- Independent read-only checks passed row counts, every coverage-times-conditional-MRR identity, unreachable-rank rules, per-regime/cap denominators, and 512/512 R2 B1 zero-by-construction status assertions.
- At cap 200, measured documented-rule local R1 MRR is B0 0.2964, B1 0.3222, B2 0.1994; P0 full/mass/shortlist answer coverage is 108 / 256 (42.2%). The paired B1-minus-B0 delta is +0.0258 (95% bootstrap interval -0.0181 to +0.0681; n=256), so this does not establish a reliable ranking gain. B2-minus-B0 is -0.0970 (-0.1469 to -0.0496).
- R2 B1 remains 0 by construction; R2 B2 is 0.0947 at cap 200, below B0 0.2964. These results support further diagnosis, not a model choice. The 58% P0 absence is a candidate-coverage limitation; it must be compared with the valid multiview diagnostic before choosing the next experiment.
- Pre-multiview review found that source-by-identity pseudo-groups can mix polarity/adduct. Existing single-view baseline results are unaffected, but multiview must filter each group to the primary view exact polarity/adduct and freeze one development-selected R2/cap-200 deployable setting before confirmation.

## Multiview safety implementation update (2026-09-16T18:28:54Z)

- The multiview path now hydrates each frozen query view from immutable audited metadata, anchors on `view_rank=0`, and retains only exact matching normalized polarity/adduct views. Missing anchor ion metadata fails closed to V0-only; no cross-ion/adduct scores enter calibration or fusion. The original single-view baseline path and frozen candidate/R1/R2 artifacts are unchanged.
- A JSONL filter artifact plus manifest is written and hashed for every multiview run. It records immutable metadata hash, primary ion state, input/retained rows, and exclusion reason. Retained rows are independently asserted to be inside the frozen R1 content-exclusion asset; the calibration context includes the development filter hash.
- Development evaluates the predeclared diagnostics, then writes one immutable `manifests/multiview_selection.json` chosen only within R2/cap-200/all-compatible-view V1/V2 by paired development delta and deterministic tie-break. Confirmation requires that manifest, matching audit/split/config/filter/calibration hashes, and runs only V0 plus the selected deployable method.
- Synthetic regression coverage passed for mixed polarity/adduct filtering, V0-only missing-anchor behavior, content-hash mismatch failure, R1-superset assertion, immutable selection, and full suite (80 passed, 10 subtests). No multiview accuracy value has been opened yet.


## Development multiview update (2026-09-16T18:38:17Z)

- Development multiview `multiview-20260916T183006Z-df9e3074` ran R2 on all 256 frozen development identities, caps 200/1000, predeclared view budgets, and V0–V5/O1 diagnostics. It completed in 491.34 seconds with 3.38 GiB parent peak RSS and no GPU, reusing the validated Weka index.
- The immutable filter artifact contains 1,629 input views, 991 exact primary-polarity/adduct retained views, and 152 / 256 ion-compatible fusion-eligible identities; 104 identities remain V0-only. The retained compatible groups exceed the configured 100-group target, but are source-by-identity pseudo-groups rather than acquisitions.
- Independent validation passed all filter record/hash counts, retained-primary and content-exclusion assertions, 56 aggregate rows, 48 paired rows, fixed-candidate-universe flags, calibration status, and linkage of the selected pair to the immutable selection manifest.
- At R2/cap-200/all-compatible views, V1−V0 is -0.0106 (95% bootstrap interval -0.0338 to +0.0085; n=152) and V2−V0 is -0.0226 (-0.0556 to +0.0053; n=152). O1−V0 is +0.0505 (+0.0269 to +0.0782) but is answer-aware and nondeployable. No deployable multiview gain is supported on development.
- The deterministic predeclared rule nevertheless freezes V1 (the larger V1/V2 development delta) for exactly one confirmation V1−V0 comparison. This is a selection protocol action, not evidence of V1 benefit.


## Final report and handoff update (2026-09-16T19:50:58Z)

- Final render `report-20260916T194918Z-7922463a` completed with **zero report validation findings**. It renders 36 baseline aggregate rows, 85 paired rows, 58 multiview aggregate rows, and 117 failure-summary rows without pooling superseded evidence.
- Final report terminal hashes verify current artifacts: `reports/EXP001_DECISION.md` SHA-256 `6b0c4d8ad772f386a0bee567be59ade9a14777611815a41564b0414eb56e2d9c`; `reports/EXP001_FULL_REPORT.md` SHA-256 `08686dff22ed8c1eeee8913ac11e7bf60d8193fd363bc0f7bf6aacf136ddc144`; report checkpoint SHA-256 `94d7998db45edef1e86c93c3fdbebaae9a1ea5835352c36d117dab5d1ead08a8`.
- Final full-suite validation: 88 tests passed and 10 subtests passed. The data symlink resolves exactly to `/mnt/weka/mbedrosian/data/enveda-casmi-2026/CASMI_Experiment_001`; `du -shL data` is 4.5 GiB and the Weka filesystem retains about 38 TiB free. No regular project file larger than 100 MiB exists outside the Weka data link.
- Ledger-recorded terminal stage use totals 4,978.15 s across 20 unique runs (0 GPU-hours; maximum recorded process RSS 8.87 GiB). The independent multiview raw-input replay added 428.94 s of read-only CPU verification outside that stage ledger; its earlier dropped-stdout attempt is preserved as a validation retry, not a scientific run.
- Final outcome: candidate coverage is the most defensible initial premise from P0-only evidence; a pinned P1/common-answer comparison is the one next experiment. P1, executable official scorer fidelity, runnable pretrained generator inference, and R3 generator recovery remain explicitly untested/blocked as documented in the reports.


## Final smoke reproduction update (2026-09-16T19:48:53Z)

- Fresh-process smoke `baseline-20260916T194505Z-f3c2a357` reran all 64 frozen smoke identities at R1/R2/cap-200 using the current code and cached validated Weka index. It completed in 54.31 s with parent peak RSS 3.23 GiB and no GPU.
- Read-only equivalence validation against repaired smoke `baseline-20260916T180203Z-d2e5f054` passed exactly: 6 / 6 aggregate rows, 6 / 6 paired comparisons, 128 / 128 per-query failure rows, and 128 / 128 B2 JSONL records match after only `producing_run_id` is removed. All current terminal artifact hashes and the latest baseline checkpoint hash match.
- This is a reproducibility confirmation, not an additional independent accuracy estimate; it does not pool with the original 64-identity screening result or alter the confirmation decision.
- A later append to `tables/paired_comparisons.csv` is expected after multiview because the final smoke stage writes its own pairs. Report checkpoint status now labels that shared-table advance explicitly for both baseline and multiview while still failing on every non-allowed immutable mismatch.


## Report rendering repair (2026-09-16T19:41:15Z)

- The first render `report-20260916T193707Z-433262db` is preserved in the terminal ledger but is not the final report: it falsely treated expected advancement of derived audit/append-only aggregate tables as an audit integrity failure, and displayed the selected multiview denominator as not reported because a blank legacy `n_molecules` field preceded populated `n_common_eligible`.
- Root cause is report-only checkpoint/CSV parsing, not a change to any Weka audit asset, split, candidate, score, bootstrap, or confirmation output. The immutable audit artifacts still match the passed audit-validation manifest; the baseline paired table advanced only because the later multiview stage appended its distinct rows.
- Repair: the renderer now checks all checkpoint artifacts but transparently labels configured derived/append-only table advancement without promoting it to H4, while substantive immutable mismatches still block interpretation. Metric parsing now selects the first populated declared alias. Focused tests cover both cases plus the coverage-decision condition.
- The erroneous first report is retained as an unsuccessful rendering attempt; final reports will be rerendered from unchanged saved evidence after this repair commit.


## Confirmation multiview update (2026-09-16T19:36:38Z)

- Held-out multiview `multiview-20260916T190439Z-17df04b1` ran exactly the immutable `V1−V0` R2/cap-200/all-compatible-view comparison on all 512 confirmation identities, using the frozen development calibration and no GPU. It completed in 427.77 s with parent peak RSS 3.38 GiB.
- Independent audit passed the scope, terminal/checkpoint hashes, ion filter, immutable audit metadata, frozen R1/R2 exclusions, fixed candidate universe, source-blind scoring, frozen calibration, selection path/SHA/pair, and no-unselected-method assertion. It retained 1,839 / 3,018 input views; 308 / 512 identities were ion-compatible fusion eligible and 204 fell back to V0.
- A full independent read-only replay from frozen inputs and the cached index reproduced V0/V1 MRR, H@1/5/10/25, missing counts, and the 2,000-resample paired bootstrap exactly to 1e-15 in 428.94 s, with zero candidate-universe violations.
- Measured documented-rule local R2 MRR@25 is V0 0.0864 and V1 0.0805. The only eligible paired V1−V0 comparison is −0.0098 (95% bootstrap interval −0.0301 to +0.0103; n=308; improved/worsened/tied 40/42/226). It does not meet the preregistered +0.02 and interval-above-zero screen; no deployable multiview gain is supported.
- R3 candidate-absence simulation is **not run** deliberately: its stated use is generator recovery, and compatibility audit found no runnable pretrained generator/input/checkpoint path within the cap. A constructed zero-R3 retrieval run would not create generator evidence and is not substituted for it.


## Confirmation baseline update (2026-09-16T19:04:12Z)

- Held-out baseline `baseline-20260916T185319Z-3d0b005e` scored all 512 frozen confirmation identities in R1/R2 at cap 200 using commit `92acff0`, the validated full Weka sparse index, and no GPU. It completed in 364.09 s with parent peak RSS 3.21 GiB.
- Independent read-only validation passed terminal/checkpoint hashes, frozen confirmation identities/sources, R2 exclusion membership, six aggregate rows, 1,024 per-query failure rows, six paired comparisons, 1,024 B2 JSONL records, all reciprocal-rank/coverage decompositions, and every 2,000-resample paired bootstrap result.
- Measured documented-rule local P0 answer coverage is 294 / 512 full and mass eligible (57.42%), and 261 / 512 after the cap-200 shortlist (50.98%), in both R1/R2. P1 remains unrun because no pinned COCONUT asset exists.
- Measured R1 MRR@25 is B0 0.3394, B1 0.4396, B2 0.2655. B1−B0 is +0.1002 (95% bootstrap interval +0.0671 to +0.1313; n=512). This is an R1 retrieval comparison, not evidence that the constructed-zero R2 B1 path is a deployable ranker.
- Measured R2 MRR@25 is B0 0.3394, B1 0.0000 by construction, B2 0.0864. B2−B0 is −0.2530 (-0.2936 to -0.2158; n=512). The P0 survival deficit is a candidate-coverage finding, but no P1/common-answer expansion exists yet to establish an expansion effect.
- These are documented-rule local evaluations, not executable-official-scorer results. The unresolved 71,341 / 2,539,608 auxiliary identity disagreement and source-by-identity pseudo-group limitation remain active.


## Reporting and confirmation-provenance update (2026-09-16T18:52:14Z)

- The append-only `manifests/result_supersessions.json` now marks only the known-invalid raw-SMILES B2 smoke aggregate/pair rows as superseded. The original artifacts remain in tables and the replacement repaired run is named; superseded rows cannot become a report primary or decision input.
- Confirmation multiview rows now carry the frozen selection-manifest relative path, SHA-256, and selected pair label. The report accepts an H2 candidate only when it is the exact V1−V0 confirmation pair named by the immutable selection, has fixed candidate universe, matching ion-filter version, matching manifest hash, `paired_bootstrap_complete`, and `confirmation_frozen_development_calibration`. O1, V2, malformed, development, or unpinned rows are ineligible even if positive.
- The report renders producing run/cap/status columns, an explicit cohort-specific run inventory, and smoke failure rows as `smoke / development` when the immutable baseline aggregate identifies smoke as the evaluation cohort and the stored per-query row records its parent split. All baseline/multiview metrics are visibly labelled documented-rule local evaluations.
- Focused regression suite passed: 26 tests (report, evidence-eligibility, and baseline-selection provenance). This is a reporting/provenance milestone, not a new accuracy measurement.


## Execution update (2026-09-16T15:54:34Z)

- The repository `data` entry is a local symlink to `/mnt/weka/mbedrosian/data/enveda-casmi-2026/CASMI_Experiment_001`; the configured stage runner validates that it is an exact private, project-specific Weka target before every stage. The symlink itself is intentionally ignored because it is user-specific.
- The prior 1.63 GB resumable official train staging directory was moved unchanged to that target. Its interface companions retain SHA-256 values `34c45718efeb03b9d130c7f1ed5a1a72f92c8818479a49d5feef08b5a9f18e04` (submission interface) and `2fa29c4aa06e93b48e0cd6619fd2de3f4e956f0019d242141678b7287f2b43e0` (dummy test).
- The dummy interface schema was inspected only for parser compatibility (1,213 rows; `ms2_mzs`, `ms2_normalized_intensities`, `collision_energy_ev`, and `ionization_mode`). It supplies no labels and has not been used for accuracy, cohort selection, or tuning.
- Acquisition verified the full training schema (18 fields, 2,539,608 rows) and SHA-256 `9423f90ec08b941a9646b535bf0606183e86ff0c5a297978f5a70693d41bcd98`; it did not infer the announced water-loss correction from names or hashes.


## Timestamped execution plan (2026-09-16T15:00:02Z)

1. Pin the supplied protocol/configuration and a project-local bootstrap environment; run preflight, inspect Slurm allocation, and record non-sensitive resource facts.
2. Verify current official competition pages, CLI semantics, file listing, scoring behavior, rules/access state, and the water-loss correction. Download only verified official files that fit the 20 GiB transfer and 100 GiB disk caps; otherwise use the protocol fallback without relabeling it as CASMI evidence.
3. Build a manifest-backed data layer: schema inventory, molecule/row/group identity index, official-compatible normalization, peak/adduct audits, source overlap, deterministic cohorts, and R1/R2 exclusion assertions.
4. Implement a resumable local stage runner and consequential integrity tests. Commit scoring/split code before any scored baseline output.
5. Run B0/B1 and the clearly labelled analogue-propagation fallback/reproduction path on 64 development identities, then broaden only when timing and data integrity allow. Measure P0/P1 coverage/pruning/ranking separately.
6. Freeze development choices; run the controlled multiview ablation and one confirmation pass where eligible. Audit FRIGID/MSFlow compatibility, attempting only small inference that remains within dependencies and resource caps.
7. Reconcile the append-only ledger, provenance manifests, aggregate tables, reports, and a final reproducibility check; commit the completed handoff.

## Stage checklist

- [x] Read protocol and inspect repository state, including both context documents
- [x] Commit protocol, configuration and environment choice
- [x] Verify credential presence/access and list current official files
- [x] Acquire/hash/validate full official data on private Weka
- [x] Build identity index and audit sources/ions/energy
- [x] Independently validate immutable audit artifacts and documented-rule identity readiness
- [x] Enforce validation pointer/hash gate; construct and independently read back frozen cohorts and R1/R2 exclusions
- [x] Run baseline smoke profile and frozen R1/R2 development/confirmation diagnostics
- [x] Run controlled development multiview and the one frozen confirmation comparison
- [x] Audit model compatibility; optional inference remains gated and unrun
- [x] Freeze selected comparison; evaluate confirmation once
- [x] Write decision/full reports; verify values and reproducibility
- [x] Commit final handoff and record remaining work

## Resume note

Update with the exact environment activation, working directory, stage command, input manifest, and job-monitoring command. A new agent should resume from here without searching the entire chat history.

## Integrity-repair update (2026-09-16T16:34:32Z)

- The initial audit run `audit-20260916T160016Z-ea1c553c` was cancelled before any scoring or result interpretation. It had scanned 90,112 rows into a 5,386,811-byte partial metadata file; that file is preserved at the private Weka cancellation archive with SHA-256 `b34617da99e01d32a1a6bf1af409a9014cefaf56b59e3fd9b54634748b974bee` and is excluded from all evidence.
- Cancellation reason: review found three consequential gaps—canonical `adduct` vs raw `adduct_orig` handling, source-specific P0 candidate provenance, and usable/content-deduplicated energy-diverse view selection. The ledger has a terminal `cancelled` record with the archived artifact hash.
- A deterministic 64-row local check found 11 disagreements between the release `inchikey14` field and the locally pinned implementation of the published tautomer-canonicalize/InChIKey14 wording. This is a data/scorer-alignment observation, not an accuracy result. The corrected audit therefore computes score identities directly, reports field agreement, and does not let the auxiliary release field redefine scoring.
- Hardened acquisition revalidation (`acquire-20260916T163445Z-2677b6f9`) reused the current immutable Weka files only after exact listing-byte, parquet, and SHA-256 checks. It transferred no new data and recorded listing SHA-256 `9d4108014f677ae9a6f7080c2eb308df8e245e5defc9160f1059dad4b9b145de`.

## Corrected audit and validation update (2026-09-16T17:14:15Z)

- Corrected full audit `audit-20260916T164313Z-4bffd754` scanned all 2,539,608 rows in 1,442.03 seconds (parent peak RSS 4.40 GiB; no GPU). It found 2,539,608 valid labelled and usable spectra, 277,566 distinct raw SMILES strings, and 274,195 documented-rule local score identities. Its immutable audit key is `e3ea00987d0c19b9`; the audit manifest SHA-256 is `796215258de12eafc22258c22c7a34bd497ffa54ac1241f8f01f0e438007065e`.
- The release contains no acquisition identifier. The experiment therefore uses source-by-identity pseudo-groups for exploratory grouping only and must not claim observed within-acquisition multiview performance. All held-out split and candidate membership operations remain identity/source explicit.
- Independent validation `audit_validate-20260916T170844Z-76b13d7c` passed artifact, source-map, schema, zero-quarantine, and score-identity readiness checks. Validation key `47fb467601a4d5bb`; pointer/manifest SHA-256 `1e4646570b268a5af5faccdecdd0c4254582406c91756675201048cd0895c3f2`.
- The validation’s auxiliary-field audit covers every row: `inchikey14` is valid-format for 2,539,608 / 2,539,608 rows, matches 2,468,267 and mismatches 71,341 (97.1909% agreement). It does not redefine the documented score identity. This establishes a material, unresolved compatibility risk because no executable official scorer was included in the verified release listing.

## Split and exclusion validation update (2026-09-16T17:35:45Z)

- Split `split-20260916T173420Z-ad38cbd0` created immutable key `e790f2b004793e78` only after the downstream audit-validation gate re-hashed all five required audit assets. The split manifest SHA-256 is `a0e37eb10d34489286837474b3b68ff6a2eb4f22ea7dcdacf74f2dae99dbbea8`.
- Frozen identity counts are 256 development, 512 confirmation, 125 bridge-development, 125 bridge-confirmation, and 64 smoke identities. Smoke is a subset of development; broad and bridge cohorts are identity-disjoint.
- An independent readback assertion passed: all 1,018 selected identities occur exactly once in the assignment and exactly once in the R2 identity exclusion set; all 8,422 selected query-spectrum `(identity, source, content)` tuples occur in the R1 exact-content exclusion asset.
- Development has 181 and confirmation 356 retained multiview pseudo-groups, exceeding the configured 100-group target in both. These are source-by-identity pseudo-groups, not observed acquisitions.
- The split Parquet artifacts (about 0.5 MiB total) are private Weka outputs under `data/processed/split-9423f90ec08b941a-e790f2b004793e78/`; no score has yet been interpreted.

## Smoke baseline update (2026-09-16T17:49:14Z)

- Smoke run `baseline-20260916T173856Z-b28b8db8` evaluated all 64 frozen smoke identities under R1 and R2, with B0/B1/B2 at candidate cap 200. It completed in 539.15 s with 8.87 GiB parent peak RSS and no GPU; the reuse-ready sparse index contains all 2,539,608 audited spectra and is pinned to audit key `e3ea00987d0c19b9`.
- Measured P0 answer membership is 16 / 64 (25.0%) before filtering, after mass eligibility, and after the 200-candidate shortlist in both regimes. P1/COCONUT was not run because no pinned eligible asset is present; therefore this is P0-only coverage evidence, not a conclusion about broader chemical coverage.
- Documented-rule local MRR@25: R1 B0 0.0938, B1 0.1731, B2 fallback 0.1105; R2 B0 0.0938, B1 0.0000 by construction, B2 fallback 0.0336. The R1 B1−B0 paired delta is +0.0793 (95% bootstrap interval +0.0028 to +0.1592; 64 identities); smoke intervals are screening-only.
- Independent output checks passed for all six baseline rows and 128 per-query failure records: MRR equals shortlist coverage times conditional MRR, unreachable ranks are absent, all 64 R2 B1 rows are explicitly zero-by-construction, and index training/audit provenance matches the immutable audit.
- No research decision is made from this 64-identity smoke profile. B2 is a named nearest-neighbor fingerprint-propagation fallback, not a reproduction of the public analogue ranker; all figures remain subject to the unresolved 2.8091% auxiliary identity mismatch.

## Post-handoff P1 acquisition and parity extension (2026-09-17)

- Completed: downloaded the September 2026 COCONUT Lite raw snapshot (raw CSV SHA-256 `6cfaa868…`), an inspectable public RDKit-2026.03.3 COCONUT scorer-key table (Parquet SHA-256 `0f5cecc…`), and the public analogue notebook plus its declared candidate/fingerprint/ranker assets. All are under the dedicated private Weka project directory; no Kaggle submission and no new model training occurred.
- Measured exploratory development P1 result: P0 full membership was 116/256 (45.3%; bootstrap 95% 39.1–51.2); COCONUT-only 141/256 (55.1%; 48.4–60.9); P0+COCONUT 173/256 (67.6%; 61.7–73.0). The paired P1−P0 full-membership gain was 57/256 = 22.3 percentage points (95% bootstrap 17.2–27.7). For the 234/256 mass-supported queries, nearest-200 survival was 108/234 (46.2%) P0 versus 151/234 (64.5%) P1, paired gain 18.4 points (13.2–23.5), with 2 losses caused by extra near-mass distractors changing a fixed 200 cap.
- Interpretation: this establishes a local candidate-coverage gain for this pinned external catalogue, not hidden-leaderboard performance and not ranking quality. It is exploratory because the original confirmation cohort was already opened before delayed P1 acquisition.
- Scorer status: the official current Kaggle file listing remains only train/test/sample submission; no official executable scorer was found. The public scorer-key table is author-derived, with included derivation code and locally matching 738,827 raw/key-table row counts; it is not executable-official-scorer parity.
- Public analogue baseline status: source and declared assets are pinned. Its fingerprint checkpoint and ranker feature data are present but were not loaded/trained: the isolated environment lacks `torch`, `scikit-learn`, and `numba`, and this extension does not start a reranker-training run. Generator repositories were pinned but no compatible non-oracle formula path or GPU allocation exists; no generator inference occurred.
- Next bounded experiment: implement/reproduce the public analogue ranker under strict disjoint training identities and evaluate P0 versus P1 on a newly reserved cohort, reporting common-answer ranking separately. Do not submit until that trained reranker path is complete and audited.

## Ranker reproduction authorization (2026-09-17)

- User clarified that the published normalization/MRR formula is the official score definition and authorized isolated dependency installation plus Slurm GPU work. The previous phrase “no official scorer” now means “no downloadable reference executable,” not absence of an official metric.
- Environment: project-local `.uv-analogue` uses Python 3.12.3, Torch 2.11.0+cu128, RDKit 2026.03.3, scikit-learn 1.9.1, NumPy 2.5.3, SciPy 1.18.1, PyArrow 25.0.1, and Numba 0.67.0. Its freeze is `manifests/analogue_environment_freeze.txt`; it is ignored by Git.
- Next command: `sbatch scripts/slurm_analogue_gpu_smoke.sh` requests one H100, 8 CPUs, 32 GiB RAM and 30 minutes on `research`. It only verifies CUDA and checkpoint compatibility; it does not train, predict, or submit.
- Planned after smoke: implement a scriptable strict-split analogue/fingerprint ranker adapter, train only on disjoint identities, and evaluate P0 versus P1 on a newly reserved cohort. Kaggle submission remains deferred until that trained path is audited.

## Kaggle notebook authorization boundary (2026-09-17)

- The prepared Code Competition notebook push reached Kaggle but the notebook-create/commit endpoint (`SaveKernel`) returned HTTP 403. No notebook, execution, submission, or leaderboard score was created.
- The same locally configured account can read the competition, data metadata, leaderboard, submission limits, and reports 30.00 GPU-hours remaining. This isolates the blocker to notebook-write authorization, not compute quota, data availability, or the submission CSV.
- Kaggle CLI exposes `kaggle auth login [--force]` for browser-mediated authorization. Per Kaggle API documentation, a personal/API token must include the `kernels.editor` scope to create or edit notebooks. Do not disclose a token in chat or logs. After refreshing local Kaggle authentication with notebook-write authority, retry exactly: `.venv/bin/kaggle kernels push -p kaggle_submission --accelerator GPU -t 32400`.

## Interactive OAuth recovery (2026-09-17)

- A forced Kaggle CLI OAuth attempt explicitly requested `resources.admin:*`, then required a browser-provided one-time verification code on standard input. The noninteractive execution context supplied EOF, so the authorization did not complete and no fresh credential was installed.
- Recovery requires the user to run the following in an actual interactive shell on this same machine, open the generated browser link, and paste the one-time verification code back into that same terminal: `.venv/bin/kaggle auth login --force`. The code is a temporary credential and must not be sent through chat.
- After successful interactive authentication, the prepared notebook push command remains `.venv/bin/kaggle kernels push -p kaggle_submission --accelerator GPU -t 32400`. If that still returns 403, the remaining account-side prerequisite to check in the Kaggle web UI is joining this competition and accepting its rules; no local code or submission-file change is indicated.

## Kaggle submission compatibility repair (2026-09-17)

- Notebook creation was repaired by removing inherited `id_no: 134523031`, which belonged to the public template author. The corrected account-owned notebook `menoobedrosian/exp001-public-analogue-reproduction` was accepted by Kaggle as version 1.
- Version 1 executed 0.10 GPU-hours and then failed before writing `submission.csv`: Kaggle mounted a current live `rank_train.npz` with 31 columns while the pinned public notebook’s `rank_features` implementation returns 25. No score or competition submission was created.
- Local inspection confirmed the pinned public ranker asset is 25-column (`142,762 x 25`, SHA-256 `f90adc996857698b54219fba0979ac6a32b63b63926bbbd64088efe37f57f04d`) and matches the notebook code. A private, project-owned Kaggle dataset snapshot `menoobedrosian/casmi-exp001-ranker-features-v1` version 1 was created from that exact 8.16 MiB file; the notebook now attaches it instead of the mutable incompatible author dataset.
- This is a source-asset compatibility repair, not a ranker change, feature padding, training run, or accuracy claim. The next notebook run remains the same raw public analogue reproduction and will be labeled author-derived if it scores.

## Submission correction (2026-09-17)

- Notebook version 2 completed and wrote a valid 400-row submission.csv after 3,328 seconds, but Kaggle competition submissions remains empty. A completed notebook is not an automatic leaderboard submission.

## First actual leaderboard baseline (2026-09-17)

- Submission 56300153 completed with public MRR@25 0.296. It is an author-derived public analogue baseline reproduction, not a new model or an ablation; it validates the executable notebook/submission path but cannot attribute the score to catalog coverage, ranking, fingerprint prediction, or multiview use.

## Final Kaggle ablation results and handoff (2026-09-17)

- Measured public MRR@25: v2 full P0+COCONUT+analogue 0.296; v4 P0-only 0.153; v5 full catalog without analogue evidence 0.280. Handoff, operational workflow, failures, provenance, and next actions are in `docs/EXP001_HANDOFF_20260917.md`.

## Evidence review resumed from dfda278 (2026-09-17)

- Current stage: completed review of existing public/local experiments; no new scored runs. Current interpretation and proposed fresh comparison are in `docs/EXP001_EVIDENCE_REVIEW_20260917.md`; both reports now lead with the current evidence and mark older conclusions historical.
- Execution/source commit: `dfda278e9d1c8f8d1000b00cd30dadb4d445a678`; the subsequent analysis commit contains this entry. Full v2 source remains `ec84871`; v4/v5 and their file hashes are pinned in `manifests/exp001_evidence_review_20260917.json`. Notebook/config/training code unchanged.
- Jobs started by this review: none remaining. New training/inference GPU use: 0 hours; downloads: 0 bytes; submissions: 0. Historical aggregate Kaggle allocation time is not fully reconciled, so remaining total GPU budget is unknown; CSV times must not be substituted for allocation accounting.
- Validation: `.venv/bin/python -m pytest -q tests` passed 88 tests and 10 subtests. Bare `.venv/bin/python -m pytest -q` failed collecting optional FRIGID tests because torch is absent from `.venv`; project tests passed independently.
- Next-stage dependencies: pin a real P2 external source, audit model/ranker exposure, reserve a fresh split excluding previously opened/fitted identities, and implement the controlled scorer adapter. Existing `p1` is development membership-only; existing `analogue` is P0 bridge-only. Neither runs the proposed comparison. No executable fresh-comparison command exists yet.
- Exact next handoff command: `cat docs/EXP001_EVIDENCE_REVIEW_20260917.md` from the experiment root, then implement and preregister that local comparison before scoring. Existing test command: `env OMP_NUM_THREADS=8 OPENBLAS_NUM_THREADS=8 MKL_NUM_THREADS=8 .venv/bin/python -m pytest -q tests`.
- Local Git only: no remote configured, no remote backup verified, no push performed.

## Stage-2 plan prepared (2026-09-17)

- Current stage: planning complete; recommended protocol is `docs/EXP001_STAGE2_PLAN.md`. Source/evidence commit: 7b1894c; this entry is included in the subsequent planning commit.
- Scope: ChEBI as a concrete proposed P2 source; fresh cohorts; auditable 25-feature ranker with uniform/hard-negative controls; one locked confirmation comparison. P2 release/hash and executable config are not yet pinned.
- Running jobs from this turn: none. New experiment GPU-hours: 0; dataset downloads: 0; predictions/fits/submissions: 0. Public documentation was read for source selection. Proposed stage cap: 4 GPU-hours, 16 elapsed job-hours, 10 GiB artifacts, all bounded by remaining original budgets. Historical remaining GPU allocation budget still requires reconciliation.
- Validation: documentation-only change; checked diff whitespace, source links, planned comparison/gate consistency, and unchanged notebook/config/code. No new accuracy claims or code tests were needed.
- Exact next handoff command: `cat docs/EXP001_STAGE2_PLAN.md`. Then implement catalog pinning, fresh splits, and the local adapter before any new outcome inspection. A stage-2 executable command does not exist yet.
- No remote backup configured; local commit only.

## Experiment 002 handoff prepared (2026-09-17)

- The current next experiment is `EXPERIMENT_002.md`, superseding the earlier ChEBI/P2 stage-2 plan as an immediate prerequisite. The user authorized the executor to train/infer on GPUs, manage environments/downloads and submit directly under the protocol gate.
- Start with `cat docs/EXP002_EXECUTION_HANDOFF.md`. Exact config is `configs/exp002.yaml`; verified/pinned inputs are in `manifests/exp002/input_snapshot.json`; ongoing execution status belongs in `docs/EXP002_STATUS.md`.
- Source revision at preparation: 81e7654; this entry is contained in the subsequent handoff commit. No EXP002 runner/model exists yet. No compute jobs, downloads of data/models, new predictions or submissions were started; EXP001 remains unchanged.
- Executor owns the implementation and first real pilot fit. No need to seek repeated authorization for the explicitly granted actions. Local Git only; no remote backup configured.

## EXP004 design prepared (2026-09-24)

- Current stage: design/documentation complete; EXP003 remains complete and
  unchanged. Read `docs/EXP004_STATUS.md` for the new planning status.
- Source revision: `e4ba5fa3a58397b3e1205df8b4fb554616c2c55a`; this entry is in
  the subsequent local planning commit on `exp/004-design-20260924`.
- New reusable record: `docs/COMMUNITY_INSIGHTS.md` (including deferred leads).
- Planned experiment: failure taxonomy, view-count sensitivity, and a four-arm
  factorial reranker comparison. `configs/exp004.yaml` is design-only; no runner.
- Jobs, fits, predictions and submissions started here: none. Proposed unused
  local ceilings: 8 H100 GPU-hours, 32 summed job-wall-hours, 25 GiB disk, 2 GiB
  downloads. Historical resource budgets are not reinterpreted.
- Preconditions for execution: official scorer version/parity, complete exposure
  union, metadata-only cohort/draw freeze, scoped implementation and its tests.
  No fresh target-domain NP cohort is established; exposed NP diagnostics do not
  become confirmation by re-splitting.
- Exact next command: `cat docs/EXP004_PROTOCOL.md`. Implement S0 next; do not
  invoke an invented EXP004 command or pass its config to the EXP003 runner.
- Validation: planning YAML, links, protocol/config consistency, and whitespace.
  No executable code changed. Unrelated Slurm logs preserved; no Git remote or
  remote backup configured.

## EXP004 execution handoff and directory organization (2026-09-24)

- Current stage: handoff ready, execution not started. Canonical entry point:
  `experiments/exp004/START_AGENT.md`; current state is in that directory's
  `STATUS.md`. Plan/config moved there; the old Markdown paths are pointers.
- User authorized the executor to implement, run, monitor and submit gated
  A/challenger comparisons autonomously, with only major chat updates.
- Shared source/evidence unchanged; design commit `c677734`. The subsequent
  organization/handoff commit records this update. No EXP004 jobs or submissions
  were launched and no experimental outcomes examined during handoff preparation.
- Limits and future exact resume/status commands are recorded in the contained
  config/handoff. Community memory remains `docs/COMMUNITY_INSIGHTS.md`.
- Exact next command: `cat experiments/exp004/START_AGENT.md`.
  Future routine updates go to the experiment status/ledger rather than here.
- Validation: YAML/links/paths/scientific-config invariance/ignore rules/whitespace.
  Local Git only; no remote backup configured; unrelated files preserved.

## EXP004 local selection closed (2026-09-24)

- EXP004 S0--S4 completed in `experiments/exp004/`. The predeclared local
  development gate selected no challenger: three-view R2 MRR@25 was A 0.29021,
  B00 0.31445, B10 0.31266, B01 0.31400, B11 0.31208, H2 0.32233 (n=256).
  Each selectable arm missed the required +0.005 gain over B00.
- Confirmation remains sealed; no deployment notebook, Kaggle run, or public
  submission was started. Full receipts and the report are under
  `experiments/exp004/`. The local resource ledger records 2:10:56 allocated
  job-wall time including a cancelled resumable parent and failed repairs.

## EXP004 diagnostic closure handoff (2026-09-24)

- Current entry point: `experiments/exp004/START_WRAPUP.md`. The model-selection
  result is closed; remaining work corrects failure attribution/NP eligibility
  and completes saved-result analysis and reporting. Fresh confirmation stays
  sealed; no refit or submission. See the contained status/handoff for limits.
- Handoff prepared from `0c83798` without launching jobs or changing scientific
  inputs/outcomes. Runtime resource totals will be reconciled by the executor.
- Exact next command: `cat experiments/exp004/START_WRAPUP.md`.
