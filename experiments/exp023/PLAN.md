# EXP023 — class-3 candidate generation, scored on the hidden set by masked probes

Designed 2026-10-21. Base: **R** (`exp019-r` v1, public .439).

## Why

EXP021 and EXP022 located the missing score:

- R earns .439. 91% of that is rank 1. Catalogue answers (pool / COCONUT /
  engine 2) are already in R's top 25.
- **About 60 of ~130 public molecules earn nothing.** EXP022's deep probes
  found at most ~3 of their answers anywhere in R's deeper lists:
  catalogue to rank 50, generated, and PubChem to 100.
- By elimination, most of those ~60 (roughly 40–55, i.e. 30–40% of the
  hidden set) are **structures absent from every source we use**: class 3.
  That fits the host's description ("real or potential natural molecules
  and their analogs"; "enough novel structures") and the forum's guessed 39%.
- R's existing generator already earns .015, about 2 public molecules, so
  novel answers can be reached. Its deeper output earns 0.
- **Literature:** with the answer absent from databases, top-1 is 2–10%
  (FOAM: 1.5–11% top-1, 10–31% top-10). On ~45 molecules that's 1–5
  molecules, +.01 to +.04 publicly. The leaders' lead over the public
  frontier is about +.045.

## The method in one paragraph

Generate novel, exact-formula candidates per molecule from known structures
by biosynthetic edits and search, rank them with our forward models, and
**measure each generator directly on the hidden set with a masked probe**.
The probe submits only the generator's novel candidates, with R's top 25
excluded, so its score is exactly the new credit that generator would add,
at zero risk to the base. That's our scoreboard on the real target
distribution, at about one-molecule resolution. A local absent-answer
dev set is used for engineering and weights, not for selection. Integration
into R is a separate step with its own no-displacement test.

## Part A — shared machinery

### A1. Formula hypotheses

Reuse EXP020's deployable formula score (`full_noR`: posterior ≥ .99, at
most 3 formulas, recall .98 on BENCH). Candidates must match one of the
hypotheses exactly.

### A2. Seeds (per molecule, label-free)

1. R's final top 10 and engine 1/2's top 20 (catalogue structures close
   to the answer).
2. Structures of engine 1's analogue spectra (the library hits it already
   uses).
3. **Reverse-edit seeds:** for each target formula F and each edit e in the
   edit set, universe structures with formula F − Δe. Draw them from
   COCONUT / LOTUS / NPAtlas / pool first, PubChem optionally (separate
   variant). Cap per edit by the existing fingerprint score + prior.

### A3. Edit set

Start from `casmi_harness/edits.py` v1.0: hydroxylation, O/N/C-methylation,
hexose/pentose/deoxyhexose glycosylation, acetyl, malonyl, coumaroyl,
galloyl, prenyl, sulfate, dehydration, ±2H, lactonisation. Add as v1.1, if
useful: demethylation, deglycosylation, other acyl sugars, epoxidation,
O-glucuronidation, caffeoyl/feruloyl esters. Each edit carries a prior
weight from how often it relates NP pairs in COCONUT (compute once,
offline).

### A4. Novelty filter

