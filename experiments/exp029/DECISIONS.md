# EXP029 decisions

Every rule of `PLAN.md` applied here, in order, before the score it concerns.

## 2026-11-12 — Part A: survey and source selection (no EXP029 score exists)

1. **Survey at start (`scripts/survey_frontier.py --tag start`, `manifests/frontier_survey.json`, leaderboard CSV of 2026-11-12 18:13 UTC, zip sha256 eacbef91...).**

   | Position | Public |
   |---|---:|
   | Rank 1 (Shehab Alshehabi, 248 submissions) | .541 |
   | Rank 2 / 3 | .539 / .534 |
   | Rank 5 | .510 |
   | Rank 10 | .503 |
   | Rank 20 | .497 |
   | Rank 50 | .490 |
   | Ranks 100, 200, 500 | .487 |
   | Rank 1,000 | .481 |
   | **Ours (MIRROR-W2 .478)** | **rank 1,400 of 5,190** |

   Counts: 14 teams >= .500, 57 >= .490, **709 >= .487**, 1,421 above .477 (1,596 at or above). The PLAN's numbers moved by under a day's drift (675 -> 709 at .487).
   Notebooks: 588 listed (score, vote and run-date orders). **The API exposes no notebook score, and the notebook pages render only through JavaScript**: a web fetch returns the page title only and the browser extension is not reachable, so every score below is a notebook's own statement (title or text), not a reading.
   Stated scores: alexchilton .487 (222 votes, last run 2026-11-10 10:01 UTC, text: submission 58185447 = .487); heliosli `casmi26-0-488` (52 votes, title only); lucifer19 IONWRAITH (53 votes; text: alexchilton's notebook run verbatim scored .487 on two submissions); prvsiyan analog-propagation (199 votes; version of 2026-11-10 = alexchilton's code, cites 58185447); avazaku evidence lab (13 votes; text .487).
   Eight notebooks title-claim >= .500, none with >= 20 votes (ozertuu x3, liuzewen123, ndaedzomukhuba x2, wenbodai, guoz112). **The two PLAN names state .500 as a target, not as a score:** `ozertuu/0-500-casmi26-dual-neural-physical-isomer` ("Continuous Optimization Cycle #1 · 2026-11-12 17:58 UTC; Target: 0.500+ MRR@25 Frontier | Verified Baseline: 0.487") and `wenbodai/casmi26-apex-0500-probe` (same text lineage, adds the LOTUS dataset); neither text gives a submission number for a .500 score (the ids they cite are the lineage's 57713785-57722897, all <= .480).
   **Rule applied for Part D (fixed now, before any score):** the survey cannot read the pages from which the PLAN took the two names and shows no better-documented .500 claim, so the PLAN's two names stand as the Part D claims; Rule D1 compares with .500, the title's claim; the copy is whatever version is latest when Part D starts. If the end survey reads a better-documented claim (a .500+ submission number in a notebook's text), it replaces them.

2. **Source selection (`manifests/source_selection.json`; static audit `manifests/source_audit.json`; inventory `manifests/asset_inventory.json`). Selected: `alexchilton/casmi26-lb-0-487-peaks-to-structures-scorer` (notebook sha256 380e2c82...).**
   (1) Leak: PASS. 0 visible molecule / spectrum ids, 0 InChIKey literals, 0 SMILES-like literals, no big literal collections in its code, markdown or outputs. Its embedded frozen pipeline is A0's audited `d1e757c2...` byte for byte, and its 8 pinned helper modules equal A0's. The v8 cell's embedded sources carry no ids, and its zlib blob is a LightGBM text model (lambdarank, 102 features) that is dormant at `V8 = 'MASS'`. The only id use is the md5 run-size switch, as in A0.
   (2) Assets: 10 datasets + the `popwenman/casmi26-scorer-train-v80` kernel output.
   - The six datasets A0 snapshotted are unchanged on Kaggle (same names and sizes; newest file 2026-10-28), so F0 reuses A0's snapshots by reference.
   - `catalogue-experiment-saner` and `metric/rdkit-2026-3-3-wheel` stay unattached as in A0 (no code path reads the first; the v4g bundle carries the wheels).
   - New: `takumuhata/casmi26-extlib` (CC0-1.0 claimed, empty description) and `samartalwar/...massbankharmonized` (CC-BY-NC-SA-4.0).
   - The v80 kernel last ran 2026-11-05 16:19 UTC, before the source's run, so its latest output is the one the source read.

   (2b) NIST audit: Part B (Rule B1 excludes rows; it cannot reject the source).
   (3) The scored version is the pulled one. The text states .487 for submission 58185447 of 2026-11-10, the last run is 2026-11-10, and the code is byte-identical to guhongbin's v589 (`be04661f...`) and to lucifer19's copy, which states .487 twice.
   (4) Fit: A0's packaging applies to the frozen pipeline unchanged. The new layers run in the notebook process.

   Rejected or not separate sources:
   - heliosli `casmi26-0-488`: six blank-named private datasets, criterion 2 fails (as PLAN 1.2 expected).
   - avazaku: one blank-named private dataset.
   - guhongbin v589: same code, lower stated score.
   - lucifer19 and prvsiyan: copies of the selected code.

   **The source's text also says the same code scores about .002 apart from run to run (time guards skip optional stages on slower machines).** This is recorded as a known source of variance for Rule F, not as a reason to retry.
