# EXP015 short report: data foundation, harness, baselines, class-3 reachability

Branch `exp/015-foundation-harness-20261007`, harness tag `casmi_harness-v1.0`, commit `e2ce47274c`. No Kaggle versions, uploads or submissions. All numbers below are local and come from `manifests/result.json`.

## What exists

- **Spectra store v1**: train 2,539,608 spectra + MassBank 2026.03 (CC0/BY/BY-SA records only, 71,079) + Enveda-180 Zenodo structures absent from train (14,341). MoNA MSnLib/CASMI and GNPS-LIBRARY are downloaded and licence-checked but **not yet ingested**. Shipped `inchikey14` disagrees with the official key on 71,341 train rows.
- **Universe v1**: 94,465,992 structures by official key (PubChem 94.4M; COCONUT 2026, COCONUT 2021/2022, LOTUS 2022, NPAtlas, PubChemLite, train structures), with first CID, PMID/patent/SID counts, source flags. Multi-fragment PubChem entries (salts, mixtures) were not canonicalised and are not in it.
- **Design**: 278,091 structures with spectra, 47,857 NP-like (NP-database member or RDKit NP-likeness ≥ 0.00, which gives ≈1% false positives on synthetic Enveda compounds), 44,451 query-eligible; 5 scaffold-grouped folds; panels HOST 2,410 and EXT 45,447 structures.
- **C3-time**: cutoff 2024-12-01 (PubChem CID 172,429,264), 350 queries. All but 2 are EXT (spectraverse/GNPS/MassBank), not timsTOF.
- **Timeline**: harness v0.9 (C1/C2, HOST/EXT, B0/B1) was tagged `casmi_harness-v0.9` about 5 h after the start (Oct 7 04:16 host time), with `HARNESS_READY.md`; everything else was done about 11 h after the start (Oct 7 10:30), so both milestones were met.
- **Harness**: `casmi_harness/` with README, 16 tests (identity/scorer parity, folds, counts, leakage audit incl. a deliberate-overlap fixture that must fail, C3 cutoff checks). `Harness.evaluate()` runs the pinned official scorer notebook and reports its parity gap against the key-based MRR.

## Baselines (official scorer MRR@25, 5 draws, ≤600-query subsample per cell, 95% bootstrap CI over structures)

