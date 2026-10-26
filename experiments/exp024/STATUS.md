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
