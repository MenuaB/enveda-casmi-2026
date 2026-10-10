# Chapter 2 strategy — build our own stack and go after the points nobody has

Drafted 2026-10-06. Deadline 2026-12-14 (team merge Dec 7). Ten weeks.
Inputs: the full forum review (COMMUNITY_INSIGHTS CI-026–034), chapter-1
history, the EXP014 probe design, and the
[literature survey](LITERATURE_SURVEY_20261006.md) (2023–2026, ~35 methods,
URL-cited), and the [public-notebook survey](NOTEBOOK_SURVEY_20261006.md)
(CI-035).

## The bet in one paragraph

Everyone public is fighting over the same ~.41 with the same assets: FPNet
fingerprints, LightGBM rankers, popularity priors and frozen MassSpecGym
forward models. We go somewhere else. We have the **exact test instrument's
data** (1.15M Enveda timsTOF spectra), lots of H100s, and permission to use
forward models and synthetic spectra. So we build the two things the field is
missing:

- a timsTOF-native forward model that tells same-formula isomers apart;
- an inverse model trained on tens of millions of real + synthetic spectra of
  natural-product-like structures, including structures that exist in no
  database.

Then we attack class 3, which nobody has scored on, with a precomputed
virtual natural-product universe and a test-time structure search verified
by our forward model.

## Where the points are (what we know)

| Pool | Evidence | Who's winning it |
|---|---|---|
| Class 1 (library spectra exist), ~16% by one LB probe | Library search reaches MRR ≈ .93 | Everyone. Little left. |
| Class 2 (in PubChem/COCONUT, no spectra) | The truth is in the top 25 ~96% of the time; **95% of the lost MRR is same-formula isomers, usually with a different scaffold** (CI-029). Seven hand-built features and DreaMS similarity failed. | Nobody well. Class-2 MRR ≈ .55–.63. |
| Class 3 (absent from PubChem and COCONUT), size unknown; the host says "enough to be worth it" | No public gain from generation; naive derivatives and wide generators hurt (CI-033) | Nobody. |

If class 2 is ~45% and class 3 ~30%, then raising class-2 MRR from .6 to .8
is worth about +.09, and class-3 MRR of .2 is worth about +.06. Together
that's well past the current leader. EXP014 tells us the real shares on our
champion before we commit GPU-months.

## What the literature changes

- **Simulation-augmented training is the largest clean, audited gain in the
  field.** MIST trained on real spectra plus ICEBERG-simulated spectra of 435k
  PubChem structures went from 9.6% to 53.8% Hit@1 on MassSpecGym's
  formula-known retrieval. This is P2's core idea, now with evidence.
- **Forward models beat plain inverse models on isomer ranking.** GLACIER
  49.9% and ICEBERG 36–46% vs MIST 9.6%, JESTR 11.9%, FLARE 22.7% on the
  audited MassSpecGym leaderboard. This supports P1.
- **Priors are as strong as models.** Spectrum-blind PubChem order gives 50%
  Hit@1 on that benchmark. In CASMI 2016, reference counts alone gave 69%
  top-1, and adding them to MS/MS scoring went from 39% to 79%. Our current
  prior is a borrowed public array. Building our own is a cheap, large lever
  (new P5).
- **De novo is hard.** Best clean top-1 is 18–24% *with the true formula*
  (FRIGID, MS-GPT), and inflated by analogs. With the truth removed from
  PubChem seeds, FOAM gets 1.5–11% top-1 and 10–31% top-10. Realistic class-3
  top-1 for us: 2–10%. P3 stays, but behind P1/P2/P5, and its gate is
  lowered.
- **Formula matters.** A predicted rather than true formula halves MIST's
  Hit@1 on MassSpecGym. Forum participants report >95% formula accuracy on
  timsTOF, but we should keep the top few formula hypotheses instead of
  hard-filtering, and train our own formula/adduct ranker.
- **Rank on the molecule, not the spectrum.** Score a merged spectrum or a
  set of spectra per molecule, rather than averaging per-spectrum ranks.
- **Test size claim:** Enveda's launch article says ~2,500 spectra for ~400
  molecules (~6 per molecule), against 3.03 in the visible copy.
  Unverified. Count-match the harness at both 3 and 6.

