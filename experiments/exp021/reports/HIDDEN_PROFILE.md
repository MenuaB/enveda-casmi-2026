# EXP021 — what R's .439 is made of on the hidden public split

Measured 2026-10-19/20 with one control and eight masked submissions of R (`exp019-r` v1, public .439). Every probe is R's own final lists with a post-processing mask, so the probes
**partition R's score exactly** and need no noise model across systems. Numbers are public-split scores rounded to .001 (±.0005 each); the public split has about 130 molecules, so one
molecule is worth about .0077. Counts of molecules below assume N = 130 and are ranges, not claims.

## Summary

- **The control passed.** The EXP020 FP1 notebook with the third-engine stage off (`MF_W3 = 0`) scored **.439 = R**. Packaging and environment are neutral; the three EXP020 drops
  (FP1 .417, MF1 .415, GF1 .416) were **real harm from the third engine on the hidden mix**.
- **Closure holds.** P1 + P2 + P3 + P4 = .146 + .036 + .241 + .015 = **.438** vs R .439 (gap −.001, tolerance ±.003). The probe mechanism is sound; the same arithmetic reproduced R exactly on
  labelled BENCH lists (48 molecules, gap 5.6e-17).
- **R's credit by candidate class:** training identities **33%** (.146), pool / COCONUT / engine-2 catalogue structures without training spectra **55%** (.241), PubChem-only **8%** (.036),
  generated **3%** (.015). BENCH v1 credit was 19% / 24% / 57% (LIB / POOL / PUBCHEM): **BENCH weights PubChem-only answers five to seven times more than the hidden set earns from them** (57% of BENCH credit vs 8% for PUBCHEM, 12% with GEN).
- **91% of R's credit is rank 1** (top-1 accuracy .401 ≈ 52 molecules); ranks 2–25 earn .038.
- **67% of R's credit (.294) comes from weak-library molecules** (lib_max < .7); molecules with lib_max ≥ .9 earn only .023 (5%), .7–.9 earn .122 (28%). All 400 visible molecules have lib_max ≥ .988,
  so the visible set says nothing about this mix. **99% of the credit (.435) comes from molecules with a core adduct** ([M+H]+ or [M−H]−).
- **About half the hidden public molecules earn nothing from R** (≈ 60 of 130; composition-based range 38–64). The probes cannot say what they are; that group is the largest unattributed headroom.
- **Decision table** (thresholds fixed before any score was read): weak band ≥ .10 **triggered** (.294); non-core adducts triggered numerically but model-dependent; PubChem ≤ .02, R − TOP1 ≥ .06 and
  GEN ≈ 0 **not triggered**. Recommended next experiment: **EXP022, weak-library catalogue-answer (OTHER-class) ranking, with a hidden-like instrument built first** (Section 6).

## 1. Submissions

