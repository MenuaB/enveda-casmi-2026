# EXP026 — candidate lists for the molecules that earn nothing: no-core-adduct retrieval (NC-RET) and sibling propagation (SIB), probe-gated on A0

Designed 2026-10-30 (branch `exp/026-unique-approach-plan`, worktree `wt-exp026`). Deadline 2026-12-14; team
merge 2026-12-07. Base: **A0** (`menoobedrosian/exp025-a0` v2, submission 57773927, public .477), fallback B0
(.463). Rationale and the full idea ranking: `docs/EXP026_IDEAS.md`. Everything below was fixed before any
EXP026 score exists.

## Why this experiment

- Molecules with no core-adduct spectrum (no [M+H]+ and no [M−H]−) earn **.004** of R's .439 on the hidden public
  split (EXP021 P8). Their count is unmeasured (10–50 public molecules; `EXP026_IDEAS.md` §1.1). Whatever list we
  give them cannot lose more than ~.004.
- On BENCH, 85–92% of such molecules have the answer in a source with the right formula but outside every list the
  engines and forward models score (EXP025 taxonomy, step E). That was measured on PubChem-scale isomer sets
  (median 9,526); for natural-product formulas the **catalogue** same-formula set has a median of 40 structures
  (COCONUT 31; EXP026 diagnostic). FPNet (AUROC .86 on NH4 / water-loss spectra) and the Mirror (in-formula MRR .34
  there) can rank 40–130 candidates.
- The four candidate-injection failures (EXP018 G2, EXP020 FP1 / MF1 / GF1, EXP025 A0N / A0M) all acted on
  molecules that earn credit, with PubChem-scale lists, as a third RRF engine that the neural layer re-scored.
  NC-RET acts only on rows measured at .004, with catalogue candidates, by **replacement in post-processing**
  after A0's last cell. Its gain is measured by a masked probe before any arm is submitted.
- The host says the ~400 hidden molecules are "natural molecules and their analogs"; no public pipeline uses the
  relations between test molecules. SIB builds the network over the hidden spectra and lets a confidently
  identified molecule constrain its neighbours' candidates. It shares NC-RET's stage and probe machinery.
- **There is no local instrument for either group** (BENCH's no-core molecules are drug-like PubChem-only
  structures; BENCH has no analog families). Local work is engineering, timing, memory and sanity checks; the
  hidden probes are the measurement. This is stated so that nobody tunes on BENCH.

## Decisions recorded at handoff (2026-10-30)

- **Clean base:** out of scope for EXP026 (see "Out of scope"). The planning session's recommendation to the user,
  **not yet confirmed by the user**: do not build a compliant base now; build it as the second final pick only if a
  unique stage lifts the public score to ≥ .49 by 2026-11-28, or the host states that every leaderboard entry will
  be checked for reproducibility. Every EXP026 stage must stay buildable from compliant parts so that this remains
  possible (`EXP026_IDEAS.md` §4).
- **Forum question (thread 752297, cross-molecule use of hidden spectra):** not posted at handoff. The executor
  never posts. SIB arms are measurements; a SIB arm becomes a final pick only on the user's word in `STATUS.md` or
  a host answer (C6).
- **Pre-test added (Part A0 below):** one H100-hour on SHADOW before Part A, with a pre-registered demotion rule.

## Part A0 — SHADOW pre-test of the MIR scorer at catalogue set sizes (≤ 1 H100-hour; before Part A)

Why: the gain estimate in `EXP026_IDEAS.md` §2.1 rests on a Mirror in-formula MRR of .34 measured on 17 BENCH
molecules. SHADOW v1 (`CASMI_Experiment_018/shadow_v1/`: `test.parquet`, `labels.parquet`, `strata.parquet`) has
720 water-loss-only molecules (`adduct_group == "waterloss_only"`), 712 of them with `mirror_seen == False`, 97%
with the truth in PubChem. It is drug-like Enamine chemistry whose truths are mostly outside the catalogue (9% in
COCONUT), so it measures the **ranker at catalogue set sizes**, not catalogue coverage; it is a prior for the
hidden probes, not a verdict, and it is never used to tune anything.

- A0.1 **Sample** 300 of the 712 (seed 26; the list is written to `manifests/pretest_molecules.json`). Per molecule:
  EXP020 formula hypotheses from the spectra (label-free, exactly as A2); candidate set = the truth plus same-formula
  PubChem structures from `exp020-universe-v1` (`CASMI_Experiment_020/universe_idx`; `b2_candidates.py` pattern),
  subsampled to 100 with seed 26, or all of them if fewer exist. Record the truth-in-hypotheses rate separately
  (that is formula recall, not the ranker).
