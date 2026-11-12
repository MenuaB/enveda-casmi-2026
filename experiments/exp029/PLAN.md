# EXP029 — refresh the base to the .487 public frontier (external spectral libraries + the 80-epoch scorer); verify the ".500" page claims verbatim

Planned 2026-11-12 on branch `exp/029-frontier-refresh-20261112` (worktree `wt-exp029`, from
`exp/028-denovo-generation` at 732e742, with `exp/027-credited-half-matcher` merged at f49949c so the
EXP027 and EXP028 records sit on one branch). Four and a half weeks left (team merge Dec 7, deadline
Dec 14 23:59 UTC). Every rule, bar and budget below is fixed before any score is read. Planning session:
no code run, no GPU job, no Kaggle version, no submission.

## 0. Why

- **Base:** A0 (`exp025-a0` v2, public **.477**), busyaprime's .477 notebook reproduced with
  packaging-only deviations, unchanged since Oct 29. Fallback B0 (.463). Aggressive candidate
  MIRROR-W2 (.478, +.001 on A0, not resolvable). EXP026–028 (Oct 31 – Nov 12, about 130 H100-hours)
  produced no candidate, and nobody surveyed the leaderboard in those two weeks.
- **The leaderboard moved** (survey 2026-11-12, Kaggle API, `docs/COMMUNITY_INSIGHTS.md` CI-046 to be
  written by the executor from `manifests/frontier_survey.json`):

  | Position | Public |
  |---|---:|
  | Rank 1 | .540 |
  | Rank 5 | .510 |
  | Rank 20 | .497 |
  | Rank 50 | .490 |
  | Ranks 100 and 200 | .487 |
  | Our best (MIRROR-W2 .478) | about rank 1,400 of 5,177 |

  14 teams are at .500 or above, 675 at .487 or above, 1,403 above .477.
- **The frontier notebook:** `alexchilton/casmi26-lb-0-487-peaks-to-structures-scorer` (221 votes,
  last run 2026-11-10, submission 58185447 = .487 stated on its page). Its code cells are
  byte-identical to `guhongbin/casmi26-v589-alex0484-extlib` (.484): popwenman's Gold Apex V22
  (zz3t3rn41's Version 22 plus romanrozen's timsTOF mass-accuracy prior, `V8 = 'MASS'`; `POP_W`,
  `SPEC_W` .12; InChIKey14 dedup; tail slot; fragment check on the V2 order; the same frozen 0.465
  pipeline, helper modules and leader-safe consensus A0 runs) plus ozertuu's external-library rank-1
  overlay: a measured reference spectrum within 10 ppm + .002 Da, cosine ≥ `TAU` .80, ≥ `K_PEAKS` 4
  matched peaks, promotes its structure to rank 1 unless the pipeline's own library match is already
  ≥ `LIB_TAU` .90. The libraries are `takumuhata/casmi26-extlib` ("GNPS + MassBank + MoNA merged";
  dataset licence CC0-1.0, description empty, 1 vote) and
  `samartalwar/casmi-2026-spectral-library-massbankharmonized` (139,744 MassBank spectra, 20,204
  structures; dataset licence CC-BY-NC-SA-4.0, per-record `license` column preserved, ND records
  excluded; 648 CASMI 2012/2016 rows flagged `is_casmi_subset` are dropped by the code); about
  324,884 reference spectra in all. The .484 → .487 step is two input changes made at once:
  `popwenman/casmi26-scorer-train-v80` attached as a kernel source (sanpier's Apache-2.0 training kit
  run verbatim on train.parquet with epochs 16 → 80, `external_paths=[]`; the pipeline picks up its
  `final_model.pt` + `config_used.json` through `_swap_to_ours`) and the LOTUS vacant-slot backfill
  dataset left off. The author has not measured which change carries the .003.
- **Why a reproduction first.** The two largest gains of this project were frontier reproductions
  (EXP024 +.024, EXP025 +.014); every own-model lever since (NOH, NC, SIB, matcher, generator) read at
  or below the base. A0 reproduced its source exactly on our packaging, so the same protocol is the
  highest-expectation step available: +.010 is more than every EXP026–028 lever's ceiling combined.
