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
    - H_out = **.013** (Mirror-ordered same-formula CAT structures beyond A0's 25, no A0 row kept). ≥ .008 → **P3: Arm X eligible**. About 1.7 public molecules at rank 1 (.0077 each);
      it is a floor for the credit a perfect re-ranker could add only in the sense that it already came from a weak ordering, not a ceiling.
    - **P1 does not fire** (needs both below threshold): Part M continues, with both arms. `manifests/decision.json["P"]` written.
    - Fail-closed check: both probes started from an all-`C` file, so .440 and .013 are results, not a fall-back (a failed cell reads .000). P-CAT-FWD > 0 also shows the stage ran on Kaggle
      and produced credited structures within the budget.
    - Not read from these two numbers: how H_in splits between ranks 2–5 and 6–25 (that is what the cross-encoder's G-R gate measures), and how much of H_out the cross-encoder can reach
      beyond the Mirror order (G-X). Both probes use the public split only; the hidden-split credit may differ.
