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

- **Part B done, committed before any fix** (`reports/NOH_TAXONOMY.md`, commit b0faa71). 580 no-[M+H]+ molecules: W 0, S 45 (7.8%), F 14 (2.4%), E 454 (78.3%), R 67 (11.6%); NH4_WL E 85%, OTHER E 92%, NEG_ONLY E 49%.
  FPNet is not adduct-blind (AUROC .859 on NH4/WL spectra vs .913 on [M+H]+, same stratum and mass range) and relabelling does not help (truth rank worse, log10 ratio +.087 [+.035, +.138] for NH4_WL).
  Ceiling of an FP + prior list: NH4_WL +.002 MRR over 416 molecules, NEG_ONLY +.068 over 113, OTHER 0.
- **Part C plan frozen before any NOH result** (`manifests/c_plan.json`): families FP / MIR / FPR, grid K in {10, 25} x W3 in {.5, 1, 1.5, 2}, selection on half T, one ledgered half-C read per candidate.
  Scripts: `noh_lists.py`, `noh_replay.py` (B0 dump, patched metric-identity fusion + E006 overlay + E2R2, fix-off parity vs EXP024's replay), `noh_eval.py`.
- **NOH probe** built from the packaged B0 notebook (`scripts/build_noh_probe.py`): offline BENCH check passes (probe MRR = B0's credit on no-[M+H]+ molecules, .0373 of .3139; mask exact), fast-path proof 4/4,
  kernel `menoobedrosian/exp025-noh-probe` v1 pushed 12:39 UTC (quota before push 6,224 / 21,600 s).
- **A0**: builder `scripts/build_a0.py` (frozen 0.465 pipeline patched: canonical full-input cell 30, fail-closed engine 2 / PubChem / main engine, stage receipt; driver: integrity layer, fast-path guard + forward smoke, receipt);
  7 datasets downloaded (17.2 GB) and hashed (568 files incl. wheels); private snapshots created on Kaggle (same slugs under menoobedrosian). Local rehearsal jobs queued: mini (369141), visible bootstrap (369146).
  Local-only: IPython / matplotlib / seaborn overlay (conda env copy) because the venv lacks them; frozen-pipeline /kaggle paths rewritten at run time (D7, never active on Kaggle).

## Next
A0 mini + visible bootstrap -> fixture -> final notebook -> proofs -> push -> submit; NOH lists + replay on half T; NOH probe submission when its commit completes.
