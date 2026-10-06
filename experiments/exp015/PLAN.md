# EXP015 — data foundation, validation harness, baselines, class-3 reachability

Designed 2026-10-06. First chapter-2 experiment. No Kaggle submissions.
Builds the shared assets every later experiment uses (see
`docs/CHAPTER2_ROADMAP.md`), so build them as project-level, versioned, tested
code, not experiment-local scripts.

## Why this comes first

Chapter 1 chose between systems with single public submissions on a
~130-molecule, leak-contaminated leaderboard (CI-026/027). Every local proxy
we had either leaked identities or saturated (np-examples ≈ .93). Chapter 2
trains its own models (forward model, inverse model, prior, class-3 module).
Those are only worth building if we can measure them honestly at home. This
experiment makes that possible, and it answers one strategic question early:
how much of class 3 is reachable by small biosynthetic edits of known
structures?

## Deliverables

1. `external_v2/`: Tier-1 downloads plus Tier-2 code repos from
   `docs/DOWNLOADS_CHAPTER2.md`, each with `SOURCE.json`, and a licence
   ledger `experiments/exp015/manifests/licence_ledger.json`.
2. **Spectra store v1.**
3. **Structure universe v1.**
4. **`casmi_harness` v1**: a project-level Python package with tests.
5. **Baselines** B0–B4 scored on the harness.
6. **Reachability report** for class 3.
7. `reports/SHORT_REPORT.md` and `manifests/result.json`.

## A. Acquisition

Download Tier 1 (items 1–14) and the Tier-2 code repos (15–23, code and
approved weights only) in parallel background jobs with resume and retry.
Fill the licence ledger as you go. NC/ND/NIST/HMDB records are filtered out
before anything is written into the stores. Record bytes and hashes. Item 26
(EnvedaDark): look; download only if public and licensed.

## B. Spectra store v1

- Sources:
  - train.parquet
  - licence-clean new GNPS/MassBank/MoNA records not already in train (match
    on exact peak arrays plus precursor, then on official key + adduct + CE)
  - the Enveda-180 Zenodo release, including spectra and structures absent
    from train
- Per-spectrum fields:
  - official key: stereo-stripped SMILES → RDKit 2026.03.3
    TautomerEnumerator → InChIKey[:14]. Solutions are stereo-stripped before
    canonicalisation (744556), and the order matters.
  - formula, neutral monoisotopic mass
  - source library, instrument class, polarity, adduct, `collision_energy_ev`
    parsed to a list, licence
- Quality flags:
  - adduct mass error over 10 ppm, with the alternative-adduct rescue
    (formate mislabels; CI-032)
  - exact duplicate spectra with conflicting labels (CI-032)
  - in-source-fragment adducts
- Storage: Parquet with raw peaks, and a compact binned array store for
  training. Document the format in `casmi_harness/README.md`.

## C. Structure universe v1

- Union of PubChem (all CIDs, neutral mass 100–1,300 Da), COCONUT latest,
  COCONUT 2021, LOTUS, NPAtlas, PubChemLite, train and external-spectra
  structures.
- One row per official key with:
  - formula, monoisotopic mass
  - **earliest PubChem CID** (deposition-order proxy) and PubChem PMID,
    patent and SID counts
  - membership flags per source (COCONUT latest/2021, LOTUS, NPAtlas,
    PubChemLite, has_spectra)
  - NPAtlas publication year
  - RDKit NP-likeness score
  - Murcko generic scaffold key
- Use the CPU partitions; canonicalising ~120M SMILES is the expensive step.
  Shard it, make it resumable, and cache the result for everyone.
- Index: formula buckets plus a sorted mass array for 10 ppm window
  queries. Report window sizes (median, p90) at test-like masses.

## D. `casmi_harness` v1

**Queries.** Structures that have spectra, restricted to test-like ones:
NP-like (in COCONUT/LOTUS/NPAtlas, or NP-likeness above a threshold you
justify), neutral mass 157–1,159 Da, adducts within the test's 10 types.

**Folds.** Five folds grouped by **Murcko generic scaffold**, so held-out
structures share neither key nor scaffold with training structures. Also
provide a plain key-grouped variant. Each fold exposes:
- `train_spectra_mask(fold, regime)` and `train_structures(fold, regime)`:
  what a model may train on;
- `library(fold, regime)`: the reference spectra lookup is allowed to use;
- `candidates(query, regime)`: universe keys within 10 ppm of the neutral
  mass, for every hypothesis the metadata allows.

**Regimes.**
- **C1:** the query's spectra come from one source; the structure's other
  sources' spectra stay in the library.
- **C2:** every spectrum of the structure, and of its key twins, is out of
  the library and out of training. The structure stays in the universe.