- A0.2 **Score** with the MIR scorer exactly as A3: Mirror v2 runner
  (`CASMI_Experiment_020/mirror_pkg/exp020-mirror-v2`, native adducts, the `noh_stage.py` call pattern, groups of
  8, 2 workers), final = z(Mirror) + 0.5 · z(prior); also record the Mirror-only and prior-only orders. Slurm:
  `research`, `--gres=gpu:h100:1`, ≤ 1 hour wall time.
- A0.3 **Report**, on the molecules whose truth is in the scored set: MRR and top-1 / top-5 / top-25 rates at set
  size 100, the same at a 40-subsample and at the full same-formula set, each with a bootstrap 95% CI (1,000
  resamples). Write `reports/SHADOW_PRETEST.md` and `manifests/pretest.json`.
- A0.4 **Rule (fixed now).** If MIR in-set MRR at set size 100 is **< .10**, NC-RET is **demoted**: Parts C and D
  are built first, S1 becomes P-NET-A0, P-COLL and P-NC-A0, and the NC stage (Part A) is built afterwards only if
  ≥ 10 days remain before 2026-12-07; the B-rules then apply unchanged. If MRR ≥ .10, proceed as written. Nothing
  else changes on this reading. Record the reading and the branch taken in `manifests/decision.json`.

## Part A — the NC stage (engineering; no science decisions)

A1. **Molecule set NC** = hidden molecules with no spectrum whose adduct is `[M+H]+` or `[M-H]-` (string match on
the adduct column, plus EXP025's numeric check that the neutral mass from every spectrum agrees within 10 ppm;
molecules that fail the numeric check are logged and left to A0).

A2. **Candidates per molecule.** EXP020 formula hypotheses (`form_sel`, k ≤ 3, frozen) → the `exp020-universe-v1`
view restricted to the catalogue tier **CAT** = pipeline pool (`flags2` bit 0) ∪ train library (bit 1) ∪ COCONUT /
LOTUS / NPAtlas (universe source flags; see `experiments/exp020/scripts/a0b_pool_flags.py`, `a0_build_index.py`)
∪ ChEBI / LIPID MAPS (EXP024 asset). Variant tier **CAT+** = CAT ∪ PubChemLite (EXP024 asset). Never PubChem-only
structures. If a molecule's CAT set exceeds N_max = 300, preselect by fingerprint + prior (EXP020 `b3_preselect`).
Record per molecule: n_cat, n_cat_plus, n_scored.

A3. **Scorers** (per spectrum, then aggregated per candidate as in EXP020 `b5_combine`, frozen `agg`):
- **MIR** (compliant): Mirror v2 (`exp020-mirror-v2` runner) on the native adducts it was trained on
  (`[M+NH4]+`, `[M-H2O+H]+`, `[M+Na]+`, `[M+K]+`, `[M+Cl]-`); `[M-2H2O+H]+`, `[M-H2O-H]-`, `[M+CH2O2-H]-`
  are not scored by the Mirror. final = z(Mirror) + 0.5 · z(prior), prior = EXP020's log-count prior + 1.0 for
  catalogue membership (COCONUT / LOTUS / NPAtlas). Molecules with no Mirror-scorable spectrum: prior order.
- **FPM** (measurement only; uses ahmedberatozer's FPNet logits, not eligible per the Oct 27 ruling): EXP020's
  frozen combination z(Mirror) + 0.5 z(prior) + 4 z(fingerprint) on the native spectra.
No weight is tuned in EXP026. If a weight must change to make the stage run, record why in `DECISIONS.md`.

A4. **Row construction** for an NC molecule: NC order slots 1–20, then A0's own top 5 (official-key dedup, ≤ 25
distinct). HAS_H and NEG_ONLY rows: byte-unchanged. Implemented as a post-processing cell on A0's final
`submission.csv` (after the neural layer, fragment check and merge), exactly like EXP025's NOH probe cell, with the
stage run as a subprocess (EXP025 `stage/noh_stage.py` pattern: groups of 8, 2 workers, fail-open per molecule,
budget 2,700 s, run cap so the whole notebook stays under 8 h).

