# casmi_harness

Chapter-2 validation harness (EXP015). Environment: `/mnt/weka/mbedrosian/data/enveda-casmi-2026/CASMI_Experiment_015/venv` (Python 3.12, rdkit 2026.03.3).
Put the repo worktree on `PYTHONPATH` (or run from it). Large data paths are in `casmi_harness/paths.py`; override with `CASMI_DATA`, `CASMI_UNIVERSE`, `CASMI_HARNESS`, `CASMI_PACKED`.

## Data products (all under `$ART = .../CASMI_Experiment_015/`)
| path | what |
|---|---|
| `spectra_v1/*.parquet` | one row per spectrum, raw peaks (`mz`, `inten`), official key, formula, neutral mass, polarity, adduct (+ error ppm, rescue), instrument class, CE list, quality flags, licence, source. Sources: train (21 shards), `massbank.parquet` (CC0/BY/BY-SA records only), `e180z_*.parquet` (Enveda-180 Zenodo structures absent from train). |
| `packed_v1/` | derived flat arrays for fast access: `meta.parquet`, `mz.npy`, `inten.npy` (peaks ≥0.5% of base, ≤128, sorted), `off.npy` offsets. Load with `casmi_harness.packed.Packed()`. |
| `universe_v1/universe.parquet` | one row per official key, sorted by mass (100–1300 Da): `key, smiles (stereo-free), formula, mass, n_frag, charge, first_cid, n_cids, pmid, patent, sid, in_pubchem, in_coconut_{2026,2022,2021}, in_lotus_2022, in_npatlas, npatlas_year, in_pubchemlite, has_spectra, n_spectra`. Load with `Universe()` (adds `window_idx` / `candidates` for ±10 ppm queries). |
| `harness_v1/structures.parquet` | one row per structure with spectra: NP-likeness, Murcko generic scaffold, `np_like`, `fold_scaffold`, `fold_key`, `twin`, `panel` (HOST/EXT/''), `query_source`, `n_query_spectra`. `design_stats.json` documents thresholds. |
| `harness_v1/c3_time_cutoff.json` | the C3-time cutoff (PubChem CID and date). |
| `harness_v1/runs/` | one directory per `evaluate` call: `results.json` (config hash, git SHA, metrics) and `per_query.parquet`. |

## API
```python
from casmi_harness.harness import Harness
from casmi_harness.baselines import B0Library, B1Prior
H = Harness()
res = H.evaluate(B0Library(), regime="C2", panel="HOST", counts=3, draws=5, max_queries=600)   # regimes: C1, C2, C3-time, C3-del; panels: HOST, EXT, None
# Restrict candidates to structures with spectra or an NP-database membership:
pool_res = H.evaluate(B0Library(), regime="C2", panel="HOST", universe="pool")
view = H.view("C2", fold=0)       # what a model may use: view.train_spectra_mask(), view.train_structures(), view.library_spectra(key), view.query_structs
view.audit()                       # raises LeakageError if any query structure/twin leaks into library/training
```
A ranker is any object with `fit(view)` (called once per fold) and `rank(query, candidates) -> positions` (best first, over `candidates.keys`). `Query` holds only peaks and metadata, never the truth. `Candidates` exposes universe features via `candidates.feature(col)`.

Metrics per call: `mrr` (per-structure mean over draws, bootstrap 95% CI over structures), `mrr_official` (the pinned scorer notebook run on the draws; `mrr_parity_gap` compares it with the key-based value), hit@1/5/25, candidate recall (truth inside the ±10 ppm window), window median/p90, realised mean spectra per molecule.

`universe="full"` is the default 94M-structure universe. `universe="pool"`
keeps candidates that have spectra or belong to COCONUT, LOTUS, or NPAtlas;
truths outside that deployable pool are retained in the denominator and count
as candidate-recall failures.

## Conventions
* Identity: stereo-strip → RDKit TautomerEnumerator.Canonicalize → InChIKey[:14] (`identity.official_key`). Shipped `inchikey14` is never used.
* Folds: 5, grouped by Murcko generic scaffold (size-balanced), twins in one fold. C1 keeps all other sources; C2 removes every spectrum of the held-out fold's structures and key twins from library and training; C3-time removes every post-cutoff structure; C3-del removes the query structures from the candidate universe.
* Spectra counts: `counts=3` or `6` target means, drawn from a truncated geometric on 1–16, five seeded draws; realised mean is reported (capped by available spectra).
* Candidate window: union of ±10 ppm windows around each selected spectrum's neutral mass (precursor and labelled adduct); multi-fragment entries are candidates only if they have spectra visible in the current regime/fold view. The global universe `has_spectra` column is never used for candidate or pool eligibility.
* Tests: `pytest tests_harness` (identity/scorer parity, count distribution, folds, leakage audit with a deliberate-overlap fixture, C3 cutoff checks).
