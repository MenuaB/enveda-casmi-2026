# EXP030 — refresh to the network chain, then our own reranker of the chain's candidates, fitted and gated on labelled strata

Planned 2026-11-15 on branch `exp/030-network-refresh-own-reranker-20261115` (worktree `wt-exp030`, from
`exp/029-frontier-refresh-20261112` at 4e59b2d). Four weeks left (team merge Dec 7, deadline Dec 14 23:59 UTC).
Every rule, bar, weight and budget below is fixed before any score is read. Planning session: one evaluation-only
CPU measurement on existing proxy files (§0.3), no fitting, no GPU job, no Kaggle version, no submission.

## 0. Why

### 0.1 The board (survey 2026-11-15 15:56 UTC, `manifests/frontier_survey_plan.json`)

| Position | Nov 13 | Nov 15 |
|---|---:|---:|
| Rank 1 | .541 | .549 |
| Rank 5 | .510 | .518 |
| Rank 10 | .504 | .507 |
| Rank 20 | .499 | .503 |
| Rank 50 | .492 | .494 |
| Rank 100 | .488 | .492 |
| Ranks 200 and 500 | .487 | .488 |
| Teams ≥ .500 / ≥ .490 / ≥ .487 | 19 / 72 / 802 | 26 / 158 / 992 |
| Ours (F0 .487, 88 submissions) | rank 721 of 5,234 | rank 892 of 5,331 |

About a thousand teams submit the same public chain and will tie on the private split. The chain is the floor.
A higher finish needs a stage the chain does not have, and the final ranking is on molecules nobody sees:
the public split is about 130 molecules, so one molecule is .0077 and one answer moving from rank 2 to rank 1
is .0038.

### 0.2 What the public chain added since F0 (pinned copies in `CASMI_Experiment_030/sources/`, hashes in `manifests/pulled_sources_plan.json`)

- **`alexchilton/casmi26-lb-0-488-peaks-to-structures-network`** (258 votes; its page cites submission
  58314720 = .488). Sixteen code cells byte-identical to the .487 notebook F0 reproduces, plus **one** cell,
  N-1c (4,283 characters, sha256 b6c76c01…), placed before the external-library overlay. Same ten datasets,
  same kernel source, same docker image. N-1c links the test's own molecules: `[M+H]+` / `[M-H]-` spectra
  merged per molecule and adduct (top 120 peaks, square-root intensities), modified cosine ≥ `TAU` .6 with
  ≥ 6 matched peaks; each of a molecule's 25 candidates gains w⁴ × Tanimoto (Morgan r2, 2048 bits) to the
  top-5 candidates of each linked neighbour; new order = z(−log rank) + `LAM` .25 × z(neighbour score); on any
  exception the submission is left as it was. It reads test spectra and the submission only: no labels, no ids.
  The page says the same rerank measured −.0033 on the author's offline panel.
- **`mathleteutd/casmi26-0-492-network-rerank-learned-reranker`** (37 votes, last run 2026-11-15 09:29).
  The .488 notebook with `LAM` .25 → .35 and a last cell holding a logistic reranker with published
  coefficients (24 evidence features; fitted on 400 molecules of `aryanawasthiteykik/casmi26-e180-not-in-train`,
  the Enveda-180 Zenodo structures absent from train; applied where the pipeline's library match is < .9;
  it re-orders the final 25 plus the candidates scored just outside them). The page's table: `LAM` 0 / .15 /
  .25 / .35 / .50 = .487 / .487 / .488 / **.492** / .484, and "this alone scored .492". No leaderboard score
  is stated for the reranker. Its own rehearsal reads .267 → .358 (5-fold, molecule-grouped).
- The board agrees with the .35 claim only indirectly: teams at ≥ .490 went from 72 to 158 in two days.
  The peak is one constant wide (.488 / .492 / .484): half a public molecule.

### 0.3 The planning measurement (evaluation only; `scripts/plan_measure.py`, `manifests/plan_measurement_{npx,cat2abs}.json`)

A0's own lists and evidence files on the EXP027 proxies (`CASMI_Experiment_027/runs/q4_npx`, `q4_cat2abs`;
labels `proxy/{npx,cat2abs}/labels.parquet`), with the two public stages applied as published. Nothing was fitted.