| regime | panel | baseline | counts 3 | counts 6 | hit@1 (3) | cand. recall | realised spectra (3 / 6) |
|---|---|---|---|---|---|---|---|
| C1 | EXT | B0_library_entropy | 0.893 [0.872, 0.914] | 0.898 [0.876, 0.919] | 0.864 | 0.972 | 2.10 / 3.29 |
| C1 | EXT | B1_prior | 0.359 [0.327, 0.393] | 0.359 [0.327, 0.393] | 0.256 | 0.972 | 2.10 / 3.29 |
| C1 | EXT | B2_fp | 0.163 [0.139, 0.186] | 0.163 [0.139, 0.187] | 0.104 | 0.972 | 2.10 / 3.29 |
| C1 | EXT | B3_fp_plus_prior | 0.173 [0.148, 0.197] | 0.173 [0.149, 0.199] | 0.114 | 0.972 | 2.10 / 3.29 |
| C1 | HOST | B0_library_entropy | 0.900 [0.873, 0.924] | 0.906 [0.880, 0.930] | 0.870 | 0.960 | 2.44 / 4.17 |
| C1 | HOST | B1_prior | 0.616 [0.577, 0.656] | 0.616 [0.577, 0.656] | 0.500 | 0.960 | 2.44 / 4.17 |
| C1 | HOST | B2_fp | 0.149 [0.123, 0.177] | 0.156 [0.127, 0.185] | 0.089 | 0.960 | 2.44 / 4.17 |
| C1 | HOST | B3_fp_plus_prior | 0.157 [0.129, 0.185] | 0.165 [0.134, 0.195] | 0.096 | 0.960 | 2.44 / 4.17 |
| C2 | EXT | B0_library_entropy | 0.007 [0.005, 0.011] | 0.007 [0.005, 0.011] | 0.000 | 0.980 | 2.18 / 3.45 |
| C2 | EXT | B1_prior | 0.220 [0.191, 0.249] | 0.219 [0.190, 0.248] | 0.161 | 0.980 | 2.18 / 3.45 |
| C2 | EXT | B2_fp | 0.232 [0.205, 0.260] | 0.236 [0.208, 0.264] | 0.157 | 0.980 | 2.18 / 3.45 |
| C2 | EXT | B3_fp_plus_prior | 0.247 [0.219, 0.276] | 0.251 [0.222, 0.281] | 0.172 | 0.980 | 2.18 / 3.45 |
| C2 | HOST | B0_library_entropy | 0.000 [0.000, 0.000] | 0.000 [0.000, 0.000] | 0.000 | 0.990 | 2.56 / 3.88 |
| C2 | HOST | B1_prior | 0.118 [0.096, 0.144] | 0.118 [0.096, 0.144] | 0.098 | 0.990 | 2.56 / 3.88 |
| C2 | HOST | B2_fp | 0.081 [0.067, 0.097] | 0.084 [0.068, 0.101] | 0.041 | 0.990 | 2.56 / 3.88 |
| C2 | HOST | B3_fp_plus_prior | 0.083 [0.069, 0.099] | 0.085 [0.069, 0.102] | 0.043 | 0.990 | 2.56 / 3.88 |
| C3-del | ALL | B0_library_entropy | 0.000 [0.000, 0.000] | - | 0.000 | 0.000 | 2.18 / - |
| C3-del | ALL | B1_prior | 0.000 [0.000, 0.000] | - | 0.000 | 0.000 | 2.18 / - |
| C3-time | ALL | B0_library_entropy | 0.000 [0.000, 0.000] | 0.000 [0.000, 0.000] | 0.000 | 0.000 | 1.71 / 2.04 |
| C3-time | ALL | B1_prior | 0.000 [0.000, 0.000] | 0.000 [0.000, 0.000] | 0.000 | 0.000 | 1.71 / 2.04 |
| C3-time | ALL | B2_fp | 0.000 [0.000, 0.000] | 0.000 [0.000, 0.000] | 0.000 | 0.000 | 1.71 / 2.04 |
| C3-time | ALL | B3_fp_plus_prior | 0.000 [0.000, 0.000] | 0.000 [0.000, 0.000] | 0.000 | 0.000 | 1.71 / 2.04 |

