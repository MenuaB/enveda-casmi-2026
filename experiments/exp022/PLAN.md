# EXP022 — split the zero-credit molecules: deep probes, then choose the investment

Designed 2026-10-20. Base: **R** (`exp019-r` v1, public .439). No new
models and no change to R's submitted lists.

## Why

EXP021 decomposed R's .439 on the hidden public split:

| Source of credit | Score |
|---|---|
| TRAIN | .146 |
| OTHER (pool / COCONUT / engine-2, non-train) | .241 |
| PUBCHEM | .036 |
| GEN | .015 |
| TOP1 | .401 |
| lib_max < .7 | .294 |

- **About 60 of ~130 public molecules (30–50%) earn nothing.** Their
  answer isn't in R's top 25. That's the largest pool of missing score.
- Re-ordering inside current lists is worth at most ~.04–.09, realistically
  +.02–.04. PubChem's ceiling is ~.01.
- EXP021's own report said not to invest in class 3 or in a new catalogue
  ranker "until the zero group is split".

**This experiment splits it.** Are the missing answers candidates our
pipeline already produces but ranks below 25 (catalogue, generated or
PubChem), or are they in no list we produce?

## Part A — deep lists (observation only)

Add an observation stage to R that, **without changing R's final lists**,
builds per molecule:

- **Deep catalogue order (CAT):**
  1. engine 1's full scored candidate set ordered by its ranker score,
     pool candidates only, no generated ones;
  2. engine 2's list extended to its top 100 (observation-only rerun of its
     output step if needed);
  3. fuse 1 and 2 with R's reciprocal-rank fusion constants (α .6, k 3);
  4. remove generated keys, PubChem-only keys and anything in R's final 25.
- **Deep generated order (GEN):** every generated candidate (`pid == -1`)
  in engine 1's scored set, ordered by engine 1's ranker score, excluding
  anything in R's final 25.
- **Deep PubChem order (PC):** the PubChem channel's ordering extended past
  its current 25 to its top 100, excluding pool keys and R's final 25.
  Observation only.

**Invariance proof (required before any push).** On the visible fixture and
a 48-molecule BENCH slice, R's final lists with the observation stage must
be **byte-identical** to R's without it. Measure peak RAM and the added
runtime: hidden runs must stay ≤ 9 h with at least 1 h margin.

## Part B — what the deep lists hold locally (BENCH, labels allowed for evaluation)

Run R + the observation stage on BENCH v1. That's one GPU run of
~1,135 molecules, ~5–6 H100-hours. Report, per stratum and for the
**weak-library subset** (lib_max < .7, the hidden-like band):

- truth position in each deep order (CAT 1–25, 26–50, 51–100; GEN 1–25;
  PC 1–25);
- the probe score each deep probe would earn;
- **the conversion** from probe score to an approximate count of molecules,
  using BENCH's distribution of truth positions inside the deep lists.
  Every hidden number in Part D needs this.

## Part C — five deep probes on the hidden set (one day of submissions)

Each probe submits, per molecule, only deep candidates in their deep order
(25 slots), using EXP021's probe machinery, placeholders and fast path. R's
own top 25 are excluded, so **each score is credit R does not already
earn**.

| Probe | Slots 1–25 hold | Score = |
|---|---|---|
| **D1 CAT-A** | deep catalogue order, ranks 1–25 | missing answers our engines rank just below the cut |
| **D2 CAT-B** | deep catalogue order, ranks 26–50 | missing answers further down |
| **D3 GEN** | deep generated order, ranks 1–25 | missing answers the current generator already makes |
| **D4 PC** | deep PubChem order, ranks 1–25 | missing PubChem-only answers (expected small) |
| **D5 CAT-A, weak band only** | D1 restricted to molecules with lib_max < .7 | where the deep catalogue credit sits |

Sensitivity: a missing answer found at deep-list position p adds about
.0077/p. One molecule at a typical deep position is worth ~.001–.004, and
scores are rounded to .001. **Read these as "deep MRR available",** with
Part B's conversion giving rough counts. Don't over-read differences under
.003.

## Part D — decision rules (fixed now, before any score is read)

Let `CAT = D1 + D2`.

| If | Then EXP023 is |
|---|---|
| **CAT ≥ .015** | **Catalogue deep re-ranking for weak-library molecules.** Bring deep catalogue answers into the top 25 without displacing current ones: a gated insertion or re-scoring with Mirror/GLACIER and the prior, judged on a hidden-like instrument. Part B's weak-library numbers say whether BENCH can serve as that instrument. |
| **D3 GEN ≥ .008** (half of today's .015) | **Generation scaling.** The current generator already finds missing answers. Improve its ranking and gating, and widen it carefully: a wider generator once cost .024 publicly. |
| **D4 PC ≥ .015** | Revisit PubChem with strict gating (unlikely after EXP018/020). |
| **All below threshold** | The missing answers are in no list we produce. The only large route is **new candidates**: de novo / class-3 generation (FOAM-style edits, SAFE-GPT/FRIGID-retrained) or new structure sources, gated so nothing displaces current answers. |

If several fire, rank them by deep credit per GPU-day and pick one. Write
the EXP023 recommendation with its own gate.

## Submissions

Five deep probes on one day (5/day). Each is its own kernel, differing
only in the probe constant. Fast path; read the quota before every push.
At most two batch GPU sessions at once on Kaggle: push in pairs and wait
for COMPLETE. One implementation repair per failure mode; resubmit the next
day.

## Budget

| Resource | Amount |
|---|---|
| Local H100 | ~8 GPU-hours (BENCH run with observation, visible/BENCH-slice invariance runs, fast-path proofs); at most 2 GPUs at once |
| Disk | ~20 GB |
| Kaggle | 5 versions, 5 submissions; quota ~250 s per version |

## Out of scope

Changing R's submitted lists; training models; anything keyed to the
visible test IDs or structures.
