# EXP026 — ideas for a unique approach, ranked (planning document)

Written 2026-10-30 on branch `exp/026-unique-approach-plan` (worktree `wt-exp026`), after reading
`docs/HANDOFF_THROUGH_EXP025.md`, the EXP021–025 reports, `docs/COMMUNITY_INSIGHTS.md` and
`docs/LITERATURE_SURVEY_20261006.md`, plus three read-only CPU diagnostics run today
(`/mnt/weka/mbedrosian/data/enveda-casmi-2026/CASMI_Experiment_026/diag/`, scripts `diag.py`,
`zenodo_adducts.py`; outputs `diag.json`, `zenodo.json`) and a web/literature refresh (Section 1.4).
Planning only: nothing was trained, no GPU job, no Kaggle version, no submission.

Units: the public split is ~130 molecules, so one molecule at rank 1 ≈ .0077 of public score; the private
split is ~270 molecules and decides the final rank. "Low / mid / high" gains are in public molecules at
rank 1 unless stated. A0 (.477) is the base; every idea is judged as a change to A0.

---

## 0. Summary

**The framing change.** The record says every public pipeline, and all of ours, treats each test molecule
as an independent [M+H]+ retrieval problem and loses on everything else. Two measured facts have not been
combined before:

1. On the hidden public split, molecules **with** a core adduct ([M+H]+ or [M−H]−) earn .435 of R's .439;
   every other molecule together earns **.004** (EXP021 P8). Their count is not pinned by the probes (10–50 public
   molecules, Section 1.1), but whatever they number, a list given to them cannot lose more than ~.004, and
   10–45 of the ~62 zero-credit public molecules are plausibly in this group.