## Week-1 base fix (cheap, measured by others)

Public measurements (CI-035) show that **a healthy ICEBERG re-rank after
two-engine fusion costs ~.02**. Our receipts confirm that ICEBERG ran
healthily in both our .393 runs. So the new base for everything else is our
existing healthy stack with:

- ICEBERG off on the base list and after fusion, GLACIER on [M+H]+ only
  (others: .393 → .417);
- V18's OR-promotion (.425 measured once);
- the PubChem join (50 PubChem proposals into engine 1's ranker when
  lib_max < 0.7; .409 → .420 measured once).

Nobody has combined all three yet. This isn't the daring part; it's the
floor our new engines fuse into, and it costs one local rehearsal and one
submission. It also drops ~1.5 h of ICEBERG runtime, which the test-time
search can use.

## The pillars

### P0 — The instrument: a validation harness we trust (week 1, everything depends on it)

The public LB is ~130 molecules and leak-contaminated (CI-026/027). We pick
models locally or not at all.

- Folds split by official InChIKey14 over all of train plus the external
  spectra. Assert zero self-matches in every library.
- Three regimes, built from Enveda-like NP molecules (np-examples, Enveda-180
  NP-like structures, the 816 Enveda-180 Zenodo structures absent from train):
  - **C1:** other libraries' spectra stay.
  - **C2:** all spectra of the structure are purged; the structure stays in
    the candidate DBs.
  - **C3-real:** genuinely absent structures, i.e. not in PubChem or COCONUT.
    Use Zenodo structures that pass that check; the EnvedaDark benchmark if
    we can get it; and a **time split**: NP structures first deposited in
    COCONUT/NPAtlas/PubChem after a cutoff date, removed from every DB
    snapshot. Don't simulate class 3 by deleting known answers; that
    overstates reach about 3× (CI-033).
- Count-matched (at ~3 and ~6 spectra per molecule; see above), averaged
  over five draws, with real candidate universes at 10 ppm.
- One public harness reportedly found that only the 250 host-measured
  structures (np-examples) predicted the LB. Another found that "locking"
  confident picks on them misled (CI-030). Keep np-examples as one panel and
  never select on it alone.
- Report per regime plus a same-formula isomer panel. **The headline number is
  a per-regime score, never a blend with guessed weights.** Once EXP014 lands,
  map regimes to LB shares.

### P1 — "Mirror": a timsTOF-native forward model (weeks 1–4)

The isomer problem is "which structure produces *this* spectrum on *this*
instrument at *this* energy?". Others used frozen MassSpecGym ICEBERG/GLACIER
trained on other instruments and got +.0015 as a feature. Our edge is training
a fragment-level forward model (ICEBERG/GLACIER/MARASON-style, MIT code) on
the full 2.5M spectra, weighted toward the 1.15M enveda-180 timsTOF spectra.

- Condition on collision energy (20/40/60 eV and merged), adduct and polarity.
- Supervise with subformula-annotated peaks.
- Model the +0.5 mDa positive-mode calibration offset (CI-032).
- Gate: on C2 same-formula panels, Mirror's spectral similarity puts the
  truth above the blocker far more often than DreaMS's 20/42. Target ≥ 70%,
  measured on the panel and on full lists.
- Inference: score the top ~200 candidates per molecule across all its
  spectra. That fits a T4 easily.

### P2 — "Judge": an inverse model trained on real + synthetic spectra at scale (weeks 2–6)

The real training set is 274k structures, mostly drug-like enveda-180. The
test is dark NP chemistry. Close that gap with a data engine:

1. **Synthetic spectra.** Mirror, plus host-allowed ICEBERG/GLACIER MSG
   weights for diversity, simulate timsTOF-style spectra at 20/40/60 eV ±
   adducts for **5–20M structures**: all of COCONUT, LOTUS, NPAtlas, the
   NP-like part of PubChem (by NP-likeness score), and the virtual NP universe
   from P3. That's on the order of 10⁸ synthetic spectra; GPU-days on our
   cluster.
2. **Model.** Spectrum-set encoder over all spectra of a molecule, every
   collision energy and both polarities. Input peaks carry subformula
   annotations relative to the predicted precursor formula (MIST-style).
   Start from DreaMS (host-allowed). Molecule encoder: graph transformer.
   Train contrastively with **same-formula, different-scaffold hard
   negatives** from PubChem; that is exactly the test failure mode.