| Set | Molecules | A0 MRR@25 | Truth at rank 1 | Truth in the 25 |
|---|---:|---:|---:|---:|
| NPX (train identities, their Enveda spectra removed; other-library spectra remain) | 250 | .943 | .916 | .996 |
| CAT2 (catalogue answers; 112 identities, each as a BENCH and a SHADOW query) | 224 | .776 | .665 | 1.000 |
| ABS (truth absent from every candidate source; 59 identities) | 97 | .000 | 0 | 0 |

**The published logistic reranker, exactly as its deployment code applies it:**

| | NPX | CAT2 |
|---|---:|---:|
| gate .90 (as shipped) | .324, Δ −.619 [−.670, −.567]; 183 lists lose, 1 gains | .073, Δ −.703 [−.745, −.662]; 222 lose, 0 gain |
| no gate | .153 | .070 |

Its `outside` coefficient is +2.80 and an unranked PubChem position costs −7.8: it was fitted where the truth
sits outside the final list, so wherever the pipeline already lists the truth it pushes about twenty outside
candidates above it. On the hidden split the classes it destroys carry the credit: on R (.439, EXP021) TRAIN
.146 + OTHER .241 against PUBCHEM .036, and only .023 of the credit has a library match ≥ .9. **A reranker
fitted on one stratum is a hazard on the others; this is the design constraint of Part C.**

**N-1c on the same lists** (network built once per set; 95 % paired bootstrap):

| `LAM` | NPX Δ | CAT2 Δ (not a valid reading, see below) |
|---|---:|---:|
| .15 | −.0001 [−.0004, +.0002] | +.0019 [+.0004, +.0041] |
| .25 | +.0003 [−.0004, +.0011] | +.0102 [+.0013, +.0204] |
| .35 | −.0038 [−.0100, +.0005] | +.0151 [+.0053, +.0257] |
| .50 | −.0095 [−.0203, −.0001] | +.0171 [+.0060, +.0292] |

NPX: 234 molecules with a core-adduct spectrum, 128 with a neighbour, 216 edges; rank 1 changes in 0 / 0 / 2 / 6
lists. CAT2 + ABS: 246 / 210 / 404 edges. **The CAT2 column is inflated:** every CAT2 identity is in the set
twice, the network links the twins, and each twin's top-5 holds the truth. Part B measures it twin-free.

### 0.4 Where the room is

- On the hidden split ranks 2–25 earned .037 of A0's .477 (EXP027 P-TOP1 .440). Each of those answers moved
  to rank 1 gains at least what it earns now, so in-list reordering is worth ≥ .037 at the limit. On CAT2 a
  perfect reorder is +.224 (truth always listed, rank-1 share .665); on NPX +.057.
- EXP027's matcher replaced the scorer with a cross-encoder trained from scratch (−.162 on CAT2). No
  experiment of ours has fitted a small model on the pipeline's own evidence columns, which is the fusion the
  chain does with hand-set weights. The public author's +.09 on a not-in-train rehearsal shows those columns
  carry unused signal; §0.3 shows what happens without strata.
- All three base moves of this project were chain adoptions; the chain moved again. Part B takes it.

### 0.5 What EXP030 is not

No new candidate source, no generator, no retrieval channel, no neural matcher, no scorer retraining (the
multi-seed v80 idea is dropped for this experiment), no tuning of any constant on the public board, no
MIRROR port, no LOTUS work. Nothing keyed to the visible test ids or structures. No NIST data or weights.

## 1. Part A — survey, sources, host statements (day 1; recorded before any score)

1. **Survey** with `experiments/exp029/scripts/survey_frontier.py` (copy to `experiments/exp030/scripts/`):
   `manifests/frontier_survey.json` "start", DECISIONS 1. Again before the report (Part D).
2. **Sources.** The three pinned copies of 2026-11-15 are the versions this plan read. Pull the current
   versions again into new directories and hash them; if a page changed, record the diff and keep using the
   pinned copy for the stage it defines (the API serves only the latest version). Add any notebook the survey
   shows at ≥ .492 with ≥ 20 votes **and** a submission id stated on its page; it is recorded, not built
   (Rule A2). Static leak audit (`experiments/exp024/scripts/audit_sources.py`) of every new code cell.