| Probe | What stays at its rank | Kernel / submission | Public score | Hidden-run time |
|---|---|---|---:|---|
| CTRL | FP1 notebook, `MF_W3 = 0` (R's lists) | `exp021-ctrl` v1 / 57392316 | **.439** | ~5.0 h |
| P1 TRAIN | candidates that are training identities | `exp021-p1-train` / 57395725 | **.146** | ~4.7 h |
| P2 PUBCHEM | PubChem-channel-only candidates (not pool, not engine 2) | `exp021-p2-pubchem` / 57395702 | **.036** | ~5.0 h |
| P3 OTHER | pool / COCONUT / engine-2 candidates, not training | `exp021-p3-other` / 57395703 | **.241** | ~5.0 h |
| P4 GEN | engine-1 generated candidates (pid < 0, not in pool) | `exp021-p4-gen` / 57413274 | **.015** | ~4.8 h |
| P5 TOP1 | first candidate of every row | `exp021-p5-top1` / 57404187 | **.401** | ~5.1 h |
| P6 LIB-HI | full rows where lib_max ≥ .9 | `exp021-p6-lib-hi` / 57413325 | **.023** | ~4.8 h |
| P7 LIB-MID | full rows where .7 ≤ lib_max < .9 | `exp021-p7-lib-mid` / 57413341 | **.122** | ~4.7 h |
| P8 CORE-ADDUCT | full rows of molecules with ≥ 1 [M+H]+ or [M−H]− spectrum | `exp021-p8-core-adduct` / 57413350 | **.435** | ~4.9 h |

Mechanism (EXP014's, ported to R): kept candidates keep their exact positions; masked positions become ordinary distinct placeholder molecules under 143 Da (hidden masses start at 157 Da);
a fully masked row is `C`. Candidate classes are disjoint in the order TRAIN → GEN → PUBCHEM (in the PubChem channel, not in the pool, not in engine 2's list) → OTHER. The eight kernels differ only in
`EXP021_PROBE`; all committed on the fast path with receipts that match their fixtures (`manifests/kaggle_receipt_p*_v1.json`). In the two local rehearsals only 12 of 10,000 (visible) and 10 of
1,200 (BENCH mini) candidates were in both the PubChem channel and engine 2, so the "channel-only" definition moves under 1% of candidates.

## 2. Decomposition of R's .439

| Cut | Probe(s) | Credit | Share of R |
|---|---|---:|---:|
| TRAIN | P1 | .146 | 33.3% |
| PUBCHEM (channel-only) | P2 | .036 | 8.2% |
| OTHER (pool / COCONUT / engine 2, non-train) | P3 | .241 | 54.9% |
| GEN | P4 | .015 | 3.4% |
| **sum of the four** | P1+P2+P3+P4 | **.438** | closure gap −.001 |
| rank 1 | P5 | .401 | 91.3% |
| ranks 2–25 | R − P5 | .038 | 8.7% |
| lib_max ≥ .9 | P6 | .023 | 5.2% |
| .7 ≤ lib_max < .9 | P7 | .122 | 27.8% |
| weak band, lib_max < .7 | R − P6 − P7 | .294 | 67.0% |
| core adducts | P8 | .435 | 99.1% |
| other adducts only | R − P8 | .004 | 0.9% |

Rounding: a difference of two scores carries ±.001, the weak band ±.0015, the class sum ±.002.

**Readings**

- **Training identities are a stable third.** EXP014's A-TRAIN was .126 of .393 (32%) on the older system; P1 is .146 of .439 (33%). The non-training credit grew from .267 to .293.
- **Catalogue answers without training spectra carry the score.** P3 alone is .241. These are the natural products in COCONUT / pool / engine-2 lists, found when the library does not match.
- **PubChem-only answers are small** (.036, about 8%), although BENCH's largest stratum is PubChem-only. **Generated candidates fill many slots but rarely hit:** they are 24% of the candidates in the visible
  rehearsal lists (2,407 of 10,000) and 11% in BENCH mini, and earn .015.
- **Ranking.** Credit below rank 1 is only .038, but that is not the headroom. Using BENCH's rank distribution (molecules below rank 1 have mean reciprocal rank .31), R's .038 corresponds to about
  **14–16 molecules in the lists but not at rank 1** (BENCH overall .31, LIB+POOL .35, PubChem core .30). Moving all of them to rank 1 would add **+.07 to +.09** (ceiling; a realistic fraction is far lower).
  Together with 52 top-1 hits, about 66–68 molecules (51–52%) are credited and **about 62–64 (≈ 48%) are not**.
- **The visible fixture is not a picture of the hidden set.** All 400 visible molecules have lib_max ≥ .988 and 98% have a core adduct; on the hidden split lib_max ≥ .9 carries 5% of the credit.
  The visible commit therefore never exercises R's weak-library paths, and anything gated on lib_max < .7 (as EXP020's stage was) acts on 67% of the hidden credit.
- **Adducts.** Non-core molecules contribute .004. That fits both a few non-core molecules and many (BENCH's non-core molecules earn MRR .015): **P8 cannot count them**.

## 3. Implied composition of the hidden public molecules

Share of molecules = class credit ÷ R's BENCH MRR for the matching stratum (TRAIN ↔ LIB, OTHER ↔ POOL, PUBCHEM ↔ PUBCHEM), with the BENCH MRR taken as its 95% molecule-bootstrap interval
(`manifests/hidden_profile.json`). TRAIN's upper MRR is 1.0 because a training identity can be found perfectly.

| Class | credit | BENCH MRR used | share (lo / mid / hi) | molecules at N = 130 |
|---|---:|---|---|---|
| TRAIN | .146 | .771–1.000 (LIB .833) | .145 / .165 / .190 | 19 / 21 / 25 |
| OTHER | .241 | .707–.830 (POOL .769) | .290 / .314 / .342 | 38 / 41 / 44 |
| PUBCHEM, mix like BENCH | .036 | .212–.260 (.236) | .136 / .152 / .172 | 18 / 20 / 22 |
| PUBCHEM, all core adducts | .036 | .436–.510 (.473) | .070 / .076 / .084 | 9 / 10 / 11 |
| GEN | .015 | no BENCH analogue | credited molecules between 2 and 50 (model-free), about 3–4 at BENCH's GEN MRR (.55) | |
| unexplained: R scores ≈ 0 | | | .296 / .421 / .495 | 38 / 55 / 64 |

Model-free bounds (each credited molecule earns between 1/25 and 1): TRAIN 19–476 credited molecules, OTHER 31–785, PUBCHEM 5–119, GEN 2–50; P5 gives the exact top-1 count: **52 molecules** (resolution one molecule).
The two estimates of the zero-credit group (composition-based 38–64; rank-based ≈ 62–64) agree that it is **30–50% of the hidden public molecules**.

**What the zero group might be (not measured).** BENCH's own zeros are 77% non-core PubChem molecules and 10% ABSENT; hidden molecules could be (a) non-core-adduct molecules, (b) PubChem-only answers
outside R's PubChem top 25, (c) natural products absent from every catalogue (class 3, where generation is the only route and earns .015), (d) catalogue answers outside the top 25. The probes cannot split it,
because a mask can only remove credit R already earns.

## 4. Why BENCH-gated PubChem work lost publicly (EXP018 G2, EXP020 FP1 / MF1 / GF1)

- **The gain side is capped.** PubChem-only answers are about 8% of R's credit (.07–.17 of molecules). EXP020's half-C PUBCHEM gains (+.039 FP, +.059 MF) applied at that share are **+.003 to +.010** of public score.
- **The loss side hits the dominant class.** FP1's −.022 is 9% of OTHER credit (.241) or 7.5% of the weak band. The control shows it is the third engine, not packaging. The mechanism consistent with the numbers: an equal-weight third
  reciprocal-rank engine of formula-restricted PubChem structures lifts them over correct catalogue answers on weak-library molecules.
- **BENCH could not have seen it.** The POOL stratum carries 31% of hidden molecules and 55% of the credit but had **15 clean half-C molecules** (CI of the FP difference −.073 to +.122, which contains the
  −.07 per-molecule loss on OTHER molecules that would produce −.022). Table (`manifests/bench_v2_postdiction.json`; stratum CIs combined linearly, covariance ignored):

| Candidate (half-C stratum deltas already read) | public Δ | BENCH v1 weights: predicted [interval] | hidden-composition weights: predicted [interval] |
|---|---:|---|---|
| FP1 | −.022 | +.033 [+.009, +.058] (observed outside) | +.013 [−.021, +.044] (observed just outside) |
| MF1 | −.024 | +.044 [+.010, +.076] (outside) | +.001 [−.049, +.043] (inside) |
| R+U2 | .000 | +.004 [−.018, +.024] (inside) | −.016 [−.061, +.024] (inside) |

With BENCH's own weights the instrument was confidently wrong for FP1 and MF1; with the hidden composition the intervals widen to include (or nearly include) what happened. The instrument is still uninformative at these stratum sizes:
a ±.01 prediction would need roughly 150–250 molecules in the OTHER stratum (per-molecule SD of the difference .19–.25 at weight .31).

## 5. BENCH v2 weights and strata to drop

Weights for a blended BENCH number that follows the hidden composition (mid; interval in brackets). The blend reproduces R's public score by construction (the calibration identity, not a validation).

| BENCH stratum | stands for | weight of molecules | normalised over scored strata |
|---|---|---:|---:|
| LIB (83) | answers with a library structure (hidden TRAIN) | .165 [.145, .190] | .285 |
| POOL (112) | catalogue answers without training spectra (hidden OTHER) | .314 [.290, .342] | .542 |
| PUBCHEM, core adducts (428) | PubChem-only answers | .076–.152 [.070, .172] | .173 (stratum as a whole) |
| ABSENT (59) | molecules R scores ≈ 0 on | .421 [.296, .495] | not scored (zero for every system; rescales only) |

BENCH v1's own molecule shares were LIB .07 / POOL .10 / PUBCHEM .78 / ABSENT .05.

**Drop from selection:**
- **PUBCHEM non-core adducts (453 molecules, R's MRR .012):** zero for every variant tested, so it carries no signal and half of BENCH's PubChem weight; the hidden non-core share is unmeasured.
- **ABSENT (59):** zero for every system; it cannot rank anything.
- **BENCH PUBCHEM as a headline:** keep only the core-adduct cell at weight ≈ .17; it must never again decide a candidate alone.
- **What is missing, not droppable:** no BENCH stratum is a hidden-like OTHER class (weak-library, timsTOF, catalogue answer). POOL and LIB are public Orbitrap/QTOF records with few peaks (109 of 112 POOL molecules are weak-band, so POOL is the closest, but small).

The numeric rule (upper end of implied share < .03) drops no stratum; the drops above are for the reasons stated.

## 6. Pre-written decision table, applied

Thresholds are in `decision_rules.json`, committed before any score was read.

| Rule | Value | Triggered |
|---|---|---|
| PUBCHEM credit ≤ .02 → stop all PubChem-expansion work; drop BENCH PUBCHEM | .036 | **No** |
| R − TOP1 ≥ .06 → ranking inside existing lists is the target | .038 | **No** (but see the headroom ceiling, Section 2) |
| weak band (lib_max < .7) ≥ .10 → weak-library work, on OTHER not PubChem | **.294** | **Yes** |
| GEN ≈ 0 (≤ .005) and ABSENT non-trivial → class 3 untouched | GEN .015; unexplained .30–.50 | **No** (GEN is not ≈ 0; the unexplained group is non-trivial) |
| non-core adducts: little credit (≤ .03) and many (implied share ≥ .10) | .004; implied .25 | **Yes numerically; model-dependent** (BENCH non-core MRR .015; the visible fixture is 2% non-core) |

PubChem is not stopped by the rule, but at the hidden composition its ceiling is about +.01 and EXP020 showed a −.022 downside; this report does not recommend more PubChem expansion.

## 7. Recommended next experiment: EXP022 — weak-library catalogue-answer ranking, instrument first

**Why this one.** Row 3 is the strongest trigger (67% of credit is weak-library; OTHER is 55%). The identified headroom is: PubChem expansion ≤ +.01; in-list reordering ceiling +.07 to +.09 (realistic +.02 to +.04); the zero-credit
group (≈ half the molecules) is larger but unattributed, and its adduct and catalogue split cannot be measured with masks. Whatever is built must not displace correct catalogue answers, which is exactly what the third engine did.

1. **Step 0 (CPU, one to two days, no Kaggle).** Make the selection instrument hidden-like or show it cannot be: ≥ 150 weak-library (lib_max < .7), catalogue-answer, timsTOF molecules per half with identity-disjoint
   components. First audit which of R's components saw which training identities; Enveda-180 training identities in the pool are the only candidate source large enough. Go / no-go at the end of this step.
2. **Calibration gate.** BENCH v2 (weights above, the new OTHER stratum) must postdict the signs of the known public deltas: EXP020 FP1 / MF1 (negative), EXP019 R+U2 (about zero). Today the instrument cannot (Section 4).
3. **Candidate work only if the gate passes:** top-1 accuracy for catalogue candidates on weak-library molecules (band-aware fusion weights, forward-model reranking of pool and engine-2 candidates), with a hard no-displacement rule:
   no loss of current top-1 truths in POOL or LIB. No new PubChem candidate sources.
4. **Submission gate.** Paired CI on the OTHER stratum > 0; LIB and POOL not worse; predicted public delta under the hidden weights ≥ +.01.
5. **Fallback if Step 0 fails in two days.** The hidden public split is the only hidden-like instrument; spend submissions on paired tests of at most three variants (paired differences are far tighter than the ±.016 of one score).

**Not recommended now:** a non-core-adduct model, until the hidden non-core share is known (P8 cannot count it; the visible fixture suggests few); a class-3 generation experiment, until the zero group is split.

## 8. Limits

- The public split is about 130 molecules; N is an assumption (shares are independent of N, counts are not). The private split is not measured.
- Implied composition rests on matching hidden classes to BENCH strata (public Orbitrap/QTOF records for LIB and POOL, commercial screening compounds for PubChem); BENCH LIB is 36% weak-band, so "TRAIN = library-matched molecules" is not exact.
  P6 + P7 (.145) ≈ P1 (.146) and the weak band (.294) ≈ P2 + P3 + P4 (.292) are close but are a coincidence-level observation, not a measured joint split.
- Each probe ran once; hidden reruns of the same notebook can differ slightly (local versus Kaggle: top-1 99.5% equal, EXP014), which the closure tolerance covers.
- Scores are rounded to .001; each probe is the sum over the same ~130 molecules, so partitions add up exactly up to rounding (observed gap −.001).

## 9. Resources and operations

- Local: 1.9 H100-hours (BENCH-mini rehearsal 0.59 h, visible rehearsal 1.26 h, two GPUs at once), CPU proofs and tests, 6.8 GB under `CASMI_Experiment_021`.
- Probe cell: no increase of the process's peak RAM in either rehearsal (peak 9,841 MB before and after the cell on the visible fixture, 6,675 MB on BENCH mini; +160 MB in the CPU dry-run); whole-run peak 16.0 GB (visible) by proportional accounting, reached in R's own subprocess stages. The probe cell took 229 s (visible) and 408 s (mini), almost all of it key canonicalisation.
- Kaggle: 9 kernel versions, 9 submissions (5 on 2026-10-19, 4 on 2026-10-20, none refused), 1,864 s of 21,600 s GPU quota used this week (refresh 2026-10-24).
- Platform failures: pushes of P6/P7/P8 were refused with "Maximum batch GPU session count of 2 reached." (queued sessions count; no version created), and a retry failed with HTTP 409 on empty ghost kernels; one repair (kernel id = the
  title slug) fixed it (`manifests/repair_ghost_kernel_409.json`). P5 sat QUEUED for 5.5 h before starting.
