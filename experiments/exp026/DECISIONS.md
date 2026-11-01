# EXP026 decisions and deviations

Every entry is written before the score it concerns is read. Format: date, decision, reason.

## 2026-11-01 — readings of PLAN.md Part A0 fixed before any pre-test score exists

1. **"In-set MRR" in rule A0.4 means MRR@25** (the competition metric: 1/rank if the truth is in the top 25, else 0) over the
   molecules whose truth is in the scored set at set size 100. This is the stricter reading (uncapped MRR is always ≥ MRR@25).
   Uncapped MRR is reported next to it and never used for the rule. Random-order MRR@25 at set size 100 is 3.816/100 = .038;
   at set size 40 it is .095.
2. **"Truth in the scored set"** = the truth's official key is found among the eligible (`FLAG_ELIG`) universe rows of the ±10 ppm
   window of the median neutral mass with a formula inside the molecule's hypotheses. The truth is never added from the label
   SMILES when the universe has no such row (those molecules count as "truth not retrievable" and are reported separately).
3. **Decoys:** same-formula (union of the k ≤ 3 hypotheses), eligible universe rows, shuffled with a per-molecule seed
   `default_rng([26, index in the sorted sample])`, truth key excluded, first 99 distinct official keys kept (all if fewer).
   The set is the truth plus those decoys. The 40-subsample is the truth plus the first 39 decoys of the same shuffle; z-scores are
   recomputed inside each subset.
4. **"Full same-formula set"**: scoring every same-formula structure does not fit the 1 H100-hour budget (median set 875). The
   full-set row is therefore reported only for molecules whose whole eligible same-formula set has ≤ 100 members (the scored set
   is then the full set); the number of such molecules and the per-molecule set size are in `manifests/pretest.json`.
5. **Formula hypotheses** use the frozen EXP020 formula model (`experiments/exp020/manifests/formula_score_T.json`) through
   `stage/noh_stage.py::formula_scores`. The engine-list votes (`v_PC`, `v_ENG`, `v_BASE`) come from the SHADOW stage dump of the
   R lineage (`CASMI_Experiment_018/runs/shadow_f3/exp017_stage_dump.pkl`), label-free; A0's own dump on SHADOW does not exist.
6. **Scorer** = A3 MIR: Mirror v2 runner on the native adducts, up to 4 spectra per molecule (adduct priority then spectrum order),
   mean over covered spectra, final = z(Mirror) + 0.5·z(prior), prior = `pop` (log1p SID + log1p PMID) + 1.0 for COCONUT / LOTUS /
   NPAtlas membership. Mirror-only and prior-only orders are also written. A molecule with no Mirror-scorable spectrum gets the
   prior order and is counted separately in the report.
7. **Nothing is tuned on SHADOW.** One implementation repair per failure mode.

## 2026-11-01 — added before the Mirror job ran (no pre-test score exists yet; phase 1 only counted candidate sets)

8. **The A0.4 reading is taken on the molecules whose scored set has exactly 100 members** (truth + 99 decoys), because the rule says
   "at set size 100". Molecules whose whole eligible same-formula set is smaller are easier and are reported separately
   ("all in-set", and the full-set row of decision 4); they never enter the rule. The rule is applied mechanically by
   `scripts/a0_pretest_report.py` (MRR@25 of the final MIR order, size-100 molecules, < .10 → demoted) and written to
   `manifests/decision.json`.
9. Phase 1 (`a0_pretest_sets.py`, job 371475, 8 s) produced: 264 scored sets, 29 molecules with the truth formula outside the
   hypotheses, 7 with the truth not retrievable in the universe window, 378 Mirror items, 37,800 candidate scorings. These counts
   involve no ranker score.

## 2026-11-01 — Part D (DISTINCT) rule details fixed before any D1 number exists

10. **Collision rule on BENCH (D1).** A collision group = molecules whose rank-1 official key coincides. The owner is the member with the strictly highest
    `lib_max` (BASE[2] of the stage dump) provided its gap to the second-highest member is ≥ .10; otherwise the group is unresolved and left unchanged ("ties keep the
    base's order"). Every non-owner member swaps ranks 1 and 2 (the shared structure drops to rank 2, its rank-2 candidate becomes rank 1); one pass, no second-order
    collisions. The neural margin and fragment agreement do not exist in B0's BENCH dumps (A0's neural layer has no BENCH run), so D1 measures the library-evidence
    version only; this is stated in the report.
