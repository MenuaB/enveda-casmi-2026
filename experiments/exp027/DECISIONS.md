# EXP027 decisions and deviations

Every entry is written before the score it concerns is read. Format: date, decision, reason.

## 2026-11-02 — Part P readings of PLAN.md §1 fixed before any EXP027 score exists

1. **Fillers** = EXP021's 24 placeholder molecules (`experiments/exp021/exp021_probe.py::PLACEHOLDERS`, all under 143 Da; the hidden set's lowest neutral
   mass is 157 Da, so a filler can never be an answer). A filler is never placed in a row whose official key it collides with; a row never repeats a key.
2. **P-TOP1 row** = A0's rank 1, then up to 24 non-colliding fillers (PLAN §1: "slots 2–25 are fillers"). The credit of the row is exactly the credit of A0's
   rank 1 (fillers earn nothing), so `H_in = A0 − P-TOP1` with A0 = .477. **Placeholder-first**: the cell reads A0's final `submission.csv`, overwrites it with
   an all-`C` file, and only then computes the TOP1 rows. A failure anywhere after the overwrite leaves the all-`C` file (reads .000), never A0's file (reads
   .477), so a failed cell is distinguishable from a result; P-TOP1 on the real run cannot plausibly read below .40 (R's rank 1 held 91% of the credit).
3. **P-CAT-FWD molecule filter** = every molecule with at least one spectrum whose adduct is one of the eight the Mirror was trained on (`MIRROR_ADDUCTS` in
   `stage/nc_stage.py`: [M+Cl]-, [M+H]+, [M+K]+, [M+NH4]+, [M+Na]+, [M-H2O+H]+, [M-H]-, [M]+). No numeric neutral-mass check is applied as a filter (EXP026's NC
   check protected A0's rows; here no A0 row is ever kept); the count of molecules whose spectra disagree by more than 10 ppm is written to the receipt.
   Molecules with no Mirror-scorable spectrum get the single placeholder `C`.
4. **P-CAT-FWD rows** = the first 25 structures of the MIR order (the unchanged EXP026 scorer: z(Mirror, mean over covered spectra, ≤ 4 spectra per molecule by adduct
   priority) + 0.5·z(prior); catalogue tier CAT; formula hypotheses k ≤ 3; N_max 300 preselected by prior) **whose official key is not among the keys of A0's
   25 guesses of that molecule**, deduplicated by official key. The MIR order is computed over the full scored set (A0's structures included, so the z-scores are
   EXP026's) and A0's keys are removed afterwards; the stage stores the top 60, A0 has at most 25, so at least 35 candidates remain whenever the set has 60.
   A row with 1–24 new candidates is padded with non-colliding fillers up to 25; a row with none is `C`. A0's rows are never kept: a molecule the stage cannot
   score (no entry), fails, or does not reach before the budget gets `C`. The hidden fall-back of a dead stage therefore reads .000.
5. **Stage code** = EXP026's `stage/nc_stage.py` byte-for-byte (sha256 in the receipt); nothing inside the stage changed. The three differences from EXP026 are the
   molecule list the notebook passes (item 3), the row writer `stage/probe_rows.py` (items 1, 2, 4) and the masking policy (no A0 rows). Stage config: budget
   min(4500 s, remaining of 8.3 h − 600 s), `group` 8, `workers` 2, `order` lib_max ascending (library-confident molecules last), Mirror on the native
   adducts, `device` cuda.
6. **Fixtures for the quota-saving fast commit** (never scored): P-TOP1's = the TOP1 rule applied to A0's visible output with string identity; P-CAT-FWD's =
   all-`C` rows (the stage never runs on the visible fixture). The hidden rerun takes the full path (EXP026 DECISIONS 29).
7. **Rehearsal order before any push** (EXP026 DECISIONS 24): unit tests; the cell replayed on a finished A0 run directory (the EXP026 48-slice run `ncm48`,
   copied, 16 NC + 32 core-adduct molecules); one full local run of each probe notebook on the 48-slice input root (receipt and merge cells included); fast-path
   proof 4/4; file size against A0's visible output; commit SHA in the receipt.
8. **Rules P1–P3** are applied by `scripts/decide.py` (written before any score) to `H_in = .477 − P-TOP1` and `H_out = P-CAT-FWD`; thresholds are PLAN §1:
   P1 stop if H_in < .015 and H_out < .008; P2 Arm R eligible if H_in ≥ .015; P3 Arm X eligible if H_out ≥ .008. Scores are public-split values read to ±.0005.

## 2026-11-02 — rehearsal readings (no score involved)

9. **Cell replays on a copy of EXP026's finished 48-slice A0 run (`CASMI_Experiment_027/runs/replay48*`), commit 8c38585 notebooks.**
   P-TOP1 (CPU job 372481): 48 / 48 rows = A0's rank 1 + 24 fillers (25 guesses), ids and order unchanged, `submission.csv` restored to A0's bytes, output 9,116 B vs A0's 68,880 B.
   The receipt's `a0_keys_in_output` is 0 for TOP1 by construction (only the CATFWD branch counts it); the evidence for TOP1 is the direct row check (0 violations of "rank 1 + fillers").
   P-CAT-FWD (CPU job 372494, the unmodified cell; the Mirror runner falls back to CPU): 46 of 48 molecules Mirror-scorable (2 have none), 46 scored, 0 failed open, 0 not reached, stage 917 s on CPU
   (20 s per molecule; the H100 timing comes from the full local run), no numeric-inconsistent molecule. Rows: 29 with 25 new catalogue structures, 7 with 1-24 (padded with fillers), 10 with none
   (their same-formula CAT sets hold 1-10 structures, all already in A0's list), 2 without a stage entry; `a0_keys_in_output` 0 by official key and 0 by exact SMILES; output 32,602 B.
   Reading for the report: on this slice 12 of 48 rows (25%) can earn nothing beyond A0 by construction (tiny catalogue sets or no Mirror spectrum).

10. **Full local runs on the 48-slice input roots, H100 (jobs 372498 P-TOP1, 372499 P-CAT-FWD; notebooks byte-identical to the pushed ones, sha256 9788be7a… / 46b1b163…).**
    Both: status complete, return code 0, receipt merged (`exp027_probe` in `exp017_receipt.json`), `sha256_after_probe` equals the file's. A0's own output in these runs is byte-identical to the EXP026
    48-slice run (sha256 e69a1b00…): A0 is deterministic here. P-TOP1: 48 / 48 rows rank 1 + 24 fillers, 44.0 min wall, output 9,116 B. P-CAT-FWD: 3,054 s wall; stage 179.5 s for 46 molecules
    (3.9 s per molecule, 2.6 spectra per molecule, 0 failed open, 0 not reached, not stopped by the budget); rows 29 with 25 new, 7 with 1-24, 10 with none, 2 without a stage entry; `a0_keys_in_output` 0;
    output 32,621 B. Extrapolation for the budget (not a measurement on a T4): ~398 Mirror-scorable hidden molecules x 3.9 s = ~1,550 s on an H100, ~2,600 s at the T4 factor of 1.7 recorded in the
    cluster notes, against the 4,500 s budget; the stage works weakest-library-first, so a budget stop would leave the library-confident molecules as placeholders.
    **GPU versus CPU:** the CPU replay (decision 9) and the H100 run have the same row counts, but the Mirror order differs in the low ranks (fp32 on both; `amp` default `none`): 30 of 36 rows with real
    structures differ, 27 of them in the set at the rank-25 cut, rank 1 equal in 30 of 36, mean Jaccard of the real sets .86. The device-dependent part is ranks near 25 (one hit there earns <= 1/20 of a
    public molecule), so it cannot move H_out across the .008 threshold; the Kaggle (CUDA) rerun is the reading that counts. No memory cap was applied locally (cgroup peak 25.5 GB incl. page cache for
    P-CAT-FWD, 37 GB for P-TOP1 which adds nothing to A0); a hidden OOM would leave the all-`C` file (.000), never A0's file.
    **Gates for S1 passed:** unit tests, cell replays, one full local run per probe, fast-path proof 4/4 for both (manifests `fastpath_proof_{pt1,pcf}.json`), fixtures are valid non-A0 files.

## 2026-11-02 — S1 readings (public split, ±.0005; rules applied unchanged by `scripts/decide.py`)

11. **P-TOP1 = .440 (submission 57885720), P-CAT-FWD = .013 (submission 57885722)**, both at code 95d2e79, both COMPLETE.
    - H_in = .477 − .440 = **.037** (A0's credit at ranks 2–25, 7.8% of its public score; rank 1 holds 92.2%, consistent with R's 91%). ≥ .015 → **P2: Arm R eligible**.
    - H_out = **.013** (Mirror-ordered same-formula CAT structures beyond A0's 25, no A0 row kept). ≥ .008 → **P3: Arm X eligible**. About 1.7 public molecules at rank 1 (.0077 each).
      This is what the unchanged Mirror ordering reached, so it is not a ceiling for a better ordering of the same set.
    - **P1 does not fire** (needs both below threshold): Part M continues, with both arms. `manifests/decision.json["P"]` written.
    - Fail-closed check: both probes started from an all-`C` file, so .440 and .013 are results, not a fall-back (a failed cell reads .000). P-CAT-FWD > 0 also shows the stage ran on Kaggle
      and produced credited structures within the budget.
    - Not read from these two numbers: how H_in splits between ranks 2–5 and 6–25 (that is what the cross-encoder's G-R gate measures), and how much of H_out the cross-encoder can reach
      beyond the Mirror order (G-X). Both probes use the public split only; the hidden-split credit may differ.

## 2026-11-02 — Part Q fixture findings (no proxy score exists yet)

12. **CAT2 and ABS hold fewer independent identities than the plan counted.** PLAN §2 Q2/Q3 counted 112 + 112 = 224 CAT2 molecules and 38 + 59 = 97 ABS molecules. Checked by official truth key
    (`labels.parquet` of SHADOW and BENCH): the 112 SHADOW `pool_coconut` identities are exactly the 112 BENCH `POOL` identities (timsTOF spectra in SHADOW, MassBank Orbitrap spectra in BENCH),
    and SHADOW `absent` (38) is a subset of BENCH `ABSENT` (59). So CAT2 = **112 independent identities in 224 queries**, ABS = **59 identities in 97 queries**; no identity sits in both sets.
    Handling, fixed before any proxy number is read: both queries stay in the fixture (different molecule ids, spectra and instruments; no spectra are merged across origins), the fixture carries a
    `cluster` column (= truth key), and **every bootstrap, paired interval and "n" in Part Q, M and I resamples identities, not queries** (1,000 resamples, seed 27, as the plan). This is the
    stricter reading of G-R's "95% paired bootstrap interval"; the gate thresholds (+.020, interval above 0; .25 and Mirror + .05) are unchanged, so the power is lower than the plan assumed.
    `PROXY_PROFILE.md` reports the SHADOW-only (timsTOF, hidden-like instrument) and BENCH-only (Orbitrap) halves of CAT2 separately as well. The builder (`scripts/build_proxy.py`) failed closed on the
    first run (truth key shared by 150 molecules) and was changed to record the overlap instead of refusing it; the first-run failure message is in the job log.
13. **NPX rows are the contiguous tail of `train.parquet`** (rows 2,538,424..2,539,607 of 2,539,608), and no other train row has a byte-identical peak list to any NPX spectrum (signature (n_peaks,
    sum m/z, sum intensity) over rows 0..2,538,423, 0 matches). The filtered mount is therefore `train.parquet[:2,538,424]`: **no later row shifts**, so the row-index hazard of the Q0 note cannot
    arise for any row-aligned table (the two mounted tables and the v4g arrays keep rows 0..2,538,423 in place; only trailing rows are absent). A0 could still assert a length; the unfiltered-versus-filtered
    slice run in Q6 settles that empirically (outputs of the non-NPX molecules must be byte-identical).

14. **Proxy fixtures and leakage tests (2026-11-02, CPU; commit of this entry follows 57d873f).** Built by `scripts/build_proxy.py` under `CASMI_Experiment_027/proxy/`:
    NPX 250 molecules / 1,184 timsTOF spectra (4.74 per molecule; `[M+H]+` 48%, `[M-H]-` 23%, `[M+CH2O2-H]-` 9%; 234 core-adduct, 16 v7_other molecules);
    CAT2∪ABS 321 queries / 1,436 spectra (112 + 59 independent identities; **Orbitrap 1,154 spectra, timsTOF 282**; 4.47 spectra per molecule; 246 core, 63 water-loss-only, 12 v7_other).
    The instrument mismatch is a Q5 reading item: the hidden set is timsTOF only, so CAT2's SHADOW half (timsTOF) is the hidden-like one and PROXY_PROFILE reports the halves separately (decision 12).
    `manifests/proxy_leakage.json` (`all_ok` true): competition dirs hold exactly {test, sample_submission, train}, a deliberately polluted copy fails the checker; NPX peak lists in the filtered train 0,
    in the unfiltered train 1,184 / 1,184 (deliberate-overlap test fires); CAT2 and ABS peak lists in train 0; filtered train = rows 0..2,538,423 of the real file (per-row signatures equal), no
    `enveda-np-examples` row left; CAT2 / ABS truth keys in no train key convention (official / shipped / pool_train: 0 / 0 / 0), NPX keys in all (250 official, 248 shipped, 250 pool_train).
    The Q0 mount listing and the "expected leaky components" list are in the manifest; the leaky list is the plan's expectation, not re-derived in code.
    Q4 jobs (`research`, `--gres=gpu:h100:1`, `--mem=29G`, the plan's cap): 372763 NPX (filtered train mount), 372764 CAT2∪ABS, A0 notebook `exp025_a0.ipynb` sha256 7a31ec7c…, `--force-full`, `EXP025_DUMP=1`.
    The NPX run is also the empirical test of whether A0 tolerates the shorter train (it asserts nothing, or it fails closed in the log); the byte-identical-slice test is not run because the tail-only removal
    makes row misalignment impossible by construction and the run's own completion with 250 / 250 molecules scored is the evidence.

## 2026-11-02 — Part M readings and deviations (written before any matcher number exists)

15. **Matcher v1 construction** (`experiments/exp027/matcher/`; committed before training). Deviations from PLAN §3 M1–M3, each a reduction or a stand-in, none changes a gate:
    - **Spectra source = train.parquet only.** MassSpecGym is not used in v1 (extra identities are few and it adds a second identity / leakage surface); recorded as a deviation from M1. A v2 with MassSpecGym is
      allowed only if M-A / M-B both train cleanly and time remains; it would be a new run, not a change to these.
    - **Hard negatives** = the nearest (Morgan-count Tanimoto) among the catalogue-tier same-formula structures (EXP026 tier CAT, eligible flag only) *and* a random eligible same-formula sample of 192
      (the union fills formulas with a small catalogue set; in the pilot 49% of truths had < 31 CAT neighbours). Training draws 31 of the nearest 48; validation takes the 31 nearest (fixed).
    - **Spectral twins** = pairs of different identities (official key, harness key twins excluded), same neutral formula and adduct, cosine >= .99 on sqrt-intensity spectra binned at 0.02 Da
      (`prep_twins.py`; 65,887 pairs, 30,053 structures with >= 1 twin in the full run); up to 8 per instance. `--no-twins` is the ablation.
    - **Hypothesis-formula instances (30%)**: the EXP020 formula model is not re-run over the 2.5 M training spectra. Stand-in: 24 negatives are decoys of other formulas, drawn from CAT structures within 10 ppm
      of the neutral mass implied by one of the instance's spectra under an alternative same-polarity adduct (the hypothesis space of a wrong adduct call). The retrieval evaluation (G-X) uses the real
      EXP026 stage sets (k <= 3 hypotheses), not this stand-in.
    - **Per-pair parameter budget**: candidate encoder + 4 cross blocks + head = 11.6 M; whole model 18.8 M (spectrum encoder 4 layers, d 384, amortised over candidates). In-batch negatives: 4 truths of other
      instances per instance. Spectrum tokens: top 64 peaks per spectrum, <= 8 spectra (520 tokens). M-B (DreaMS init) is implemented separately if M-A trains.
    - **Early stopping** on fold-0 validation only (identity-disjoint: fold-0 structures' spectra never trained on; they remain valid negatives as structures): the mean of validation MRR on the clean 64-list set and the
      hypothesis-formula set, 1,500 instances each (fixed seed). The proxy is not read by any training script (the exclusion keys are removed from truths, pools, twins and spectra lists).
16. **Evaluation set definitions fixed before any matcher score.** G-R: A0's own submission rows per CAT2 query (25 SMILES); F(w) = reciprocal-rank fusion of A0's order and the matcher's order over those 25
    (score 1/(60 + rank_A0) + w/(60 + rank_matcher), w in {.5, 1, 2}), w chosen once on CAT2 by the larger mean, ties to the smaller w, and recorded; ΔMRR is F(w) minus A0 with the identity-cluster
    bootstrap (decision 12). G-X: the matcher's order over (the stage's preselected CAT set, <= 300, k <= 3 hypotheses) ∪ A0's 25 against the Mirror order of the same set (EXP026 scorer) on the CAT2
    queries that have a Mirror-trained adduct spectrum; "truth in the CAT set" is the denominator the gate names, and both MRR@25 values are also reported over all CAT2 queries.
17. **G-X reading clarified (before any matcher score; amends decision 16).** The Mirror has no scores for A0's own rows (the stage orders the CAT set only), so G-X's primary comparison is
    matcher order over the preselected CAT set against the Mirror order of the same set, on the CAT2 queries whose truth is in that set (the denominator the gate names). The matcher over CAT set ∪ A0's 25
    and the all-queries version are reported alongside, not read for the gate. G-R and the thresholds are unchanged.

## 2026-11-02 — M-A failure and Part F hand-off (no matcher or MIRROR-W2 score exists)

18. **M-A (`ma_s27`, job 372812) diverged and is discarded.** The loss was smooth (3.42 at step 3000, train MRR .24) and became NaN inside the 3000–3100 window (about 47 of that window's 100 steps, so from step ~3050 on);
    every later step was NaN, the `last.pt` and the step-4000 `best.pt` hold NaN weights, and the logged validation MRR of 1.0 is an artefact of the rank computation (a NaN truth score outranks nothing, so it ranked first).
    The run was cancelled at step ~26,400 (1.2 h of one H100 spent on a dead model) and moved to `matcher/runs/ma_s27_nan_diverged`; no matcher number was read from it. Fixes, committed before any relaunch (4a4ac25):
    `listwise_loss` ranks NaN columns above the truth and a NaN truth last (tested), validation raises on any non-finite score, a non-finite loss or gradient skips the optimiser step (zero-loss backward keeps DDP in step),
    dumps the batch (first 5) and aborts after 50 skips, parameters are checked for finiteness every 100 steps before any checkpoint, the log carries the maximum gradient norm and the skip count, and a `--inject-nan-at` smoke
    flag exercises the guard. Hyper-parameters are unchanged (lr 3e-4, warmup 1500): the cause is not yet known, the dumped batch decides whether it was a data event or optimisation instability. If a relaunch skips
    steps repeatedly or diverges again, the peak lr is halved and the run is repeated; that would be recorded here as a new entry, with the evidence.
19. **Part F hand-off merged** (`exp/027-partf` into this branch; the agent's own files only: `partF/`, `scripts/build_mw2.py`, `stage/mw2_logic.py`, `tests/test_mw2.py`). Its report is saved as `partF/REPORT_F.md`. Nothing from it
    was uploaded or submitted. The weight-2 notebook is the B1W20 behaviour on A0, whose score effect is unmeasured; EXP024 measured the same arm on B0 at .471 against .463 (BENCH POOL loss growing with the weight).
    Whether and when it takes one of the remaining six submission slots is decided with the Part Q proxy evidence, not before.
    Guard smoke (job 372839, 40 steps, NaN injected at step 20): one step skipped and its batch dumped (`bad_batch_20_r0.pt`), training continued, validation ran on finite scores, `skipped_nonfinite_steps` = 1 in the manifest.
    M-A was relaunched as job 372840 (same arguments as before: lr 3e-4, warmup 1500, batch 16) and M-B as 372841 (`--spec-init dreams --backbone-lr 0.1`), both with the guard.
20. **Cause of the NaN: the cuDNN attention kernel (found 2026-11-02; supersedes the "cause unknown" line of decision 18).** The relaunched M-A (372840) and M-B (372841) each aborted at the 50-skip limit (about one
    skipped step per 100, all with a finite loss and a NaN gradient; the first M-A divergence was the same fault with no guard). All ten dumped batches had a 61-atom maximum (64-token candidate sequences), which is a
    common size, so the batches are not otherwise unusual. Replay of the dumps through the step-5000 M-A checkpoint: CPU fp32 and bf16 finite; CUDA fp32 finite; **CUDA bf16 non-finite in 159 of 159 parameters** (first non-finite
    module `blocks.2.qkv`); with the default backend and with `CUDNN_ATTENTION` non-finite, with `EFFICIENT_ATTENTION` or `MATH` finite (job 372873, torch 2.11 cu128). Fix (de10db4): `Block._sdpa` pins
    `EFFICIENT_ATTENTION` for every CUDA call (training and scoring). With the fix all ten dumps (five M-A, five M-B, job 372877 / 372878) give finite bf16 gradients. The failed runs are kept as
    `matcher/runs/{ma,mb}_s27_cudnn_nan` (logs, dumps, checkpoints; no matcher number was read from them); M-A and M-B were relaunched from scratch with unchanged arguments (lr 3e-4, warmup 1500, batch 16, seed 27).

## 2026-11-02 — Q5 reading (A0 on the proxy sets; written before any matcher number on them exists)

21. **Proxy profile and acceptance (Q4 jobs 372763 NPX and 372764 CAT2+ABS, both `ok`; `reports/PROXY_PROFILE.md`, `manifests/proxy_profile.json`).** Whole-run parity of the key-based MRR with the official scorer: NPX .9428 / .9428,
    CAT2+ABS .5413 / .5413, 0 missing rows. A0 on CAT2: MRR@25 **.776** [.717, .829] (identity-cluster bootstrap, 112 identities), SHADOW half .784, BENCH half .767; rank-1 share of credit **.858**, weak-band (lib_max < .7)
    share **.978**, in-list headroom **.110**, truth in A0's 25 for 224 of 224. **All three fixed acceptance checks pass; the proxy is accepted as hidden-like** (PLAN Q5). NPX: .943 [.918, .965], rank-1 share .972, weak band .093,
    truth in A0's 25 for 249 of 250 (class-1-like and easy: it can only show harm). ABS: .000 on 97 queries (nothing can score them, as designed). Reading notes, none changes a gate:
    - CAT2 is all core adducts (224 of 224), so G-R's per-adduct-group harm check has a single group; the no-core adducts are covered only by G-X and the public probes.
    - CAT2's MRR (.776) is far above the public .477 because it is the pool-covered, library-weak, core-adduct class only; the headroom a reorder can use is the 14% of queries not at rank 1 (at most +.224).
      Arm R is conditional on the truth being in A0's 25 (true for every CAT2 query by construction, so Arm R's measured gain is an upper bound for the hidden rows where it is not); Arm X is the part that can add rows.
    - SHADOW (timsTOF, hidden-like instrument) and BENCH (Orbitrap) halves agree within the interval, so the instrument mismatch does not move the profile.

## 2026-11-02 — Part M follow-up runs (written before they start; fold-0 validation only, no proxy number has been read)

22. **"The better" of M-A / M-B is M-B, chosen on fold-0 validation alone.** At ~4 h, M-B (372881) validation score is .51–.54 over steps 68000–88000 (best .5368, step 76000); M-A (372880) peaked at .4164 (step 60000) and then
    fell to .30–.33, with 5 of its 6 patience evaluations used. Validation is noisy (±.05 between evaluations at 1500 instances), so the choice rests on the gap (.12 in the best score), not on any single evaluation.
    The two follow-up runs use M-B's arguments unchanged (lr 3e-4, warmup 1500, batch 16, backbone lr factor .1, workers 7) and differ in one thing each: **M-B2** `--seed 28` (seed repeat); **M-B-NT** `--seed 27 --no-twins`
    (twin-negatives-off ablation). That makes four matcher runs in all, as planned (M-A, M-B, repeat, ablation). Both go on one H100 each; together with M-A and M-B that is four of mine on the `research` partition
    (cap 4). Which checkpoint goes to G-R / G-X is decided on fold-0 validation score only, before the proxy sets are scored: the best-validation checkpoint of M-B unless M-B2 / M-B-NT beats it by .02 on validation.

23. **CAT-set reading (jobs 372911 CAT2+ABS and 372912 NPX, both completed; profile re-run adds the truth-in-CAT-set column; before any matcher score).** The truth is in the stage's preselected CAT set for **224 of 224 CAT2 queries (1.000)**,
    **0 of 97 ABS (0.000, as designed)** and 243 of 250 NPX (.972). So G-X's condition (truth in the CAT set; decision 17) selects every CAT2 query and the ≥ .25 retrieval floor is not the discriminating part: the CAT2 sets are small
    (median 5 structures, 36% of them ≤ 3, 90th percentile 104, max 300; 10% are a single structure), so the discriminating part is the matcher-over-Mirror margin (≥ +.05), most of which will come from the 64% of molecules with more
    than 3 structures. NPX sets are large (median 46, 90th percentile 170). Nothing about the gates changes; the small-set share is carried into the report as a reason the G-X margin, not its level, is the test.

## 2026-11-02 — Exclusion defect found by the manifest's leakage check (before any matcher score on the proxy sets)

24. **The pool and decoy inputs of M-A / M-B contain proxy identities as NEGATIVES; the four runs are re-run on cleaned inputs.** `matcher/build_manifest.py` recomputes the leakage check from the files (not from the prep scripts' claims) and failed:
    - `pools.parquet` (prep_pools applies the exclusion set to the truths only; the docstring's "never a negative" was not true for the pool lists): 214 excluded identities (196 NPX, 18 CAT2, 0 ABS) are in the hard-negative lists of
      1,183 of 273,256 pools (1,297 slots, none in the random lists). `matcher/leak_probe.py`, job 372982.
    - `cat/cat_table.parquet` (the decoy table of the hypothesis-formula decoys, `Store.decoys`): 360 excluded identities (248 NPX, 112 CAT2, 0 ABS) among its 755,878 structures, drawable as decoys for any spectrum whose
      alternative-adduct mass matches. `matcher/leak_probe_decoys.py`, job 372984.
    - Nothing else: pool truths, twin lists, twin truths and the identities with a trained spectrum (271,233) contain 0 excluded identities; spectra of excluded identities were never trained on.
    The contamination is negatives-only (a proxy structure appears with label 0 against another structure's spectrum; it never appears as anyone's truth and its own spectrum is never seen), so it can only bias against the
    proxy truths, not towards them. It is still a breach of the exclusion rule the gates rest on, and its size is not something to argue about when four clean runs cost ≈ 20 H100-hours of a 110-hour budget with weeks of slack.
    Action: (a) M-B2 and M-B-NT (372973, 372974; 15 minutes of training) are cancelled, directories kept as `*_cancelled_dirty_pools`; (b) `matcher/make_clean_inputs.py` writes `pools_clean` (excluded rows dropped from every hard / rand
    list, order kept, `cand_smiles.parquet` linked unchanged) and `cat_clean` (excluded structures dropped from the decoy table, mass order kept) with a manifest that recomputes the counts on the new files (must be 0);
    (c) the four runs are re-run with `--pools pools_clean --cat cat_clean` and otherwise the same arguments (seeds 27 / 27 / 28 / 27 + `--no-twins`) as `ma_c27`, `mb_c27`, `mb_c28`, `mb_c27_notwins`;
    (d) the finished / running dirty runs (`ma_s27`, `mb_s27`) are kept as evidence and are **not eligible for G-R / G-X**; they are used only to say how much the clean inputs moved fold-0 validation;
    (e) `build_manifest.py` checks the pools and the decoy table each run actually used (from its train_manifest args), so a run on dirty inputs fails the manifest. The `prep_pools.py` docstring gets a pointer to this decision.
    Selection of the checkpoint for the gates is unchanged (decision 22), now among the clean runs: M-B-clean's best-validation checkpoint unless M-B2-clean / M-B-NT-clean beats it by .02 on validation; M-A-clean is the comparison.
    Done: `make_clean_inputs.py` (job 372985, 22 s): `pools_clean` (1,297 hard slots removed in 1,183 pools, 0 random slots) and `cat_clean` (360 of 755,878 decoy structures removed), counts on the written files 0 and the decoy table still
    mass-sorted; sha256 in `pools_clean/pools_clean_manifest.json`. Relaunched at 2026-11-02: `mb_c27` (372986), `mb_c28` (372987, seed 28), `mb_c27_notwins` (372988); `ma_c27` follows when the dirty `mb_s27` (372881, at step 97500 of 120000)
    ends, to keep four of mine on the partition. Same arguments as before apart from `--pools` / `--cat`.

## 2026-11-02 evening — the four clean runs read (training only; written before any matcher score on the proxy sets)

25. **Clean-run outcomes (all four `train_manifest.json`, 0 skipped non-finite steps in every run; fold-0 validation score = mean of clean and hypothesis-decoy MRR on 1,500 instances).**

    | run | steps | stopped by | best validation | hours |
    |---|---|---|---|---|
    | `mb_c27` (M-B, seed 27) | 120,000 | steps | **.5485** (.548 at 96k / 104k / 108k, .545 at 120k) | 6.2 |
    | `mb_c28` (M-B, seed 28) | 40,000 | patience | .346 | 2.7 |
    | `mb_c27_notwins` (M-B, no twin negatives) | 48,000 | patience | .386 | 2.6 |
    | `ma_c27` (M-A, random init) | 88,000 | patience | .317 | 4.4 |

    Readings, none of them a gate:
    - The clean inputs did not move validation: `mb_c27` .548 against the dirty-input `mb_s27` .542 (same seed, same arguments). `ma_c27` .317 against the dirty `ma_s27` .416 is within the staircase noise of M-A (it stood at .30–.34 for most of both runs and jumped to .37–.42 once, at 52–60k, in the dirty run).
    - Validation is a staircase: runs sit on a plateau for 20–30k steps and then step up by .05–.1. Patience 6 evaluations (24k steps) therefore ended `mb_c28` and `mb_c27_notwins` on the plateau, while `mb_c27` at the same step counts was already .44–.49. The repeat and the ablation are **not trained to the same length** as `mb_c27`, so neither the seed repeat nor the twins ablation can be read from these three numbers.
    - Two further reasons they are not comparable: the validation subset depends on the seed (`validation_set(..., seed=a.seed)`), and the no-twins run's validation set also has no twins as negatives (`Store(twins=None)`), so it is an easier set that it still scored lower on. At matched steps `mb_c28` is lower than `mb_c27` by about .1 (.33 against .44–.49 at 24k–40k): at least one seed in the pair is not training like the other, and seed variance is large. This is a risk to carry into the report, not a finding.
    - M-B (DreaMS-initialised) is clearly better than M-A on validation (.548 against .317).

    **Selection (decision 22 applied, validation only, before any proxy number): the gates are read on `mb_c27/best.pt`.** It beats every other clean run by more than .02 on validation (next best .386). G-R and G-X are read **once** on it, with the fixed thresholds (G-R: CAT2 delta MRR@25 of F(w) over A0 at least +.020 with the interval above 0, no adduct group of 20 or more queries significantly worse, NPX delta at least −.010, w chosen once on CAT2 from {.5, 1, 2}; G-X: matcher order over the CAT set at least .25 and at least the Mirror order + .05 on the CAT2 queries whose truth is in the CAT set).

    **Completing the repeat and the ablation (a deviation from the patience rule, recorded here):** `mb_c28` and `mb_c27_notwins` are resumed from their `last.pt` with `--patience 1000` and every other argument unchanged, to the full 120,000 steps (about 4 h each on one H100; the resumed stream uses seed + 1000 x resumes, recorded in `last.pt`). Purpose: a seed replication of the gate result and an ablation at equal length. They change neither the selection nor the gate outcome. They are scored on the proxy sets only after they finish, once each, and reported as a replication check; a clearly lower replication is reported as such and is a reason for caution before Part I spends submissions. `ma_c27` is not resumed (its role, the random-init comparison, is answered by its validation: .317 against .548, and its plateau-then-jump pattern is the same in both M-A runs).

26. **Gate readings on `mb_c27/best.pt` (step 108,000, sha256 3bcbdd1e…0e972), read once: jobs 374011 (CAT2 + ABS) and 374012 (NPX), both COMPLETED; files `runs/gate_mb_c27/{cat2abs,npx}.json`, copied to `manifests/gate_mb_c27_{cat2abs,npx}.json`.** Written before any further run; thresholds are those of decision 25.

    G-R (reorder A0's 25 by F(w) = RRF 1/(60+rank_A0) + w/(60+rank_matcher); w chosen once on CAT2 = **.5**, the least harmful):

    | set | A0 MRR@25 | matcher-only MRR@25 | F(.5) delta [interval] | F(1) delta | F(2) delta |
    |---|---|---|---|---|---|
    | CAT2 (224 q) | .776 | .395 | **−.143** [−.189, −.099] | −.211 | −.271 |
    | CAT2 SHADOW (timsTOF) | .784 | .399 | −.134 [−.187, −.082] | −.198 | −.265 |
    | CAT2 BENCH (Orbitrap) | .767 | .390 | −.152 [−.203, −.103] | −.223 | −.277 |
    | ABS (97 q) | 0 | 0 | 0 (A0 has no truth in its 25, nothing to reorder) | | |
    | NPX (250 q) | .943 | .249 | **−.260** [−.300, −.220] | −.382 | −.500 |

    Core adduct group (the only CAT2 group with 20 or more queries): −.143, significantly worse. **G-R fails on every line**: CAT2 delta is −.143 against the required +.020, the interval is entirely below 0, the one adduct group is significantly worse, NPX is −.260 against the floor −.010. The loss grows with w on all sets and in both instrument halves, so no weight rescues it.

    G-X (matcher order over the preselected CAT set; Mirror order over the same set; queries whose truth is in the CAT set):

    | set | queries | matcher over CAT set | Mirror over CAT set | matcher − Mirror [interval] | needs |
    |---|---|---|---|---|---|
    | CAT2 | 224 | **.647** | .824 | **−.177** [−.246, −.114] | level ≥ .25 (met), margin ≥ +.05 (**not met**) |
    | NPX | 243 | **.175** | .842 | −.667 [−.710, −.618] | level ≥ .25 (**not met**), margin ≥ +.05 (not met) |

    (All queries with a CAT set: CAT2 .500 against .637, NPX .173 against .835. Matcher over CAT set + A0's 25: CAT2 .399, NPX .107.) **G-X fails**: on CAT2 the matcher clears the level but is .177 below the Mirror it was meant to beat, with an interval wholly below 0; on NPX it fails both tests.

    **Reading, subject only to the validity check below:** both gates fail by large margins, in the same direction on every subset (instrument halves, adduct group, NPX) and for every weight; this is not a near miss and no threshold, weight, subset or checkpoint can change it. By the rule fixed in the plan (both fail → EXP027 ends at Part M) there is no Arm R, no Arm X, no detector and no P-GATE submission; submissions used stay 2 of 8. The resumed repeat and ablation are not read to rescue the result (decision 25: they cannot change the gate outcome).

    **Validity check, declared before it runs (it is not a gate reading and touches no proxy set).** Nothing so far verified that the inference path (`Scorer` plus `eval_proxy.spectra_of`) feeds the model what the training path feeds it, and a silent train/inference mismatch would make a reading this bad a pipeline defect and not a result. Check `matcher/scorer_parity.py`: 300 fold-0 validation instances of each kind (clean, hypothesis decoys; seed 27, the clean pools and tables of `mb_c27`), the same instances scored by (a) the training forward path (`collate` → `to_device` → `model`, bf16) and (b) `Scorer.score` on spectrum dictionaries rebuilt from the packed rows (the proxy path's convention, with the same instrument / adduct / collision-energy fields). Pass if all hold: truth rank identical on at least 97% of instances in each set; |MRR(a) − MRR(b)| ≤ .01; MRR(b) within .06 of the logged `mb_c27` validation value at step 108,000 (clean .522, hypothesis .574, n = 1,500; the standard error at n = 300 is about .02). **If it passes, the gate readings above stand and are final.** If it fails, the gate readings are void (a pipeline defect, reported as such), the defect is fixed and the gates are read once more on the same checkpoint, with the same thresholds, and both readings are kept in this file.

27. **Part F: MIRROR-W2 on A0 takes one submission slot (written before the push and before any score).** The gates of decision 26 failed, so S2 / S3 have no arm to carry and the plan's reserve is untouched; PLAN §5 and §6 give Part F one submission "on any day with a free slot", and 6 of 8 remain. Submitted: `menoobedrosian/exp027-a0-mw2` v1 (weight 2, notebook sha256 `5c22ddb6…b4598` (`mw2_final`, checked against the file on 2026-11-03), byte-identical to `mw2_v0`; 48-slice weight-0 parity, unit tests and fast-path proof 4/4 as in `partF/REPORT_F.md`). The weight-0 notebook (`mw20`) is evidence of parity only and is **not** submitted. Prerequisites: private dataset `menoobedrosian/exp027-fixture-mw2` (A0's own fixture, re-labelled, never scored) is created first; `menoobedrosian/exp020-mirror-v2` is present on the account (listed 2026-11-03: `ckpt/mirror.pt`, `gl_fuse.py`, `gl_runner.py`, shims). Kaggle GPU quota read before the push: 6,674 of 21,600 s used (refresh 2026-11-07 00:00 UTC); the two S1 commits cost about 2,400 s each, so the push is within the allowance. Receipt and file size are checked before any score is read.

    Reading rules, fixed now (PLAN §5, §6): MIRROR-W2 is **never the base** (public dose-response on B0 .464 / .466 / .471 with BENCH POOL harm growing with the weight; the score effect on A0 is unmeasured, caveat 1 of `REPORT_F.md`). Public ≥ .477 (A0): listed in `docs/FINAL_CANDIDATES.md` as the aggressive-pick candidate; [.474, .477): not a pick, reported only; below .474: the arm is dead, one repair only for a packaging fault evidenced by receipts, no score-based retry. No weight change after the score is read; the user selects the final picks.

28. **The validity check of decision 26 FAILED; the gate readings of decision 26 are void until the cause is found (job 374161, `manifests/parity_mb_c27.json`, step 108,000, 300 instances per set).** Written before the diagnosis.

    | set | MRR, training forward path (B=1) | MRR, `Scorer` path | truth rank identical | max abs score difference | logged validation MRR (n = 1,500, batches of 16) |
    |---|---|---|---|---|---|
    | clean | .293 | .295 | 91.0% | 20.0 | .522 |
    | hypothesis | .333 | .333 | 91.7% | 11.0 | .574 |

    Two of the three pass conditions fail (rank agreement 91% against ≥ 97%; scorer-path MRR .295 / .333 against the logged .522 / .574, more than .06 below), and the third holds (the two paths' MRRs differ by .001–.002). By the rule written in decision 26 the gate readings are **void**, not final: they are a measurement of a pipeline that has not been shown to score the way the model was trained to score. Nothing in this entry says the matcher is good; it says the reading cannot yet be trusted in either direction.

    What the table already shows: the **training forward path itself**, run on one instance at a time, reproduces neither the logged validation score nor the Scorer's ranks exactly, while the Scorer agrees with it on MRR. The common factor of the two paths I ran is batch size 1 (the logged number was measured with batches of 16 and no in-batch columns). The first suspect is therefore a dependence of the model's scores on batch composition (padding of spectra and candidates, masks), which would make every inference call, which scores one query at a time, a train/inference mismatch. The second is the check script itself (instances rebuilt the same way, but not through `train.evaluate`). Diagnosis (`matcher/batch_dependence.py`, no proxy set touched): `best.pt` through `train.evaluate` itself on the full 1,500-instance validation sets at batch 16 (must reproduce .522 / .574, else the checkpoint is not the one that was logged), then the first 300 instances through the same function at batches 1, 4 and 16. A batch-size effect confirmed there is a defect to fix in the inference path (or in the model's masking, which would also make the trained checkpoint suspect); the gates are then read once more on the same checkpoint with the same thresholds, and both readings stay in this file.

29. **Diagnosis of decision 28, first result (job 374189, `manifests/batch_dependence_mb_c27.json`; no proxy set touched). Written before the follow-up measurement.**

    - `train.evaluate` on `mb_c27/best.pt`, full 1,500-instance validation sets, batch 16: clean **.52248**, hypothesis **.57449**, exactly the logged values. The checkpoint is the logged one, and the validation instances of the failed check were the right ones.
    - Same function on the first 300 instances at batch 1 / 4 / 16: clean .517 / .510 / .523, hypothesis .567 / .562 / .573; by spectrum count (1–4 spectra, 173–550 instances each) bs1 and bs16 differ by at most .008. **The model's scores do not depend on batch composition or padding.** The first suspect of decision 28 is ruled out.
    - So the .293 / .333 of the parity check does not come from the model or from batching. What differs between that script and `evaluate` is the **rank rule**: `train.listwise_loss` ranks the truth with a strict `>` (a negative with exactly the truth's score does not outrank it), while `scorer_parity.truth_rank` counts ties **against** the truth (`>=`). Scores leave the model as bf16 (autocast), and the score differences of up to 20 between two numerically equivalent paths imply score values large enough that bf16 spacing is several units. If the scores sit on a large offset (the listwise loss is invariant to one), many candidates share one bf16 value with the truth, and the strict rule counts every such tie as a win for the truth. That would inflate every logged validation MRR (all runs use the same rule) and would also make inference scores coarse.
    - Follow-up measurement (`matcher/score_resolution.py`, 300 clean and 300 hypothesis validation instances, no proxy set): the score offset and spread per instance; the share of instances where the truth ties with at least one negative; the MRR with ties for the truth (`>`, the logged rule), against the truth (`>=`), and split (expected rank); each for bf16 autocast (as trained and as `Scorer` runs) and for full fp32 inference of the same weights.
    - What follows from it, fixed now. (a) If the logged MRR is tie-inflated, the validation numbers of decisions 22 and 25 are restated with the split-tie rule and the selection of `mb_c27` is re-checked on the same rule from the saved `log.jsonl` only if that rule can be computed there (it cannot: the log holds the strict-rule value only), otherwise the selection stands as made, on the rule it was made under, and the caveat goes in the report. (b) The inference path is changed to the lowest-noise numerics the weights allow (fp32 head or fp32 model, chosen by this measurement alone, not by a proxy number), and a repeat of the validity check with a pre-stated rule (below) decides whether the gates are read again. (c) Rule for that repeat, fixed now: on the same 300 + 300 validation instances the fp32 `Scorer` path must reproduce the training-path MRR measured with the split-tie rule within .01, with at least 97% of truth ranks identical between the fp32 `Scorer` and the fp32 training forward path. (d) If it passes, G-R and G-X are read once more on `mb_c27/best.pt` with the new inference path and the same thresholds, and **both readings stay in this file**; the first (decision 26) is void as measured, not discarded.

30. **The cause: bf16 score ties; the logged validation MRR of every run is tie-inflated (job 374275, `manifests/score_resolution_mb_c27_n300.json`, `mb_c27/best.pt`, 300 + 300 validation instances). Written before the fix is built or run.**

    | | clean bf16 | clean fp32 | hypothesis bf16 | hypothesis fp32 |
    |---|---|---|---|---|
    | score mean per instance (median) | −175.3 | −176.6 | −180.2 | −180.5 |
    | score std within an instance (median) | 3.66 | 3.50 | 6.95 | 6.37 |
    | instances where the truth ties with ≥ 1 negative | **83.3%** | 1.0% | **78.7%** | 1.0% |
    | mean number of tied negatives | 4.8 | 0.01 | 3.5 | 0.01 |
    | MRR, ties for the truth (the logged rule, strict `>`) | **.523** | .270 | **.573** | .325 |
    | MRR, ties split (expected, random tie order) | **.383** | .269 | **.427** | .325 |
    | MRR, ties against the truth (`>=`) | .296 | .269 | .336 | .325 |

    - The listwise loss is invariant to a common offset, and the model's scores sit about 175 below zero with a spread of 3.5–7 inside an instance. bf16 spacing at 128–256 is 1.0, so most of the 64 candidates in an instance share a handful of values and the truth shares its value with 3.5–4.8 negatives on average. `train.listwise_loss` counts such ties as wins for the truth. **The logged validation scores (`mb_c27` .548 = mean of .522 and .574) are therefore not MRRs of the model; with ties split they are .383 / .427 (mean .405) on these 300 instances.** The same rule produced every `val` line of every run (decisions 22 and 25) and the "best" checkpoint choice inside each run; the M-B against M-A comparison and the claim that clean inputs did not move validation were made on that rule and are re-checked below.
    - Inference as run for the gates (`Scorer`, bf16 autocast) has the same coarse scores, and `eval_proxy.ranked` / `fuse` break ties by the input order (stable argsort): A0's order in G-R (which favours the matcher side of the fusion, and its matcher-only MRR), the CAT-set file order in G-X. **The gate readings of decision 26 are void as measured**, as decision 28 said.
    - **Full fp32 inference is not the fix**: it removes the ties but gives .269 / .325, below the tie-split bf16 numbers; the scores of the two numerics differ by a median of 4.3 (max 28.5), as large as the within-instance spread. The network was trained in bf16 and behaves like a different function in fp32. The model's own operating point is bf16 numerics.
    - **Fix, chosen by validation only (no proxy number).** Keep the bf16 network and resolve the output: `Matcher.head_mode` ∈ {`bf16` (as trained, default, behaviour unchanged), `fp32_last` (final Linear in fp32 from the bf16 hidden state), `fp32_all` (the whole scoring head in fp32)}. On the full 1,500 + 1,500 validation instances of `mb_c27`, tie-split MRR of the four modes (`bf16`, `fp32` network, `fp32_last`, `fp32_all`) is measured by `score_resolution.py`. Rule, fixed now: `bf16` and the fp32 network are excluded; the mode with the higher mean of clean and hypothesis MRR is the inference path, ties within .005 go to `fp32_last` (the smaller change). Consistency requirement on the chosen mode: a head that only resolves bf16 ties must keep every non-tied order, so its MRR lies between the bf16 reading with ties against the truth and the one with ties for the truth (± .005), and must be at least the tie-split bf16 value − .02; otherwise the fix is not a refinement and the readings stay void.
    - **Repeat of the validity check (rule replaces decision 29(c), whose fp32 premise failed):** `scorer_parity.py` with the chosen head mode in both paths, 300 + 300 instances: truth rank identical on ≥ 97%, |MRR training path − MRR `Scorer`| ≤ .01 (now meaningful: ties are gone), and the MRR of the chosen mode inside the consistency interval above. If it passes, G-R and G-X are read once more on `mb_c27/best.pt` with the chosen head mode and the thresholds of decision 25, and **both readings stay in this file**. The comparison with the logged strict-rule validation value is dropped (it is the defect).
    - **Selection re-check** (read-only, the same measurement, no proxy): the tie-split MRR of `ma_c27`, `mb_c27` (all checkpoints that exist: `best.pt`), and the current `best.pt` of the two resumed runs on the same 1,500 + 1,500 instances. If the M-B above M-A ordering or the choice of `mb_c27` as the gate checkpoint changes under the honest rule, the selection of decision 25 is reopened before any further proxy reading. The resumed runs' final readings stay a replication check.
    - What this does to the report: every validation number from the logs is labelled strict-tie (optimistic); honest ones are quoted with the split rule. A matcher whose honest validation MRR is about .4 over 64 hard candidates is a weaker ranker than the logs suggested, whatever the proxy says.

31. **Head mode chosen; honest validation numbers (jobs 374292 `mb_c27`, 374293 `ma_c27`; `manifests/score_resolution_n1500_{mb_c27,ma_c27}.json`; 1,500 + 1,500 validation instances each). Written before the second validity check is run.**

    | `mb_c27/best.pt` (step 108,000) | clean | hypothesis | mean |
    |---|---|---|---|
    | logged rule (ties for the truth), bf16 | .5225 | .5745 | .5485 |
    | bf16, ties split | .3755 | .4206 | .3981 |
    | bf16, ties against the truth | .2914 | .3291 | .3103 |
    | fp32 network | .2716 | .3240 | .2978 |
    | `fp32_last` (final Linear in fp32) | **.3870** | **.4330** | **.4100** |
    | `fp32_all` (scoring head in fp32) | .3867 | .4326 | .4097 |

    Share of instances where the truth tied with a negative: bf16 .819 / .793, fp32 head modes .011 / .011. Scores of the bf16 and `fp32_last` readings differ by a median of .68 and at most .71 (output rounding only); the fp32 network differs by a median of 4.2 (max 28.5).

    - **Head mode by the rule of decision 30: `fp32_last`** (`fp32_all` is within .0003 on the mean; ties within .005 go to `fp32_last`). The consistency requirement holds: .3870 lies in [.2914 − .005, .5225 + .005] and is above the tie-split value .3755 − .02; hypothesis .4330 in [.3291, .5745] and above .4206 − .02. The fix is a refinement of the bf16 order (it breaks the ties; it does not reorder anything else).
    - **Honest validation MRR of the gate checkpoint: .387 clean, .433 hypothesis (mean .410), not .548.** The logged .548 is the ties-for-truth reading of the same model.
    - M-A (`ma_c27/best.pt`, step 64,000) has far fewer ties (scores centred near 16, std 3.0): logged-rule .289 / .346 (its logged .317 is the mean), honest `fp32_last` .2635 / .3192 (mean .2913). **M-B above M-A holds under the honest rule (.410 against .291).** The resumed repeat and ablation (`mb_c28`, `mb_c27_notwins`, current `best.pt`) are measured by jobs 374294 and 374295; the selection of decision 25 is reopened only if one of them beats `mb_c27` under this rule by the margin of decision 22 (.02).
    - From here every inference call of the matcher uses `head_mode = "fp32_last"` (`Scorer(..., head_mode="fp32_last")`, now the value the evaluation and Kaggle stage pass explicitly; the class default stays `bf16` so a training run is unchanged). The validation numbers in the logs of every run stay labelled strict-tie (optimistic) in all reports.

32. **Validity check v2 (head mode `fp32_last`, job 374303, `manifests/parity_v2_mb_c27_fp32_last.json`) FAILS its rule on one of three conditions; selection re-check passes. Written before the next check runs.**

    | set | MRR, training path | MRR, `Scorer` path | truth rank identical (needs ≥ 97%) | consistent with the bf16 reading |
    |---|---|---|---|---|
    | clean (300) | .3884 | .3840 | **94.3%** | yes |
    | hypothesis (300) | .4307 | .4325 | **93.7%** | yes |

    The MRR condition (|Δ| ≤ .01) and the consistency condition hold; rank identity does not. By the rules of decisions 30 and 28 the gate readings stay void and **no re-read is made on this check**. Ties are gone (1% of instances), so the 6% of instances with a different truth rank are genuine score differences (max abs score difference 19.5 / 10.2 on single candidates), not tie noise.
    - Hypothesis, to be tested and not assumed: the two paths do not feed the model the same thing. `Scorer.pick_spectra` puts core-adduct spectra first, while the training instance keeps the sampler's random order, and `SpecEncoder` / `DreamsSpecEncoder` add a **spectrum-position embedding** (`sidx`), so the score depends on the order of an instance's spectra (training draws the order at random, so the model is only approximately order-invariant). bf16 shape differences (batch of 1 against chunks of the candidates, different padding) add numerical noise on top. Instances with one spectrum have no order and should agree almost exactly.
    - **Check v3 (declared now, `scorer_parity.py --match-order`, same 300 + 300 instances, `fp32_last`):** (i) *plumbing*, gated: `Scorer.score(..., reorder=False)` receives the spectra in the instance's own order; rule unchanged from v2 (truth rank identical on ≥ 97% per set, |ΔMRR| ≤ .01, consistent with the bf16 reading). (ii) *order sensitivity*, reported and not gated: rank identity and MRR of the default `Scorer` (core adducts first) against the training path, broken down by number of spectra (1, 2, 3, 4+), so the order effect and the numerical noise are separated. **If (i) passes**, G-R and G-X are read once more on `mb_c27/best.pt` with `head_mode = "fp32_last"` and the `Scorer`'s production spectrum order, with the thresholds of decision 25; both readings stay in this file; the order sensitivity measured in (ii) is quoted next to them. **If (i) fails**, the gate readings stay void for good, Part M closes without a valid gate reading, the report says that the first readings (decision 26) are indicative only and why, and nothing further is spent on the matcher.
    - **Selection re-check** (jobs 374294, 374295; `manifests/score_resolution_n1500_mb_c28_step68000.json`, `…_mb_c27_notwins_step72000.json`; `best.pt` of the two resumed runs as it stood at the time of the jobs): honest `fp32_last` MRR, clean / hypothesis / mean: `mb_c28` .3066 / .3647 / **.3357** (step 68,000), `mb_c27_notwins` .3282 / .3783 / **.3533** (step 72,000), against `mb_c27` .3870 / .4330 / **.4100**. The ties-for-truth readings of the same checkpoints are .3240 / .3838 and .3619 / .4181 (ties 31% and 62%), so the tie inflation differs by run (M-B seed 27: 82%; seed 28: 32%; no twins: 62%; M-A: 60% on clean). **`mb_c27` stays the gate checkpoint**: it leads both by more than .02 under the honest rule (.057 and .074), and M-B stays above M-A (.291). Both resumed runs are still training, so these are intermediate checkpoints; their final readings remain replication checks.

33. **Validity check v3 PASSES (job 374304, `manifests/parity_v3_mb_c27_fp32_last.json`); the gates are read once more. Written before the read.**

    - Gated reading (spectra in the instance's own order, `fp32_last`, 300 + 300 instances): truth rank identical on **100%** (clean) and **99.7%** (hypothesis); MRR training path / `Scorer` .3884 / .3884 and .4307 / .4313 (|Δ| ≤ .001); largest score difference on any candidate .033 / .049; consistent with the bf16 reading (inside the tie interval and above the tie-split value − .02). All three conditions of decision 32 (i) hold. **The inference path (features, `Scorer`, head mode) is the training path; the defect of decision 28 was the validity check's own ordering of spectra, on top of the bf16 output ties of decision 30.**
    - Reported, not gated (decision 32 (ii)): the default `Scorer` order (core adducts first) against the training order, truth-rank identity by number of spectra: 1 spectrum 100% / 99%, 2 spectra 98% / 100%, 3 spectra 93% / 96%, 4 or more 85% / 80% (clean / hypothesis); with the training order every group is 100% (hypothesis, 1 spectrum, 99%). MRR with the default order .3840 / .4325 against .3884 / .4307: the order moves individual ranks (the spectrum-index embedding makes the score depend on the order of an instance's spectra) but not the mean, which is a property of the model, worth reporting; it adds noise to the proxy readings of queries with several spectra, not bias that I can measure here.
    - **Gate re-read (the second and last): `mb_c27/best.pt`, `head_mode = fp32_last`, `Scorer` production spectrum order, `eval_proxy.py --head-mode fp32_last`; jobs on the same Q4 runs and CAT sets as decision 26; thresholds, weights {.5, 1, 2}, bootstrap (1,000 resamples, seed 27) and the rules of decision 25 unchanged.** Both readings (decision 26, bf16 / ties by input order, void as measured; and this one) stay in the file; **this re-read is final**. If G-R and G-X both fail here, EXP027 ends at Part M exactly as decision 26 stated; if either passes, Part I proceeds for that arm only after the other checks of the plan (P-GATE for Arm X; replication check of `mb_c28` / `mb_c27_notwins` at their final steps; a stage and detector that do not exist yet), and the margin has to survive the order sensitivity above.

34. **FINAL gate readings: G-R and G-X both FAIL; EXP027 ends at Part M (jobs 374348 CAT2 + ABS, 374349 NPX; `manifests/gate_final_mb_c27_fp32_last_{cat2abs,npx}.json`; `mb_c27/best.pt` step 108,000, `head_mode = fp32_last`, production spectrum order; thresholds of decision 25).** This is the reading declared final in decision 33; the first reading (decision 26) is kept above, void as measured.

    G-R (reorder A0's 25 by F(w) = RRF 1/(60+rank_A0) + w/(60+rank_matcher); w chosen once on CAT2 = **.5**, again the least harmful):

    | set | A0 MRR@25 | matcher-only MRR@25 | F(.5) delta [interval] | F(1) | F(2) | decision 26 (void), F(.5) |
    |---|---|---|---|---|---|---|
    | CAT2 (224 q) | .7756 | .3385 | **−.1621** [−.2129, −.1124] | −.2288 | −.3082 | −.1430 |
    | CAT2 SHADOW (timsTOF) | .7838 | .3548 | −.1588 [−.2121, −.1036] | −.2182 | −.3104 | −.1342 |
    | CAT2 BENCH (Orbitrap) | .7675 | .3221 | −.1655 [−.2200, −.1128] | −.2394 | −.3059 | −.1517 |
    | ABS (97 q) | 0 | 0 | 0 (A0 has no truth in its 25) | | | 0 |
    | NPX (250 q) | .9428 | .1531 | **−.2866** [−.3290, −.2450] | −.4652 | −.6363 | −.2599 |

    Core adduct group (the only CAT2 group with 20 or more queries): −.1621 [−.2129, −.1124], significantly worse. **G-R fails on every line**: required CAT2 delta ≥ +.020 with the interval above 0 (got −.162, interval entirely below 0), no group significantly worse (the core group is), NPX ≥ −.010 (got −.287). The loss grows with w in both instrument halves.

    G-X (matcher order over the preselected CAT set, queries whose truth is in the CAT set):

    | set | queries | matcher over CAT set | Mirror over CAT set | matcher − Mirror [interval] | decision 26 (void) |
    |---|---|---|---|---|---|
    | CAT2 | 224 | **.6354** | .8242 | **−.1887** [−.2585, −.1226] | −.1769 |
    | NPX | 243 | **.1686** | .8417 | −.6731 [−.7164, −.6235] | −.6671 |

    (All queries with a CAT set: CAT2 .4908 against .6366, NPX .1672 against .8348; matcher over CAT set + A0's 25: CAT2 .2584, NPX .0810.) Needed: ≥ .25 and ≥ Mirror + .05. CAT2 clears the level and misses the margin by .24; NPX misses both.

    **Consequence, per the plan rule fixed before any score ("Both fail → EXP027 ends at Part M").** There is no Arm R, no Arm X, no detector, no P-GATE and no S2 / S3 arm submission. Submissions used: **3 of 8** (S1 × 2, MIRROR-W2). The matcher (`mb_c27`) and the proxy (NPX / CAT2 / ABS, truth-in-CAT-set rates, parity with the official scorer) are kept as assets. The resumed repeat and ablation (jobs 374008, 374009) finish on their own; each is scored once on the proxy sets with `fp32_last` as a replication check (decision 25), which cannot change this outcome. What the number says about the matcher: honest fold-0 validation MRR .410 over 64 hard candidates (decision 31) against A0's .776 over 25 on CAT2, so a cross-encoder of this size, trained 6.2 H100-hours on `train.parquet` (about 2.4 M spectra, 272 k identities) from DreaMS initialisation, does not add to A0's order and does not beat the Mirror as a retriever of the CAT set. This is a statement about this model and this budget, not about the class of method.

35. **Replication readings of the completed repeat and ablation (written before they are read).** Both resumed runs finished all 120,000 steps with 0 skipped non-finite steps (`mb_c28`: logged best .3829 at step 116,000, 4.44 h in the resumed segment, `best.pt` sha256 `484b9b2d…fd0d`; `mb_c27_notwins`: logged best .4092 at step 108,000, 4.26 h, `0015225…af97d`; `hours` in a resumed run's manifest is that segment only, the first segments were 2.67 h and 2.62 h). Logged scores use the tie-inflated rule and are not comparable with `mb_c27`'s .5485 beyond ordering.

    Decision 25 fixes the use: each checkpoint is scored **once** on the proxy sets (CAT2 + ABS, NPX; G-R and G-X) as a replication check, and nothing read here can change the gate outcome of decision 34 or the choice of `mb_c27`. Exact specification: final `best.pt` of each run, `head_mode = fp32_last`, production spectrum order, the same Q4 runs and CAT sets, `eval_proxy.py` unchanged, w chosen on CAT2 / NPX by the same rule. Honest validation (1,500 + 1,500, `score_resolution.py`, tie-split and fp32 head) is measured for both as well. The no-twins run's validation set contains no twin negatives (decision 25), so its validation number is not comparable with the others'; its proxy reading is. Reporting rule: report each as measured, in the same table as `mb_c27`; if either gate would have passed for a replicate, say so as a seed-dependence risk of the verdict and do not act on it (the verdict is decision 34's); a replicate clearly below `mb_c27` is reported as seed variance, not as a result about the twin negatives, since the repeat and ablation share one training history each and differ in one factor only in name.

36. **MIRROR-W2 reading (Part F): public .478 (submission 57921943, `menoobedrosian/exp027-a0-mw2` v1, read 2026-11-03).** A0 is .477, so the change is +.001. Rules of decision 27, applied as written: public ≥ .477 → MIRROR-W2 is **listed in `docs/FINAL_CANDIDATES.md` as the aggressive-pick candidate**; it is **not the base** (never, by PLAN §6) and nothing about A0's standing changes. The public split is a fraction of the hidden test set and A0's .477 is a single score: a difference of .001 is at most a fraction of one molecule at this resolution, so this reading says only that adding the Mirror at weight 2 on top of A0 did **not hurt** the public score, not that it helped. No weight was changed after the score (none will be); the dose-response on B0 (.464 / .466 / .471 for weights .5 / 1 / 2; BENCH POOL loss growing with weight) is unchanged context. Submissions used: 3 of 8 (S1 × 2, MIRROR-W2); 5 left, none planned (the plan's S2 / S3 and reserve belong to arms that do not exist). Kaggle GPU quota: 7,251 of 21,600 s used after the commit run (refresh 2026-11-07 00:00 UTC).

37. **Replication readings, as measured (2026-11-03; jobs 374382–374386 ran 10:15–10:31 UTC, far ahead of the cluster's 2026-11-04 estimate; `CASMI_Experiment_027/runs/replicates/`).** Read once each under decision 35's specification (final `best.pt`, `fp32_last`, production order, w chosen by the same rule: w* = .5 on both). Nothing changes: decision 34 stands and `mb_c27` stays the gate checkpoint.

    | run (final step) | CAT2 matcher alone | G-R CAT2 Δ at w .5 [CI] (w 1 / w 2) | G-R NPX Δ [CI] | G-X CAT2 matcher vs Mirror (.8242) | G-X NPX matcher vs Mirror (.8417) | honest validation clean / hyp / mean |
    |---|---|---|---|---|---|---|
    | `mb_c27` (108,000), decision 34 | .3385 | −.1621 [−.2129, −.1124] (−.2288 / −.3082) | −.2866 [−.3290, −.2450] | .6354 (−.1887) | .1686 (−.6731) | .3870 / .4330 / .4100 |
    | `mb_c28` (116,000) | .2674 | −.1582 [−.2112, −.1072] (−.2533 / −.3597) | −.3032 [−.3413, −.2624] | .6211 (−.2030 [−.2668, −.1363]) | .1721 (−.6696 [−.7123, −.6208]) | .3413 / .3912 / .3663 |
    | `mb_c27_notwins` (108,000) | .2675 | −.1829 [−.2420, −.1265] (−.2600 / −.3595) | −.3306 [−.3701, −.2932] | .6141 (−.2100 [−.2794, −.1418]) | .1521 (−.6896 [−.7310, −.6445]) | .3446 / .4012 / .3729 (no twin negatives in its validation set: not comparable) |

    **Outcome: both replicates fail G-R and G-X on every line, in the same direction and about the same size as `mb_c27`** (core adduct group significantly worse in both; every weight worse than A0). No replicate would have passed either gate, so there is no seed-dependence risk to report for the verdict. Reading under the rule of decision 35: the replicates are within seed variance of the gate checkpoint on the proxy (G-R −.158 / −.183 against −.162; G-X .621 / .614 against .635); the honest validation scores of both completed runs rose from their intermediate readings (`mb_c28` .3357 → .3663, `mb_c27_notwins` .3533 → .3729) and remain below `mb_c27` (.4100) by .044 and .037, so the selection of decision 25 and its margin rule (.02) hold at the final checkpoints as well. The no-twins run is **not** read as a result about twin negatives (one training history, one seed). Tie share of the bf16 head at the final checkpoints (clean / hyp): `mb_c28` .30 / .23, `mb_c27_notwins` .59 / .49 (`mb_c27` .82 / .79), so the logged validation scores of these runs are inflated by different amounts, as decision 31 noted.