2. On BENCH, for 78–92% of molecules without [M+H]+ the answer is in our sources with the right formula but
   never enters the candidate set anything scores (EXP025 taxonomy, step E). That measurement was made on
   PubChem-scale isomer sets (median 9,526 same-formula structures). For natural-product formulas the
   **catalogue** same-formula set has a median of **40** structures (COCONUT 31; today's diagnostic), a size at
   which our own measured discriminators (FPNet AUROC .86 on NH4/water-loss spectra; Mirror in-formula MRR
   .34 on NH4/water-loss, .41 on negative mode) rank well.

So the unique lever is **not** a better re-ranker of A0's lists and **not** more candidates for molecules that
already earn credit. It is to give the molecules that earn nothing (bounded loss .004) a candidate list built
for their spectra: formula hypotheses → catalogue-restricted candidates → scored on the native adducts by the
Mirror and FPNet → inserted by post-processing, bypassing A0's engines, neural layer and fragment check
entirely. Idea 1 (NC-RET). Its downside is measured, its upside is measurable with one masked probe, and the
same probe machinery can test the second unique lever, the **structure of the hidden set itself**: the host
says the ~400 molecules are "natural molecules and their analogs", so test molecules are related to each
other, and a confidently identified molecule constrains its networked siblings (Idea 2, SIB). Both act on the
zero-credit group, neither touches a molecule that earns credit, and both are falsifiable in two submissions.

**Ranking (Section 3):** 1 NC-RET, 2 SIB, 3 DISTINCT, 4 WL-TRAIN, 5 MIRROR-W2, 6 CONSENSUS, 7 XENC,
8 STRUCT-PROBES (information), 9 FAMILY (the swing, ~15% odds), 10 DENOVO-GATED, 11 TTA, 12 LINEAGE-ENS. **Pick for EXP026:** NC-RET gated
by probes, with SIB as the second arm on the same probe infrastructure and DISTINCT as a free add-on.
Plan: `experiments/exp026/PLAN.md`, `experiments/exp026/START_AGENT.md`.

---

## 1. What the evidence says (verified, with the new diagnostics)

### 1.1 How big is the no-core-adduct group, and is it the zero-credit group? (arithmetic; the count is unmeasured)

- EXP021 P5: R's top-1 credit is .401 → **52 public molecules at rank 1** (exact, resolution one molecule).
  R's total .439 → about 66–68 credited molecules, so **≈ 62–64 earn nothing** (EXP021 §2).
- EXP021 P8: molecules with ≥ 1 core-adduct spectrum ([M+H]+ or [M−H]−) earn .435; **all other molecules together
  earn .004**: at most one credited no-core molecule at rank 1, or a few at deep ranks.
- EXP025 NOH probe (B0): molecules without an [M+H]+ spectrum earn .075. With P8, the negative-mode-only molecules
  earn ≈ .07, i.e. at BENCH's NEG_ONLY MRR (.34) they number ≈ 15–25 public molecules — negative mode is a large,
  partly solved group, which is why EXP025's fix (applied to all no-[M+H]+ molecules) displaced credit.
- The **count of no-core molecules is not pinned by the probes**: if the core-adduct molecules have MRR m, they
  number .435 × 130 / m, so N(no-core) = 130 − 57/m: **10 molecules at m .47, 30 at m .57, 50 at m .71**. BENCH's
  HAS_H MRR for B0 is .57 (POOL .77, LIB .83), so 10–50 is the honest range, and 20–35 the centre.
- The platform priors (Section 1.3) say 6–10% no-core for drug-like and filtered natural-product chemistry, rising
  to 24–28% for oxygen-rich or heavy natural products; the hidden set keeps the water-loss adducts that train drops.
- **Reading.** Between ~10 and ~45 of the ~62 zero-credit public molecules are plausibly no-core molecules (the rest
  are class 3 and wrong isomers among core-adduct molecules). The group earns .004 today, so any list we give it
  has a measured downside of ≤ .004 and an upside that only a probe can measure. That asymmetry, not the count, is
  what makes it the first target.
- **Why this was not acted on:** EXP021 read P8 as "non-core molecules are few" because the visible fixture is 98%
  core adducts. The visible fixture is byte-identical *training* rows, and today's diagnostic shows the training
  copy of Enveda-180 has **no water-loss adducts at all** (train has 7 adduct types; the data page lists 10 for the
  hidden set, "including [M−2H2O+H]+ and [M−H2O−H]−"). The Zenodo release of the same library has 11,600
  [M−H2O+H]+ spectra. The host filtered train to standard adducts and did not filter the hidden set the same way.

### 1.2 For no-core molecules the answer is usually in our sources; the engines never surface it

EXP025 taxonomy (BENCH, B0, labels for diagnosis only), 580 molecules without [M+H]+:

| group | n | S absent | F formula | **E engines** | R in list | B0 MRR |
|---|---:|---:|---:|---:|---:|---:|
| NH4_WL (no [M+H]+, positive, NH4 / water loss) | 416 | 9.4% | 1.9% | **84.6%** | 4.1% | .009 |
| OTHER (Na / K only) | 51 | 3.9% | 3.9% | **92.2%** | 0 | .000 |
| NEG_ONLY ([M−H]− only) | 113 | 3.5% | 3.5% | 48.7% | 44.2% | .340 |

W (adduct arithmetic) is 0 everywhere; the formula hypotheses (k ≤ 3) hold the truth for 96–98%. The loss is
**candidate retrieval**, and the retrieval failure was measured on PubChem-scale isomer sets:

| same-formula candidates of the truth (today's diagnostic) | catalogue* | COCONUT | PubChem |
|---|---:|---:|---:|
| BENCH NH4_WL truths, PUBCHEM stratum (n 377; drug-like) | median 130 | 21 | **9,526** |
| BENCH NH4_WL truths, ABSENT stratum (n 39) | 108 | 17 | 6,197 |
| enveda-np-examples identities (250 natural products on Enveda's platform) | **40** (94% ≤ 200) | 31 | 875 |
| a random COCONUT structure | 20 (69% ≤ 50) | — | — |

*catalogue = COCONUT 2026 ∪ LOTUS ∪ NPAtlas ∪ structures with training spectra (the pool), from the EXP015 universe.

On the hidden set 55% of R's credit comes from catalogue structures without training spectra and 8% from
PubChem-only structures (EXP021). For a hidden no-core natural product whose answer is in the catalogue, the
formula-restricted catalogue set is ~40–130 structures, not ~10,000. FPNet's AUROC .86 on NH4/water-loss spectra
gives a median truth rank ~2,800 of 10,700 on BENCH; the same AUROC over 40–130 candidates puts the truth near the
top in a large fraction of cases, and the Mirror (native NH4/water-loss adducts) ranks the truth at MRR .34 inside
same-formula groups where it is present (EXP024, n 17). The handoff's "ceiling +.002" for NH4_WL is the ceiling of
EXP025's design (PubChem-scale preselection to 500 by fingerprint + prior, on drug-like BENCH chemistry); it is not
a ceiling for catalogue-restricted retrieval on natural products.

### 1.3 Platform priors for the hidden adduct mix (today's diagnostics; the hidden share is still unmeasured)

| source | molecules | spectra / mol | has [M+H]+ | has [M−H]− | **no core adduct** | NH4 / water-loss only |
|---|---:|---:|---:|---:|---:|---:|
| train.parquet, enveda-180 (7 adducts, water loss filtered out) | 182,941 | 6.3 | 91.4% | 36.0% | 3.2% | 0.4% |
| train.parquet, enveda-np-examples (250 NPs on the platform) | 250 | 4.7 | 84.0% | 48.8% | 6.4% | 4.4% |
| Zenodo Enveda-180 *filtered* (CC BY 4.0; Enamine catalogue compounds; in-source losses labelled as adducts) | 184,944 | 6.4 | 85.6% | 34.0% | 9.4% | 1.1% |
| SHADOW v1 (EXP018; the 816 Zenodo structures absent from train) | 400 | — | 24% | — | ~66% NH4 / water-loss-only | |
| BENCH ABSENT (59 Enveda timsTOF molecules absent from every source) | 59 | — | — | — | 63% water-loss-only | |

Readings. (a) Enveda-180 is drug-like Enamine chemistry; its [M+H]+ share is not the natural-product share.
(b) Among the 250 natural products Enveda measured, the no-core share rises with oxygen count and mass: **O ≥ 10:
24%; ≥ 700 Da: 28%** (glycosides, saponins), and that is *after* the water-loss filter. The hidden set spans
157–1,159 Da (median 348) with the water-loss adducts kept. (c) The structures the train filter removed (SHADOW,
BENCH ABSENT) are two-thirds water-loss-only, i.e. the filter removed exactly the molecules whose only good
precursors were water-loss ions. The hidden set was built with those adducts in. A hidden no-core share of
**15–40%** (20–50 public molecules) is the range consistent with (b), (c) and the P8 arithmetic in 1.1; the exact
number cannot be probed (masks measure credit, not counts), which is why NC-RET's gate is a probe of *new credit*,
not a count.

### 1.3a The "unfiltered" Zenodo file

`enveda-180.parquet.gz` (2.6 GB) holds the same 1,175,202 spectra as the filtered file (the extra bytes are
isotope and ion-mobility columns), so the platform prior above is final: on Enveda's platform, drug-like
compounds show no core adduct 9.4% of the time (positive-mode-only in-source losses such as [M−NH3+H]+,
[M−H2+H]+, [M−CH3OH+H]+ dominate; NH4 / water-loss-only 1.1%; negative-only 5.0%), with no mass dependence.
Enveda's Zenodo adduct vocabulary labels in-source losses as adducts; the competition's ten-adduct vocabulary
keeps only the water losses, so hidden molecules whose only precursor is another in-source ion are either
re-labelled or dropped. Nothing in train or Zenodo tells us the hidden share; the probe does (Idea 8).

### 1.4 What Enveda has published (web refresh 2026-10-30; details and URLs in the agent notes below)

- **EnvedaDark / MS2Mol** (ChemRxiv 2023, never journal-published): 1,010 spectra of **226 purified natural
  products absent from PubChem and COCONUT, purchased from AnalytiCon Discovery**, pooled by mass range on
  384-well plates and injected directly on a timsTOF Pro 2 (20 / 40 / 60 eV, both polarities; seven adducts
  scored: [M+H]+, [M+NH4]+, [M+Na]+, [M+K]+, [M−H2O+H]+, [M−H]−, [M+Cl]−). "EnvedaLight": 454 molecules with
  known structures but no public spectra. **The benchmark was never released** (no GitHub, no Zenodo record).
  The class-1/2/3 design of CASMI 2026 mirrors EnvedaLight / EnvedaDark, and the launch article says the test
  spectra were "generated on the isolation and profiling platforms" Enveda built. AnalytiCon sells purified natural
  products (MEGx) and **semi-synthetic natural-product analog series (NATx)**: the most economical reading of
  "real or potential natural molecules and their analogs" is a purchased, pooled set with analog families in it.
  This is an inference, not a host statement; it is the main external support for the cross-molecule ideas (2, 9).
- **Enveda-180** (Zenodo 20436851, CC BY 4.0; code github.com/enveda/enveda-180): 1.16 M spectra of 184k
  **Enamine HLL-200 drug-like compounds**, pooled, timsTOF Pro 2, 20 / 40 / 60 eV, 14 adducts. It is the
  instrument prior, not the chemistry prior.
- **enveda-np-examples** (in train): 1,151 spectra of 250 natural products "on the same instruments and pipeline as
  the test set" (data page as relayed). It is the only hidden-like labelled chemistry we have, and it is in every
  public engine's training set, so it cannot evaluate them.
- **PRISM** (2024 blog): BERT-style masked-peak model on ~1.2 B spectra; no weights, embeddings or paper released.
  Not usable.
- No Enveda publication describes the adduct behaviour of natural products on their platform, the isolation
  workflow, or whether the CASMI molecules form analog families.

### 1.5 Forum and host statements since Oct 6 (read 2026-10-30 through a third-party mirror of the forum,
`github.com/Satsuki-Tam/CASMI2026/docs`; Kaggle pages themselves do not render for our fetcher, so treat
thread numbers as pointers to verify, not as verified quotes)

- **The ID leak is dead.** Kaggle staff (`inversion`, Oct 7, thread 745715): "There is no overlap in IDs between
  train and test, or between dummy test and rerun test." No remap is needed; nothing changes for us (we never used
  IDs), but public scores of leak forks are now honest.
- **Rerun data fix** (746954, 748882): hidden positive-mode m/z were corrected for an electron-mass error; train was
  not. To match, subtract 0.000548 Da from positive-mode train m/z (CI-017's +0.5 mDa offset). Immaterial at 10 ppm;
  relevant to any fragment matcher tighter than ~2 mDa.
- **Eligibility has moved against the public chain.** David Healey (host), Oct 9 / Oct 17 (pinned 750330): open
  non-commercial data (CC-BY-NC) is allowed; proprietary data and NIST are not; train.parquet is open. Marie Killian
  (organizer), Oct 14 / 27: third-party weights need the original training code; **`fpnet-full1` and the ranker
  features dataset "are not eligible" without it; "the winner's package would need to include the training script
  that reproduces the v3 weights"; "we reserve the right to remove submissions that are not reproducible from the
  leaderboard, regardless of ranking."** Unanswered (753502, 753662): whether checks cover only the two final picks.
  **Consequence:** A0 and the whole .464–.477 cluster (619 teams between .466 and .4725 on Oct 28) depend on
  ahmedberatozer's v3 / v4b / fpnet-full1 weights, whose training code is unpublished. Any EXP026 stage must be
  buildable from compliant parts (our Mirror = MSG GLACIER weights + our own fine-tuning code; our own fingerprint
  models; PubChem / COCONUT / LOTUS / NPAtlas / Enveda-180 data), so that it can be carried onto a clean base if
  the user decides one final pick must be clean. See Section 4.
- **Classes:** the host will not give the breakdown (745758) but "participants should expect members of all three
  classes in both sets" (748882). Participant fits: ~28 / 20 / 52% (748524; contested). Antriksh Arya (~.480):
  "almost half class 3". No host statement on the adduct mix.
- **Nobody reports a hidden measurement of molecules without [M+H]+.** The public stack restricts GLACIER to
  [M+H]+ spectra; one participant's proxy GLACIER on NH4 / water-loss-only molecules gained +.02–.07 on dev folds
  and failed confirmation; not submitted (Satsuki-Tam notes, Oct 27). Our P8 / NOH probes remain the only hidden
  measurements of this group.
- **Cross-molecule reasoning:** thread 752297 (Oct 24) asks whether clustering test spectra or using a confidently
  identified test molecule to rank similar ones is allowed; **no reply as of Oct 28**. Open compliance question for
  Ideas 2, 3 and 9 (Section 4).
- **Leaderboard, Oct 28–29:** .516, .513, .499, .495, .495, then .490 ×2, .489, .484 ×2; ~20 teams ≥ .480; 273 at
  exactly .472, 258–273 at .472 and the .477 cluster not separately visible. No top-20 write-up exists. One
  participant's survey of 17 notebooks concludes "nobody near the top is generating molecules" (inference).
  A class-3 approach is reported at +.003–.004 (751300, no method); 65 biotransformations of the 15 nearest
  spectral analogs reach the truth for 16–46% of *validation* molecules with an estimated net +.004–.010, not used
  (753400) — the same picture as EXP023.
- **Hidden set (data page via the mirror):** ~1,500 spectra for ~400 molecules (the press release says ~2,500),
  1–16 per molecule, median 3; all timsTOF; 157–1,159 Da, median 348; ten adducts; public ≈ 31% (~125–132).

### 1.6 Literature refresh (2026-10-30; URLs in the agent notes; numbers as reported)

- **Network propagation works where the single-spectrum method is weak.** ZODIAC (Ludwig 2020): Gibbs sampling
  over formula candidates of all compounds in a dataset, pairwise priors from shared fragments and losses; formula
  error 49.2% → 3.1% on the hardest set, and **with the correct adduct supplied 67% → 99.5%**. NAP (da Silva 2018):
  MetFrag candidates re-ranked by networked neighbours' library hits or candidate similarity: mean rank 14.7 → 10,
  median 5 → 2, +29% relative top-1 ("Fusion"), low-cosine subset median rank 5 → 1. MetDNA3 (2025): recursive
  propagation from standard-matched seeds, top-3 65.6% → 84.4%. ModiFinder (2024): localises a modification from a
  known / unknown spectrum pair by shifted peaks. No 2024–26 deep-learning structure-ID paper reports a top-1 gain
  from cross-compound constraints: the lever is unclaimed in the modern pipelines.
- **Water-loss precursors are hard only for models never trained on them.** Che, Du & Xu (2026): DiffMS pretrained
  (NPLIB1) top-5 with oracle formula .17 on [M+H]+, **.04 on [M+H−H2O]+, .01 on [M+H−2H2O]+**; retrained in domain
  .73 / .75 / .56. MIST-CF retrained in domain: formula top-5 on water-loss .16 → (pretrained) .85. ICEBERG v2
  takes ten adducts including water losses as one-hot inputs (NIST-trained; MSG weights see [M+H]+ / [M+Na]+ only).
  Spectraverse drops water-loss adducts; MassSpecGym has none. **Our training copy of Enveda-180 has none either.**
- **Consensus across spectra:** MVP (2025/26) merges all CEs (and adducts when formulas match) into one spectrum
  before ranking; rank@1 36.0 vs 26.4 single-spectrum (mass track). Training on [M+H]+ only beat training on all
  adducts. FRIGID picks the best-matching simulated CE (NPLIB1 19.8 → 25.0).
- **Test-time adaptation without test labels:** SPARC (Sep 2026) adapts an ICEBERG-style predictor on the *test
  structures* plus a reference library; NPLIB1 entropy similarity .470 → .575, [M+Na]+ .180 → .284. No paper on
  label-free adaptation to an instrument shift.
- **No global one-to-one assignment** across queries exists in the MS literature (NetID is an ILP at the formula
  level with adduct / in-source edges, no distinct-molecule constraint).

---

## 2. The ideas

Each idea: mechanism; target and size; evidence for / against; why the public chain does not have it; expected
public gain (low / mid / high, molecules at rank 1); why it should hold on the private split; cheapest
falsification with a kill criterion; cost; licence / eligibility; red team.

### Idea 1 — NC-RET: native-adduct, catalogue-restricted retrieval for molecules with no core adduct

**Mechanism.** For every hidden molecule with no [M+H]+ and no [M−H]− spectrum (≈ 10–50 public molecules; earns
.004 today): EXP020 formula hypotheses (k ≤ 3, recall .98) → same-formula candidates restricted to catalogue
sources (pool = structures with training spectra, COCONUT 2026, LOTUS, NPAtlas, ChEBI / LIPID MAPS; **no
PubChem-only structures**; median 40–130 candidates) → every candidate scored on the molecule's own spectra with
the Mirror on its native adduct ([M+NH4]+, [M−H2O+H]+, [M+Na]+, [M+K]+, [M+Cl]−, [M−H]− are Mirror-trained;
[M−2H2O+H]+ and [M−H2O−H]− fall back to the fingerprint + prior order) plus the fingerprint logits and an NP /
popularity prior, combined with EXP020's frozen weights → the NC order fills slots 1–20 of the row and A0's own top
5 fill 21–25. **Pure post-processing** on A0's `submission.csv`, after the neural layer and fragment check, so the
public chain's components never see or re-score the new lists. HAS_H and NEG_ONLY rows are byte-unchanged.

**Targets and size.** The no-core group: 10–50 public molecules (Section 1.1), of which BENCH-like taxonomy says
~85–90% have the truth in a source with the right formula; catalogue coverage of hidden answers is 55 / (55 + 8) ≈
87% of in-source answers (EXP021 class shares). Reachable pool ≈ 8–38 molecules; at a Mirror / FPNet MRR of
.20–.35 over 40–130 candidates: **+.012 to +.10**. Honest band: low +.008 (1 molecule), mid +.02–.03, high +.05.

**Evidence for.** P8 (.004) bounds the loss. Taxonomy: E dominates, S is 4–9%, F 2–4%, W 0. Catalogue set sizes
(Section 1.2). FPNet AUROC .86 and Mirror in-formula MRR .34 (NH4 / water loss), .41 (negative mode) measured on
BENCH. EXP018 SHADOW: F3 − F1 on water-loss-only molecules +.0059 [+.0023, +.0102] (the Mirror helps where GLACIER
is blind). Che 2026: in-domain-trained models handle water-loss precursors as well as [M+H]+.
**Evidence against.** EXP020 FP1 / MF1 (−.022 / −.024) and EXP025 A0N / A0M (−.009 / −.013) both lost: but both
acted on molecules that earn credit (lib_max < .7: 67% of credit; all no-[M+H]+: .075) with PubChem-scale
candidate sets as a *third RRF engine* that the neural layer then re-scored. NC-RET differs on all four counts
(no-core only; catalogue only; replacement by post-processing; nothing downstream). The NH4_WL "ceiling +.002" was
measured on PubChem-scale drug-like BENCH chemistry. The remaining unknown is the hidden count and class mix of
the no-core group, which only a probe can measure.

**Why the public chain lacks it.** Its engines are library / analog matchers plus [M+H]+ forward models; its only
step for these spectra (N1 proxies) re-ranks a window-40 list that holds the truth for ~5% of such molecules.
Nobody has a hidden measurement of the group (Section 1.5).

**Expected public gain.** low +.008 / mid +.025 / high +.05. **Private split:** the mechanism is adduct-class-
specific, the downside is bounded by the same probe on the same class, and the private split has ~2× the molecules
of the same composition ("members of all three classes in both sets"); nothing is tuned on public scores except
a go / no-go.

**Falsification (2 submissions, ≤ 1 day after the stage is built).** P-NC-A0: A0's rows only on no-core molecules
(displacement bound on A0; expected ≤ .01). P-NC-MIR: the NC list alone (slots 1–25, placeholders elsewhere) = new
credit. **Kill if P-NC-MIR < .008** (less than one molecule). Adopt the integrated arm if P-NC-MIR ≥ P-NC-A0 + .008.
A third probe P-NC-FPM (FPNet + Mirror + prior) measures the non-compliant fingerprint's marginal value.

**Cost.** Stage code = EXP025's `noh_stage.py` with a different molecule filter, a catalogue flag on the universe
view, and a post-processing writer (2–3 days of agent work). Hidden-run time: ≤ 50 molecules × ≤ 300 candidates ×
~3 spectra on a T4 at ~10 s per molecule per 400 candidates (EXP023 measurement) ≈ 10–20 min on top of A0's 4.5 h;
memory as EXP025's NOH stage (groups of 8, 2 workers). Assets: `exp020-universe-v1` (4.0 GB) + Mirror v2 package
(already on Kaggle). Local: ~5 H100-hours of rehearsal. Fits the 9 h limit with margin.

**Licence / eligibility.** Mirror = MSG GLACIER weights (MIT) + our fine-tuning code on train / Zenodo / MassBank:
compliant. Universe from PubChem, COCONUT, LOTUS, NPAtlas, ChEBI / LIPID MAPS (CC0 / CC BY): compliant. The FPNet
logits come from ahmedberatozer's v3 models (**not eligible per the Oct 27 ruling**): use them only in the
measurement probe; the deployable scorer is Mirror + our own fingerprint model (EXP016) + prior, or a fingerprint
model we retrain with published code. Record every asset's hash and licence in `manifests/assets_manifest.json`.

**Red team.** The four injection failures lost because the added list displaced correct answers on molecules
that earn credit, because the local instrument was not hidden-like, and because the neural layer re-scored the
union. NC-RET touches only rows whose total credit is measured at .004, replaces rather than fuses, and is judged
by its own hidden probe, not by BENCH. It can still fail if (a) the no-core molecules are mostly class 3 (then the
probe reads ~0 and the idea dies at one submission), (b) the Mirror mis-ranks on [M+NH4]+ because the hidden
molecules are glycosides whose NH4 spectra fragment unlike Enveda-180's (then FPNet + prior carries it; the two
scorer probes separate this), or (c) the stage silently fails on Kaggle and the probe scores the placeholder (file
size and receipt checks, as in EXP023). It cannot lose more than ~.004 of public score in any case.

### Idea 2 — SIB: transductive sibling propagation across the hidden set

**Mechanism.** Build a molecular network over the hidden spectra inside the run (modified cosine ≥ τ with ≥ 5
matched or shifted peaks, same polarity; plus neutral-mass deltas from a small table of biosynthetic and
semi-synthetic transformations). An **anchor** is a molecule whose A0 rank-1 is confident (library similarity ≥ .9,
or neural-score margin and fragment-check agreement above thresholds fixed on the visible rehearsal). For each
networked neighbour B of anchor A with a formula hypothesis F_B: candidates = (i) catalogue structures of formula
F_B with Tanimoto ≥ .5 to A's answer (retrieval, NAP-style), (ii) one-step transforms of A's answer whose formula
is F_B (ModiFinder-style, localised by the shifted peaks), scored by the Mirror on B's spectra, similarity to the
anchor, and the shifted-peak consistency. Insert for B only where B's own evidence is weak (no core adduct, or low
lib_max and low engine agreement), slots 1–20; elsewhere slots 16–25 only.

