# EXP030 decisions

Every rule of `PLAN.md` applied here, in order, before the score or reading it concerns.

## 2026-11-16 — Part A: survey, sources, host statements (no EXP030 score exists)

1. **Survey at start (`scripts/survey_frontier.py --tag start`, 07:23 UTC; `manifests/frontier_survey.json` "start"; leaderboard CSV zip sha256 45b5f7aa...).**

   | Position | Nov 15 (plan) | Nov 16 07:23 UTC |
   |---|---:|---:|
   | Rank 1 / 2 / 3 | .549 / – / – | .549 / .540 / .536 |
   | Rank 5 | .518 | .521 |
   | Rank 10 | .507 | .509 |
   | Rank 20 | .503 | .503 |
   | Rank 50 | .494 | .495 |
   | Rank 100 / 200 | .492 / – | .492 / .492 |
   | Rank 500 / 1,000 | .488 / – | .488 / .487 |
   | Teams ≥ .500 / ≥ .490 / ≥ .487 | 26 / 158 / 992 | **27 / 356 / 1,051** |
   | Ours (F0 .487, 88 submissions) | rank 892 of 5,331 | **rank 957 of 5,376** |

   Teams at ≥ .490 more than doubled in 16 hours (158 → 356): the `LAM` .35 copy is being submitted widely. Notebooks: 580 listed. Title claims ≥ .487 with ≥ 20 votes:
   heliosli `casmi26-0-494` (95 votes), mathleteutd `casmi26-0-492-test-set-network-rerank` (59), alexchilton `.488` network (261). Six title claims of .500, none with ≥ 20 votes
   (ozertuu ×3, liuzewen123, wenbodai, ndaedzomukhuba; the same lineage EXP029 measured at .465 / .487). The API exposes no notebook score; every score here is a page's own statement.