3. **Curriculum.** Pretrain on synthetic; fine-tune on real; final epochs on
   timsTOF real only. Reweight synthetic by a sim-to-real discriminator.
4. **Two heads:**
   - **Dual-encoder**, with molecule embeddings precomputed offline for the
     whole formula-indexed universe (fast shortlist).
   - **Cross-encoder Judge** that attends peaks↔atoms, for the top ~500
     candidates.
- Gate: C2 MRR beats our best reproduction of the public FPNet engine on the
  same harness by ≥ .05, and adds ≥ .03 in fusion with the v29 stack.
- First submission: Judge as a third engine inside the v29 fusion. It's
  cheap and shows whether it transfers.

### P3 — Class 3: a virtual NP universe plus test-time structure search (weeks 3–8)

The daring part. Novel natural products are mostly close biosynthetic
relatives of known ones: one more hydroxyl, a methyl, a glycoside, an acyl
group, a ring closure.

1. **Virtual universe (offline).** Enumerate biosynthetically plausible
   edits of COCONUT/LOTUS/NPAtlas scaffolds with reaction rules: oxidation,
   methylation, glycosylation (common sugars), acylation (acetyl, malonyl,
   coumaroyl, galloyl), prenylation, dehydration, sulfation. Keep only
   structures absent from PubChem and COCONUT. Index by exact formula. Target
   10⁸–10⁹ structures, pruned by an NP-likeness model trained on real NP vs
   decoys. Measure **reachability** first: what share of the C3-real time
   split falls within one or two edits of an older structure? That number
   decides how big to go.
2. **Generator.** Fine-tune SAFE-GPT (Apache) on COCONUT and other NP
   corpora, conditioned on Judge's predicted fingerprint/embedding and the
   top formula hypotheses, querying a band of thresholds as MS-GPT does. Or
   retrain FRIGID-base from its Apache code; its checkpoints are CC-BY-NC, so
   don't use those. FRIGID-base costs ~6.6 s per spectrum on an Ada GPU,
   roughly 20–30 s on a T4 by our estimate, so it fits. Full FRIGID
   refinement and DiffMS (86–131 s) don't, except for a few gated molecules.
   It samples exact-formula candidates at test time.
3. **Test-time search.** Take the top database and generated candidates and
   run a FOAM-style (MIT code) local search in structure space (mutations and
   crossovers that keep the formula), maximizing Mirror agreement across all of the molecule's spectra plus the
   Judge score. Budget ~60 s per molecule on a T4. This works like an
   AlphaFold-style verify loop: propose, simulate, compare, refine.
4. **Gating** (MRR punishes a bad insertion hard; CI-033). A "database miss"
   classifier, trained on harness C2 vs C3-real, decides how many slots
   novel candidates get and where. A novel candidate never displaces a
   confident database rank-1.
- Gate: on C3-real, MRR > .05 (the literature says 2–10% top-1 is realistic)
  with a < .005 loss on C1/C2 after gating. Below that, drop P3 and put the
  time into P1/P2/P5.

### P4 — Assembly and eligibility (weeks 7–9)

- A learning-to-rank layer over all engines (ours plus v29 if eligible),
  plus a per-molecule regime router, trained on the harness.
- An eligibility-clean final stack: our own models plus host-approved assets
  only. The ahmedberatozer non-commercial assets are unresolved (CI-031).
  Keep them only in an "if allowed" variant.
### P5 — Our own structure prior (weeks 1–3, cheap)

- Learned prior from PubChem CID order, PubChem literature and patent counts
  (public FTP), number of data sources, COCONUT/LOTUS/NPAtlas membership,
  NP-likeness and synthetic accessibility.
- Fuse it in the ranker with a weight learned per regime on the harness.
  Priors help class 2 and hurt class 3 and rare analogs, so the router must
  know the difference.
- This replaces the borrowed public popularity arrays. The author's private
  arrays were worth about +.02 publicly (.415 vs our .393 copy).

## Timeline and gates

