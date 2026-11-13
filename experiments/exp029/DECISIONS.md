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

## 2026-11-12 — Part B: library audit, Rules B1 and B2 (before F0 is built; no EXP029 score exists)

3. **Library audit read; Rule B1 applied: D8 excludes 0 rows. Rule B2 applied: three flags** (`reports/LIBRARY_AUDIT.md`, `manifests/library_audit.json`, `manifests/extlib_upstream.json`, `manifests/assets_manifest.json`).
   - **MassBank-harmonized (139,744 rows): 0 NIST rows.** The `source` column is "MassBank" for every row, from 60 institutions. A case-insensitive "nist" search over all 17 string columns finds only InChIKey letter strings (28 rows), genistein-family names (198) and one publication author "Nistor" (12). `is_casmi_subset` = 648, as expected.
     Licence flag: non-commercial. The dataset is CC-BY-NC-SA-4.0, and 41,188 records are CC BY-NC or BY-NC-SA. This is allowed under the host's statement on open non-commercial data and flagged like the v4g bundle.
   - **extlib (200,724 rows): 0 NIST rows by B1's wording.** It has no source, library, origin or licence column. "nist" appears only inside 7 InChIKey14 strings, and in the unread COCONUT table, in 13 keys and 47 compound names.
     Upstream cross-match (GNPS full export of 868,735 spectra in 75 libraries, MassBank, MoNA MSnLib; cosine ≥ .95, ± .02 Da): 3,278 rows trace to public libraries and **197,446 (98.4%) trace to none**. Of those, 195,351 are "LC-ESI-Orbitrap"; their median best cosine is .19.
     136 rows match GNPS-NIST14-MATCHES. That library holds GNPS contributions annotated by NIST matching, so the rows are kept, as Rule B1 says verbatim. The unattributed rows carry no value naming NIST, so B1 cannot exclude them.
     Licence flag: "CC0 claimed; upstream mixed; 98.4% unattributable". This is recorded for the eligibility review; it is not a reason to deviate from the source.
   - **v80 scorer:** trained on train.parquet only. Its recorded sha256 `9423f90e...` equals ours, `external_paths` is empty, and the log never mentions test.parquet. It stopped early at epoch 56 of 80 (best epoch 52), then refit on all data. The checkpoint is `c08d2101...`.
   - **Overlay reference rows (the source's own filters, re-implemented): 200,724 + 124,160 = 324,884** (the PLAN's "about 324,884"). D9 fails closed on any other count.
   - **Repair of the column scan (one per failure mode, before any reading was used).** The first run of `audit_libraries.py` skipped pandas-3 string columns (dtype `str`) in its "nist" scan and value counts, so it reported MassBank's scan as empty. I caught this because the provenance-column summary was empty. Fixed with `pd.api.types.is_string_dtype`; the job was re-run (384126) and the readings above are from the fixed run.

4. **Packaging readings for F0 (fixed before it is built).**
   - **Slice.** The rehearsal slice is A0's own `bench_mini` (48 BENCH v1 molecules, 138 spectra, 69 [M+H]+). 15 of its 48 truths (by InChIKey14, labels used for selection only) have spectra in extlib or MassBank, so the overlay can fire. GLACIER-scorable [M+H]+ spectra are present, and A0's 2,260 s on the same slice is the timing reference.
     BENCH v1 queries are themselves external library spectra (MassBank, GNPS, MoNA, enveda180), so the overlay's hit rate on BENCH says nothing about its value on the hidden set. The rehearsal checks mechanics only.
   - **v80 snapshot.** Kaggle dropped `kit_staged/__pycache__/*.pyc` (4 files) on the first upload (`exp029-scorer-v80` v1). Version 2 leaves them out and records that in `MANIFEST.json` (no code path reads compiled caches). `exp029-massbank` was versioned together with it because the manifest format changed. One repair, recorded.
   - **The `kit_staged/` copy is kept.** It makes the source's `find_bundle` see two identical public bundles, and the source then takes `_find_bundle_safe`'s fallback. F0 mounts the same tree and follows the same path.
   - **Docker image.** F0's kernel requests the source's image (`gcr.io/kaggle-private-byod/python@sha256:37c64f7d...`, pinning "original"). alexchilton lists it as one of the inputs of the .487 version. If Kaggle refuses the image, the repair is the default image A0 used (one repair, recorded).
   - **Placeholder `submission.csv` (the START_AGENT rule) does not apply to F0's first stage.** The source's first stage is the frozen pipeline run by `runner.py`, a hash-pinned module, and it asserts that no `submission.csv` exists ("Fresh pipeline directory required"). The source's `run_public_pipeline` asserts the same. A placeholder written before it would need two changes to the source's own guards.
     F0 adds no stage of its own; every stage is the source's. The rule's purpose (a failed stage must not be scored as some other system) is met by D4 / D9: every pipeline stage fails closed, and on a raised error Kaggle reports a failed submission, not a score. A0 ran the same way.
   - **What the PLAN calls "the entry point on a CPU node" has two parts here.** (a) The four-scenario fast-path proof. (b) A CPU replay of every driver cell around the frozen pipeline on A0's own 48-molecule outputs (`scripts/replay_f0_post.py`). The replay covers D1 over all nine mounts, D7, the bundle finder and `_swap_to_ours` on our mounts, the D9 neural receipt, the fragment check, the v8 cells, the final layer, the overlay with its D9 receipt, and the final receipt.