- **C3-time:** pick a PubChem CID cutoff so that roughly 300–800 test-like
  queries have their earliest CID above it and are absent from COCONUT 2021
  and from pre-cutoff LOTUS/NPAtlas. For this regime:
  - the universe is only pre-cutoff structures (CID ≤ cutoff ∪ COCONUT
    2021);
  - every post-cutoff structure is removed from training and library.
  Report the cutoff date that the CID corresponds to.
- **C3-del:** classic deletion of the answer only, kept to measure how much
  it overstates, against C3-time.

**Panels** (reported separately, never blended):
- **HOST:** np-examples 250 plus NP-like Enveda timsTOF structures.
- **EXT:** NP-like structures from GNPS/MoNA/MassBank.
- **ISO:** same-formula isomer panels. The truth plus the top 30
  same-formula candidates by the B3 baseline, frozen once B3 exists.

**Spectra counts.** Resample each query molecule's spectra to test-like
counts. Two settings: mean ≈ 3 (visible copy) and mean ≈ 6 (launch article
claim). Five draws. Report the realised mean.

**Scoring.**
- Wrap the pinned official scorer (EXP004) for full-list MRR@25.
- Also: hit@1/5/25, candidate-set recall, ISO pairwise and top-1 accuracy,
  per-regime and per-panel bootstrap 95% intervals.
- One call: `harness.evaluate(ranker, regime, panel, counts, draws)`. The
  ranker gets query spectra and metadata plus the candidate list, and
  returns ordered keys. Write results to a run directory with config hash
  and git SHA.

**Tests (must fail when they should):**
- zero self-matches: C2/C3 library search returns no exact key
- deliberate-overlap fixture trips the leakage check
- key-twin exclusion
- no post-cutoff structure in the C3-time universe or training
- deterministic folds and draws
- official-scorer parity on synthetic fixtures
- candidate dedup by official key

## E. Baselines (all trained or fit fold-disjoint)

- **B0 — library search.** Entropy similarity against `library(fold,
  regime)`, aggregated per molecule. Expect C1 MRR around .9 (forum: .907–.93).
- **B1 — prior only.** Rank candidates by a fixed prior: PMID + patent + SID
  counts, earliest CID, COCONUT membership. No spectra.
- **B2 — public-recipe fingerprint model, retrained per fold.** A
  spectrum→fingerprint network in the FPNet style (binned spectrum + metadata
  → multi-fingerprint logits, BCE), with candidates scored by f·z. Train on
  `train_spectra_mask(fold, C2)`. This is the "public-recipe equivalent" that
  EXP018's Judge has to beat. Keep it simple and documented, about one
  node-day total.
- **B3 — B2 + B1** fused with weights fit on a fold-internal split.
- **B4 — frozen MSG GLACIER** on the ISO panel only (spectral similarity of
  simulated vs observed), as the reference forward model for EXP017's gate.

Report every baseline per regime, panel and count setting. Sanity targets:
- B0 high on C1 and about zero on C2/C3;
- B3 ≥ B2 on C2;
- the C3-del vs C3-time gap documented.

## F. Class-3 reachability study

For each C3-time query, against the pre-cutoff universe:

- **One- and two-step biosynthetic reachability.** Is the truth one or two
  edits away from a pre-cutoff structure? Edit set: hydroxylation, O/N/C
  methylation, hexose/pentose/deoxyhexose glycosylation, acetyl, malonyl,
  coumaroyl, galloyl, prenyl, sulfate, dehydration, ±2H, ring closure by
  condensation. Write it as reaction SMARTS and keep it versioned.
- **Graph-edit reach:** smallest MCES distance to the pre-cutoff universe.
  Use an approximate bound if exact is too slow, and say so.
- **Search burden:** how many exact-formula structures the reachable set
  produces per query.

Report the fractions at 1 and 2 edits and the median candidates per formula.
This number sets EXP020's scale and decides whether class 3 is worth it.

## G. Leaderboard calibration hook

If EXP014's probe scores exist by the time you finish, compare them with the
harness's regime shares and record the mapping. If not, leave a function and
a note.

## Constraints

- Shared code goes in project-level `casmi_harness/`, with experiment
  scripts in `experiments/exp015/`.
- Large data lives under
  `/mnt/weka/mbedrosian/data/enveda-casmi-2026/CASMI_Experiment_015/` and
  `external_v2/`. Disk budget 3 TB; report usage.
- Compute: CPU partitions for canonicalisation and indexing; at most 8 GPUs
  at once, about 1 node-day of GPU in total.
- Use the official canonicalisation everywhere; never the shipped
  `inchikey14`.
- Never touch the visible `test.parquet` IDs or structures (CI-026).
- Timebox: harness v1 with C1/C2, HOST/EXT panels and B0/B1 usable by
  **day 3**, so EXP017/018 can start. Then C3-time, ISO, B2–B4 and
  reachability by **day 6–7**. Freeze `casmi_harness` as v1.0 with a tag;
  later changes bump the version.
