# Chapter-2 roadmap: experiments EXP015–EXP022

Written 2026-10-06. Strategy and rationale: [CHAPTER2_STRATEGY.md](CHAPTER2_STRATEGY.md).
Downloads: [DOWNLOADS_CHAPTER2.md](DOWNLOADS_CHAPTER2.md). Evidence:
[COMMUNITY_INSIGHTS.md](COMMUNITY_INSIGHTS.md) CI-026–036.
Deadline 2026-12-14; team merge 2026-12-07.

## What generally needs to exist

Everything later depends on four shared assets. EXP015 builds them once, as
project-level code and data that every later experiment imports:

1. **Unified spectra store.** train.parquet plus licence-clean newer
   GNPS/MassBank/MoNA and the Enveda-180 Zenodo release. Deduplicated,
   official-keyed, adduct-cleaned, in a compact training format.
2. **Structure universe.** PubChem + COCONUT + LOTUS + NPAtlas +
   PubChemLite + train structures. One row per official InChIKey14, with
   formula, monoisotopic mass, earliest PubChem CID, source flags, NP-likeness
   and prior features. Indexed by formula and mass.
3. **Harness.** Identity- and scaffold-disjoint folds; regimes C1/C2/C3-time
   plus host-instrument and isomer panels; test-like spectra counts;
   official scorer; leakage tests. One function call evaluates any ranker.
4. **Baselines** on that harness: library search, prior-only, and our own
   fold-trained fingerprint model (the public-recipe equivalent we must beat).

## Experiment sequence

| Exp | Name | Starts | Depends on | Kaggle subs | Gate to pass |
|---|---|---|---|---|---|
| **014** | Attribution probes (running) | now | — | 5 | — (measurement) |
| **015** | Data foundation + harness + baselines + reachability | Oct 7 | downloads | 0 | Leakage tests pass; baselines reproduce known behaviour (library MRR ≈ .9 on C1; prior-only and FP baseline in sane ranges); reachability number reported |
| **016** | Base fix: ICEBERG off + V18 promotion + PubChem join | after Oct 10 quota | EXP013 package | 1–2 | Public ≥ .41 (others measured .417–.425) |
| **017** | Mirror v1: timsTOF forward model | ~Oct 12 | 015 | 0 → 1 | Isomer-panel win rate ≥ 70% on C2; beats MSG GLACIER on the same panel |
| **018** | Judge v1 (real data) + own prior P5 v1 | ~Oct 12 | 015 | 1 | C2 MRR ≥ FP baseline + .05; fused with the 016 base, a gain ≥ .03 on the harness |
| **019** | Synthetic data engine + Judge v2 | ~Oct 20 | 017, 018 | 1 | Judge v2 > v1 on C2 and C3-time; no C1 loss |
| **020** | Class 3: virtual universe + generator + test-time search + gating | ~Oct 27 | 015 reachability, 017, 019 | 1 | C3-time MRR > .05 with < .005 loss on C1/C2; else drop |
| **021** | Assembly: LTR + regime router + clean stack + T4 runtime fit | ~Nov 17 | all | 2 | Full hidden-size rehearsal inside the time limit; harness gain holds |
| **022** | Final selection | Dec 7–14 | 021 | 2 | One robust (harness-best), one daring |

EXP017 and EXP018 run in parallel as soon as EXP015's harness v1 is usable.
EXP016 runs in parallel with everything, since it's a small change to an
existing package.

## Compute plan (local H100 cluster via Slurm)

| Exp | GPU | CPU | Notes |
|---|---|---|---|
| 015 | ≤ 1 node-day (FP baseline per fold) | heavy: PubChem canonicalisation (~120M SMILES) | Parallelise RDKit over CPU workers; cache keys once for all experiments |
| 017 | 2–4 node-days | moderate (subformula annotation) | Train on all spectra; fold-disjoint copies for the harness |
| 018 | 2–4 node-days | moderate | DreaMS init; same-formula hard negatives |
| 019 | 5–15 node-days | heavy | ~10⁸ simulated spectra; store binned and compressed |
| 020 | 3–5 node-days | heavy (edit enumeration) | Universe size set by the EXP015 reachability result |

Disk: keep each experiment's large artifacts under its
`CASMI_Experiment_NNN/` tree and report usage at closeout. Total chapter-2
budget ≤ 15 TB.

## Kaggle deployment rules for every chapter-2 model

- T4 16 GB, internet off, hidden set ~400 molecules (~1,200–2,500 spectra).
  Verify the runtime limit; EXP012's hidden run took ~4.3 h.
- Precompute everything molecule-side offline: embeddings, simulated spectra
  for pool structures, formula buckets. Only spectrum-side work runs on
  Kaggle.
- Check Kaggle dataset size limits before designing a 10⁸-row universe;
  compress (product quantisation, formula buckets) as needed.
- Keep the health gates from chapter 1: coverage counts, fail closed, no
  silent fallbacks, ordered inputs, receipts.
- Submissions: 5 per day. GPU version quota: 6 h/week on this account so far
  (standard is 30). Fast-commit path (EXP014 style) for every version.