## 2026-11-12 — Part C: F0 built and the CPU preflight (no EXP029 score exists)

5. **F0 built (`scripts/build_f0.py`, code 15dffcf; `package/f0`, notebook sha256 24998e46...; 37 cells, 12 under the fast-path switch, no exec fallback).** The frozen pipeline after A0's patches has sha 28133fd2, **byte-identical to A0's packaged frozen pipeline**. 633 pinned assets (19.49 GB): A0's 587 plus 46 files of the three new snapshots. Overlay D9 expectations: 200,724 / 324,884. The kernel requests the source's docker image ("original" pinning). The static gate found one bare name (`rdkit`, behind a `globals()` check in the receipt, as in A0's receipt). It was rewritten without the bare name and rebuilt (one repair).
   **CPU preflight (b), replay of every driver cell around the frozen pipeline on A0's own 48-molecule outputs (`scripts/replay_f0_post.py`):**
   - 384131, 82 s, rc 0. The fragment check failed open because the replay had not copied a frozen-pipeline file it reads (`e004_candidate_inputs.json`). That is a replay gap, not a notebook defect.
   - 384134, after adding the file, 45 s: **receipt status ok**.
     - D1: 633 assets verified in 57 s.
     - The guard took the full path.
     - D7: the source's bundle finder hit two matching public bundles and its fallback chose `casmi-spectrum-model-v1`.
     - `_swap_to_ours` built the v80 bundle. The D9 neural receipt shows the public bundle `44436b2d...` and ours `c08d2101...`.
     - Fragment check: 18 rows changed, the same as A0's rehearsal.
     - v8 mass prior on: 43 molecules, 271 of 1,075 candidates penalised, 34 lists touched; mass rank-1 rule 1 move.
     - Final layer applied: 48 rows re-ordered at ranks 2–25, 7 library-hit molecules.
     - Overlay: **324,884 references loaded (200,724 + 124,160), 10 hits, 10 rank-1 promotions, 12.0 s**. The D9 overlay receipt passed.
   - Not covered by the replay: the frozen pipeline itself (A0's, byte-identical) and the two real neural passes (a replay stub copies A0's public scores). The H100 run covers those.
   - The replay ran F0's entry point on a CPU node end to end, apart from the frozen run. On that basis the H100 rehearsal was queued at 18:51 UTC (384135, time limit 1.5 h = 2 × the expected ~40 min: A0's measured 37.7 min on this slice, plus a second neural pass and a 12 s overlay). The fast-path proof (384132) runs in parallel and gates the push.

