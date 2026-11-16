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