**Targets.** Zero-credit molecules that have a credited sibling. Size unknown: the host's "natural molecules and
their analogs", the AnalytiCon-style pooled-plate design (Section 1.4) and the ZODIAC / NAP precedent suggest
analog families are common; nothing measures it yet. If 30% of the ~62 zero-credit molecules have a credited
sibling and the sibling-constrained candidate set reaches MRR .3: ~+.045; if 10%: +.015.

**Evidence for.** NAP: +29% relative top-1 and median rank 5 → 2 from neighbours; ZODIAC's largest gains where
the per-compound method is weak; EXP023's reach came from "generic one-step neighbours of a known structure" — and
the only seeds tried were database structures, never the test set's own answers; EXP022/021: the missing answers
are not deep in any per-molecule list, so a different candidate generator is required.
**Evidence against.** EXP023: biosynthetic edits of database / library seeds reach 1–2 molecules; 753400 reports
the same for 65 biotransformations of spectral analogs. If the hidden analogs are semi-synthetic (NATx-like), the
edit vocabulary must include amide / ester / N-alkyl / sulfonyl derivatisations, not hydroxylations. Chimeric
spectra from pooled injections could create false edges.

**Why the public chain lacks it.** Every public pipeline (and the community baseline README) treats molecules
independently; the one forum question about it (752297) is unanswered.