A5. **Probes** (EXP021 mask mechanism; placeholder = `C` for masked rows; placeholder file written before the
stage):
- **P-NC-A0**: A0's own rows on NC molecules, `C` elsewhere. (= A0's credit on NC; the displacement bound.)
- **P-NC-MIR**: the A4 rows built with MIR on NC molecules, `C` elsewhere.
- **P-NC-FPM**: the A4 rows built with FPM on NC molecules, `C` elsewhere.
- **P-COLL** (Part D): A0's rows only where the rank-1 official key is shared with another molecule, `C` elsewhere.
- **P-NET-A0** (Part C): A0's rows only on molecules with ≥ 1 network edge, `C` elsewhere.
- **P-SIB** (Part C): SIB candidate rows only (A0's 25 removed per row), `C` elsewhere.
Every probe kernel = the A0 notebook + the stage cell(s) + one probe constant; receipts record the number of
rows kept, masked and the stage's per-molecule status; `submission.csv` size is checked against A0's before any
score is read (EXP023 lesson).

A6. **Rehearsals** (local, H100 on `research`): the 48-molecule BENCH slice (end-to-end), the visible fixture (400
molecules; ~8 NC molecules; fast-path proof 4/4 scenarios), and one BENCH NH4_WL + OTHER slice (467 molecules) under
a 29 GB cap for timing and memory. Sanity check of the scorer on catalogue answers: run the stage with the filter
widened to NEG_ONLY POOL / LIB molecules (40, truths in CAT by construction) and require truth-in-CAT ≥ 90% and
MIR MRR ≥ .25 on them (B0 earns .34 there with its own engines); this checks machinery, not the hidden gain.
Parity: with the stage disabled the notebook's output must be byte-identical to A0 on the slice.

## Part B — NC decision rules (fixed now)

Scores are public-split values (±.0005 rounding; one molecule at rank 1 ≈ .0077).

| Rule | Condition | Action |
|---|---|---|
| B1 kill | max(P-NC-MIR, P-NC-FPM) < .008 | NC-RET is dead: no NC arm; record; Parts C and D continue |
| B2 go | max(P-NC-MIR, P-NC-FPM) ≥ P-NC-A0 + .008 | submit **A0+NC-best** (best = the higher probe; ties → MIR); expected public = .477 − P-NC-A0 + P-NC-best |
| B3 adopt | A0+NC-best public ≥ .477 + .005 | A0+NC-best is the new base; A0 the fallback |
| B4 fault | A0+NC-best public < expected − .005 | packaging fault, not a science result: check receipts, one repair, resubmit once |
| B5 between | .008 ≤ max(P) < P-NC-A0 + .008 | not adopted; the pre-registered variant NC-CAT+ (A2) may still be submitted as a labelled variant; no other retune |
| B6 compliance | P-NC-FPM ≥ P-NC-MIR + .008 | the compliant scorer is insufficient: Idea 4 (WL-TRAIN) becomes the next experiment; the A0-based pick may use FPM (A0 is non-compliant on the same assets) and this is recorded in FINAL_CANDIDATES |

Variants never become the base on their own score. No weight, N_max, tier or threshold is changed after a score
is read, except through B5's one pre-registered variant.

## Part C — SIB (sibling propagation), probe-gated

C1. **Network** over the hidden spectra, built inside the run on CPU: modified cosine (0.01 Da / 10 ppm) within
polarity, edge if cosine ≥ τ_c and ≥ 5 matched-or-shifted peaks, **or** |Δ neutral mass| matches an entry of the
transformation table within 5 ppm **and** cosine ≥ τ_c / 2. τ_c is fixed from BENCH edge precision (share of
edges whose truths have Tanimoto ≥ .5 must be ≥ .6; BENCH has few families, so this mostly rejects noise) and from
the visible fixture (≤ 10% of visible molecules may be connected; the visible rows are random training molecules).
C2. **Anchors**: A0 rank-1 with lib_max ≥ .9, or neural-score margin and fragment-check agreement above thresholds
that give anchor precision ≥ .9 on BENCH (B0 / A0 lists vs labels; one read, recorded).
C3. **Candidates for a neighbour B of anchor A** with formula hypotheses hyp(B): (i) CAT structures with formula
∈ hyp(B) and Tanimoto ≥ .5 to A's answer; (ii) EXP023 `genlib` edits (v1.1 set plus a bounded semi-synthetic set:
N-/O-acylation C2–C4, methyl / ethyl esters, N-alkylation C1–C3, sulfonylation, halogenation) applied to A's
answer, kept if the formula ∈ hyp(B); novelty filter as in EXP023; (iii) score = z(Mirror on B's native spectra) +
0.5 z(prior) + 1.0 z(Tanimoto to A) + 0.5 · shifted-peak support (fraction of B's peaks explained as A's peaks ±
the modification mass). Weights fixed now; not tuned.
C4. **Insert policy**: NC rows → reciprocal-rank fusion of the NC order and the SIB order (equal weights) in slots
1–20; weak-evidence core rows (lib_max < .7 and A0's rank-1 ≠ engine 2's rank-1) → SIB candidates in slots 16–25
only; all other rows unchanged.
C5. **Probes**: P-NET-A0 and P-SIB (A5). **Rules:** C-kill if P-SIB < .008; C-go if P-SIB ≥ .008 → submit
A0+NC+SIB (or A0+SIB if NC was killed); adopt if public ≥ current base + .005. Secondary kill: if P-NET-A0 < .05
(less than ~10% of A0's credit sits on networked molecules), note that families are rare and do not fund Idea 9.
C6. **Rule question.** Transductive use of hidden *spectra* uses no IDs or structures, but forum thread 752297
(is clustering test spectra allowed?) is unanswered. SIB arms are submitted as measurements; a SIB arm becomes a
**final pick** only if the user accepts that status or the host answers. Write this in `STATUS.md` for the user;
do not post to the forum without the user's approval (`AGENTS.md`).

## Part D — DISTINCT (free add-on)

D1. On BENCH (B0 and, if dumps exist, A0 lists): apply the collision rule (owner by lib_max, then neural margin;
losers' shared structure → rank 2) and require ΔMRR ≥ 0 with no stratum or adduct group significantly worse
(reorder-only, so BENCH is valid). D2. P-COLL probe. D3. If D1 passes and P-COLL ≤ .01, include the rule in the
next arm (labelled DISTINCT); it never ships alone.

## Part E — submissions (≤ 5 per day; hidden runs 4.5–6 h; read the quota before every push)

| Day | Submissions | Purpose |
|---|---|---|
| S1 (first day the stage passes A6) | P-NC-A0, P-NC-MIR, P-NC-FPM, P-COLL | NC gate and the collision bound |
| S2 | A0+NC-best (if B2), NC-CAT+ variant (if B5 or B2), P-NET-A0 | NC confirmation; network structure |
| S3 | P-SIB, DISTINCT arm (if D1 / D3) | SIB gate |
| S4 | A0+NC+SIB or A0+SIB (if C-go) | SIB confirmation |
| reserve | 2 | one repair per failure mode (B4 / stage failure); MIRROR-W2 on A0 as a pre-registered filler only if slots and quota remain |

Expected total: 9–12 submissions, 8–11 kernel versions on the fast path (~300–800 s each; 9,204 of 21,600 s used
on Oct 30, refresh Oct 31 00:00 UTC).

If A0.4 demotes NC-RET, S1 = P-NET-A0, P-COLL, P-NC-A0, and the NC probes move to S3 or later (or are dropped if
the stage is never built); the per-day cap and the reserve are unchanged.

## Budget

| Resource | Amount |
|---|---|
| Local H100 (`research`, `--gres=gpu:h100:N`, N ≤ 2 here) | ≤ 26 GPU-hours: A0 pre-test ≤ 1 h; A6 rehearsals (48-slice ~40 min each × ~4 arms; 467-slice ~3 h; visible fixture ~1.5 h); Mirror scoring for SIB rehearsal |
| CPU (`research_cpu`) | networking, candidate construction, replay, fast-path proofs |
| Disk | ≤ 60 GB under `/mnt/weka/mbedrosian/data/enveda-casmi-2026/CASMI_Experiment_026/` (A0 assets are mounted from EXP025's snapshots, not copied) |
| Kaggle | assets already on Kaggle: EXP025's A0 snapshots (19.1 GB), `exp020-universe-v1` (4.0 GB), `exp020-mirror-v2`; one new private dataset for the stage code and the transformation table |
| Duration | 9–11 days: A0 (½) → A (3) → S1 → C in parallel with S2 → S3 → S4 → report |
| Hidden run | A0 ~4.5 h + NC stage ≤ 45 min + SIB ≤ 45 min < 8 h run cap (9 h limit) |

## Out of scope (recorded so nobody drifts)

Any change to A0's own stages; PubChem-only candidates; third-engine fusion; retuning public thresholds; retraining
the Mirror (Idea 4 is EXP027 if B6 fires); class-3 generation beyond SIB's one-step edits; anything keyed to the
visible test IDs or structures; posting to the forum. Building a compliant base (B-clean) is a separate experiment,
not part of EXP026. Selecting final picks, creating or merging a team: the user's, never the agent's.

## Reporting

`STATUS.md` kept current (stage, running jobs, blockers, next command); `DECISIONS.md` for every deviation;
`manifests/{assets_manifest,decision,result}.json`, per-probe receipts; `reports/SHORT_REPORT.md` (verdict first,
the probe table, the rules applied, resources); `docs/FINAL_CANDIDATES.md` (robust / aggressive, with the
compliance note of `EXP026_IDEAS.md` §4), `docs/COMMUNITY_INSIGHTS.md` (CI-043: probe facts, the host's Oct 27
eligibility statements, the ID-leak closure), `docs/STATUS.md`. Report plainly, including "the no-core group earns
nothing from NC-RET: the zero group is class 3 or unreachable".