6. **2026-11-12 19:20 UTC: the H100 rehearsal cannot run for days; its checks move to a Kaggle T4 rehearsal of the same notebook (fixed before any score; the H100 job stays queued).**
   - **The queue.** 384135 (1 H100, 1.5 h) is PENDING with reason Priority, priority 7191, behind about 30 higher-priority pending jobs. All 56 H100s on `research` are allocated (raffi 6 × 4 GPUs with 3.8–4.5 days left, npetrosyan 3 × 2 with 9.8 days, others). The scheduler's start estimate went from 2026-11-13 06:41 to **2026-11-16 13:37 UTC**. The PLAN does not cover this case.
   - **Applied answer.** Rehearsal (b) exists to show that the full path of THIS notebook runs, with the libraries loaded at the expected counts, promotions > 0, the v80 scorer in use, its stage times, and memory under the T4's ~29 GB. The checks run instead in the target environment itself: a private Kaggle kernel `exp029-f0-t4`, never submitted.
     - It is F0's notebook plus one first cell that sets `KAGGLE_IS_COMPETITION_RERUN=1`. That is the variable Kaggle sets on the hidden rerun; F0's guard and the source's own `IS_RERUN` read it.
     - It runs the full path on the visible test's 400 molecules / 1,213 spectra on a T4 (the same scenario as the proof's "rerun env → full", run to completion).
     - Memory is proven by completing on Kaggle's box, and its elapsed time is a direct measurement of a hidden-size run against the 8 h target.
     - Cost: about 4.5–5 h of the 19,888 s of GPU quota left this week (refresh 2026-11-14 00:00 UTC).
   - **Gates.** The full-rehearsal check moves from the push gate to the submit gate (`presubmit_f0.py submit --t4-out ...`, or the local H100 run if it comes first). F0's own push and fast commit (about 10 min of quota) go first, so the quota for it is secured, and **nothing is submitted before a full rehearsal of this notebook passes**.
   - The H100 job stays queued; if it runs, its receipt and PSS are added. It is cancelled (it is my own job) once F0 is submitted, if it has not started by then.

7. **2026-11-12 19:45 UTC: audit addendum, extlib's upstream named (report only; Rule B1's result is unchanged: 0 rows excluded).** I re-ran the cross-match against GNPS's full export `ALL_GNPS.mgf` (downloaded 2026-11-12, sha256 234696d0…, 2,003,814 spectra including the propagated and synthesis libraries; the first run used the no-propagated export, 868,735 spectra).
   - **At the .95 bar:** 83,477 rows attributed (GNPS 82,425, mostly `MULTIPLEX-SYNTHESIS-LIBRARY-ALL-PARTITION-1…6`) and 117,247 unattributed. The unattributed rows' best cosine has a median of .92 (10th / 90th percentiles .87 / .94), so they are near-matches.
   - **At a .85 bar** (`manifests/extlib_upstream_allgnps_cos85.json`): **198,296 of 200,724 rows (98.8%) attributed** — GNPS 196,395, of which **187,519 (93.4% of extlib) are GNPS's MULTIPLEX-SYNTHESIS-LIBRARY** (LC-ESI-Orbitrap, acyl / amide / bile-acid conjugates), REFRAME 3,712; MassBank 1,526; MoNA 375. Only 2,428 rows (1.2%) remain unattributed.
   - **NIST-named library:** only GNPS-NIST14-MATCHES (126 rows at .95, 258 at .85), kept by Rule B1's wording. No match names any other NIST library.
   - train.parquet holds 1,091 extlib spectra (0.5%; riken 415, gnps 291, massbank 264, mona 67, msdial 37, pluskal_ms2 17).
   - **Reading for B2:** extlib is what its subtitle says, GNPS + MassBank + MoNA, and 93% of it is one GNPS library. GNPS reference libraries are CC0 by default (`external_v2/gnps/SOURCE.json`), so the dataset's CC0 claim holds for that part; the MassBank and MoNA parts (about 1%) carry their own Creative Commons licences.
   - The flag in `assets_manifest.json` becomes "CC0 (GNPS, 98% of rows); about 1% MassBank / MoNA under their own licences; 1.2% unattributed". The 98.4% "unattributable" in DECISIONS 3 was an artefact of the no-propagated GNPS export and the strict bar; the record is kept as written and corrected here.

