# What the .477 notebooks change relative to B0 (EXP025 Part A)

Sources read as untrusted data, never executed from their download directories: `busyaprime/lb-0-477-two-0-472-fixes-merged-the-right-way` (sha256 `ef88fe15...`, selected) and
`alexchilton/casmi26-lb-0-477-0-472-weights-fragment-check` (sha256 `ce7ce393...`; its code cells are byte-identical to busyaprime's, only the field-record figure data differ). Selection record:
[`manifests/source_selection.json`](../manifests/source_selection.json); static audit: [`manifests/source_audit.json`](../manifests/source_audit.json); inventory: [`manifests/dataset_inventory.json`](../manifests/dataset_inventory.json).
B0 = `exp024-b0` v1 (public .463), a reproduction of `ahmedberatozer/casmi26-v22-n1-challenger`. A0 = the selected notebook with packaging-only deviations (D1-D7 in `scripts/build_a0.py`).

## The recipe in layers

| Layer | In B0 | In the .477 notebook (A0) |
|---|---|---|
| 1. Base pipeline | `ahmedberatozer` v22: E006 window 40 + ICEBERG fallback, v7c MetFrag-lite gap, E2R2 rank-2 insert, ChEBI/LMSD + PubChemLite in engine 2, N1A / N1 GLACIER [M+H]+ proxies re-ranked jointly with ICEBERG | the **frozen 0.465 pipeline** of dmitriigluzdov's "The Data Behind Spectra to Structures" (embedded, sha256 `d1e757c2...`, public .465): the same engines and the same E006 / v7c / E2R2 / N1 final stages, repackaged on one asset bundle |
| 2. PubChem-only channel | popularity prior `pop_lam` .25, union 200, four prior arrays | fold-safe FPNet (fold 0, weight 1/3) added to the A+B ensemble; prior lambda .15 plus depositor-source bonus .5, natural-product bonus 1.0, LOTUS reference prior .5, synonym prior .5, and the "delta" / "growth" PubChem supplement stores (+47k rows); candidate-specific promotion evidence (the promotion rule reads the evidence of the structure it promotes) |
| 3. Assets | 15 datasets (13.4 GB mounted) | 6 datasets in our snapshots (19.1 GB): the v4g bundle (225 files, 6.0 GB: v2 pool, v3 / v4b models, ICEBERG, GLACIER, FPNet full1, COCONUT, ChEBI/LMSD, PubChemLite, RDKit wheels), PubChem popularity prior subset (11.6 GB), fold-safe FPNet, NP knowledge table, NP panel benchmark, the neural checkpoint |
| 4. Neural scorer | none | `sanpier/casmi-spectrum-model-v1`: a spectrum-candidate transformer trained from random weights on the competition's train.parquet (2.43 M spectra, 273,833 identities; its data_audit.json states no external data and no hidden data read; Apache-2.0). Scores the pipeline's final 25 per molecule and up to 20 outside candidates |
| 5. Neural fusion | none | reciprocal-rank fusion of the pipeline order with the neural order, offset 3: **rank 1 at weight .25, ranks 2-25 at weight .75** (leader-safe; the .472 step of alexchilton) |
| 6. Fragment check | v7c MetFrag-lite only for molecules without forward-model scores | Roman Tamrazov's untrained fragment check on the V2 order (rank-1 leader moves when the library match < .87 and the candidate explains more fragment intensity and scores higher with the neural model; adjacent swaps; last place) |
| 7. Merge | none | busyaprime's merge: only the fragment check's rank-1 moves are kept, applied on the neural order at weight .75 ("0.477 rather than 0.472": the two public changes collide in the fragment check's contender window when stacked the plain way) |

## Overlap with the EXP024 Mirror arms and the EXP025 NOH fix

* The Mirror arms (B1 / B2) act inside the E006 overlay's joint re-rank, i.e. in layer 1. The neural fusion (layers 4-5) re-orders the final 25 afterwards, so the two are not redundant and have not been combined; the Mirror's public signal (+.003 to +.008) is of the same size as the weight sweeps the .477 recipe is built from.
* The NOH list (EXP025) acts on the **candidate set** before the E006 overlay (layer 1) and adds candidates only for molecules without an [M+H]+ spectrum; the neural scorer then re-scores the final 25 of those molecules too. BENCH cannot evaluate that interaction: the neural checkpoint was trained on every identity of train.parquet, which includes BENCH's truths.

## Flags (eligibility review)

* New non-commercial or unlicensed assets: the v4g bundle (CC-BY-NC-SA-4.0, repackages datasets of prvsiyan / ahmedberatozer / dmitriigluzdov), dmitriigluzdov's popularity prior, fold-safe FPNet, NP knowledge table and NP panel benchmark ("other"), sanpier's checkpoint (Apache-2.0, training provenance as stated by the author, not reproduced here). `sanpier/catalogue-experiment-saner` ("unknown" licence) is attached by the source but not read by its code and is not mounted in A0.
* The popularity-prior dataset was re-created on 2026-10-27 (all files dated that day, 80 GB listing); A0 uses a hash-pinned subset (117 files, 11.6 GB).
* The v4g bundle's listing is paged at 200 files; the second page (37 files, 15.9 GB) holds the v4b weights the pipeline's manifest check needs. The 12 files of `hengck23-dreams-enveda-casmi26/` (6.9 GB) and the three top-level `pubchem_tier__*.npy` copies (7.2 GB) are not read by any code path of the pinned pipeline and are left out of the snapshot.