2. **Sources, host statements, Rules A1 and A2 (`manifests/source_selection.json`, `source_diff.json`, `pulled_sources.json`, `source_audit.json`; re-pull in `CASMI_Experiment_030/sources/_pull_20261116/`, the pinned copies untouched).**
   - **alexchilton .488** re-pulled: code byte-identical to the pinned copy; N-1c (sha256 b6c76c01...) is its only cell not in F0's source.
   - **mathleteutd**: the pinned ref now returns 404; the page moved to `mathleteutd/casmi26-0-492-test-set-network-rerank` (run 2026-11-16 04:32 UTC). Its code is the pinned copy
     **without the learned-reranker cell**, with the picture cell redrawn and display strings re-encoded; its N-1c is the same one-line edit (`LAM` .25 → .35, "public 0.492").
     No submission id on the page. **Applied (PLAN 2.1, Rule V):** V1 is built verbatim from the pinned copy (sha256 a6f28f9a...), which still holds the published reranker.
   - **New candidates (≥ .492, ≥ 20 votes, submission id on the page):** none qualifies. heliosli `casmi26-0-494` is the pinned `casmi26-0-489` renamed (code byte-identical); its text
     states .477 (submission 57722897) and no submission for .494 (58984375 occurs inside an embedded data table). mathleteutd states .492 without an id.
   - **Recorded, not built (Rule A2):** zz3t3rn41 `casmi26-peaks-to-structures-v2` (127 votes, run 06:59 UTC; header "0.504+ Apex Architecture", no submission id): the chain at `LAM` .35
     plus three "v23" evidence cells and another overlay. Its text says it **removed the published logistic reranker because its outsider bonus +2.80 "displaced true candidates"**, the
     same failure §0.3 measured. Goes to CI-047.
   - **Static leak audit** (`experiments/exp024/scripts/audit_sources.py`, visible test as reference): 0 visible molecule ids, 0 spectrum ids, 0 InChIKey literals in code, markdown and
     outputs of the four re-pulled notebooks and the pinned V1 source; SMILES-like literals 0 (heliosli 1, not adopted); no big literal collections.
   - **Host statements** (forum read through the API, read-only, `CASMI_Experiment_030/survey/forum_start.json`, 160 topics listed, 50 kept; the API does not expose authors, so
     identification is by content, as in EXP029):
     - (a) joint use of test spectra, topic 752297 "Rules question: automated processing across test spectra at inference" (asked 10-24 of "David": "clustering test spectra by
       similarity, or using a confidently identified test molecule to help rank candidates for similar test molecules"). Answer 2026-10-26 15:23 UTC: **"Yes, automated, unsupervised
       processing across test spectra at inference time is allowed."**
     - (b) Enveda-180, topic 745148, 2026-10-05: "Data in the Zenodo release of Enveda-180 are fine to use."
     - (c) reproducibility of intermediates, topic 756893: 2026-11-11 "Solutions that load intermediate data artifacts without being able to reproduce those artifacts are not
       reproducible."; **2026-11-16 00:52 UTC (new since EXP029): "public weights are fine to load only if the code and permitted data that produced them are available, so the weights
       can be regenerated. A statement that they were trained on train.parquet isn't enough without the training code available."** This reads on the chain's third-party weights
       without training code (A0's and F0's known prize-review risk, `docs/FINAL_CANDIDATES.md`); it changes no EXP030 rule and goes to `STATUS.md` for the user. R1's model is
       rebuilt from committed code and allowed data (PLAN 3.2), so it adds no such asset.
     - Also new: topic 757307, 2026-11-16 00:53 UTC: "GNPS-NIST14-MATCHES in GNPS is fine to use as" (text ends there), on the rows EXP029 Rule B1 kept.
   - **Rule A1 applied:** no statement forbids joint use of test spectra, and (a) allows it → N1 / N1b are built and may be submitted; the N-1c neighbour score is an allowed Part C
     feature if Rule N adopts the stage. **Rule A2 applied:** no public stage other than N-1c is adopted.

## 2026-11-16 — Part B: N1 / N1b / V1 built, CPU preflights, the twin-free network reading (no EXP030 score exists)

3. **Builds and preflights (`scripts/build_n1.py`, `n1c_audited.py`, `make_verbatim.py`, `presubmit_n1.py`; package records `CASMI_Experiment_030/package/{n1,n1b}/package_record.json`).**
   - **Template check:** EXP029's `build_f0.py`, run unchanged today, reproduces F0's packaged notebook byte for byte (sha256 24998e46...).
   - **N1** = that build + the pinned N-1c cell (sha256 b6c76c01..., text verified against the pinned notebook 9bc6431e...) inserted, under the fast-path switch, right after the
     v8 rank-1 rule and right before the extlib overlay (the source's position) + **D10** (three anchored receipt lines inside the cell and one receipt cell after it;
     `exp030_n1c_receipt.json`; the final receipt carries a `network` field and reads "degraded" if the stage did not run; the cell's own rule stands: on an exception the list is
     left as it was). Every other cell equals F0's packaged notebook except the header, the guard's arm / fixture names and the receipt's network field (cells 0, 17, 36; checked by
     the push gate). Same 633 pinned assets, same ten mounts, same docker image. **N1b** = N1 with `LAM=0.35` on the `def` line and nothing else (the '.492' page's edit).
   - **The audited copy** (`n1c_audited.py`): the cell's function verbatim (rebuilt cell hashes to b6c76c01...) plus a refactor (spectra / edges / rerank) that builds the network once.
   - **Preflight (b), N-1c on F0's real 400-molecule T4 outputs** (job 388915, `manifests/preflight_n1c_t4.json`; input `submission_pre_apex_extlib.csv` = the T4 `submission.csv`,
     0 overlay promotions; visible spectra only, no label): 400 molecules, 391 with a core-adduct spectrum, 114 with a neighbour, 109 edges. `LAM` .25: 114 lists changed,
     **0 rank-1 changes, 51.2 s**; `LAM` .35: 114 changed, **3 rank-1 changes**, 34.9 s (bar 600 s). The refactor's lists equal the verbatim cell's at both weights.
   - **Preflight (a), 48-molecule CPU replay of each notebook** (388926 / 388928; `runs/replay48_{n1,n1b}`): rc 0, receipt **ok**; network stage **ran** at the arm's `LAM`
     (48 molecules, 32 with spectra, 0 neighbours, so no list changed on this slice); overlay 324,884 references, 10 hits, 10 promotions; v8 mass prior on.
   - **Preflight (c), fast-path proof**: N1 4 / 4 (388927), N1b 4 / 4 (388929); `manifests/fastpath_proof_{n1,n1b}.json` (fixture and re-encoded input take the fast path and return the fixture; altered input and the rerun variable take the full path).
   - **V1** = `mathleteutd/casmi26-0-492-network-rerank-learned-reranker` verbatim from the pinned copy (sha256 a6f28f9a..., `make_verbatim.py --from-pinned`): private, internet off,
     T4, the author's ten datasets and the v80 kernel output as attached, the author's docker image and commit mode. A measurement, never a candidate or a pick.
   - Private fixture datasets `exp030-fixture-n1`, `exp030-fixture-n1b` created (the host's visible `sample_submission.csv`, sha 34c45718..., as for F0).
   - **Gate for N arms (fixed now):** `presubmit_n1.py` keeps every F0 push / submit check and replaces F0's full-path rehearsal check (PLAN 2.1: no GPU rehearsal for a CPU
     post-processing cell) by: F0's T4 rehearsal receipt ok (covers every cell but the two new ones), preflight (b) ok at the arm's `LAM`, the 48-molecule replay of THIS notebook
     ok with the network stage run, the structural diff against F0, and projected hidden runtime F0 5.10 h + cell seconds < 8 h.

