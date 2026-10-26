# EXP024 status (kept current)

Worktree `/mnt/weka/mbedrosian/code/enveda-casmi-2026/wt-exp024`, branch `exp/024-frontier-refresh-20261026` (from `exp/023-class3-generation-20261021`; plan and brief committed 7161a38).
Data: `/mnt/weka/mbedrosian/data/enveda-casmi-2026/CASMI_Experiment_024/` (sources/ = untrusted downloads, read only).
Base: R (`exp019-r` v1, public .439). Kaggle quota at start: 4,175 of 21,600 s used, refresh 2026-10-31 00:00 UTC.

## 2026-10-26 (day 1)

- Pulled the sources with `kaggle kernels pull` (never executed). **Versioned pulls (`.../16`, `.../47`) returned 403 Forbidden**, so the unversioned pulls returned each kernel's *latest* version:
  - `ahmedberatozer/casmi26-v22-n1-challenger`: last run 2026-10-21 15:29 UTC, title "v22 (v15 + N1 challenger)"; matches the stated v1.
  - `dmitriigluzdov/casmi-26-the-data-behind-spectra-to-structures`: last run 2026-10-24 05:06 UTC, i.e. later than the v16 scored on Oct 21-22; the pulled notebook may not be v16.
  - `flexonafft/casmi26-closing-the-evidence-gap`: last run 2026-10-26 12:21 UTC; the pulled notebook is a different recipe ("Neural RRF - Offset One", new spectrum model `sanpier/casmi-spectrum-model-v1`), not the N1-challenger v47.
  - `amrkhalid124/casmi26-upstream-data-v16`: 403; the author's current slug is `casmi26-upstream-data-v18`.
  Directories are named `*__latest`; no version is claimed for them without evidence.
- Static leak audit (`scripts/audit_sources.py`, AST + string scan, nothing executed) of all three notebooks (+ the base64 inner notebook of flexonafft's latest): no hard-coded molecule or spectrum ids, no InChIKey or SMILES literals, no ID -> structure tables. Only id use: a run-size switch (md5 of the visible spectrum_id set decides smoke vs full run), as in our own commit switch.
- Dataset inventory (`manifests/dataset_inventory.json`): ahmedberatozer v22 attaches 15 datasets, 12 already used by R; new: dmitriigluzdov popularity prior ('other', 11.6 GB listing), franciscoangulo PubChemLite (CC0), sergiomalv ChEBI/LMSD (CC BY 4.0). prvsiyan datasets are CC-BY-NC-SA (already in R; flag for the eligibility review).
- **SELECTION RECORDED (before any EXP024 score): `ahmedberatozer/casmi26-v22-n1-challenger` -> B0** (`manifests/source_selection.json`). It is the only source whose stated version could be pulled and hashed verbatim, it is pipeline-only and on R's own lineage; stated .463 vs .464 / .462 is noise.

## 2026-10-26 (day 1), build and rehearsal

- **B0 built** (`scripts/build_b0.py`, commit 8ec275c and later): the source notebook (35 cells, sha 6ed28d3c...) plus packaging-only deviations D1-D6 (docstring of the script lists them; each anchor replacement is asserted, every wrapped cell is AST-checked equal to the source cell). Expected-asset table: 205 files / 13.45 GB (R's verified hashes for the 11 shared datasets + the popularity arrays, fresh hashes for the two new snapshots). Private snapshot datasets `menoobedrosian/exp024-chebi-lmsd-v1` and `exp024-pubchemlite-cc0-v1` uploaded and verified (names + bytes).
- Popularity prior: the four arrays the pipeline reads (pc_lsid, pc_lpmid, pool_lsid, pool_lpmid) of dmitriigluzdov's current dataset are byte-identical (sha256) to our pinned `exp013-pinned-popularity-prior-v1`; only README / MANIFEST_ANNOTATIONS differ. B0 therefore uses our pinned copy.
- **Part B built**: arms B1 / B2 (and local-only multi-arm BX, Mirror-weight variants B1W05 / B1W20) share every upstream cell; they differ in a Mirror stage cell and the joint re-rank patch in `rerank_row` (`scripts/arms.py`). Interpretation recorded: the Mirror set = molecules with no real [M+H]+ and >= 1 Mirror-trained-adduct spectrum (not only the N1 proxy molecules), scored on the same candidate set as ICEBERG / GLACIER / N1, runner groups of 8, 2 workers, 3000 s budget; B1 puts the Mirror in the GLACIER slot of the joint ICEBERG re-rank (weight 1.0), B2 adds z(Mirror) (weight 1.0) to B0's own re-scorers. The upstream PubChem-list re-rank keeps the N1 proxies in all arms (the arms differ only in the final overlay).
- **Mirror parity (200 pairs, job 362561):** the exp020-mirror-v2 runner reproduces the EXP017-accepted packaged scores bit-identically (max |diff| 0 over the 191 scored pairs, both fixed-32 and production batching; 9 pairs are unsupported adducts). Against the EXP016 harness scorer (batch-aligned reference): max 0.059, mean 4.1e-4, 94% within 1e-6 (identical to the accepted EXP017 state); production atom batching vs fixed-32 batching differ by max 0.0045 (95% within 1e-6). `parity/parity_report.json`.
- Jobs: B0 mini (48 BENCH molecules) 362556, B0 visible bootstrap 362557, BX mini 362563 (running).