| Weeks | Deliverable | Gate before going on |
|---|---|---|
| 1 (Oct 6–12) | EXP014 probes scored; base fix submitted; downloads; harness v1; formula-indexed candidate universe; reachability study; P5 prior v1 | Harness reproduces the known public FPNet engine's behaviour; leak checks pass |
| 2–4 | Mirror v1; Judge v1 (real data only); first Judge-as-engine submission | Mirror isomer-panel win rate ≥ 70%; Judge C2 gain ≥ .05 |
| 3–6 | Synthetic data engine; Judge v2 (real + synthetic); virtual universe v1 | Judge v2 beats v1 on C2 and C3-real |
| 6–8 | Generator + test-time search + gating | C3-real MRR > .10 without hurting C1/C2 |
| 8–9 | LTR assembly, clean stack, runtime fitted to T4 | Full hidden-size rehearsal under the time limit |
| 10 (Dec 7–14) | Final picks: one harness-best robust system, one daring one | — |

Run P1, P2 and P3 in parallel streams; they share the harness and the
candidate universe.

## Compute and Kaggle constraints

- Local: H100 nodes through Slurm. Synthetic generation and Judge pretraining
  are the big spends (tens of GPU-days); claim them by stream, not
  opportunistically. `/mnt/weka` is 91% full (35 TB free): budget the
  synthetic store, keep spectra in compact binned form, and delete
  intermediates.
- Kaggle inference: T4 16 GB, internet off, hidden ~400 molecules. Verify the
  runtime limit (EXP012 took ~4.3 h hidden). That is roughly 60–80 s per
  molecule: enough for a shortlist, cross-encoder over ~500, Mirror over
  ~200, and a short search. Precompute every molecule-side embedding offline.
  Check dataset size limits early: a 10⁸-structure universe needs
  compression such as product-quantized embeddings plus formula buckets.
- GPU quota: version creation only. Fix the 6 h vs 30 h account question.

## Downloads to request now

1. COCONUT (latest full), LOTUS, NPAtlas; PubChem full CID→SMILES, plus
   `CID-PMID` and `CID-Patent` counts for our own prior; PubChemLite.
2. Enveda-180 Zenodo record 21346580 (full).
3. Newest GNPS (external.gnps2.org per-library), MassBank 2026.03 and MoNA
   exports. Keep CC0/CC BY/CC BY-SA records only; drop NIST-, HMDB- and
   NC-licensed records.
4. MassSpecGym (dataset, candidate sets, MCES splits).
5. DreaMS code + the self-supervised checkpoint only. Some of its fine-tuned
   heads used NIST20; don't use those. Optionally a GeMS subset for extra
   unlabelled pretraining.
6. ms-pred (ICEBERG/GLACIER training code + MSG weights only; the MARASON
   and ICEBERG NIST weights are out), FIORA, MIST, FOAM (MIT). CFM-ID 4:
   the host explicitly allowed its METLIN-trained weights (743774), but the
   literature survey flags its training data. Use it only as an optional
   diversity simulator, never as a core dependency. msbuddy/BUDDY,
   CSI:FingerID and SIRIUS are out (NIST/commercial training).
7. Generative: SAFE-GPT (Apache, 1.1B-molecule pretraining), FRIGID code
   (Apache; retrain, don't use CC-BY-NC weights), DiffMS, MADGEN.
8. Enveda MS2Mol paper supplements, to see whether the EnvedaDark spectra are
   public.

Every item needs a licence note before training. Nothing NIST-derived,
including the ICEBERG PubChem atlas.

## What we stop doing

- Picking between variants with single public submissions.
- Small rerankers, weight sweeps and feature tweaks around frozen public
  engines.
- Simulating class 3 by deleting known answers.
- Touching the visible molecule IDs (CI-026).

## Risks

- **Sim-to-real gap** in synthetic spectra. Mitigation: real-data
  fine-tuning, a sim-to-real reweighting discriminator, and Mirror trained on
  the target instrument.
- **Class 3 may be small or far from known scaffolds.** The reachability
  study in week 1 decides how much to invest.
- **Kaggle runtime and dataset size** limit the universe and search budget.
  Mitigation: design for the T4 from day one, distill.
- **The harness doesn't track the LB.** Mitigation: EXP014 probes plus
  regime-level calibration. Treat the LB as ~130 molecules of evidence, not
  truth.