- **The ".500" pages** (`ozertuu/0-500-casmi26-dual-neural-physical-isomer`,
  `wenbodai/casmi26-apex-0500-probe`, 0–10 votes, run Nov 10–12) are the .487 code with knobs
  (`NP_PROMO_MARGIN` .040 / .048, V8 variants, a dual-neural z-average). Alexchilton's own
  "what did not work" table shows this lineage's page claims re-running .004–.010 lower on another
  account (heliosli .478 → .468, zz3t3rn41 .481 → .477 / .474, ozertuu .482 → .478) and `V8 = 'RR'` /
  `'BOTH'` at −.020. **A page claim counts only after a verbatim run on our account** (Part D).
- **What EXP029 is not:** no own-model work, no Mirror port, no NOH / NC stage, no de novo (closed on
  two probes), no knob tuning by us, no LOTUS experiments. It is the EXP024/EXP025 protocol applied to
  the Nov 12 frontier, with a licence and NIST audit of two new spectral libraries in front of it.

## 1. Part A — survey refresh and source selection (recorded before any score)

1. **Survey at start** (`scripts/survey_frontier.py`, kept as a reusable tool): leaderboard
   distribution (top, ranks 5 / 20 / 50 / 100 / 200, counts ≥ .500 / ≥ .487 / > .477, our rank);
   `kernels_list` by score with votes and last-run dates; metadata of the top 10 by score and of every
   notebook ≥ .487 with ≥ 20 votes. Write `manifests/frontier_survey.json` and DECISIONS 1.
   Run it again before the final-candidates addendum (Part E).
2. **Candidates:** alexchilton .487 (primary), guhongbin v589 (.484, the code's origin), heliosli
   `casmi26-0-488` (busyaprime's text with six blank-named private datasets and a FRIGID stage: fails
   criterion 2 unless the survey shows those datasets public), and any notebook the survey shows at
   ≥ .487 with ≥ 20 votes and a submission number stated on its page.
3. **Selection protocol = EXP024's, in order:** (1) no leak (static AST + string scan of every code
   cell, the embedded pipeline and every pinned module: no hard-coded molecule or spectrum ids, no
   InChIKey or SMILES literals, no id → structure table; the md5 run-size switch is allowed as in A0);
   (2) every asset pinnable, licences recorded, non-commercial assets flagged; **(2b) every spectral
   library passes the NIST audit of Part B**; (3) the scored version pullable and hashable (the API
   pulls only the latest version: confirm from the page text that the latest run is the scored one);
   (4) fits our packaging and the 9 h T4 limit; then the higher stated score. Record in
   `manifests/source_selection.json` and DECISIONS 2 before building anything.

## 2. Part B — library audit (the defining measurement, before any build)

For `takumuhata/casmi26-extlib`, `samartalwar/casmi-2026-spectral-library-massbankharmonized` and
the v80 scorer output, each pulled into its own directory and never executed from there:

| Check | What is written |
|---|---|
| Files, sizes, sha256, columns, row counts | `manifests/library_audit.json` |
| Distinct values with counts of every source / library / origin / institution / licence / authors / copyright / comment column | same file, per library |
| Rows from each upstream (GNPS, MassBank, MoNA, other) | same |
| Per-record licence distribution of the MassBank-harmonized `license` column; `is_casmi_subset` count (expected 648) | same |
| Case-insensitive "nist" over every string column: the matching values and what they are | same, plus a sentence each in `reports/LIBRARY_AUDIT.md` |
| v80 scorer: `data_audit.json`, `training_result.json`, `config_used.json` from the kernel output; train.parquet sha256 equal to ours; `external_paths` empty | same |

**Rule B1 (NIST, fixed now).** A row whose origin is a NIST library (a `source` / `library` / `origin`
value naming NIST as the data's source) is excluded from F0 as packaging deviation D8, with the rule and
the count recorded in DECISIONS before F0 is built. A GNPS library whose *name* refers to NIST matching
but whose spectra are GNPS contributions is not NIST data: record the reading and keep the rows. Zero
matches are recorded as "0 rows". The exclusion applies whatever its size; if it removes more than
5 % of a library, say so in the report.

**Rule B2 (licences).** The MassBank-harmonized library is non-commercial (CC-BY-NC-SA-4.0 dataset,
mixed per-record Creative Commons licences): allowed under the host's statement that open
non-commercial data is permitted (`docs/FINAL_CANDIDATES.md`, EXP026 compliance note), flagged like the
v4g bundle. `casmi26-extlib` claims CC0 but merges MassBank and MoNA records: record it as "CC0 claimed;
upstream mixed", the same flag. The v80 scorer is sanpier's Apache-2.0 kit retrained by a public script
on train.parquet only: better provenance than sanpier's own checkpoint (whose training is the author's
statement), and it meets the organizer's "third-party weights need the training code" literally.
Record all three in `manifests/assets_manifest.json`.