8. **2026-11-12 22:20 UTC: T4 rehearsal read. The submit gate reads overlay promotions on the replay, not on the visible test. Fixed before any F0 score.**
   - **T4 rehearsal** (`menoobedrosian/exp029-f0-t4-rehearsal` v1, F0 + the rerun variable):
     - COMPLETE; Kaggle wall time 9,967 s; the notebook's own elapsed 9,656 s = **2.68 h** on the visible 400 molecules / 1,213 spectra. Tesla T4 × 2, Python 3.12.13, RDKit 2026.03.3.
     - `exp017_receipt.json`: status **ok**, path **full** (rerun variable present, fast = false). The frozen pipeline ran with sha 28133fd2 and processed 400 molecules.
     - Stage times: public pipeline 9,158 s (PubChem channel 2,881 s, second engine 2,637 s, ICE 1,432 s, GL 586 s); the two neural passes 88 + 87 s; outsiders 43 + 68 s.
     - Neural mode **0.5·z(public) + 0.5·z(ours)**, ours sha c08d2101 (v80), public 44436b2d.
     - v8 mass prior on: 238 lists touched, 1,713 of 10,000 candidates penalised. Mass rank-1 rule: 0 moves. Final layer applied (399 lists re-ordered). Fragment check: 131 rows.
     - Overlay: 200,724 + 124,160 = **324,884 references** loaded from `exp029-extlib` / `exp029-massbank` in 31.0 s, with **0 hits and 0 promotions**.
     - Output: 400 rows × 25 identities. GPU quota after the run: 11,601 of 21,600 s (refresh 2026-11-14 00:00 UTC).
   - **Problem.** DECISIONS 6 kept "overlay promotions > 0" as a rehearsal check. The visible 400 molecules cannot meet it, in the source either. The source's own commit run on the same visible input (its kernel output, pulled 22:16 UTC into `sources/alexchilton__…/kernel_output/`) reads **400 molecules, 0 hits, 0 promotions, 29.6 s**. That run was a fast commit, with no pipeline evidence, so `LIB_TAU` protected no molecule. The visible test therefore has no library match at all at `TAU` .80 / `K_PEAKS` 4. The PLAN asked for promotions on "a 48-slice where the overlay fires". The T4 substitute ran on an input where the overlay cannot fire.
   - **Applied answer** (a gate implementation repair; the notebook does not change). For the T4 kind, the check splits into three:
     1. The T4 overlay loaded the pinned libraries at the expected counts, with no per-molecule error.
     2. Its reading equals the source's own reading on the same input (400 / 0 / 0).
     3. Promotions are > 0 on the 48-molecule CPU replay of **this** notebook. The replay was re-run as 385066 on notebook sha 24998e46: 63 s, rc 0, receipt ok, overlay 324,884 references, **10 hits, 10 promotions**, D1 633 assets. The gate regenerates the replay script from the notebook and requires it byte-identical.

     The local-H100 kind keeps "promotions > 0" as written.
   - **Hidden-run check.** No mounted dataset carries a `test.parquet` (0 of the 633 pinned assets; the fixture holds only `fixture_F0.csv` and its manifest). On the hidden rerun the overlay's glob therefore reads the competition's own test.
   - **Second gate repair.** "Build code unchanged since the build commit" covered all of `scripts/`. Only `extlib_upstream.py`, an audit script, changed after ca1cbfc (DECISIONS 7). The check now covers the files that produce the notebook (`build_f0.py`, `build_a0.py`, `fastpath.py`); the notebook sha check is unchanged.

## 2026-11-13 — Rule F applied (F0's score read)

9. **2026-11-13 03:30 UTC: F0 = .487 public. Rule F met ("reproduced"), so F0 is the new base, with A0 (.477) as the fallback.**
   - **Receipts before the score.**
     - Commit-run receipt: fast path, status ok, 633 assets, smoke ok.
     - Kernel status: COMPLETE. Submit gate 21/21.
     - The hidden rerun shows no error description.
   - **Hidden runtime.** Submitted 22:22:12 UTC (ref 58286255); first seen COMPLETE at 03:28:33 UTC with 5-minute polls. That gives **5.02–5.10 h** including queueing (A0 4.5 h; limit 8 h, target ≤ 8 h).
   - **Score.** Public **.487**, equal to the source's page score (.487) and +.010 over A0. Rule F: ≥ .480 is adopted; ≥ .484 is "reproduced". No repair was used. `manifests/decision.json`.
   - **What the score does and does not show.** The overlay cannot be tied to the gain. It matched nothing on the visible test (DECISIONS 8), and no ablation is allowed (PLAN §4).
   - **Part D bars with base F0 (.487).**
     - Rule D1: a claim is verified if ours ≥ claim − .003 (.497 for a .500 claim).
     - Rule D2: F1 is built only if a verified claim is ≥ .495.

## 2026-11-13 — Part D: verbatim copies of the two ".500" claims (measurements, never candidates)