11. **"No stratum or adduct group significantly worse"** = for every BENCH stratum and every adduct group with ≥ 20 molecules, the 95% paired bootstrap interval
    (1,000 resamples over molecules, seed 26) of ΔMRR@25 is not entirely below 0. D1 passes if overall ΔMRR@25 ≥ 0 and no group is significantly worse.

## 2026-11-01 — Part C (SIB) network and calibration details fixed before any SIB number exists

12. **Modified cosine** (`stage/netlib.py`): peaks ≥ 1% of the base peak, precursor window ±1.5 Da removed, at most the 100 most intense peaks, √intensity, L2-normalised; greedy
    one-to-one matching by descending product; tolerance max(0.01 Da, 10 ppm · m/z); a peak matches directly or after the precursor-m/z shift between the two spectra.
    n_match = matched pairs. Within polarity, any adduct pair (as PLAN.md C1). A molecule–molecule edge comes from the best spectrum pair: (cos ≥ τ_c and n_match ≥ 5) **or**
    (|Δ neutral mass| equals a transformation-table entry within 5 ppm and cos ≥ τ_c / 2).
13. **Transformation table** (`stage/transformations.json`): the formula deltas of EXP023 `genlib` EDITS v1.0 + v1.1 (both signs) plus CH2, C2H4, C3H6 (alkyl), C2H2O, C3H4O,
    C4H6O (acyl), SO2 (sulfonyl), Cl−H, Br−H, F−H (halogen), O, H2, H2O. Fixed now; no entries added after a score.
14. **τ_c** = the smallest value of the grid {.5, .6, .7, .8, .9} for which (a) BENCH edge precision ≥ .6 (share of molecule edges whose two truths have Morgan r2 / 2048 Tanimoto ≥ .5)
    and (b) at most 10% of the visible fixture's molecules have ≥ 1 edge. If no grid value passes both, SIB is stopped before S3 (no usable network) and that is the result. One read of each
    instrument; recorded in `manifests/sib_thresholds.json`.
15. **Anchors** = molecules whose A0 rank-1 has `lib_max` ≥ .9. A0's neural margin and fragment-check agreement have no BENCH run, so no threshold for them can be calibrated to
    precision ≥ .9; they are not used. Anchor precision of the `lib_max` rule is read once on B0's BENCH lists and recorded (no threshold change after).

## 2026-11-01 — Part C gate read (job 371489; netlib verified against a naive reference first, tests/test_netlib.py)

16. **Result of the pre-registered Part C gates (read once):** no τ_c in {.5, .6, .7, .8, .9} passes. BENCH edge precision is .090 / .148 / .222 / .307 / .393 and the visible
    connected share is .613 / .435 / .300 / .200 / .125 (τ_c = .5 … .9); the best value (.9) fails both limits (precision < .6, share > .10). The `lib_max` ≥ .9 anchor rule has BENCH
    precision .431 (31 of 72), far below the plan's .9. By DECISIONS items 14 and 15 and PLAN.md C1/C2: **SIB is stopped before S3 — no usable network and no anchor rule that
    meets the precision target.** Nothing is retuned. P-NET-A0 and P-SIB have no defined τ_c and are not run; the SIB-dependent arms (A0+NC+SIB, A0+SIB) are dropped.
    The user may relax the gate; that is the user's decision (STATUS.md).
17. **P-COLL is demoted to a filler.** D1 failed (ΔMRR@25 −.0009), so D3 ("D1 passes and P-COLL ≤ .01") cannot fire whatever P-COLL reads; a probe would change no decision.
    It runs only if a submission slot and Kaggle quota remain after the NC arms.

## 2026-11-01 — Part A engineering decisions (written before any NC probe score exists)

18. **Row fill.** An NC row is: the first 20 distinct NC-order structures, then A0's own top 5 (distinct by official key), then A0's ranks 6+ in A0's order until the row has 25 distinct structures.
    PLAN.md A4 says "NC order slots 1–20, then A0's own top 5"; it is silent when the NC list has fewer than 20 members (small catalogue sets). Filling from A0's own list can only keep credit A0 already
    earned on that row; it never adds a non-catalogue candidate.
19. **Preselection above N_max.** Rows beyond N_max = 300 are cut by prior only for the compliant MIR scorer (no FPNet logits), and by z(fingerprint) + 1.0 · z(prior) for the FPM scorer (EXP020 b3_preselect).
    PLAN.md A2 says "fingerprint + prior"; the v3 FPNet logits are not eligible (EXP026_IDEAS §4), so the compliant arm must not depend on them. The prior-only cut applies only to sets larger than 300.
