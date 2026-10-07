# EXP016 — local model sprint: one forward model, one inverse model, a prior

Designed 2026-10-07, trimmed the same day for a shared cluster. Runs locally
until the Kaggle quota returns (2026-10-10 00:00 UTC). **No Kaggle use.**
One question per arm, the cheapest test that answers it, all on fold 0 of
the EXP015 harness.

## What we want to learn (each answer changes what we build next)

1. **Does a forward model fine-tuned on our spectra beat frozen
   MassSpecGym GLACIER at telling same-formula isomers apart?**
   - Yes → forward models are worth scaling (simulated-data engine, deeper
     integration).
   - No → frozen GLACIER is close to that ceiling; don't spend more GPU
     there.
2. **Does a modern inverse model (DreaMS-initialised) beat the popularity
   prior on class-2-like molecules?** Today our fingerprint model doesn't.
   - Yes → owning the inverse model is worth scaling.
   - No → put effort into priors and forward models instead.
3. **How much does a learned prior add over the fixed one?** CPU only.
4. **What does our own stack score on class-2-like molecules** when the
   three signals are combined, against the baselines? That's the honest
   number for deciding what to integrate into the champion.

## Starting point (EXP015, fold 0)

C2 regime, counts 3:

| | HOST MRR | EXT MRR |
|---|---|---|
| Prior (B1) | .118 | .220 |
| Minimal fingerprint model (B2) | .081 | .232 |
| B2 + prior (B3) | .083 | .247 |

ISO top-1, counts 3 / 6:

| Ranker | top-1 |
|---|---|
| Prior (B1) | .24 |
| Frozen MSG GLACIER (B4), positive mode only | .34 / .47 |

## Arm A — Mirror: fine-tune GLACIER (~40 GPU-hours)

- First, fix the ISO panel (harness v1.1, CPU): decoys = 15 by B1 prior
  plus 15 random same-formula candidates, seeded. Re-score B1/B3/B4.
- Fine-tune MSG GLACIER (ms-pred, MIT; MSG weights only, never NIST) on a
  **subset**: fold-0 C2 training spectra that are timsTOF or NP-like,
  roughly 0.5M spectra, both polarities, conditioned on instrument,
  collision energy and adduct.
- One run, at most 4 H100s. Fragment annotation of the subset runs on CPU.
- No from-scratch arm and no variants. Add them only if this run is clearly
  promising.
- Measure: ISO top-1 and pairwise (HOST, EXT, by polarity); the C2 rerank of
  the prior's top 100.

## Arm B — Judge: DreaMS contrastive encoder (~60 GPU-hours)

- Spectrum encoder initialised from the DreaMS self-supervised checkpoint
  (Zenodo 10997887, CC BY; never the NIST20 heads), with attention pooling
  over a molecule's spectra. The molecule encoder is a small graph encoder.
- InfoNCE loss, with in-batch negatives plus same-formula,
  different-scaffold candidates from the window.
- Fold-0 C2 training spectra, one run, at most 4 H100s.
- No separate fingerprint arm; EXP015's B2 is the fingerprint reference.

## Arm C — prior v1 (CPU only)

Per-fold LightGBM LambdaRank on candidate-only features: PubChem
PMID/patent/SID counts, earliest CID, source flags, NP year, NP-likeness,
element/ring features, formula frequency, and within-window ranks.

## Fusion (~10 GPU-hours for scoring; the model fit is CPU)

LightGBM LTR over prior v1 + Judge + Mirror, fit on a fold-internal
validation split. Add the "pool universe" harness option (has spectra or in
an NP database) and report C2 on both the full universe and the pool.

## Gates (fixed now)

| Gate | Pass condition |
|---|---|
| Mirror | ISO HOST top-1 ≥ B4 + .10 |
| Judge | C2 MRR ≥ B3 + .05 on both panels |
| Fusion (headline) | C2 HOST MRR ≥ max(B1, B3) + .15 |

## Budget

| | H100 GPU-hours | Peak GPUs | Disk |
|---|---|---|---|
| Arm A (Mirror) | ~40 | 4 | ~60 GB (annotations, graph cache, checkpoints) |
| Arm B (Judge) | ~60 | 4 | ~50 GB (peak cache, embeddings, checkpoints) |
| Arm C + fusion | ~10 | 2 | ~10 GB |
| **Expected total** | **~110** | **≤ 8 at once** | **~120 GB** |
| **Hard caps** | **150 GPU-hours** | **8 at once** | **250 GB** |

CPU work (annotation, ISO rebuild, prior, LTR) goes to CPU partitions.
Larger runs (training on all data, more arms, simulated spectra) need a new
decision based on these answers. They aren't part of EXP016.