10. **2026-11-13 03:31 UTC: both claims pushed verbatim.**
    - **The claims and the versions pushed.**
      - **C1** `ozertuu/0-500-casmi26-dual-neural-physical-isomer`. The page changed twice during EXP029 (sha 148c7114 at Part A, 722a5b61 at 22:45 UTC, **b0713ceb** pushed now). The pushed version's header reads "Continuous Optimization Cycle #9 · 2026-11-13 02:01 UTC", "Target: 0.500+ MRR@25", "Verified Baseline: 0.487". It sets `V8 = 'BOTH'` (mass prior plus the learned RR8 reranker).
      - **C2** `wenbodai/casmi26-apex-0500-probe`, **7714a623**, unchanged since Part A. It also mounts `qwertykeypadapple/casmi26-lotus-candidates`.
      - Neither page gives a submission id with a .500 score. The claim value is .500 by rule (DECISIONS 1).
    - **Method (PLAN §4).** Each notebook is copied byte for byte into `menoobedrosian/exp029-c1` and `menoobedrosian/exp029-c2`. Both keep the author's inputs as attached and the author's docker image ("original" pinning), and run on a private GPU T4 with internet off.
      - The author's commit mode is a fast commit when the visible test signature matches, so each commit costs minutes of quota.
      - Push gates passed (9/9 each): byte-identical, static leak audit 0 / 0 / 0, every source readable, sessions 0 → 1, quota 11,601 → 11,621 s of 21,600.
      - Submissions follow through `presubmit_verbatim.py submit` once each commit is COMPLETE: EXP029 submissions 2 and 3 of 5.
    - **Bars (base F0 .487).**
      - D1: verified if ours ≥ .497.
      - D2: F1 if a verified claim is ≥ .495. In practice D1 decides: a claim verified at ≥ .497 also clears .495.

## 2026-11-13 — Rules D1 / D2 applied (the claims' scores read)

11. **2026-11-13 08:09 UTC: neither ".500" claim reproduces. C1 = .465, C2 = .487 (bar .497). No claim is verified, F1 is not built, and F0 stays the base.**
    - **Receipts before the scores.**
      - Commit runs: the author's fast commit; COMPLETE (C1 61 s, C2 92 s); 400-row placeholder; no traceback.
      - Submit gates all_ok (`presubmit_submit_exp029-c1.json`, `-c2.json`).
      - Both submissions COMPLETE with no error description (`manifests/score_c1.json`, `score_c2.json`).

      | Claim (version copied) | Page states | Ours, public | Rule D1 (≥ .497) | vs base F0 .487 | Hidden run |
      |---|---:|---:|---|---:|---|
      | C1 `ozertuu/0-500-casmi26-dual-neural-physical-isomer` (b0713ceb, "Cycle #9") | .500 (title, "Target: 0.500+") | **.465** (ref 58293796) | not verified | −.022 | 4.43–4.51 h |
      | C2 `wenbodai/casmi26-apex-0500-probe` (7714a623) | .500 (title) | **.487** (ref 58293808) | not verified | .000 | 4.51–4.59 h |

      Hidden run = from the submission to the first 5-minute poll that saw it COMPLETE, queueing included (F0 5.02–5.10 h, A0 4.5 h).
    - **Rule D1:** each is recorded as "page claim not reproduced (ours X)" in CI-046, and nothing else happens.
    - **Rule D2:** no verified claim exists, so F1 is not built. The two EXP029 submissions held for a repair and F1 are not used: 3 of 5 spent.
    - **What the copies differ in (code-cell diff against the .487 source, read as data, not an ablation: `scripts/diff_claims.py`, output `CASMI_Experiment_029/verbatim/exp029-c{1,2}/code_diff_vs_source.txt`).**
      - **C1:** 208 code lines added and 137 removed. It sets `V8 = 'BOTH'` (the source uses `'MASS'`), `RR8_ALPHA` .20 (source 1.0), a new `NP_PROMO_MARGIN` .040, and loads its private neural model alone in place of the source's public-plus-ours z-average.
      - **C2:** 58 lines added and 37 removed. It sets `V8 = 'BOTH'`, `RR8_ALPHA` .25 and `NP_PROMO_MARGIN` .048, accepts any attached second model bundle, adds a "library leader promotion" block, and mounts `qwertykeypadapple/casmi26-lotus-candidates`.
      - Which change cost C1 .022 is not separable (PLAN §8: no ablations). C2's changes leave the public reading at the source's .487.
    - **C1's page has moved on again.** The end survey shows a run at 07:29 UTC (after our copy). The reading applies to b0713ceb only. The page still states .500 only as a target.