20. **NC molecule set.** A molecule is NC when none of its spectra has adduct `[M+H]+` or `[M-H]-` and the neutral masses implied by all its spectra agree with their median within 10 ppm; molecules that fail
    the numeric check are logged in the receipt and left to A0 (PLAN.md A1).
21. **Mirror inputs for the stage** are at most 4 spectra per molecule by adduct priority (EXP025 frozen); the NC stage runs with `forward=True` always; A0's dump (BASE / PC / ENG) is written by the notebook with
    `EXP025_DUMP=1` set in the driver before the pipeline cell (the dump code is A0's own, observer-only; the frozen pipeline blob is unchanged).

## 2026-11-01 — A0.4 verdict (SHADOW pre-test, jobs 371475 + 371476; `reports/SHADOW_PRETEST.md`)

22. **A0.4 fired: MIR MRR@25 at set size 100 = .088 (95% CI .062–.116, n = 264 molecules) < .10 → NC-RET demoted.** Applied mechanically by `a0_pretest_report.py` under items 1 and 8.
    Context that does not change the branch: 128 of the 264 in-set molecules have no Mirror-scorable spectrum (only `[M-2H2O+H]+`, `[M-H2O-H]-` or `[M+CH2O2-H]-`) and get the prior order, which is at random level on
    SHADOW's PubChem decoys (prior-only MRR@25 .038 = random); on the 136 Mirror-covered molecules the Mirror alone reaches .148 and the final order .137 (random .038). The hidden catalogue sets differ from
    SHADOW (median 40 same-formula catalogue structures), so this is a prior for the probes, not a verdict.
23. **Branch taken (PLAN.md A0.4):** Parts C and D first (done: C gate fails, D1 fails — items 16, 17 and `reports/D1_DISTINCT.md`); S1 = P-NET-A0, P-COLL, P-NC-A0 becomes **P-NC-A0 alone** (P-NET-A0 has no τ_c, P-COLL is a filler);
    the NC stage (Part A) is built afterwards because 36 days remain before 2026-12-07 (≥ 10 required). The B-rules then apply unchanged; P-NC-MIR / P-NC-FPM follow after the A6 rehearsals. P-NC-A0 needs no stage, so it
    is built and submitted first.

## 2026-11-01 — implementation failure found by the 48-slice rehearsal (one repair for this failure mode)

24. **Failure:** the NC cell called `find(...)`, a function that is local to the A0 guard cell, not a driver global; the rehearsal (job 371505, A0 pipeline completed in 36.6 min) died with `NameError` at the cell.
    The fast-path commit run and the fast-path proof cannot reach that cell, so the **P-NC-A0 v1 kernel (submission 57853274, notebook sha 644cb444…) contains the same fault and its hidden rerun is expected to fail
    at the NC cell** (the cell raises before touching `submission.csv`). It is not read as a result. **Repair (the one for this mode):** the cell defines its own `_nc_find` with the frozen pipeline's lookup; all four calls
    use it; nothing else changed. Verified by replaying the cell verbatim on the finished rehearsal run (jobs 371519: NCM, FULL arm, 16 NC molecules all scored in 57 s, 32 other rows byte-identical; 371520: the three probe
    notebooks). Process change: no kernel is pushed for a scored run before its cell has been replayed on a finished run directory, and one full local run of a probe notebook (receipt and merge cells included) has passed.

## 2026-11-01 — Part B application and the hidden-output check (written before any NC probe score exists)

25. `scripts/decide.py` applies PLAN.md B1–B6 verbatim (B1 / B2 / B5 are exclusive in that order; B6 is independent) and writes `manifests/decision.json["B"]`. It is the only place the rules are applied.
26. **Hidden-output check.** The competition API exposes no file size and no receipt for a hidden rerun (the submission listing has date, description, status, scores only). The checks that exist are: the commit-run receipt,
    the fast-path proofs, the full local 48-slice rehearsal with the merged receipt, and the placeholder-first write (a killed stage leaves exactly the P-NC-A0 file). Consequence for reading: a probe score equal to
    P-NC-A0's within rounding cannot separate "stage fell back" from "the NC rows earned the same"; P-NC-MIR / P-NC-FPM put A0's top 5 at slots 21–25, so a working stage differs from P-NC-A0 unless A0 earned nothing on the
    no-core molecules. Such an equality is recorded as "no credit change or fall-back, not distinguishable"; there is no score-based retry.
27. **Timing / memory rehearsal slice.** PLAN.md names "one BENCH NH4_WL + OTHER slice (467 molecules)", which is not reproducible from the repository; the rehearsal uses all BENCH molecules of adduct group
    `waterloss_only` + `v7_other` (500 molecules; larger than 467, so stricter) with the job's memory capped at 29 GB.
28. **Slice rehearsal 371541 failed in A0's own health check; NC stage replayed on its run dir (2026-11-01, written before the replay result; no score involved).** A0 pipeline on the 500-molecule slice: all A0 stages completed
    (82.5 min to the execution receipt, 4,915 s total at the stage dump; max RSS 9.43 GB, cgroup memory.peak 16.02 GB including page cache, oom_kill 0 under the 29 GB cap), then A0's cell 59 raised
    `EXP025 health: a forward-model stage returned no non-null scores`: the slice has no molecule GLACIER can score ("v29 GLACIER [M+H]+ only: molecules 0 of 500"; ICE scored 41). This is a property of the slice (adduct groups
    waterloss_only + v7_other), not of A0 or the NC cell; the NC cell is after cell 59 and never ran. No repair of A0's stages (they stay untouched). The measurement that was wanted (NC stage time and memory at 500 molecules)
    is taken by `replay_nc_cell.py` on this finished run dir (the stage dump was written before the raise), NCM notebook, `--mem=29G`, job limit 3 h. Reading: NC stage seconds, peak memory, molecules scored/failed open, byte
    identity of non-NC rows. A0's own timing is the 82.5 min above; an end-to-end 500-molecule run with a GLACIER-eligible mix is not repeated (the hidden run of A0 itself is established by its public score).
29. **Part B applied (2026-11-01, after the three probe scores; rules and `decide.py` were fixed before any score).** Public scores: P-NC-A0 v2 (57856386) .007, P-NC-MIR (57856491) .007, P-NC-FPM (57856767) .007; the first
    P-NC-A0 (57853274, NameError cell) .477 = A0's unmasked file (the stage cell fails open: it is not a probe reading, and it shows that the hidden rerun took the full path and that a failing stage cell leaves A0's output).
    `decide.py --nc-a0 .007 --nc-mir .007 --nc-fpm .007` -> **B1 kill fires** (max(MIR, FPM) = .007 < .008); B2, B5, B6 do not. Action fixed in advance: NC-RET is dead, no NC arm, no NC-CAT+ variant (B5 only), Parts C and D
    already negative. `manifests/decision.json["B"]`.
    **What the reading can and cannot say (DECISIONS 26 applies; no file size or receipt exists for a hidden rerun).** (a) A0's own rows on the no-core molecules earn .007 on the public split (1.5% of .477; about 0.9 of a
    rank-1 public molecule at .0077; credit, not a count). (b) Both NC arms equal it to three decimals. The probe masking took effect in all three kernels (.477 -> .007), so the NC cell ran at least to the placeholder-first write;
    whether the stage itself ran at the hidden rerun is not observable. If it fell back, `apply_arm` leaves A0's rows and the arms are P-NC-A0 by construction; if it ran, the NC rows earned the same credit as A0's rows within
    rounding. (c) Label-free local descriptive check (`scripts/nc_overlap.py` -> `manifests/nc_overlap_slice500.json`, 500-molecule replay, no labels, nothing tuned): the NC row's rank-1 equals A0's rank-1 for 7.8% of molecules, A0's rank-1 sits at slots 21-25 of the
    NC row for 61.6%, mean top-25 overlap .444. A working stage therefore usually changes the credit of an A0 hit; two exactly equal scores make a hidden fall-back less unlikely than coincidence, and I cannot tell the two
    apart. Per DECISIONS 26 there is no score-based retry; B1 stands as the recorded outcome and this limit is written into the report and STATUS.md for the user, who may order one diagnostic submission.
    **Not run, and why:** NC-CAT+ (B5 only); P-NET-A0 / P-SIB / SIB arms (Part C gate failed, DECISIONS 14-16); DISTINCT arm and P-COLL (D1 failed; P-COLL was filler and no rule could depend on it); MIRROR-W2 filler (reserve
    item, not in START_AGENT's done list, needs a new arm on A0's E006 overlay, and "no change to A0's own stages" is out of scope: it is the first EXP027 item instead).
