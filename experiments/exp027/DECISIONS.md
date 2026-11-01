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
