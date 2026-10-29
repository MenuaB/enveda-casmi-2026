# EXP025 status

Worktree `../wt-exp025`, branch `exp/025-sync-and-noh-retrieval-20261029` (from exp/024).
Data: `/mnt/weka/mbedrosian/data/enveda-casmi-2026/CASMI_Experiment_025/` (sources/ = untrusted downloads, audit/, assets/, taxonomy/, logs/).
Kaggle quota at start: 6,224 / 21,600 s (refresh 2026-10-31 00:00 UTC). Disk budget 60 GB.

## 2026-10-29 (start)
- Worktree created; plan and start brief copied (first commit).
- **Part A, source selection recorded before any score** (`manifests/source_selection.json`, commit 7699e24): selected `busyaprime/lb-0-477-two-0-472-fixes-merged-the-right-way`
  (sha256 ef88fe15...; alexchilton's .477 notebook runs the same code cells byte for byte). Static leak audit passed for all eight notebooks read; heliosli's .478 page needs two
  private datasets (fails criterion 2); kunaldesale2408 / youyouwou / rajrajak99 are threshold retunes of the same code (not selected: no retuning of public thresholds).
  Structure: frozen 0.465 pipeline (embedded base64, sha256 d1e757c2...) + neural RRF (sanpier checkpoint) + fragment check + merge.
- Assets: 7 datasets (17.2 GB without the 12 popularity-prior fingerprint shards), per-file download running (`scripts/download_assets.py`; the whole-dataset endpoint returns 404).
- Part B scripts: `scripts/noh_taxonomy.py` (W/S/F/E/R on the EXP024 B0 BENCH dump, CPU job), `scripts/noh_fpnet_remap.py` (FPNet native vs relabelled).
- Findings from EXP020 that Part B must respect: FPNet / Mirror were uninformative on non-core-adduct molecules on half T and a remap did not repair it (manifests/adduct_remap_negative.json).

## Next
Taxonomy -> NOH_TAXONOMY.md (commit before any fix); A0 build (driver + frozen pipeline patches, local-path shim for the base64 frozen notebook), snapshots, rehearsals.