**Expected public gain.** low 0 / mid +.015 / high +.045. **Private split:** the network is built over all ~400
molecules at rerun time, so private molecules get the same treatment; the anchors are confident identifications
whose precision is measured by probes, not tuned on public scores.

**Falsification (2 submissions).** P-NET-A0: A0's rows only on molecules with ≥ 1 network neighbour (how much of
A0's credit is networked; also a displacement bound for the weak-evidence subset). P-SIB: sibling-derived candidates
only, A0's 25 removed per row (new credit). **Kill if P-SIB < .008.** Also kill if the local rehearsal on the
visible fixture builds a network with < 10% of molecules connected at τ (visible rows are random training
molecules; a dense visible network would mean the threshold admits noise).

**Cost.** Networking: minutes on CPU. Candidate construction reuses EXP023 `genlib.py` (edit application, formula
arithmetic, novelty filter) plus a Tanimoto filter over the universe view; Mirror scoring ≤ 100 molecules × 200
candidates ≈ 15–25 min on a T4. 3–4 days of agent work; ~5 H100-hours local.

**Licence / eligibility.** Same assets as Idea 1 plus EXP023's edit library (ours). **Rule question:** transductive
use of the hidden spectra is standard on Kaggle and uses no IDs or structures, but 752297 is unanswered; the user
decides whether to ask the host (a public post needs the user's approval under `AGENTS.md`). The plan treats SIB
as probe-only until that is settled.

**Red team.** Fails like the injection attempts if anchors are wrong (a wrong anchor propagates a wrong family) or
if insertions displace credited rows: the design inserts at slots 1–20 only on weak-evidence rows (no-core or
low lib_max with low engine agreement; A0's credit on such rows is measured by P-NC-A0 / P-NET-A0 first), and at
16–25 elsewhere (EXP022: ranks 16–25 hold 0.2% of credit). The gating thresholds are fixed before any score.

### Idea 3 — DISTINCT: the hidden molecules are distinct structures

**Mechanism.** The host says the test molecules are distinct. When two molecules' rank-1 identities (official key)
coincide, at most one is right. Resolve each collision group by evidence (library similarity, neural margin,
fragment-check agreement; ties keep A0's order): the owner keeps rank 1; for every other member the shared
structure drops to rank 2 and its rank-2 candidate becomes rank 1. Also remove from each row any structure that is
a confident (lib ≥ .95) rank-1 of another molecule. Reorder-only.

**Targets and size.** Today's diagnostic on B0's BENCH lists: 32 of 1,135 molecules (2.8%) share a rank-1 key
(15 groups); among them the truth is at rank 1 for 9, **at ranks 2–25 for 18**, absent for 5; BENCH truths are all
distinct. SHADOW: 4 of 400, truth absent in all. On the hidden set at 2.8% → ~4 public molecules in collisions; if
analog families are common (isomeric analogs), more. Perfect ownership would gain ~+.004 on BENCH.

**Evidence for / against.** For: the constraint is true by construction and costs nothing; collisions on BENCH are
informative (18 of 32 losers have the truth just below). Against: identity is stereo-stripped, so two hidden
molecules that are stereoisomers would legitimately share an answer (we do not know whether the host's
"distinct" is stereo-stripped; the scorer's identity is); a wrong owner choice costs .5 per molecule.

**Why the public chain lacks it.** Nobody uses cross-row constraints (Section 1.5).

**Expected gain.** low 0 / mid +.004 / high +.01. **Private split:** scales with the collision rate; no tuning.
**Falsification (1 submission, or none).** P-COLL: A0's rows only where rank 1 collides. If P-COLL ≤ .004, the
collisions hold no credit to lose and the resolution can be applied at tail risk only. Local: on BENCH, apply the
rule and require ΔMRR ≥ 0 with no stratum harmed (reorder-only, so BENCH is valid here).
**Cost.** One CPU post-processing cell; a day. **Licence:** none. **Red team:** stereo-pairs in the hidden set
(cannot be excluded); mitigate by demoting to rank 2 rather than removing, which caps the loss at .5 per molecule
and only on the ~3% of rows involved.

### Idea 4 — WL-TRAIN: a new training signal nobody in the chain has (water-loss and NH4 spectra)

**Mechanism.** Train adduct-native models on the spectra the public chain never saw: the Zenodo Enveda-180
release's 11,600 [M−H2O+H]+ and 5,467 [M+NH4]+ spectra (plus 15,230 [M+Na]+) and the 3,193 spectra of the 816
Zenodo structures absent from train, together with Mirror-simulated NH4 / water-loss spectra of COCONUT
structures (the Mirror simulates those adducts; simulation-augmented training is the largest clean gain in the
literature: MIST 9.6 → 53.8 Hit@1). Products: (a) Mirror v3 fine-tuned on [M−2H2O+H]+ / [M−H2O−H]− proxies and
contrastive same-formula decoys; (b) FPNet-NC, a fingerprint model for non-protonated precursors. Both feed Idea 1.

**Targets.** The same no-core group; raises Idea 1's per-molecule MRR if the probe shows the group is reachable.
**Evidence.** Che 2026: in-domain training on water-loss spectra restores accuracy (.04 → .75 top-5). EXP025:
FPNet is "a little less accurate" on NH4 / water loss (AUROC .86 vs .91) and isomer ranking is unforgiving. EXP016:
Mirror fine-tuning gave +.03 top-1 over frozen GLACIER on isomer panels. Against: our own inverse models never beat
priors on full windows (but the task here is 40–130 catalogue candidates); contrastive fine-tuning of GLACIER needs
MAGMa labelling (CPU-heavy) and days of GPU.
**Why the chain lacks it:** train.parquet has no water-loss spectra; nobody has used the Zenodo adducts.
**Expected gain:** on top of Idea 1, low 0 / mid +.008 / high +.02. **Private:** same argument as Idea 1.
**Falsification:** local first: on BENCH NH4_WL molecules (truth in the candidate set), Mirror v3 vs v2 in-formula
MRR; kill if no gain on the Mirror-clean subset. Then the same P-NC probe with v3. **Cost:** 20–40 H100-hours and
4–6 days: too much for EXP026's first week; schedule after Idea 1's probe. **Licence:** Zenodo CC BY 4.0; MSG
weights MIT; our code — fully compliant, and it replaces the non-eligible FPNet in Idea 1's deployable scorer.
**Red team:** Enveda-180's water-loss spectra are drug-like; natural-product glycosides lose water differently.
Mitigation: weight the np-examples and Zenodo NP-like subset, and judge only by the hidden probe.

### Idea 5 — MIRROR-W2: the only own-model change with a consistent positive public sign

**Mechanism.** B1W20 (Mirror at weight 2 in the GLACIER slot of the joint forward re-rank for no-[M+H]+
molecules) gave .464 → .466 → .471 on B0 with the weight (dose-response); untested on A0. Port the arm to A0's
E006 overlay (parity check: weight 0 = A0 byte-identical).
**Targets:** NEG_ONLY and NH4 / water-loss molecules whose truth is already in the scored set (BENCH: 65 of 498).
**Evidence:** for: monotone public sign over three points; against: BENCH POOL harm grows with the weight (five
negative-mode library-backed molecules), inside the noise publicly.
**Expected gain:** low −.005 / mid +.005 / high +.01. **Private:** a weight tuned by a public dose-response is
exactly the kind of threshold that may not transfer; keep it as the "aggressive" pick only.
**Falsification:** one submission (A0 + W2); paired delta; kill if < A0 − .003. **Cost:** a day; no training.
**Licence:** Mirror compliant; the rest is A0. **Red team:** it is a weight sweep on 130 molecules; the dose-
response is the only thing that distinguishes it from noise.

### Idea 6 — CONSENSUS: aggregate-then-rank across every spectrum of a molecule

**Mechanism.** The chain scores spectra and fuses ranks per spectrum. Instead, build one consensus spectrum per
molecule and adduct class (all CEs merged, max intensity, peaks formula-annotated under the formula hypothesis)
and score candidates once, with cross-polarity consistency (a candidate must explain the [M−H]− losses and the
[M+H]+ losses with the same substructures) as an extra feature. Reorder-only on A0's final 25.
**Targets:** the ~15–17 public molecules in the list but not at rank 1 (EXP021: ranks 2–25 earn .038).
**Evidence:** MVP +10 points rank@1 for consensus vs single spectrum (mass track); FRIGID CE selection +5; against:
CI-029's seven same-formula features gave nothing marginal; the hidden median is 3 spectra per molecule.
**Expected gain:** low −.005 / mid +.004 / high +.01. **Private:** reorder-only with a mechanism; BENCH can test it.
**Falsification:** BENCH reorder test (HAS_H / NEG_ONLY, paired CI > 0, no stratum harmed) then one submission;
kill on BENCH. **Cost:** 2–3 days, no training. **Licence:** none new. **Red team:** reorder gains were how chapter 1
lost; it must pass BENCH and a paired public delta, and must never add candidates.

### Idea 7 — XENC: our own spectrum–candidate cross-encoder as a second neural opinion

**Mechanism.** The .472 step was a transformer trained from scratch on train.parquet that re-scores A0's final 25
(leader-safe RRF). Train our own cross-encoder fold-disjoint (EXP015 folds), with same-formula hard negatives
(JESTR +5.7%), consensus-spectrum inputs, instrument / adduct conditioning, Mirror-simulated augmentation, and
fuse it as a second RRF opinion at the same leader-safe weights.
**Targets:** the same 15–17 in-list molecules. **Evidence:** the only learned re-scorer that moved the public
score is of this kind (+.007); MSAlign reports +10 points from late fusion of heterogeneous scorers. Against:
"more of the same model is not where the next points are" (YahiaZakaria, +.002 from a second FPNet); our Judge
failed; BENCH cannot evaluate re-scorers trained on train identities unless fold-disjoint, which costs 5 models.
**Expected gain:** low −.005 / mid +.006 / high +.015. **Private:** reorder-only; leader-safe fusion.
**Falsification:** fold-disjoint BENCH re-rank of A0's 25 (needs A0 BENCH dumps): paired CI > 0; kill otherwise.
**Cost:** 30–60 H100-hours, 6–8 days. **Licence:** our model, train.parquet (open): compliant and it would be a
compliant replacement for sanpier's layer if that is ever questioned. **Red team:** every own inverse model so far
was below the prior; the cross-encoder must be judged on A0's lists, fold-disjoint, before any submission.

### Idea 8 — STRUCT-PROBES: use the scoreboard to learn the hidden set's structure

**Mechanism.** Masked probes partition A0's credit exactly (closure within .003). A short series answers the
questions the ideas above hinge on, at ~one molecule resolution and zero risk: credit by adduct class (no-core /
NEG_ONLY / HAS_H on A0), by network membership (Idea 2), by rank-1 collision (Idea 3), by number of spectra
(1 / 2–3 / 4+), by neutral-mass band. Each is one submission; none changes a pick.
**Why unique:** nobody else runs them. **Gain:** none directly; it decides where the next 20 submissions go.
**Falsification:** n/a. **Cost:** CPU post-processing cells on the A0 notebook; 1 submission each. **Licence:**
none. **Red team:** probes measure credit, not counts; never read a probe as a molecule count (EXP021 §3).

### Idea 9 — FAMILY (the swing): joint structure assignment over analog families

**Mechanism.** Idea 2 taken to its limit: build the hidden-set network, find connected components with consistent
mass deltas and shared fragment ladders (families), and solve each family jointly: a ZODIAC-style Gibbs sampler
over per-member candidate sets (catalogue + anchor-derived + de novo from the family's shared scaffold), with
pairwise terms from shifted-peak alignments (ModiFinder) and a learned transformation model (biosynthetic edits
from COCONUT pairs and semi-synthetic edits from NATx-like pairs mined from PubChem patents / ChEMBL analog series).
Family members with no catalogue candidate get FOAM-style formula-constrained generation seeded by the family
scaffold, scored by the Mirror.
**Targets:** entire families among the zero-credit molecules, including class 3 members that per-molecule de novo
cannot reach (EXP023: 1–2). **Evidence:** ZODIAC's 16× formula-error reduction on the hardest dataset; NAP; the
host's wording; against: no modern structure-ID paper shows a top-1 gain from it; everything depends on the
families existing and on anchor precision.
**Expected gain:** low −.005 / mid +.01 / high +.05 (6+ public molecules). **Odds that it clears +.008 publicly:
~15%**; odds of ≥ +.03: ~5%. **Private:** families span both splits; a family-level success on public implies the
same on private, and a family-level failure is bounded by the weak-evidence gating of Idea 2.
**Falsification:** it inherits Idea 2's probes; additionally, kill if the P-NET-A0 probe shows < 20% of A0's credit
on networked molecules (families are rare). **Cost:** 2–3 weeks and 40–80 H100-hours (edit model, de novo stage,
sampler); only after Ideas 1–2 read positive. **Licence:** ours + CC0/CC BY data; ChEMBL (CC BY-SA) if used.
**Red team:** this is where "local gain, public loss" is most likely: a propagated wrong anchor is a correlated
error across a family, and pooled-plate chimeras create false edges. It is a bet, and the plan funds it only behind
two positive probes.

### Idea 10 — DENOVO-GATED: de novo only where retrieval has provably nothing

**Mechanism.** For molecules with no catalogue candidate under any formula hypothesis (BENCH S ≈ 4–9% of no-core
molecules; class 3 generally), run a formula-conditioned generator (FOAM-style GA from NC-RET / SIB seeds, or a
retrained SAFE-GPT conditioned on fingerprint and formula) scored by the Mirror; slots 1–25 only where nothing
else exists, else 16–25.
**Evidence:** literature 2–10% top-1 when the truth is absent from databases; EXP023 reached 1–2 molecules with
edits; a participant reports +.003–.004 from "a class-3 approach". **Expected gain:** low 0 / mid +.004 / high
+.01; odds of ≥ +.008: ~15%. **Private:** gated to rows that earn nothing. **Falsification:** EXP023's probe design
(novel candidates only); kill < .008. **Cost:** EXP023 machinery exists; a GA run per molecule ~30 s on a T4; 2–4
days. **Licence:** FOAM MIT; SAFE-GPT Apache; FRIGID weights CC-BY-NC (allowed since Oct 17 for open data, but
retrain anyway). **Red team:** EXP023 is the red team; the only new thing is better seeds from Ideas 1–2.

### Idea 11 — TTA: test-time adaptation of the forward model to the hidden candidates

**Mechanism.** SPARC-style: at rerun time, adapt the Mirror on the *candidate structures* of the hidden molecules
using reference spectra of their nearest library neighbours (no hidden labels), then re-score. Alternatively adapt
the spectrum encoder self-supervised on the ~1,500 hidden spectra (masked-peak objective, DreaMS-style).
**Evidence:** SPARC +.1 entropy similarity on NPLIB1 and on [M+Na]+ adducts; no instrument-shift result; DreaMS as
a re-ranker lost publicly for everyone (−.004 to −.013). **Expected gain:** low −.005 / mid +.003 / high +.01;
odds ~10%. **Falsification:** BENCH Mirror-clean in-formula MRR before / after adaptation; kill if no gain. **Cost:**
a T4 adaptation step must fit in ~30 min; 4–6 days. **Licence:** ours. **Red team:** adaptation on a T4 in a
hidden run is fragile (time, memory, nondeterminism); any failure must fail closed to the unadapted scores.

### Idea 12 — LINEAGE-ENS: a second, independent public lineage as a reorder-only second opinion

**Mechanism.** The handoff's option 2(b): run an independent lineage (EXP008's two-ranker reproduction, .341, or
prvsiyan's analog-propagation baseline, both different code and engines from the E006 / neural chain) on the
hidden set and fuse its ranks into A0's final 25 by reciprocal rank, leader-safe (rank 1 at .25, 2–25 at .75);
let a structure from outside A0's 25 in only if it is the other lineage's top 1–3 **and** the row is weak-evidence.
**Targets:** the 15–17 in-list molecules (reorder) and a few out-of-list catalogue answers that a different
engine surfaces. **Evidence:** late fusion of heterogeneous scorers adds ~10 points R@1 in MSAlign; CASMI 2016
consensus beat every single fragmenter; against: EXP022 D1 found ~1 molecule in R's own catalogue order below the
cut, and both lineages share the same libraries and COCONUT, so their errors are correlated. **Expected gain:**
low −.005 / mid +.004 / high +.01; P(≥ +.008) ≈ .25. **Private:** reorder-only, leader-safe. **Falsification:**
BENCH reorder test on A0's lists (needs an A0 BENCH run with dumps), then P-ENS: the other lineage's top-3-only
rows removed of A0's 25 (new credit; kill if < .005). **Cost:** 2–3 days; the EXP008 pipeline adds ~1–1.5 h to the
hidden run (fits). **Licence:** EXP008's source is a public notebook with its own asset questions; prvsiyan's
datasets are CC-BY-NC-SA (open NC now allowed). **Red team:** correlated engines; a second opinion that is weaker
than the first mostly adds noise; it must be judged on the same probes as everything else.

---
## 3. Ranking by expected value (6 weeks, ~30–60 H100-hours per experiment, 5 submissions a day)

EV = P(clears +.008 publicly) × mid gain, discounted for what it costs in submissions and days and for whether a
loss is bounded. Gains in public score; one molecule ≈ .0077.

| # | Idea | P(≥ +.008) | mid gain | downside | days | H100-h | submissions | EV / week-equivalent | note |
|---|---|---:|---:|---:|---:|---:|---:|---:|---|
| 1 | **NC-RET** | .40 | +.025 | ≤ .004 (measured) | 4–6 | 5–10 | 3 probes + 2 arms | **high** | the only lever whose loss is bounded by a measurement |
| 2 | **SIB** | .30 | +.015 | ≤ P-NET-A0 on weak rows | 5–7 | 5–10 | 2 probes + 1–2 arms | high | shares infrastructure with 1; rule question open |
| 3 | DISTINCT | .35 | +.004 | ≤ .5 × collision rows | 1 | 0 | 1 probe + 0–1 arm | mid (free) | reorder-only; BENCH-testable |
| 4 | WL-TRAIN | .30 | +.008 (on top of 1) | 0 (feeds 1) | 5–8 | 20–40 | 1 probe | mid | compliant replacement for FPNet |
| 5 | MIRROR-W2 | .35 | +.005 | −.005 | 1 | 2 | 1 arm | mid (cheap) | aggressive-pick filler |
| 6 | CONSENSUS | .25 | +.004 | −.005 | 2–3 | 2 | 1 arm | low-mid | BENCH-gated |
| 7 | XENC | .20 | +.006 | −.005 | 6–8 | 30–60 | 1–2 arms | low | compliant stand-in for the neural layer |
| 8 | STRUCT-PROBES | n/a | 0 | 0 | 1 | 0 | 3–5 probes | information | decides where the next 20 submissions go |
| 9 | **FAMILY (swing)** | **.15** | +.03 (if it works) | −.01 | 14–21 | 40–80 | 4+ | low EV, high variance | only behind two positive probes |
| 10 | DENOVO-GATED | .15 | +.004 | 0 (gated) | 2–4 | 5 | 1–2 probes | low | EXP023 says 1–2 molecules |
| 11 | TTA | .10 | +.003 | −.005 | 4–6 | 10 | 1 | low | fragile on a T4 |
| 12 | LINEAGE-ENS | .25 | +.004 | −.005 | 2–3 | 2 | 1 probe + 1 arm | low | correlated engines; leader-safe |

**What a team at .50+ must be doing differently** (Section 1.5: ~20 teams ≥ .480, two above .51; no write-ups).
.50 is three public molecules above the cluster; .517 is five. The public chain's own increments are one molecule
each. Three molecules is what a single group-specific mechanism yields: the no-core group (if ~20 molecules at MRR
.15), a family of analogs resolved together, or a strong own re-scorer on the in-list 15–17. The forum's only
first-hand hints are "rule-based re-ranking has a low ceiling" and "class 3 needs generation but yields few hits"
from a .480 team; a .516 team that merely stacked the chain with a private re-scorer would show up as .48–.49. The
leader is likely doing something structural; nothing says what. Our ranking chooses the two structural levers
whose loss is bounded and whose test is one submission each.

**Are the ~60 zero-credit molecules one problem or several?** Several, and the split matters:
(a) **no-core-adduct molecules with a catalogue answer** (Section 1.1: 10–45; the group earns .004; answer present
in sources for ~85–90% on BENCH-like chemistry): reachable in six weeks with Idea 1, and the only part with a
measured downside; (b) **class 3** (per-molecule de novo reaches 1–2; forum fits put class 3 at ~half of the public
set, which the elimination argument of EXP021 cannot confirm or refute): reachable only through family structure
(Ideas 2, 9) and only if families exist; (c) **core-adduct molecules ranked wrong** (the 15–17 in-list and an
unknown number out-of-list): small per-idea gains (5, 6, 7); (d) a residue of non-core molecules whose answer is in
no source. Idea 1's probe separates (a) from (b)+(d) in one submission: if P-NC-MIR reads ~0, the no-core molecules
are mostly class 3 or unreachable, and the remaining six weeks go to (b) via Idea 2 / 9 and to (c).

**The two picks.** **EXP026 = Idea 1 (NC-RET) gated by three probes, with Idea 2 (SIB) as a second arm on the same
probe machinery and Idea 3 (DISTINCT) as a free add-on; Idea 8's probes are the gate.** Ideas 4 and 9 are the
follow-ups if the probes read positive (EXP027), Ideas 5–7 and 12 the fallbacks if they read zero. Plan and runbook:
`experiments/exp026/PLAN.md`, `experiments/exp026/START_AGENT.md`.

---

## 4. Licence and eligibility register for EXP026 (facts as of 2026-10-30; verify thread text before relying on it)

| Asset | Licence | Status under the Oct 9 / 17 / 27 statements | Used by |
|---|---|---|---|
| train.parquet, enveda-np-examples | competition data; host: "treat as open source" | fine | all |
| Enveda-180 Zenodo (21346580 / 20436851) | CC BY 4.0 | fine; explicitly permitted (CI-031) | Idea 4; Mirror fine-tuning |
| MSG GLACIER / ICEBERG weights | MIT, MassSpecGym-trained | fine (CI-020) | Mirror base |
| Mirror v2 (our fine-tune; code in EXP016 / EXP020) | ours | fine if the training code is in the package | Ideas 1, 2, 4, 5, 9, 10, 11 |
| EXP015 universe (PubChem, COCONUT 2026, LOTUS, NPAtlas, ChEBI / LIPID MAPS, PubChemLite) | CC0 / CC BY | fine; PubChem and COCONUT explicitly allowed | Ideas 1, 2 |
| EXP020 formula hypotheses, EXP023 edit library, EXP016 fingerprint model | ours | fine | Ideas 1, 2, 9, 10 |
| ahmedberatozer v3 / v4b models, `fpnet-full1`, ranker features (inside A0 via the v4g bundle, CC-BY-NC-SA) | "other" / NC; **training code unpublished** | **"not eligible" without the original training code (Killian, Oct 27)**; non-reproducible submissions may be removed from the leaderboard | A0 base; FPNet logits in the EXP020/025 stages (probe-only in EXP026) |
| dmitriigluzdov popularity prior, fold-safe FPNet, NP tables | "other" | NC data now allowed (Oct 17); the fold-safe FPNet needs its training code — check the source notebook | A0 base |
| sanpier neural checkpoint | Apache-2.0; trained on train.parquet per author | needs the training script in a winner's package | A0 base |
| FRIGID weights | CC-BY-NC-4.0 | open NC now allowed (Oct 17); retrain preferred | Idea 10 only |
| NIST, CSI:FingerID / SIRIUS, METLIN | — | banned | never |

**Decision for the user (not for the agent):** the base of every pick is A0, which depends on weights the host now
says are not eligible without training code that nobody has published. EXP026's stage is built from compliant
parts so it can move to a compliant base (B-clean = our EXP012-style engines on train.parquet + Mirror + the NC
stage) if the user wants one clean final pick; building B-clean is a separate experiment (~1 week) and is not
part of this plan.

---

## 5. Rules this plan binds itself to

- Never use the visible test IDs or structures as predictions; cross-molecule reasoning uses hidden *spectra* only.
- No NIST data or weights anywhere; every asset hashed with its licence in the manifest.
- Decision rules, thresholds and probe definitions are written before any score is read; one implementation repair
  per failure mode; no score-based retries; labelled variants never become the base.
- Slurm: CPU on `research_cpu`; GPU only on `research` with `--gres=gpu:h100:N`, N ≤ 4; never `research8`, never
  RTX A6000; never cancel others' jobs; ≤ 60 GB under `CASMI_Experiment_026/`.
- Kaggle: fast-path commits; read the quota before every push (9,204 of 21,600 s used on Oct 30, refresh Oct 31
  00:00 UTC); ≤ 2 GPU sessions at once; ≤ 5 submissions a day; hidden run ≤ 9 h on a T4 with ~29 GB (A0 alone
  ~4.5 h); placeholder `submission.csv` written before any new stage; file-size and receipt checks on every probe.

## 6. Sources consulted today (beyond the repository)

Enveda: MS2Mol ChemRxiv 10.26434/chemrxiv-2023-vsmpx-v4 (Cambridge Open Engage mirror); Enveda-180 Zenodo
20436851 and github.com/enveda/enveda-180; PRISM blog enveda.com/posts/prism-a-foundation-model-for-lifes-chemistry;
launch press release (BusinessWire 2026-09-15); Bruker customer note on Enveda; J. Nat. Prod. 2026
10.1021/acs.jnatprod.6c00498. Forum mirror: github.com/Satsuki-Tam/CASMI2026/docs (threads 745715, 746954, 748882,
749430, 745072, 745615, 750330, 751373, 752541, 745758, 752297, 753400, 751300, 748524, 749412, 753525).
Literature: ZODIAC (biorxiv 10.1101/842740; Nat Mach Intell 2020); NAP (PLoS Comput Biol 2018, 10.1371/journal.pcbi.1006089);
ModiFinder (biorxiv 10.1101/2024.02.17.580849); MetDNA3 (PMC12398597); Che, Du & Xu 2026 (arXiv 2601.00941);
ICEBERG v2 (PMC12154671); Spectraverse (PMC12903054); MVP (biorxiv 10.1101/2025.11.12.688047; PMC12980492);
FRIGID (arXiv 2604.16648); SPARC (arXiv 2609.35649); test-time-tuned LM (arXiv 2510.23746); MS-GPT (arXiv
2607.23607); NetID (biorxiv 10.1101/2021.01.06.425569); MassSpecGym in the Wild (arXiv 2606.19624).
Diagnostics: `/mnt/weka/mbedrosian/data/enveda-casmi-2026/CASMI_Experiment_026/diag/{diag.py,diag.json,zenodo_adducts.py,zenodo.json}`.