3. **Host statements** through the forum API (`experiments/exp029/scripts/read_forum.py`, read-only): anything
   on (a) using the test set's spectra jointly at inference (molecular networking across test molecules),
   (b) Enveda-180 (allowed: CI-018, CI-027's list), (c) reproducibility of intermediates. Quote each in DECISIONS 2.
4. **Rule A1.** If a host statement forbids joint use of test spectra, N1 / N1b and any network feature are not
   built or submitted; Part C runs on F0. No statement = the stage is allowed, like the chain's other
   test-time steps, and the absence is recorded.
5. **Rule A2.** No public stage other than N-1c is adopted in EXP030. A new public claim is written into
   CI-047 with its page text and goes to the next plan.

## 2. Part B — N1: F0 plus the network cell; the claim at `LAM` .35; the instrument check

### 2.1 Builds

- **N1** = `scripts/build_n1.py` from `experiments/exp029/scripts/build_f0.py`: F0 (deviations D1–D9
  unchanged, same 633 pinned assets, same docker image) plus the N-1c cell verbatim from the pinned copy,
  at the source's position and constants (`LAM` .25, `TAU` .6, 6 peaks, 120 peaks, top-5, w⁴), and **D10**: a
  receipt for the stage (molecules, with spectra, with neighbours, edges, changed lists, rank-1 changes,
  seconds, exception text if any) written beside the other stage receipts. No other change. The cell's own
  rule stands: on an exception the list is left as it was.
- **N1b** = N1 with `LAM` .35 and nothing else (the content of the ".492" claim that has a stated score).
- **V1** = `mathleteutd/casmi26-0-492-network-rerank-learned-reranker` verbatim from the pinned copy
  (sha256 a6f28f9a…), through `experiments/exp029/scripts/make_verbatim.py` and `presubmit_verbatim.py`:
  private, inputs as attached, the author's commit mode. A measurement, never a candidate or a pick.
- **Preflight for N1 / N1b, all on CPU (`research_cpu`):** (a) replay of the driver cells on A0's 48-molecule
  outputs as for F0 (`replay_f0_post.py`), now with N-1c; (b) N-1c on F0's real 400-molecule rehearsal
  outputs (`CASMI_Experiment_029/kaggle_out/f0_t4`: its `submission.csv` and the visible `test.parquet`):
  receipt counts and seconds at the real size (the planning run took 12–19 s for 250–321 molecules; fail the
  preflight above 600 s); no label is read; (c) fast-path proof 4 / 4. A GPU rehearsal is not needed: the
  only new code is a CPU post-processing cell, and (b) runs it on real stage outputs. Then the push gate,
  the fast commit with its receipt, the submit gate.

### 2.2 Submissions of Part B (three, on day 1 if the gates pass)

N1, N1b, V1. At most two GPU sessions at once; quota read before every push.

### 2.3 The twin-free network reading (CPU; written to DECISIONS before any Part B score is read)

`scripts/measure_network.py`: our audited copy of the N-1c logic applied to A0's proxy lists on three sets in
which every identity occurs once: **NPX** (250), **CAT2-BENCH with ABS-BENCH as bystanders** (112 + 59),
**CAT2-SHADOW with ABS-SHADOW** (112 + 38). `LAM` ∈ {.15, .25, .35, .50}; paired bootstrap over identities;
Δ per set and the pooled CAT2 Δ (the two halves averaged per identity). Also: edges, share of edges whose two
truths have Tanimoto ≥ .5, lists changed, rank-1 changes. Output `manifests/network_reading.json`.
`C_net(LAM)` = .16 × Δ_NPX + .31 × Δ_CAT2 (weights of §3.3). This is a reading for Rule N, not a tuning: no
other `LAM` is built.

### 2.4 Expected readings (derived now)

| Run | Expected public | From |
|---|---|---|
| N1 | .488 | the source's stated submission; NPX reads ±0 at .25 |
| N1b | .492 | the page; a half-molecule peak; NPX reads −.004 (interval includes 0) |
| V1 | about .19 | weights of §3.3 on the §0.3 readings and the author's own +.091: .16 × (−.62) + .31 × (−.70) + .13 × (+.09) = −.30 from a .49 base |

### 2.5 Rules (fixed now)

- **Rule N (the base after Part B).** A network weight is *eligible* if `C_net` ≥ 0 and Δ_NPX ≥ −.005 in the
  twin-free reading. N1 is "reproduced" at public ≥ .485. The base is the eligible build of {N1, N1b} with
  the higher public score, provided that score ≥ F0's .487; two scores less than .004 apart are a tie, broken
  by the higher `C_net`, then by the smaller `LAM`. If neither is eligible or neither reaches .487, F0 stays.
  F0 becomes the fallback whenever the base changes. One receipt-driven repair for a stage failure; no
  score-based retry; no third `LAM`.
- **Rule V (the instrument check).** V1's score tests the strata weights with a large effect.
  V1 ≤ .40: the instrument's direction holds; Part C proceeds as written. V1 in (.40, .48): proceed, and
  the report says the weights overstate the loss. **V1 ≥ .48: the instrument is contradicted** (the hidden
  split behaves like the not-in-train rehearsal): Part C still fits and reports its out-of-fold table, but R1
  is not pushed; the finding goes to `STATUS.md` for the user. V1 is submitted whatever the page says by then.

## 3. Part C — R1: our reranker of the chain's own candidates

### 3.1 Strata and their data

| Stratum | Molecules | Stands for (hidden class, EXP021) | Stage inputs come from |
|---|---:|---|---|
| NPX | 250 | TRAIN: truth has library spectra | EXP027 `q4_npx` frozen-pipeline files + post-pipeline replay of the base |
| CAT2 | 224 (112 identities) | OTHER: catalogue answer, weak library | EXP027 `q4_cat2abs` + the same replay |
| NIT (new) | up to 400 | PUBCHEM: structure absent from train | a full run of the base on Enveda-180 structures absent from train |
| ABS | 97 (59 identities) | no credit possible | bystanders in the CAT2 run; reported, never in a gate |

- **Post-pipeline replay (NPX, CAT2 + ABS).** A0 and F0 share the frozen pipeline byte for byte (sha256
  28133fd2), so its outputs in the EXP027 run directories are the base's. `scripts/replay_base.py` (from
  `replay_f0_post.py`, without its stub) runs every later stage of the base for real: the two neural passes
  (public bundle and v80) and their z-average, the consensus, the mass prior, the final layer, the rank-1
  rule, N-1c if Rule N adopted it, the overlay. Where N-1c runs on CAT2 + ABS it runs inside each twin-free
  half (BENCH, SHADOW) separately, as in §2.3, so no molecule is linked to its own twin; the same holds for
  the neighbour-score feature. **Validity check first, no labels:** the same replay started
  from F0's T4 rehearsal's frozen files must reproduce that run's `neural_ours.parquet` (max abs difference
  ≤ 1e-4 in the scores) and its `submission.csv` (identical lists); a mismatch is repaired once, else the
  three sets get full runs. Where it runs: a CPU node if the rate measured on 12 molecules projects ≤ 4 h per
  set, else a Kaggle T4 session, else one H100 if the scheduler's estimate is under 12 h.
