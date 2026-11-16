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