**Expected reading at the bar.** F0's hidden public score is expected at .487, the source's stated
score. Verbatim re-runs of this lineage by other accounts landed .000 to −.010 below their pages
(table in §0; two stages carry wall-clock budgets, `PHYSICAL_POST_SECONDS` 1500 and the RR8 budget,
which is off at `V8 = 'MASS'`); A0 reproduced its source exactly. The adoption bar of §5 (public
≥ .480) is set from this: one molecule under the source and clearly above A0.

## 3. Part C — F0, the faithful reproduction on our packaging

- **Inputs.** The six private pinned snapshots A0 already uses (`experiments/exp025/manifests/
  package_a0.json`, `dataset_inventory.json`: 587 files / 19.1 GB; verify their hashes, reuse by
  reference), plus new private snapshots for `casmi26-extlib` (after D8), the MassBank-harmonized
  library (after D8), the v80 scorer output (`kaggle kernels output`, hash-pinned) and the RDKit wheel
  if not already snapshotted. LOTUS candidates not attached, as in the source.
- **Build** `scripts/build_f0.py` from EXP025's `build_a0.py`: deviations D1–D7 as for A0 (integrity
  layer over the pinned snapshots, canonical full-input execution of the hidden rerun, fail-closed
  engine 2 / PubChem channel / main engine with stage receipts, the final receipt, fast-path switch,
  local path rewrite for rehearsals), **D8** (NIST rows, if any) and **D9** a receipt for the overlay
  stage (rows loaded per library and source, matches, promotions, seconds) and for the neural scorer
  (which bundle `_swap_to_ours` selected, swap or z-average as the code does it, sha256 of
  `final_model.pt`). Every anchor asserted, every wrapped cell AST-checked. **No scientific change:**
  `V8 = 'MASS'`, `TAU` .80, `K_PEAKS` 4, `LIB_TAU` .90, `POP_W` / `SPEC_W` .12, `CUSTOM` weights,
  `PHYSICAL`, `FRAG_ON_V2`, K14 dedup, tail slot and every other constant as in the source.
- **`reports/F0_DIFF_VS_A0.md`:** what the chain changes relative to A0 (mass prior, weights, dedup,
  tail slot, overlay, scorer, no LOTUS), the wall-clock-budgeted stages, the new assets and flags.
- **Rehearsals, in this order:** (a) CPU preflight of the notebook entry point (fast path) on
  `research_cpu` before any GPU queue; (b) one full local run on one H100 on a 48-molecule BENCH slice
  chosen so that the overlay can fire (truth structures with a spectrum in the libraries, identified by
  InChIKey14; labels used for slice selection only, recorded) and GLACIER-scorable molecules are present
  (CI-043 lesson 3); the receipt must show the libraries loaded with the expected row counts, promotions
  > 0 on the slice, the v80 scorer in use, stage times, peak RSS under 29 GB; (c) fast-path proof 4 / 4
  on CPU; (d) Kaggle commit with receipt after reading the quota. A watcher on every Slurm job.
- **Push and submit F0** (1 submission). Hidden runtime from the submission timestamps; it must stay
  ≤ 8 h (A0 4.5 h). Above 8 h is a packaging failure to repair (library loading), not a science change.

## 4. Part D — verbatim verification of the ".500" claims (after F0's score is read)

- **Claims:** at most two, the highest-scoring public notebooks of this lineage with a submission
  number stated on the page and a run after 2026-11-08 (today: ozertuu and wenbodai above; replace by
  what the start-of-experiment survey shows).
- **Method:** Copy & Edit verbatim on our account (private), inputs as attached, the author's commit
  mode, GPU T4, internet off; submit (1 submission each). No pins, no packaging: a verbatim copy is a
  measurement and is never a candidate or a final pick.
- **Rule D1:** a claim is verified if our score ≥ claim − .003; otherwise recorded as "page claim not
  reproduced (ours X)" in CI-046 and nothing else happens.