4. **The twin-free network reading (`scripts/measure_network.py`, job 388932, `manifests/network_reading.json`; A0's EXP027 proxy lists; written before any Part B score).**
   The control run on the full CAT2 + ABS set (twins linked) reproduces the planning reading exactly at all four weights (e.g. CAT2 +.0102 at .25, +.0151 at .35), and NPX equals
   the planning NPX reading, so the refactor and the inputs are the planning run's.

   | `LAM` | Δ NPX (250) | Δ CAT2 pooled (112 identities; BENCH and SHADOW halves averaged) | `C_net` = .16 Δ_NPX + .31 Δ_CAT2 | Eligible (Rule N) |
   |---|---:|---:|---:|---|
   | .15 | −.0001 [−.0004, +.0001] | +.0025 [+.0006, +.0050] | +.0007 | yes |
   | **.25** | **+.0003 [−.0003, +.0012]** | **+.0094 [+.0010, +.0183]** | **+.0030** | **yes** |
   | **.35** | **−.0038 [−.0100, +.0007]** | **+.0096 [−.0043, +.0206]** | **+.0024** | **yes** |
   | .50 | −.0095 [−.0201, +.0004] | +.0124 [−.0009, +.0255] | +.0023 | no (Δ_NPX < −.005) |

   Per half (CAT2 Δ at .25 / .35): BENCH +.0150 / +.0184, SHADOW +.0039 / +.0007. Networks: NPX 234 with spectra, 128 with a neighbour, 216 edges, 21 % of edges join truths with
   Tanimoto ≥ .5; CAT2-BENCH 126 / 68 / 76 edges, 95 %; CAT2-SHADOW 120 / 68 / 85, 74 %. Rank-1 changes: NPX 0 at .25 (2 lost at .35, 5 at .50); CAT2-BENCH 3 at .25 (2 gained,
   1 lost), CAT2-SHADOW 0 at .25 and 1 lost at .35. ABS: no credit possible, 0 change in MRR.
   **Reading.** Twin-free, the CAT2 gain at .25 is nearly what the twin-inflated planning number said (+.0094 vs +.0102); at .35 the inflation was larger (+.0096 vs +.0151), and
   .35 costs NPX (−.0038). **Both built weights are eligible; `C_net` ranks .25 above .35 (+.0030 vs +.0024)**, which breaks a public tie (< .004) in N1's favour under Rule N.
   Expected public readings stay as PLAN 2.4 derived them: N1 .488, N1b .492, V1 about .19. This is a reading for Rule N, not a tuning; no other `LAM` is built.

5. **2026-11-16 07:39–07:54 UTC: Part B pushes and submissions (no score read).**
   - N1 (`exp030-n1` v1) and N1b (`exp030-n1b` v1): push gates 24 / 24 each (`manifests/presubmit_push_{n1,n1b}.json`); fast commits COMPLETE in 274 s / 426 s; commit outputs
     (`kaggle_out/{n1,n1b}_commit_v1`): receipt fast path, status ok, forward smoke ok, 633 assets, `submission.csv` = the fixture. Submit gates all ok
     (`presubmit_submit_{n1,n1b}.json`). **Submitted: N1 ref 58422179 (07:53:07 UTC), N1b ref 58422208 (07:53:40 UTC), code e0bca9a.**
   - V1 (`exp030-v1` v1, verbatim): push gate 9 / 9; the author's commit COMPLETE (wall 731 s, queueing included). GPU quota after the three commits: 693 of 21,600 s.

## 2026-11-16 — Part C data: replay validity, NIT (no EXP030 score read)

6. **The post-pipeline replay is valid; NIT is built; the NIT run goes to a Kaggle T4 (fixed before any score).**
   - **Rate (PLAN 3.1):** the two neural passes on 12 NPX molecules on a CPU node: 2.8 s per molecule, projecting 0.3–0.5 h per set (bar 4 h) → the replays run on
     `research_cpu` (job 388951, `runs/rate_neural_npx12/rate.json`).
   - **Validity check** (`scripts/replay_base.py` + `check_replay_validity.py`, job 388960, `manifests/replay_validity.json`; no label): F0's packaged notebook started from F0's
     T4 rehearsal frozen files, with ONE line replaced (`PIPELINE_DONE = True`) and the scorer device set to CPU, everything else real, 369 s. **`neural_ours.parquet` max
     |Δ score| 2.4e-6 (bar 1e-4), 10,000 / 10,000 rows; `neural_public` 2.9e-6; outsiders 7,957 / 7,957; the V2 control, the pre-mass-rule list, the pre-overlay list and
     `submission.csv` byte-identical.** Passed at the first attempt (no repair). N-1c is not in F0: it is applied afterwards by the audited copy, inside each twin-free half
     for CAT2 + ABS (identical to what the N1 cell would do on the same list).
   - **NIT** (`scripts/build_nit.py`, job 388961; `manifests/nit_manifest.json` label-free; data `CASMI_Experiment_030/nit/v1`): source = the harness store's Enveda-180 Zenodo
     rows (14,341 spectra of 3,717 structures, all absent from train; the store holds only those). Exclusions: 59 proxy truths (NPX / CAT2 / ABS), 1,804 structures with no
     eligible spectrum (adduct type absent from the strata files, < 3 peaks, non-finite precursor, or a duplicate of a train spectrum: 189 spectra), 0 by mass range or empty
     pool window. Eligible 1,854 (core 416, water-loss only 1,105, other 333). **Selected 400 (seed 30) at the strata mix: core 306, water-loss only 79, other 15; 1,213
     spectra (mean 3.03, max 6), all timsTOF, 1,055 positive / 158 negative.** Leakage: 0 truths in train (official or shipped key), 0 in the proxies, 0 spectra equal to a
     train spectrum, 0 key re-computation mismatches. ≥ 150 → **NIT is in the gates.**
     **Caveat (recorded, no rule changes):** the release's not-in-train structures are a drug-like screening library (median mass 324, 1 % NP-like, 0 % in COCONUT, 97 %
     in PubChem); NIT therefore stands for a PubChem-only, non-natural-product answer class, as the plan defines it, and not for natural products absent from train.
   - **Where NIT runs:** 95 H100 jobs pending on `research` (a > 12 h wait) → a private Kaggle T4 kernel `exp030-nit` (never submitted): F0's packaged notebook + one first cell
     that builds a mirror input root whose competition folder holds the NIT spectra (sha-pinned) and sets the rerun variable and `EXP012_INPUT_ROOT` (D7 then rewrites the
     frozen pipeline's paths), `/kaggle/input` → mirror in F0's code cells, and a cleanup cell; nothing else (`scripts/build_nit_kernel.py`, gate `presubmit_nit.py`).
     Inputs dataset `exp030-nit-inputs` (private): spectra and anonymous ids only. **CPU preflight of this notebook** (job 388970, 56 s): mirror ready, full path, the frozen
     pipeline's canonical test = exactly the 400 NIT ids (0 visible ids), E004 runtime path = the mirror, engine 2 started. Push gate 8 / 8. Its frozen outputs feed the same
     CPU replay as the proxies; its own post-pipeline outputs are a cross-check.

## 2026-11-16 — Part C model: the feature list frozen, proofs, code tests (before any real fit; no gate read)

7. **Feature list frozen (`manifests/feature_list.json`, sha256 c6180527...; `scripts/r1_features.py` r1f-v1); stage and training code fixed.**
   - **46 features** from the plan's groups only: the evidence columns of the two feature files (neural score / cosine / fingerprint / spread / ok, ICEBERG, GLACIER,
     GLACIER proxy flag, log ranks of baseline / main / pre-fusion / engine 2 / PubChem / outsider source, outsider source one-hot, candidate count); the position handed to the
     stage (inside flag, log position, outsiders at 26); mass error against the chain's timsTOF centre (ppm, |ppm + 1.5|, the chain's penalty ramp); the chain's priors from
     `pool_popularity.csv` (popularity, spectral-library flag, natural-product flag); the fragment check's per-molecule margins (`spectral_parallax_audit.csv`); molecule
     level (library match and its < .7 / < .9 flags, precursor m/z, spectra count, adduct group); within-molecule z-scores and the neural rank. **Plus `nbr` and `z_nbr` (the
     N-1c neighbour score of every row) only if Rule N makes N1 or N1b the base.** Excluded: SMILES / tokens, fingerprints, any structure key as a feature (keys only join the
     chain's priors and de-duplicate), molecule ids, anything derived from a label. The chain has no separate train-structure flag at the stage's position; its
     train / library signal enters as `library_max`, the `lib_lt_*` flags and `spec_lib`.
   - **Computability proof** (`scripts/prove_features_t4.py`, job 388999, `manifests/feature_proof_t4.json`; no label): the table built from F0's real T4 rehearsal files
     (stage list = the pre-overlay list after N-1c at .25; visible spectra as the notebook reads them): 400 molecules, 17,957 rows (10,000 list + 7,957 outside),
     **0 missing columns, 0 all-NaN features**, 127 s. NaN by design: ICEBERG / GLACIER for outside candidates (51 %).
   - **Data path** (`assemble_strata.py`, `r1_network.py`): L0 = the replay's pre-overlay list; L1 = N-1c(L0) per twin-free half when Rule N adopts it; the overlay applied
     exactly from the replay's recorded matches (`replay_base.py --record-overlay`, one replay-only line; NPX outputs byte-identical with and without it, 86 / 86 hits
     recorded); `overlay(L0)` must equal the replay's `submission.csv` (fail closed).
   - **Stage** (`r1_stage.py`, `build_r1.py`): logistic scores or LightGBM trees evaluated in numpy (equal to LightGBM's own prediction: max |Δ| 0.0 on the smoke model);
     order = z(−log position) + α z(score) or the score alone, stable (ties keep the incoming order); fail closed.
   - **Code tests (no gate can be read from them):** a label-permuted run of `train_reranker.py --smoke-permute` on the NPX table (every molecule's target moved to a
     random candidate; 47 s, folds split 0 identities) and G5 (b) on its model (`check_g5.py`: the generated stage cell executed on NPX reproduces the training table,
     max |Δ| 0.0, and all 250 lists). Outputs under `CASMI_Experiment_030/smoke_train`, never read as a result.
   - **One plan wording made concrete:** D6 wraps every driver cell under the fast-path switch, so in a fast commit the R1 cell does not run at all (the fast-path proof
     expects the fixture and no R1 receipt); "skipped: no evidence files" is what the stage records in a full run without them.
   - Base replays measured on CPU: NPX 624 s; CAT2 + ABS slower (13 min per neural pass on BENCH's long Orbitrap spectra), so its recorded replay was resubmitted with
     16 CPUs and a 2.5 h limit (389019) next to the 1 h one (388980).

8. **2026-11-16 09:20 UTC: the overlay's library contains the CAT2 query spectra; held-out identities are removed from it for the evaluation (fixed before any R1 fit or
   reading; the plan did not foresee it).**
   - **Finding** (`replay_base.py --record-overlay`, `overlay_refs.py`; labels used for this description only): on the F0 replays the extlib overlay acts on **220 of 224
     CAT2 queries (110 BENCH + 110 SHADOW), all at cosine 1.0, the truth in 204**: the reference libraries (extlib / MassBank-harmonized) hold the CAT2 query spectra
     themselves. F0's CAT2 MRR is .939 / .947 (BENCH / SHADOW) after the overlay against .813 / .821 before it. NPX: 86 hits (80 the truth), cosine median .875, **none ≥ .99**:
     other-library spectra of training identities, which is NPX's definition (its Enveda spectra removed, other-library spectra kept). ABS: 0 hits. On the visible test the
     overlay acts on 0 of 400 molecules.
   - **Why it matters:** the overlay acts after R1, so a self-match fixes rank 1 whatever R1 does; CAT2 would then measure R1 on 20 of 224 queries, and the base's CAT2 level
     would describe the proxy's construction, not the hidden OTHER class (catalogue answers with weak or no library). The project's standing rule (AGENTS.md: held-out
     identities removed from every spectral library used in evaluation) and CAT2's own definition (EXP027: no library spectra of the truth) both require removing them.
   - **Rule applied (once, for every reading of Part C):** the overlay is emulated exactly from the full record of its qualifying references (every reference with ≥ 4
     matched peaks and cosine ≥ .80, in the cell's encounter order; the standalone run reproduces the replay's output byte for byte and its 86 / 220 matches), with
     **every reference whose structure is a truth identity of the same set removed** (CAT2 + ABS truths for the CAT2 + ABS set, NIT truths for NIT); it then promotes the
     first reference with the largest remaining cosine, as the cell does, or nothing. **NPX keeps all references.** Base and R1 lists are both scored after this overlay.
     The notebook itself is unchanged; this concerns only the labelled measurement. The report gives the CAT2 base level both ways.

9. **2026-11-16 11:30 UTC: the NIT kernel finished; its outputs exposed a replay mismatch; one implementation repair (on that receipt); the replays are redone (no gate read).**
   - **NIT kernel** (`exp030-nit` v1, never submitted): COMPLETE, wall 10,013 s; receipt **ok**, full path, 400 molecules, notebook elapsed 9,957 s on two T4; v80 z-average,
     outsiders ok, fragment check, mass prior, final layer applied; overlay 0 hits of 400 (Enveda-180 not-in-train spectra are not in its libraries). GPU quota 10,680 of 21,600 s.
   - **Mismatch.** The CPU replay from the kernel's frozen files reproduced its neural scores (max |Δ| 3.3e-6) and its V2 control byte for byte, but **18 of 400 pre-overlay
     lists differed**, all through the fragment check (kernel 19 rank-1 moves, replay 3). The same 18 differ when the replay is given the kernel's own neural files, so the
     cause is not the GPU / CPU neural noise. **Cause:** the fragment check's `finite()` calls `float()` on each spectrum's collision energy, a one-element array; Kaggle's
     NumPy converts it, NumPy 2.5.3 on our nodes raises `TypeError`, so locally every spectrum falls back to 30 eV and the per-energy spectrum selection keeps fewer spectra
     (252 of 400 NIT molecules). The visible test hid it: there the fragment check moves no rank 1, and the final layer re-sorts ranks 2–25.
   - **Repair (the one allowed for this failure mode, on the receipt of the kernel's outputs):** `replay_base.py` inserts, replay only, a shim that gives
     `parallax_physical.finite` Kaggle's behaviour for one-element arrays; nothing else changes. **With it the NIT replay reproduces the kernel byte for byte**, both with
     the kernel's neural files and with its own CPU neural passes (pre-overlay list and `submission.csv` identical, 400 / 400). The NPX and CAT2 + ABS replays and the T4
     validity replay are rerun with the shim (`runs/replay_base_s_*`, `replay_valid_t4_s`); every Part C reading uses these. The unshimmed runs are kept, unused.
   - The notebook is not affected: it runs in Kaggle's image.

## 2026-11-16 — Rule N applied (N1 and N1b scores read); Part C on the new base

10. **12:45 UTC: N1 = .488, N1b = .492. Rule N makes N1b the base; F0 (.487) is the fallback** (`scripts/decide.py`, committed before any score; `manifests/decision.json`,
    `score_{n1,n1b}.json`).
    - Status checks before reading: both submissions COMPLETE (N1 ref 58422179, submitted 07:53:05, first seen complete 12:29:17 → hidden run ≤ 4.60 h; N1b ref 58422208,
      07:53:39 → 12:44:18, ≤ 4.85 h; 5-minute polls), fast-commit receipts ok and outputs = the fixture (submit gates). Hidden reruns expose no file or receipt.
    - Readings against expectations (PLAN 2.4): N1 .488 (expected .488; "reproduced" at ≥ .485: yes), N1b .492 (expected .492). Both reproduce their pages exactly.
    - Rule N: both weights eligible (`C_net` +.0030 / +.0024, Δ_NPX +.0003 / −.0038 ≥ −.005), both ≥ .487. N1b is higher by **exactly .004**, which is not "less than .004
      apart", so it is not a tie: **the base is N1b**. F0 becomes the fallback, A0 the third.
    - Consequence for Part C (PLAN 3.1–3.2): the lists handed to R1 are N-1c at `LAM` .35 inside each twin-free half (`strata_lam0.35`), and the model's features are the 46
      frozen ones **plus `nbr` and `z_nbr`** (48). Rule V waits for V1's score; it decides only whether R1 may be pushed, so the fit and the gate reading go ahead now.

## 2026-11-16 — Part C gates read (once); Rule V applied

11. **13:00 UTC: the five gates, read once on the outer out-of-fold lists (`scripts/train_reranker.py`, job 389464, 193 s; `manifests/cv_report.json`, `gates.json`,
    `g5_parity.json`, `folds.parquet`). G3 fails on CAT2 → no R1. Nothing is refitted, reweighted or re-gated.**

    | Stratum | Molecules (identities) | Base MRR (N1b lists, overlay as DECISIONS 8) | R1 out-of-fold | Δ [95 %] | Gained / lost | Base rank-1 lost |
    |---|---:|---:|---:|---:|---:|---:|
    | NPX | 250 (250) | .9385 | .9554 | **+.0169** [+.0069, +.0283] | 13 / 3 | 0 of 225 (0 %) |
    | CAT2 | 224 (112) | .8065 | .8765 | **+.0700** [+.0353, +.1046] | 46 / 9 | **6 of 151 (4.0 %)** |
    | NIT | 400 (400) | .3933 | .5530 | **+.1597** [+.1335, +.1858] | 141 / 5 | 2 of 118 (1.7 %) |
    | ABS | 97 (59) | 0 | 0 | 0 | 0 / 0 | — |

    | Gate | Reading | Bar | Result |
    |---|---|---|---|
    | G1 | C = **+.0452** [+.0340, +.0569] (equal weights +.0822) | ≥ +.008, lower bound > 0 | pass |
    | G2 | NPX +.0169, CAT2 +.0700, NIT +.1597; lower bounds +.0069 / +.0353 / +.1335 | each ≥ −.005, lower ≥ −.020 | pass |
    | G3 | NPX 0 %, **CAT2 4.0 % (6 / 151)**, NIT 1.7 % (2 / 118) | each ≤ 2 % | **fail (CAT2)** |
    | G4 | 0 ties of 874 gated molecules; tie-split MRR = MRR | < 1 % | pass |
    | G5 | 0 identities split across folds; the generated notebook stage reproduces the training table (max \|Δ\| 0.0) and every list on NPX (250) and CAT2-BENCH (171), neighbour score included | as stated | pass |

    - Selection: every outer fold chose LightGBM LambdaRank (7 or 15 leaves), the score alone, everywhere, over the 25 + outside candidates (inner C .046–.050; 142–150
      of 150 configurations feasible). The full-data choice (what would have shipped) is logistic C = 1, same use.
    - **Applied (PLAN 3.3): any gate fails → no R1.** The report gives the table and the failing gate. No configuration is re-searched; no other gate bar is consulted.
    - NIT's level on the base (.393) is above the public rehearsal's .267 that fixed its weight; the weights are not re-estimated (PLAN 3.3).

12. **13:05 UTC: V1 = .099 (expected about .19). Rule V: ≤ .40, the instrument's direction holds** (`score_v1.json`, `decision.json`). V1 (ref 58422548) COMPLETE,
    submitted 08:03:41, first seen complete 12:49:18 (≤ 4.76 h). The published logistic reranker takes the .492 chain to .099 on the hidden public split (−.393); the strata
    weights predicted −.30. The hidden split punishes it more than the instrument said, in the instrument's direction. R1 may not be pushed anyway (G3).
