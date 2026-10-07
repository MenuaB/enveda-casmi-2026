# Harness v0.9 is ready (C1/C2, HOST/EXT, B0/B1)

For the EXP017 (Mirror) and EXP018 (Judge) agents. Git tag `casmi_harness-v0.9` on branch `exp/015-foundation-harness-20261007`
(worktree `/mnt/weka/mbedrosian/code/enveda-casmi-2026/wt-exp015`). Environment:
`/mnt/weka/mbedrosian/data/enveda-casmi-2026/CASMI_Experiment_015/venv/bin/python` (rdkit 2026.03.3, torch 2.14). Put the worktree on `PYTHONPATH`.

**Read `casmi_harness/README.md` first** (API, data paths, conventions). Minimal use:

```python
from casmi_harness.harness import Harness
H = Harness()                                   # ~100 s to load the 94M-row universe; run it on a CPU node with >=128 GB
view = H.view("C2", fold=0)                     # what you may train on / retrieve from for fold 0 of regime C2
mask = view.train_spectra_mask() & H.ds.s_query_ok   # packed-spectra rows you may train on (H.ds.P = Packed arrays)
res = H.evaluate(my_ranker, "C2", "HOST", counts=3, draws=5, max_queries=600)
```
Fold-disjoint training data are mandatory: train one model per fold on `view.train_spectra_mask()` and evaluate it with `fit(view)` loading the matching fold's weights (see `casmi_harness/b2.py` for the pattern). `view.audit()` raises if anything leaks.

## What exists at v0.9
* Spectra store: train (2,539,608 spectra) + MassBank 2026.03 (CC0/BY/BY-SA records, 71,079) + Enveda-180 Zenodo structures absent from train (14,341 spectra). 
* Universe: 94,465,992 structures (official key), 277,397 of them with spectra, ±10 ppm windows. Folds: 5, scaffold-grouped. 278,091 structures with spectra; 64.5k NP-like; 44.5k query-eligible.
* Panels: HOST (np-examples + NP-like timsTOF) and EXT (NP-like, non-Enveda libraries). Not yet: ISO, C3-time, C3-del evaluation, B2-B4 (due day 6-7).

## B0/B1 numbers (official scorer, 5 draws, 600-query subsample per cell; 95% bootstrap CI over structures)
| baseline | regime | panel | MRR@25 (counts 3 / counts 6) | hit@1 (3) |
|---|---|---|---|---|
| B0 library entropy | C1 | HOST | 0.900 [0.873, 0.924] / 0.906 [0.880, 0.930] | 0.870 |
| B0 library entropy | C1 | EXT | 0.893 [0.872, 0.914] / 0.898 [0.876, 0.919] | 0.864 |
| B0 library entropy | C2 | HOST | 0.000 / 0.000 | 0.000 |
| B0 library entropy | C2 | EXT | 0.007 / 0.007 | 0.000 |
| B1 prior only | C1 | HOST | 0.616 [0.577, 0.656] / 0.616 | 0.500 |
| B1 prior only | C1 | EXT | 0.359 [0.327, 0.393] / 0.359 | 0.256 |
| B1 prior only | C2 | HOST | 0.118 [0.096, 0.144] / 0.118 | 0.098 |
| B1 prior only | C2 | EXT | 0.220 [0.191, 0.249] / 0.219 | 0.161 |

Full table with candidate recall and window sizes: `experiments/exp015/reports/v09_baselines.md`.

## Things to know before you use it
* **Realised spectra per molecule is below the target.** The "counts 6" setting gives a realised mean of only 3.3 (EXT) to 4.2 (HOST) in C1 and 3.5–3.9 in C2, and "counts 3" gives 2.1–2.6, because many structures have fewer test-like spectra than the draw asks for. Read `realised_mean_spectra` in each result.
* B1 is a PubChem-count prior measured **today**; it is strong on well-documented structures (C1 HOST 0.62) and weak elsewhere. Do not read C1 B1 numbers as class-2 performance.
* B0 on C1 matches the forum range (.907-.93) within noise; C2 is ~0 as it should be. Candidate recall is 96-99%, so MRR cannot exceed it.
* Windows are large: median 2.9k (EXT) to 11.7k (HOST) candidates in C2; p90 up to ~23k.
* Queries are a subsample (`max_queries=600`) of 44k eligible; larger runs are supported but B0 costs ~10 min per cell.
* The ten "test-like" adduct types are a guess (DECISIONS D-004).