- **Rule D2:** a verified claim ≥ base + .008 (one public molecule) → **F1** = its reproduction on our
  packaging through Parts B–C (audit any new asset first), adopted under Rule F below applied to its
  verified score. No other arm, no ablation of which input carries alexchilton's .003.

## 5. Decision rules (fixed now)

1. **Rule F (base).** F0 becomes the base if public ≥ **.480** (A0 + .003, and within one molecule of
   the source, the EXP024/EXP025 convention). ≥ .484 is "reproduced"; .480–.483 "reproduced with a
   loss" (receipts and dataset versions compared; one implementation repair allowed only if a receipt
   shows a stage failure); < .480: check the receipts, one repair, else A0 stays. No score-based retry.
2. **Rule F1.** F1 becomes the base if public ≥ max(F0, A0) + .003 and ≥ its verified score − .007.
3. **No retuning by us** of any public threshold (`TAU`, `K_PEAKS`, `LIB_TAU`, `V8`, `NP_PROMO_MARGIN`,
   `w_top` / `w_mid`, `POP_W` / `SPEC_W`, budgets). No knob sweeps, no variants.
4. **Picks** (`docs/FINAL_CANDIDATES.md` addendum, recommendation only; the user selects): robust = the
   base after Rule F; if F0 is adopted, A0 becomes the fallback and B0 the third; MIRROR-W2 is retired
   as the aggressive candidate once a base ≥ .480 exists (it is +.001 on A0; porting it is out of
   scope); aggressive = F1 if adopted, else none. The clean-second-pick trigger (a unique stage at
   public ≥ .49 by 2026-11-28, or the host saying every entry is checked) is unchanged: F0 has no unique
   stage. Record any new host statement on eligibility found during the survey (forum pages through a
   web fetch if reachable; never post).
5. **Receipts before scores.** Read a score only after the commit receipt and the kernel status are
   checked; a hidden rerun has no file size or receipt through the API, so a stage failure there can
   only be inferred from the score and the local run (CI-043).

## 6. Submissions and Kaggle

- Authorized for EXP029: **up to 5 competition submissions** (F0; one repair; two claim verifications;
  F1), ≤ 5 a day, ≤ 2 GPU sessions at once, fast-path commits for our notebooks, the author's commit
  mode for verbatim copies (20–30 min of quota each per alexchilton's page); read the quota
  (21,600 s / week), the running kernels and today's submissions before every push.
- Day 1: survey, audit, selection, F0 build and rehearsals; push F0 when the rehearsal passes.
  Day 2: F0's score and Rule F; verbatim pushes of the claims. Day 3: claim scores, Rule D; F1 if
  triggered; report. Day 4: F1's score, docs. Nothing waits on the user.

## 7. Budget

| Resource | Amount |
|---|---|
| Local H100 | ≤ 12 GPU-hours (48-molecule rehearsals about 40 min each: F0, one repair, F1); at most 2 at once; `research` partition with explicit `--gres=gpu:h100:N`; release when idle |
| CPU | `research_cpu`: audits, proofs, preflights |
| Disk | ≤ 40 GB under `/mnt/weka/mbedrosian/data/enveda-casmi-2026/CASMI_Experiment_029/` (two libraries, three snapshots, rehearsal dumps) |
| Kaggle | 5 submissions; quota read before every push |
| Duration | 3–4 days |

## 8. Out of scope

Mirror port to F0; NOH / NC / SIB stages; de novo generation; training any model; tuning any public
threshold; LOTUS backfill experiments; ablations of the source's input changes; anything keyed to the
visible test ids or structures; posting to the forum; team actions; final-pick selection.

## 9. What done looks like

`DECISIONS.md` (every rule applied, in order, before the score it concerns); `manifests/
frontier_survey.json` (start and end), `source_selection.json`, `library_audit.json`,
`assets_manifest.json`, `package_f0.json`, `fastpath_proof_f0.json`, `kaggle_receipt_*.json`,
`decision.json`, `result.json`; `reports/LIBRARY_AUDIT.md`, `F0_DIFF_VS_A0.md`, `SHORT_REPORT.md`;
`scripts/survey_frontier.py`, `build_f0.py`, the audit and proof scripts; `docs/FINAL_CANDIDATES.md`
addendum, `docs/COMMUNITY_INSIGHTS.md` CI-046, `docs/STATUS.md` top, `EXPERIMENTS.md` entry;
`experiments/exp029/STATUS.md` current throughout; everything committed, the SHA of every scored run
in its receipt.
