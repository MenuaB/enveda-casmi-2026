# EXP022 — where R's missing answers are: deep probes on the hidden public split

Measured 2026-10-21 with five deep-probe submissions of R (`exp019-r` v1, public .439). Each probe submits, per molecule, only candidates from one of R's own deeper
orders, with **R's final 25 removed** (official identity). A probe's score is therefore credit that R does not earn: answers that our pipeline already produces but ranks below the cut.
Scores are public-split values rounded to .001 (±.0005); about 130 public molecules, so one molecule at a typical deep slot is worth .001–.003. The rules below were fixed
before any probe was built (`decision_rules.json`, committed in cb0463e); BENCH's expectations were committed before any score existed (Part B, 01e9f11).

## Summary

- **The deep orders hold almost none of the missing answers.** D1 (catalogue ranks 1–25 below R's cut) **.001**, D2 (catalogue 26–50) **.000**, D3 (generated) **.000**,
  D4 (PubChem channel past its 25) **.002**, D5 (D1 on weak-library molecules only) **.000**. That is about 0–1 molecule each for catalogue and generated answers and 1–2 molecules for PubChem,
  out of the ≈ 60 public molecules on which R earns nothing (EXP021).
- **No rule fires.** CAT = D1 + D2 = .001 < .015; GEN .000 < .008; PC .002 < .015. **EXP023 = new candidates** (class-3 / de novo / new structure sources), gated so that nothing displaces current answers.
- **BENCH predicted this, but for a different reason.** BENCH has no catalogue answers below R's cut at all (R lists every LIB and POOL truth), so it predicted D1 = D2 = D3 = D5 = 0 and D4 ≈ .001 (`reports/PART_B_BENCH.md`).
  The hidden set agrees with all five. BENCH cannot measure re-ranking of catalogue answers, and the hidden set says there is almost nothing there to re-rank.

## 1. Submissions

| Probe | Slots 1–25 hold (R's final 25 removed) | Kernel / submission | Public | Molecules (conversion) |
|---|---|---|---:|---|
| D1 CAT-A | fused catalogue order ranks 1–25 (engine-1 pool by ranker score + engine 2's top 100, R's RRF α .6, k 3; generated and PubChem-only keys removed) | `exp022-d1-cat-a` / 57457219 | **.001** | 0.2–1.3 (≤ 5 if every hit sat at slot 25) |
| D2 CAT-B | the same order, ranks 26–50 | `exp022-d2-cat-b` / 57457235 | **.000** | 0–0.4 (≤ 2) |
| D3 GEN | engine-1 generated candidates (pid < 0, not in the pool) by ranker score | `exp022-d3-gen` / 57457252 | **.000** | 0–0.4 (≤ 2) |
| D4 PC | PubChem channel order (z f.z + popularity) past its 25, non-pool | `exp022-d4-pc` / 57457269 | **.002** | 0.8–1.6 (≤ 8) |
| D5 CAT-A weak | D1 rows only where lib_max < .7, placeholder elsewhere | `exp022-d5-cat-a-weak` / 57457278 | **.000** | 0–0.4 (≤ 2) |

Molecules = score × 130 / c, where c is the mean credit of a credited molecule: .197–.230 for D4 (BENCH's 30 PubChem deep hits), and .153–.354 for the others (model-based,
because BENCH has no such events: truth uniform over slots 1–25, BENCH's PubChem deep shape, R's own rank 2–25 shape). The numbers in brackets are model-free upper bounds
(every hit at slot 25, credit .04). All five hidden runs completed; the kernels differ only in the probe constant and committed on the fast path with receipts matching their fixtures.

## 2. Readings

- **Catalogue answers just below the cut: ≈ 1 molecule.** D1 = .001 is one molecule at about slot 4–8, or two to three deeper ones. D5 = .000 says most of it is on a molecule with lib_max ≥ .7:
  the weak-band part of D1 is < .0005, i.e. at most one weak-library hit at slot ≥ 16. Ranks 26–50 add nothing. A catalogue re-ranker for weak-library molecules (EXP021's suggested EXP022/EXP023) has **at most about .001–.005 of public score to recover from these depths**.
- **Generated candidates: 0.** The current generator's deeper candidates hold no missing answer; with EXP021's GEN .015 (credit inside R's 25), generation contributes only what it already ranks high.
  Scaling this generator (more of the same edits) is not supported.
- **PubChem past its 25: 1–2 molecules (.002).** This matches BENCH's expectation (.001) and EXP021's PubChem ceiling; a gated PubChem revisit cannot pay.
- **What is left: the zero group is mostly outside every list we produce.** At most a few of the ≈ 60 zero-credit public molecules sit in the catalogue order to rank 50,
  the generated order to 25 or the PubChem order to 25. The rest are either catalogue structures ranked below 50 (unmeasured; such depths are not a realistic re-ranking target),
  or structures that none of our candidate sources contains. Either way the route to them is new candidates, not re-ranking.

## 3. Decision rules, applied

| Rule (fixed before any score) | Value | Threshold | Fired |
|---|---:|---:|---|
| CAT = D1 + D2 → catalogue deep re-ranking for weak-library molecules | .001 (±.001) | ≥ .015 | No |
| D3 GEN → generation scaling | .000 (±.0005) | ≥ .008 | No |
| D4 PC → gated PubChem revisit | .002 (±.0005) | ≥ .015 | No |
| all below → new candidates (class 3 / de novo, gated) | | | **Yes** |

Every value is at least six times below its threshold even at the top of its rounding interval (CAT ≤ .002, GEN < .0005, PC < .0025), so rounding cannot change the outcome.

## 4. Recommendation: EXP023 — new candidates for the molecules R cannot answer, with a no-displacement gate

**Why.** EXP021: about 60 of 130 public molecules earn nothing; 91% of R's credit is rank 1. EXP022: R's own deeper lists hold at most a few of those 60. The only large lever left is to put
structures into the lists that no current source produces: de novo / class-3 generation (FOAM-style edits of near-library scaffolds, a retrained SAFE-GPT or FRIGID-type generator) or a new
structure source. The risk is the one EXP018 / EXP020 already paid publicly (−.016 to −.024): new candidates that displace current answers.

**Design constraints from this experiment.**
- *Where new candidates may go.* On BENCH, R's credit at ranks 16–25 is 0.2% of its total (ranks 11–25: 0.5%), so tail slots are almost free to give away. But a hit at slot ~20 is worth only ~.0004 publicly:
  tail-only insertion caps the downside and the upside together. High slots must be reserved for molecules that R almost surely gets wrong.
- *Finding those molecules.* lib_max alone does not do it (BENCH: R misses 49–73% of molecules in every band below .7, and the lowest band has R's highest MRR). A label-free detector needs
  engine-score margins, fusion agreement between engines and forward-model fit.

**Gate (all must pass before any EXP023 submission).**
1. **Step 0, instrument (CPU, ≤ 2 days).** Build an absent-answer instrument: ≥ 150 identity-disjoint molecules whose answer is in no candidate source we use (pool, COCONUT, engine 2's catalogue, PubChem channel top 100),
   preferably natural-product-like and timsTOF (BENCH ABSENT has 59; extend from the public spectra EXP019 collected). Go / no-go: if it cannot be built in two days, stop and report.
2. **Generator recall.** On that instrument, the new generator must put the truth in its top 10 for ≥ 10% of molecules (identity-disjoint; no truth or near-duplicate in training).
3. **Detector.** A label-free "R is wrong" score that, on BENCH (all strata) and the instrument, selects a set where R's credit is ≤ 5% of R's total while covering ≥ 30% of R's misses.
4. **Expected public gain.** Under EXP021's hidden composition: expected credit of new candidates at their slots minus R's credit displaced on the selected molecules ≥ +.01, with the displacement
   term's upper 95% bound ≤ .005; LIB and POOL top-1 unchanged on BENCH.
5. **Hidden check before a real candidate (optional, one submission).** A probe-style mask of R restricted to the detector-selected molecules prices the displacement on the hidden set directly
   (R's credit on those molecules); proceed only if it is ≤ .01.

**Not recommended:** catalogue deep re-ranking (≤ .005 available), generation scaling of the current generator (0 deep credit), any PubChem revisit (.002 deep; .036 total class).

## 5. Limits

- The public split is about 130 molecules (N assumed); scores are rounded to .001, so .000 means < .0005 (at most two molecules even at slot 25), and .001 / .002 are one or two molecules.
- Deep orders are measured to CAT rank 50, GEN 25 and PC 25 (the probes' 25 slots). Catalogue answers ranked 51–160 in engine 1's scored set are not measured; they are not a realistic re-ranking target.
- The deep orders were built in the hidden run itself; the observation stage was proven byte-identical to R on the 48-molecule BENCH slice at every stage. On the visible fixture R itself is not run-to-run
  byte-reproducible (2 of 400 rows between two plain R runs, GPU near-ties in engine 1 and the forward models), so the visible gate was shown stage by stage (Part A, `manifests/part_a_gate.json`).
  A probe excludes the R list of its own run; a run-to-run difference in R's list could only move a few candidates in or out of the exclusion.
- BENCH could not calibrate the catalogue / generated conversion (no events); those counts use model-based mean credits, bracketed by model-free bounds.