- **NIT.** `scripts/build_nit.py` from our Zenodo copy (`/mnt/weka/mbedrosian/data/enveda-casmi-2026/external_v2/enveda180/`,
  record 21346580, CC BY 4.0, host-approved): structures whose official key (`casmi_harness.identity.official_key`)
  is in no train.parquet row and in none of NPX / CAT2 / ABS, with at least one spectrum of ≥ 3 peaks whose
  adduct type occurs in the EXP027 strata files (the visible test is not read for this). A structure that
  the release lists only through in-source-fragment precursors is a "water-loss only" or "other" molecule,
  as on the hidden split. Up to 400 structures, seed 30, sampled to the adduct-group mix of the EXP027
  CAT2 + ABS strata (core 246 : water-loss only 63 : other 12), at most 6 spectra each, written in
  test.parquet's columns and m/z convention. Count, adduct mix,
  mass range and the exclusions go to `manifests/nit_manifest.json`. Fewer than 150 qualifying structures →
  NIT is reported but leaves the gates, and its weight moves to nobody (the composite then has two terms).
  The public Kaggle copy of this set is not used as data; its build script is read for comparison only.
  One full run of the base on NIT with the stage dump on: a private Kaggle kernel `exp030-nit` (never
  submitted; about 9,700 s of quota at F0's measured T4 rate) or one H100 for ≤ 3 h.
- Every stratum keeps, per molecule: the base's final list, every candidate with its evidence
  (`neural_candidate_features.parquet`, `outsider_neural_features.parquet`, `frozen_candidate_evidence.parquet`,
  the stage receipts), and the label key. Labels live only under the data tree, never in a notebook or dataset.

### 3.2 The model (search space fixed now; nothing outside it is tried)

- **Rows:** one per candidate of a molecule, from the base's final 25 and the candidates it scored outside
  them. **Target:** candidate key = truth key.
- **Features (the list is frozen in DECISIONS before the first fit, from these groups only):** the evidence
  columns of the two feature files (library match, ICEBERG, GLACIER, neural cosine / fingerprint / combined
  score and spread, spectra and adduct counts, the engines' ranks, inside / outside, outsider source and rank);
  the candidate's position in the list handed to the stage; the mass error against the chain's timsTOF
  centre; the popularity prior and the natural-product flag as the chain computes them; the
  train-structure flag the chain already uses; the fragment-check score where present; the N-1c neighbour
  score if Rule N adopted the stage; the molecule's adduct group and precursor m/z; log ranks and
  within-molecule z-scores of the numeric columns. Every feature must be computable from files that exist in
  the hidden run at the stage's position: proven by building the feature table from F0's T4 rehearsal files
  on CPU with zero missing columns (no label is read). **Excluded:** fingerprints, SMILES tokens or any
  encoding of the candidate's identity, molecule ids, anything derived from a label.
- **Families:** L2 logistic regression (C ∈ {.01, .1, 1}; class weights balanced per molecule) and LightGBM
  LambdaRank (200 trees, learning rate .05, `num_leaves` ∈ {7, 15}, `min_data_in_leaf` 20), five model
  settings in all, seed 30.
- **Use of the score:** new order = z(−log position) + α × z(score) with α ∈ {.25, .5, 1, 2}, or the score
  alone; applied where the molecule's library match is below g ∈ {.7, .9} or everywhere; over the final 25
  only or the final 25 plus outsiders. 5 × 5 × 3 × 2 = 150 configurations.
- **Selection: nested, identity-grouped 5-fold cross-validation.** Folds by truth key (CAT2 twins together;
  `cluster` where the strata file has it), stratified by stratum. Inner folds pick the configuration that
  maximises the composite of §3.3 among those with every stratum's inner Δ ≥ −.005; "no stage" is always a
  permitted choice. The outer out-of-fold lists give the gate reading. The shipped model is the configuration
  the full-data selection picks, refitted on all rows. Scores in float64; ties broken by the incoming order.
- **Placement in the notebook:** after the final layer, the rank-1 rule and N-1c, **before** the
  external-library overlay, so a measured reference-spectrum match still takes rank 1. Deviation **D11**:
  the model as embedded JSON with its sha256, the feature builder, a receipt (molecules below the gate,
  lists changed, rank-1 changes, outsiders promoted into the 25, seconds), and fail-closed behaviour: any
  error leaves the list as it was and is written to the receipt. In a fast commit the evidence files do not
  exist; the stage records "skipped: no evidence files" and the fast-path proof expects exactly that.
- **Reproducibility (the host's condition on intermediates):** `scripts/train_reranker.py`, the fold file,
  the feature list, the seeds and the data manifests are committed; the model is rebuilt from train.parquet,
  the Zenodo record and the pinned chain by commands listed in `reports/RERANKER.md`.

### 3.3 The composite and the gates (fixed now)

Weights turn a stratum's Δ into an expected hidden Δ: the hidden credit of the class (R, .439: TRAIN .146,
OTHER .241, PUBCHEM .036) divided by the stratum's own level (NPX .943, CAT2 .776, NIT .267 from the public
rehearsal): **w = .16 (NPX), .31 (CAT2), .13 (NIT)**; the remaining .40 of the hidden split is taken as
unreachable by a reorder. **C = .16 Δ_NPX + .31 Δ_CAT2 + .13 Δ_NIT**, all Δ out-of-fold against the base's
list, bootstrap over identities within strata (2,000 draws). The weights are not re-estimated; the report
adds the equal-weight composite as a sensitivity line.

| Gate | Bar |
|---|---|
| G1 composite | C ≥ **+.008** (one public molecule) and its 95 % lower bound > 0 |
| G2 no harm, each of NPX, CAT2, NIT | Δ ≥ −.005 and 95 % lower bound ≥ −.020 |
| G3 rank-1 safety, each stratum | of the molecules the base answers at rank 1, ≤ 2 % lose rank 1 |
| G4 tie honesty | truth tied with another candidate in < 1 % of molecules; MRR quoted tie-split |
| G5 leak and replay | folds by identity; the feature table of the notebook stage equals the training table on a stratum sample (max abs difference ≤ 1e-6); the notebook stage reproduces the out-of-fold configuration's lists on that sample when given the same model |

The gates are read once, on the outer out-of-fold lists. **All five pass → R1 is built** (base + D11), CPU
replay on the 48-molecule outputs and on F0's T4 rehearsal files (receipt counts, seconds; fail above 900 s),
fast-path proof, push gate, commit, submit gate, one submission. **Any gate fails → no R1**; the report gives
the per-stratum table and which gate failed; nothing is refitted after the reading.

**Expected public reading at the bar:** base + .008 ± one molecule. The board cannot confirm a gate-bar gain,
so the board only vetoes:

- **Rule R.** R1 is a pick candidate if public ≥ base − .004. It becomes the base only at public ≥ base + .004.
  Below base − .004: R1 is not a candidate; the receipts are checked for a stage failure (one repair, only on
  a receipt), and the report says the strata gain did not transfer.

## 4. Picks (recommendation only; the user selects)

Robust = the base after Rule N (a chain-only build). Second = R1 if Rule R makes it a candidate; otherwise F0
when the base is N1 / N1b, otherwise A0. A0 stays the third. The verbatim copies (V1, and EXP029's C1 / C2)
are never picks: `STATUS.md` reminds the user that Kaggle's default selection takes the best public scores,
so the picks must be selected by hand. The clean-second-pick trigger is unchanged; if R1 reads ≥ .490 by
2026-11-28 the report says the trigger's first condition is met and leaves the decision to the user.

## 5. Submissions and Kaggle

- Authorized for EXP030: **up to 6 competition submissions** (N1, N1b, V1, R1, one repair of a stage failure,
  one reserve that may only be used for a second repair). ≤ 5 a day, ≤ 2 GPU sessions at once, fast-path
  commits for our notebooks, the author's commit mode for V1. Read the quota (21,600 s a week; 0 used on
  Nov 15; refresh Nov 21 00:00 UTC), the running kernels and today's submissions before every push.
- Kaggle GPU budget: ≤ 20,000 s before Nov 21 (NIT run about 9,700 s; replays only if the CPU rate fails),
  ≤ 10,000 s after.

## 6. Schedule

| Day | Work |
|---|---|
| 1 (Nov 16) | Part A; N1 / N1b / V1 built and preflighted; twin-free network reading committed; three submissions |
| 2 (Nov 17) | scores, Rules N and V; replay validity check; NPX and CAT2 replays of the base; NIT built and its run started |
| 3–5 (Nov 18–20) | feature table, frozen feature list, nested cross-validation, the gate reading |
| 6–7 (Nov 21–22) | R1 build, replays, proof, push, submit; `reports/RERANKER.md` while it runs |
| 8 (Nov 23) | R1's score, Rule R, end survey, report and docs |

Hard stop Nov 28: whatever is unfinished is reported as unfinished. Nothing waits on the user.

## 7. Budget

| Resource | Amount |
|---|---|
| Local H100 | optional, ≤ 8 GPU-hours, one at a time, `research` with explicit `--gres=gpu:h100:1`; about 100 H100 jobs were pending on Nov 15, so no step may wait on the queue for more than 12 h |
| CPU | `research_cpu`: replays, features, cross-validation, proofs, preflights |
| Disk | ≤ 30 GB under `/mnt/weka/mbedrosian/data/enveda-casmi-2026/CASMI_Experiment_030/` (/mnt/weka is 95 % full) |
| Kaggle | 6 submissions; GPU quota as in §5 |
| Duration | 8 days, hard stop Nov 28 |

## 8. Out of scope

Any `LAM` other than .25 and .35; the published logistic model as a stage; any public stage other than N-1c;
scorer retraining or seed ensembles; new candidate sources; changes to the frozen pipeline; a second model
search after the gate reading; ablations by submission; probes by submission other than V1; anything keyed to
the visible test ids or structures; forum posts; team actions; final-pick selection.

## 9. What done looks like

`DECISIONS.md` (every rule applied, in order, before the score it concerns); `manifests/frontier_survey.json`
(start and end), `source_selection.json`, `network_reading.json`, `package_n1.json`, `package_n1b.json`,
`fastpath_proof_*.json`, `score_{n1,n1b,v1,r1}.json`, `decision.json`, `replay_validity.json`,
`nit_manifest.json`, `feature_list.json`, `folds.parquet` (keys hashed), `cv_report.json`, `gates.json`,
`model.json` with its sha256, `result.json`; `reports/N1_DIFF_VS_F0.md`, `RERANKER.md`, `SHORT_REPORT.md`;
`scripts/` (builders, replay, NIT, features, training, gates, presubmit); `docs/FINAL_CANDIDATES.md` addendum,
`docs/COMMUNITY_INSIGHTS.md` CI-047 (the Nov 15 survey, the two notebooks, §0.3's readings, V1's score),
`docs/STATUS.md` top, `EXPERIMENTS.md` entry; `experiments/exp030/STATUS.md` current throughout; everything
committed, the SHA of every scored run in its receipt.