## 2026-11-13 — Part E: end survey (no score depends on it)

12. **End survey (`survey_frontier.py --tag end`, 08:10 UTC, leaderboard CSV zip sha256 5fc98153...; `manifests/frontier_survey.json` "end"; claim texts re-pulled to `manifests/pulled_sources_end.json`, start copies kept in `sources/_start_20261112/`; forum read through the API to `CASMI_Experiment_029/survey/forum_end.json`, read-only, `scripts/read_forum.py`).**
    - **Leaderboard.** Unchanged at the top: rank 1 .541, rank 5 .510, rank 10 .503. Ranks 20 / 50 / 100 rose by .001 (.498 / .491 / .488).
      - Counts: 5,215 teams; 15 ≥ .500; 64 ≥ .490; 761 ≥ .487; 1,446 > .477.
      - **Ours: .487, rank 711** (the F0 / C2 tie block; rank 1,400 at .478 at the start).
    - **Notebooks.** 591 listed. The same eight title-claim ≥ .500; none is new, and none has ≥ 20 votes except C1 (10 votes).
      - Re-pulled texts give no submission number with a .500+ score. The highest numbers are .513 in ozertuu's quad-ensemble text (the leaderboard top at some date, not a score of the notebook) and .500 in mohitnehete2005's v4 title (a target). The cited ids remain the lineage's 57713785–57722897 (≤ .480).
      - **DECISIONS 1's replacement clause does not fire.** PLAN §4 allows two claims; both are spent.
      - Two high-vote notebooks re-ran today (zz3t3rn41 peaks-to-structures-v2, 123 votes; ozertuu from-peaks-to-structures, 67 votes, "Cycle #10", stating "Public Leaderboard: 0.487"). Neither states more than .487.
    - **Host statements on eligibility.** PLAN §5 rule 4 asks for any new host statement found during the survey.
      - Source: the API's forum endpoint (read-only). It does not expose authors, so a statement counts as the host's when it is an answer, addressed by name to David / Marie, that rules in the first person plural. The earlier record (`docs/FINAL_CANDIDATES.md`, read on 2026-10-30 through a mirror) is extended:

      | Date (UTC) | Thread | Statement (short quote or paraphrase) |
      |---|---|---|
      | 10-30, addendum dated 11-04 | 753662 | "Intermediates also need to be reproducible. All solutions need to be fully provenanced to their data." |
      | 11-04 | 753662 | Public weights may be loaded if the code and data that produced them are available. |
      | 11-04 | 748065 | Asked whether a team with only one reproducible pick of its two is still considered for a prize on that pick: "I believe so, unless kaggles rules say otherwise". Retraining every weight with another participant's MIT inference code: "Yes". |
      | 11-05 | 754610 | Official DreaMS checkpoints are fine. A final submission must be reproducible end to end: "Yes". They reserve the right to disqualify. |
      | 11-10 / 11-11 | 756064 | COCONUT, ChEBI, LIPID MAPS and NPAtlas are allowed; non-commercial licences are permitted; test.parquet is a placeholder, and the hidden test is "roughly similar size". |
      | 11-11 | 753662, 756893 | Intermediate data and models must be reproducible; a solution whose artifacts cannot be reproduced "is open to being disqualified". Use others' intermediate artifacts at your own risk. |
      | 11-11 | 757307 | "MassSpecGym and MIST models are fine". |

    - **What this does to the picks (recommendation only).**
      - The clean-second-pick trigger is unchanged (PLAN §5 rule 4). The host has not said that every entry is checked, and no unique stage of ours is at ≥ .49.
      - The 748065 answer supports the trigger's premise: one compliant pick keeps a team in the prize review.
      - F0 adds two more intermediate datasets with no published generator: extlib (takumuhata, no description; 98.8% of rows attributed to GNPS / MassBank / MoNA at cosine .85 by our audit, but no build code) and the MassBank-harmonized table (samartalwar). Under the 11-11 statements these raise F0's prize-review risk above A0's. Both are already flagged in DECISIONS 3 and 7.
      - The v80 scorer is a public kernel's own training run on train.parquet; its code is the kernel itself.
      - None of this changes the leaderboard reading. Under the host's statements it bears only on prize eligibility; the pick is the user's.