**Reading these.** B0 library search gives 0.89–0.91 on C1 (forum: .907–.93) and 0.00–0.01 on C2, as it should. B1 (a fixed PubChem-count prior, measured today) is strong on C1 HOST (0.62) because np-examples are heavily documented. It falls to 0.12 (HOST) and 0.22 (EXT) on C2. B2, our fold-trained fingerprint model, reaches only 0.08 (HOST) and 0.23–0.24 (EXT) on C2: **below B1 on HOST and about equal on EXT**. B3 (B2 + prior, weights fit on B2's held-out validation structures) is ≥ B2 on C2 as required but within the intervals, and below B1 on HOST. So the target for EXP018 is low: a Judge has to clear roughly 0.12 (HOST) / 0.25 (EXT) MRR on C2 to matter. C1 B2/B3 use the C2-trained model and are not a like-for-like C1 model. Candidate recall is 96–99%, so recall is not the limit.

**The "counts 6" setting does not reach 6 spectra per molecule.** The realised means (column above) are 2.1–4.2, because many structures have fewer query-eligible spectra than the draw asks for. Differences between the 3 and 6 settings are therefore small and mostly not significant.

**C3-time and C3-del** are 0.000 for every database ranker, with candidate recall 0.000, by construction (the truth is removed from the universe). They exist to define the regimes; the informative C3 numbers are the reachability results below.

## Candidate windows (±10 ppm, union over per-spectrum neutral masses)

| regime/panel | median | p90 | mean | truth inside window |
|---|---|---|---|---|
| C1/EXT | 4,889 | 14,187 | 5,994 | 97% |
| C1/HOST | 5,930 | 14,060 | 7,097 | 96% |
| C2/EXT | 2,946 | 12,148 | 4,886 | 98% |
| C2/HOST | 11,651 | 22,836 | 12,528 | 99% |
| C3-del/ALL | 4,022 | 12,953 | 5,576 | 0% |
| C3-time/ALL | 1,659 | 11,976 | 3,813 | 0% |

## Class-3 reachability and the deletion overstatement

Edit set: hydroxylation, O/N/C-methylation, hexose/pentose/deoxyhexose glycosylation, acetyl, malonyl, coumaroyl, galloyl, O/C-prenyl, sulfate, dehydration, ±2H, lactonisation (`casmi_harness/edits.py`, version 1.0). Reachable = a retro-edit of the truth (1 or 2 steps) is in the pre-cutoff universe by official key.

| query set (n) | 1 edit, whole universe | 2 edits, whole universe | 1 edit, NP-database seeds | 2 edits, NP seeds | 1 edit, specific edits only* | MCS edit-bound ≤ 4 / ≤ 8 |
|---|---|---|---|---|---|---|
| C3-time (post-cutoff) (350) | 33% | 42% | 9% | 11% | 4% | 11% / 21% |
| C3-del (answer deleted, mass-matched) (350) | 73% | 82% | 57% | 62% | 18% | 64% / 76% |
| C3-absent (no PubChem record) (350) | 65% | 77% | 6% | 7% | 7% | 8% / 20% |

*glycosyl, acyl, prenyl, sulfate and lactone edits (excludes ±2H, methyl, hydroxyl). The MCS bound is an upper bound on edit distance (differing heavy atoms + bonds), not exact MCES.

**C3-del overstates reach about 2.2× at one edit against the whole universe and 6.2× against NP-database seeds** (73% vs 33%; 57% vs 9%). At two edits the ratios are 2.0× and 5.7×. Median MCS bound to the nearest of 10 Tanimoto neighbours: 23 (C3-time) vs 2 (C3-del).

**Search burden** (one edit from pre-cutoff NP-database seeds, exact formula): median 62 candidate structures per query (mean 279, p90 586); 29% of queries have none, and the truth is among them for 8%.

**What this says for EXP020.** Only 9% of genuinely new structures are one edit from an older NP-database structure, and 11% within two. Counting all of PubChem as seeds gives 33%/42%, but that figure includes generic edits (±2H, methyl, hydroxyl) on a 94M-structure universe and is partly chance. A small-edit virtual NP universe would reach a small minority of class 3. Caveat: the C3-time queries come from spectraverse (152), GNPS (126) and MassBank (73 from the train copy, 75 from the 2026.03 release) rather than from Enveda's timsTOF measurements, and I have not inspected their chemistry. Reachability for the dark natural products Enveda measures could differ. The C3-absent set shows the same pattern (NP-seed reach 6%).

## ISO panel (truth + 30 same-formula decoys; 500 structures, 250 HOST / 250 EXT; median same-formula pool 2,232)

| ranker | counts | top-1 (ALL) | pairwise accuracy | MRR | top-1 HOST | top-1 EXT |
|---|---|---|---|---|---|---|
| B1_prior | 3 | 0.242 [0.206, 0.280] | 0.599 | 0.349 | 0.144 | 0.340 |
| B1_prior | 6 | 0.242 [0.206, 0.280] | 0.599 | 0.349 | 0.144 | 0.340 |
| B2_fp | 3 | 0.097 [0.073, 0.122] | 0.380 | 0.184 | 0.038 | 0.157 |
| B2_fp | 6 | 0.099 [0.074, 0.124] | 0.381 | 0.190 | 0.032 | 0.166 |
| B3_fp_plus_prior | 3 | 0.104 [0.079, 0.128] | 0.384 | 0.191 | 0.039 | 0.168 |
| B3_fp_plus_prior | 6 | 0.106 [0.080, 0.131] | 0.386 | 0.199 | 0.034 | 0.178 |
| B4_glacier_msg | 3 | 0.340 [0.305, 0.375] | 0.766 | 0.460 | 0.385 | 0.296 |
| B4_glacier_msg | 6 | 0.465 [0.425, 0.508] | 0.851 | 0.588 | 0.558 | 0.373 |

Chance is top-1 0.032 and pairwise 0.50. **The decoys were chosen as B3's 30 highest-scoring same-formula candidates, so B2 and B3 are tested against their own favourites and score below chance (pairwise ≈ 0.38). Do not read that as a fair estimate of B2/B3.** B1 and B4 are less affected. B4 (frozen MassSpecGym GLACIER, entropy similarity of predicted vs observed spectra, positive-mode adducts only) beats B1 (top-1 0.34 vs 0.24 at counts 3; 0.47 vs 0.24 at counts 6); for B4, queries without any supported positive-mode spectrum (26% at counts 3, 10% at counts 6) are ranked by tie-break and count as failures. B4 is the reference EXP017's Mirror has to beat on this panel.

## Licence ledger

Items by status: downloaded-not-yet-ingested 2, use-filtered 1, quarantine 2, use 14 (`manifests/licence_ledger.json`, with bytes and SHA-256 per file). Excluded or quarantined: MassBank records under CC BY-NC(-SA), govdata dl-de/by-2-0 and without licence field; MoNA libraries with no per-record licence (40, quarantined), GNPS third-party libraries (61, quarantined), MoNA ReSpect (CC BY-NC, deleted). Not downloaded: NIST-derived data and weights, HMDB, METLIN, CFM-ID, FRIGID checkpoints (CC BY-NC), DreaMS NIST20 heads, ICEBERG atlas. Tier-2 repos cloned as code only (licence heads in the ledger). The MoNA/GNPS keep/quarantine calls come from a subagent's report and were not independently re-verified.

## Disk and compute

- Disk: 20 GB under `CASMI_Experiment_015` + 30 GB under `external_v2` = 0.050 TB (budget 3 TB).
- Compute: 457 Slurm jobs, 981 CPU-hours (mostly PubChem tautomer canonicalisation, ≈9 ms/molecule), 24.4 GPU-hours allocated over 34 jobs (0.13 node-days of 8×H100; budget about 1; the GPUs were often idle while CPU-bound fingerprinting ran). B2 training took ≈90–130 s per fold on one H100.

## Things that look wrong or limit the results

- B2 is weak (C2 HOST 0.08) and fits below the simple prior on HOST. I did not tune it (one architecture, 8 epochs, no sweep, per the plan's "keep it simple"). It is the baseline to beat, but it may be a weak one.
- B3's fitted weights are very large (log-likelihood ≈ 3,000–5,700 vs priors ≈ 100–380) because the listwise fit is nearly separable; only ratios matter for ranking, but the fit is under-regularised.
- B1 uses today's PubChem counts. For C3-time they carry post-cutoff information on pre-cutoff candidates.
- Results use a 600-query subsample per cell (1000 for C3-time); the eligible pool is 44k. Intervals are over structures and ignore fold-to-fold model variance.
- NP-likeness threshold and the ten test adduct types are my choices (DECISIONS D-004, D-015). 7.2k NP-like structures with spectra are absent from PubChem (mostly GNPS and spectraverse entries; I looked at a sample under an earlier, looser threshold and they looked synthetic), which is why C3-absent is reported separately.
- The leaderboard-calibration hook (PLAN G) is a note only: EXP014 scores were not available, so no mapping from harness regimes to LB shares was made.
- Unfinished vs the plan: MoNA/GNPS ingestion into the spectra store, NP-likeness/Murcko columns for the full 94M universe (computed only for structures with spectra), `fold_key` variant evaluation, and a B4 comparison restricted to positive-mode queries.