Keep only valid structures whose official key is **not** in the universe
(PubChem + COCONUT + pool + engine 2's catalogue). Those are R's domain
already. Add an NP-likeness floor and basic sanity (valence, charge,
ring strain).

### A5. Scorer

`z(Mirror) + w_g·z(GLACIER, [M+H]+ routing) + w_f·z(FPNet f·z) + w_p·z(NP prior) + w_e·log(edit prior)`

- Mirror covers all adducts it was trained on. FPNet `f·z` is engine 1's
  predicted fingerprint logits dotted with the candidate fingerprint.
- Choose the weights on the **local dev set**. Use a small grid and keep
  it fixed for all variants.

### A6. Runtime

The hidden run must stay ≤ 9 h with ≥ 1 h margin. R itself takes about
4–5.4 h.

- Generation budget: ≤ 2.5 h on a T4.
- Order of work: prefilter candidates cheaply (FPNet `f·z`, NP prior),
  then Mirror-score at most `N_gen` per molecule (start at 1,000, fewer if
  timing requires).
- Use EXP020's v2 Mirror runner: parallel featurisation, fp16, batch 32.
- **Fail open:** an unreached molecule simply gets no generated candidates.
  Record that in the receipt.

## Part B — local dev set (engineering and weights only)

Label-allowed, identity-disjoint absent-answer molecules:

- BENCH ABSENT: 59 molecules, timsTOF, the most hidden-like;
- EXP015 C3-time: 350, with the pre-2024-12 universe as the only candidate
  source;
- EXP015 C3-absent: 350, no PubChem record. Check that none is in COCONUT
  or the pool.

For each, the universe and seeds must exclude the truth and its key twins
(for C3-time, only pre-cutoff structures). Report per set:

- truth in the generated pool;
- truth top-1 / top-10 / top-25 after scoring;
- MRR;
- the share whose truth is one or two edits from a seed (EXP015 measured
  9–11% NP-seed reach on C3-time).

These numbers guide engineering. **They do not select the hidden
variants.**

## Part C — generator variants and hidden probes (scoreboard)

| Variant | Seeds | Generation |
|---|---|---|
| **V1 FWD-R** | R top 10 + engine top 20 | 1 forward edit |
| **V2 REV-NP** | reverse-edit seeds from NP DBs + pool | 1 forward edit to F |
| **V3 REV-ALL** | V2 + PubChem reverse-edit seeds | 1 forward edit |
| **V4 GA** | V1 ∪ V2 seeds | FOAM-style formula-constrained mutation/crossover, ~5 generations, Mirror fitness, fixed budget |
| **V5 UNION-2** | V1 ∪ V2, plus a second edit on the top 50 | joint scoring |

An optional V6 (a SAFE-GPT sampler, Apache, conditioned on formula and
predicted fingerprint) goes in round 2, only if V1–V5 show any signal.

**Probe for each variant.** Per molecule, slots 1–25 hold the variant's top
25 novel candidates in score order. Molecules with no candidates get one
placeholder, `C` (EXP021/022 machinery). R's lists are not touched, and
none of R's top 25 can appear because candidates are novel by
construction.

- **Score = new public credit available from that generator.**
- One molecule at rank 1 adds .0077; at rank 5 about .0015.

Round 1 (one day): V1–V5. Round 2 (next day): up to 5 refinements of the
best variant (edit set v1.1, weights, `N_gen`, V6). Each round's choice
comes from the probes, plus the dev set where the probes tie. Generator
cost is the tie-breaker.

## Part D — integration into R (real candidates)

### D1. Detector: "R is probably wrong here"

Label-free features:

- R's top-1 fused score and its margin over rank 2;
- whether engines 1 and 2 agree on the top-1;
- R top-1's forward-model fit (Mirror/GLACIER similarity) against the best
  generated candidate's fit;
- `lib_max`;
- the pool's candidate count in the window.

Fit it on BENCH all strata plus the dev set (labels: R's top-1 wrong). Pick
the operating point on BENCH and dev only.

### D2. Displacement probe (1 submission)

A mask of R that keeps R's full lists **only on detector-selected
molecules**, with placeholders elsewhere. Its score is R's credit on those
molecules, i.e. the most an insertion there could displace. Proceed with
insertion at high slots only if it's ≤ .01. Otherwise move the operating
point and re-probe once.

### D3. Integration candidates (real submissions)

- **I-TAIL:** R with generated top candidates in slots 16–25 on all
  molecules. Nearly free on displacement (R's BENCH credit at 16–25 is
  0.2%), but each hit is worth only ~.0004.
- **I-GATE:** on detector-selected molecules, the best generated candidate
  goes to slot 2 (or slot 1 when its forward fit beats R's top-1 by a
  margin set on dev), the next ones to slots 3–5, and the tail to 16–25.
  Elsewhere, I-TAIL.

## Decision rules (fixed now)

1. **Generator signal:** the best round-1 probe must score ≥ .008 (about one
   molecule at rank 1). If round 1 is all < .008, run round 2 once. If it's
   still < .008, stop the class-3 effort and report it. That would be strong
   evidence that small-edit generation can't reach the hidden novel
   structures.
2. **Adopt an integration candidate** as the new base only if:
   - public ≥ R + .008 (about one molecule net), and
   - BENCH LIB and POOL top-1 change on ≤ 1% of molecules, and
   - the dev-set gain is > 0.
   A candidate that's ≥ R but fails the margin goes into
   `docs/FINAL_CANDIDATES.md` as the "aggressive" option.
3. **Generalisation guard:** the chosen variant must win by whole molecules
   (≥ 2 more molecules than the runner-up's credit implies), not by .001–.002.
   Otherwise prefer the simpler, cheaper generator.

## Submissions

There's no fixed cap; use up to 5 per day:

- day 1: V1–V5 probes;
- day 2: refinements;
- day 3: the D2 displacement probe plus I-TAIL / I-GATE;
- later days: refinements of the integration.

Fast path for every version. Push in pairs, since Kaggle allows only two
GPU sessions at once. Read the quota before every push; fast-path versions
cost about 820 s now. Weekly quota is 21,600 s, so plan for about 20
versions a week.

## Budget

| Resource | Amount |
|---|---|
| Local H100 | ~30 GPU-hours (dev-set generation and Mirror scoring for 5 variants, BENCH displacement checks, rehearsals); at most 4 GPUs at once; release when idle |
| CPU | edits, reverse-edit index, novelty filtering, NP prior, detector |
| Disk | ≤ 100 GB under `CASMI_Experiment_023/` |
| Duration | 4–6 days |

## Out of scope

Retraining Mirror or the engines; PubChem expansion; changes to R outside
the integration candidates; any use of the visible test IDs or structures.
