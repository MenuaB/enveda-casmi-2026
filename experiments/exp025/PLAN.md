# EXP025 — sync to the .477 frontier; fix retrieval for molecules without [M+H]+

Designed 2026-10-29. Six and a half weeks left (merge Dec 7, deadline
Dec 14).

## Why

- **Base:** B0 (`exp024-b0` v1, public .463), a faithful reproduction of
  `ahmedberatozer/casmi26-v22-n1-challenger`. Alternatives: B2 .467, and
  B1W20 .471, our best public score (rank ~493 of 4,309).
- **The public cluster is now .477** (276 teams):
  `busyaprime/lb-0-477-two-0-472-fixes-merged-the-right-way` and
  `alexchilton/casmi26-lb-0-477-0-472-weights-fragment-check` (both
  Oct 29). The top is .516.
- **EXP024's mechanism finding.** On BENCH v1, molecules without an
  [M+H]+ spectrum rarely have their answer in the list the forward models
  score:

  | Group | Truth in scored list |
  |---|---|
  | All no-[M+H]+ molecules | 13% (65 of 498) |
  | [M+NH4]+ / water-loss only | **5% (17 of 366)** |

  Inside the list, Mirror ranks the truth at MRR .34–.41.
- **That points at first-stage retrieval** for those molecules. It's the
  best-supported hypothesis for the ~55 hidden public molecules R/B0 earns
  nothing on, and it's where the public frontier's largest steps (N1A / N1)
  acted. EXP021 measured that hidden molecules without a core adduct earn
  about .004.

## Part A — sync to the .477 frontier (arm A0)

- Use EXP024's selection protocol exactly, recorded in
  `manifests/source_selection.json` before any score.
  - Candidates: the two .477 notebooks above, plus any newer
    higher-scoring public notebook found when the experiment starts.
  - Order: leak audit (no hard-coded test IDs or visible structures) →
    every asset pinnable, licences recorded, new non-commercial assets
    flagged → the exact scored version pullable and hashable → fits our
    packaging and the 9 h limit → score.
- **A0 is a faithful reproduction** with EXP024's packaging-only
  deviations (D1–D6).
- **Rule A:** A0 becomes the base if public ≥ .470. Otherwise check the
  receipts and keep B0.
- Also write a short diff list: what the .477 notebooks change relative to
  B0. If the Mirror arms touch the same stage, record that.

## Part B — diagnose the no-[M+H]+ retrieval failure (BENCH, labels for diagnosis only)

Use the EXP024 BENCH stage dumps of B0 (1,135 molecules). Groups:

- NH4_WL: 416;
- NEG_ONLY: 113;
- OTHER: 51;
- HAS_H: 555, the control.

For every molecule without [M+H]+, record where the truth is lost, as
mutually exclusive, ordered steps:

| Step | Question |
|---|---|
| **W** | Neutral mass: does each spectrum's computed neutral mass (from precursor and labelled adduct) land within 10 ppm of the truth? Check the water-loss, NH4, Na, K and formate arithmetic per adduct. |
| **S** | Source: is the truth in any source we use (train, pool, COCONUT, engine-2 catalogue, PubChem tier, PubChemLite, ChEBI / LIPID MAPS)? |
| **F** | Formula: is the truth's formula among the EXP020 formula hypotheses (k ≤ 3)? |
| **E** | Engines: truth rank in engine 1's full scored set, engine 2's list, the PubChem channel's order, and the fused top 40. Which engine loses it first, and by how much? |
| **R** | In the scored list: forward-model / final rank (EXP024 already measured this part). |

Also test **why** engine 1 fails on these spectra: score the truth with
engine 1's FPNet on the native spectrum vs the spectrum relabelled as
[M+H]+, shifted by the adduct mass difference where that applies. That
shows whether the fingerprint model is adduct-blind or the input is wrong.

**Taxonomy table:** counts and shares per group of W / S / F / E / R.
Commit it before designing Part C.

## Part C — the fix, chosen by the taxonomy (mapping fixed now)

| Dominant failure | Fix |
|---|---|
| **W** (neutral-mass arithmetic) | A deterministic correction to the adduct handling. It's a bug fix, so it applies to every arm. |
| **E** (truth in sources and formula, but ranked out by the engines) | **NOH list:** for no-[M+H]+ molecules only, a formula-restricted candidate list (EXP020 Part A/B machinery, `N_max` 500 preselected by fingerprint + prior). Score it with Mirror on the **native** adduct spectra; variant: + FPNet on the relabelled spectrum. It enters fusion as a third engine via reciprocal-rank fusion, with weight and slots chosen on BENCH half T. HAS_H molecules are untouched by construction. |
| **F** | Widen the formula hypotheses for no-[M+H]+ molecules only (k up to 5, adduct-aware), then the same as E. |
| **S** (truth absent from all sources) | Nothing to fix by retrieval. Report it. That part is class 3 and closed by EXP023. |

If two failures each exceed 25%, fix both in order W → F → E.

**Local selection (EXP019 rules):** tune on BENCH half T, read half C once
per candidate, log the reads in `manifests/c_ledger.jsonl`. Acceptance on
half C:

1. HAS_H rows byte-unchanged;
2. no stratum or adduct group significantly worse;
3. the NH4_WL + NEG_ONLY combined gain has CI lower bound > 0;
4. a written mechanism.

## Part D — hidden checks and submissions

- **NOH probe (1 submission):** the base's own lists only on molecules
  without an [M+H]+ spectrum, placeholders elsewhere (EXP021 machinery).
  The score is the credit the base earns there now, i.e. the most a change
  restricted to those molecules can lose. If it's ≤ .005, the downside of a
  NOH-only change is bounded at about one molecule.
- **Fix arms** on the current base (A0 if adopted, else B0): every accepted
  Part-C candidate, plus at most two labelled variants (e.g. NOH-list
  weight). Port the fix to A0 with a parity check if the base changed: the
  replay on the A0 dumps must reproduce A0 byte-for-byte with the fix off.
- **Decision rule:** adopt a fix as the new base if:
  - public ≥ base − .003;
  - the half-C acceptance holds;
  - and the NOH probe bound is ≤ .005.
  If the fix's public score is ≥ base + .008, note it as a measured gain.
  If it's lower, the local and probe evidence still decide, unless the
  public score is below base − .003.
- **Final candidates:** update `docs/FINAL_CANDIDATES.md` (robust = the
  adopted base; aggressive = the best public alternative, e.g. B1W20-style
  on the new base) and the evidence behind each.

**Order of submissions** (up to 5/day):

- day 1: A0 and the NOH probe;
- then the fix arms as they pass local acceptance;
- the Mirror-weight variant on the new base only if spare slots remain.

## Budget

| Resource | Amount |
|---|---|
| Local H100 | ~30 GPU-hours (A0 rehearsals; NOH-list Mirror scoring on BENCH; an A0 BENCH run with dumps only if the fix must be re-validated on A0); at most 4 GPUs at once; release when idle |
| CPU | taxonomy, formula hypotheses, replay |
| Disk | ≤ 60 GB under `CASMI_Experiment_025/` |
| Duration | 4–5 days |

## Out of scope

Class-3 generation; PubChem expansion for core-adduct molecules (EXP020);
retuning public thresholds; retraining Mirror; anything keyed to the
visible test IDs or structures.
