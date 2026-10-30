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

- **Part C half T / half C done** (`manifests/frozen_T.json`, `manifests/c_ledger.jsonl`, `reports/part_c/`): 24 settings replayed on B0's BENCH dump (fix-off parity byte-identical to EXP024's replay); selection frozen on half T before any half-C read:
  FP_K25_W1.0, MIR_K25_W2.0, FPR_K25_W0.5. Half C (one ledgered read each): **FP +.0192 [+.0084, +.0321] on NH4_WL + NEG_ONLY (cluster lower bound +.0085), HAS_H rows unchanged, no stratum / adduct cell harmed -> passes**;
  **MIR +.0113 [+.0021, +.0218] (clean molecules +.0204) -> passes**; **FPR +.0053 [-.0045, +.0155] -> fails rule 3**. The packaged stage (stage/noh_stage.py on B0's dump) reproduces 553 of 580 offline lists exactly; replaying the stage lists gives identical T / C numbers (second ledgered C read, disclosed).
  Mechanism: 20 of 580 no-[M+H]+ molecules move the truth up (median rank 4.5 -> 1.5, the NOH list agrees with engine evidence), 12 gain the truth into the list (final ranks 6-24), 3 move down.
- **NOH probe** submitted 2026-10-29 12:47 UTC = 57771265 (pending).
- **A0 assets repair**: the first listing page of the v4g bundle held 200 of 237 files; the missing v4b weights / fragnet / COCONUT / wheel files (1.9 GB) were fetched and the snapshot re-versioned (225 files, 6.0 GB; the 12 files of hengck23-dreams-enveda-casmi26/ and the pubchem_tier__* root copies, 14.1 GB, are not read by the pipeline's code paths and stay out).
  The Kaggle commit of A0 v1 passed the integrity layer on the real mounts (about 17 GB verified in under 4 minutes) and failed only on a wheel-mount listing I have since removed (the bundle carries the wheels; no separate wheel datasets, as in the source).
- Local rehearsals queued (GPU queue estimate 14:00 UTC): A0 mini 369169, A0N (A0 + NOH-FP) mini 369170. B0N builder ready as insurance.

- **NOH probe scored .075** (2026-10-29 16:44 UTC, 57771265): B0 earns .075 of its .463 on molecules without an [M+H]+ spectrum (16%; BENCH .037 of .314, 12%). **Part D's bound (<= .005) is not met**: EXP021's ".004 for non-core adducts" excluded [M-H]- molecules, which this set contains (NEG_ONLY). By the pre-registered rule no NOH fix can be adopted as the base on its public score; the fix arms are still measured.
- **A0 submitted** 2026-10-29 14:32 UTC = 57773927 (v2; commit receipt ok on Kaggle, rehearsal 48 molecules ok, fast-path proof 4/4). **A0N** (A0 + NOH-FP, K25, W3 1.0) committed (receipt ok, 595 assets / 25.7 GB) and submitted 16:54 UTC. Variants A0V1 (W3 .5) / A0V2 (W3 2.0) packaged with proofs 4/4, fixtures created; A0M (Mirror) mini rehearsal queued.

## Next
Scores of A0 and A0N; A0M mini -> push -> submit; variants if slots remain; docs and reports.

- **A0 scored .477** (2026-10-29 ~19:00 UTC, 57773927): equals the source's stated public score. **Rule A met (>= .470): A0 is the new base**; B0 (.463) is the fallback. A0M pushed 19:04 UTC (v1, commit running).
- **A0M** (A0 + NOH-MIR: fingerprint + prior + Mirror forward list, K25, W3 2.0): v1 committed on Kaggle 19:19 UTC (receipt ok: 636 assets / 25.8 GB, forward smoke ok, 886 s quota, 8,312 / 21,600 s used), submitted 19:19 UTC = 57780744. In flight now: A0N, A0M (two GPU sessions); variants A0V1 / A0V2 wait for a free slot (4 of 5 submissions used on 2026-10-29).
- **A0N scored .468** (2026-10-29 ~21:57 UTC, 57777407): -.009 vs A0 (.477). **Rule D fails** (public >= base - .003 not met; the probe bound also fails): NOH-FP is not adopted. BENCH half C said +.019 on NH4_WL + NEG_ONLY; the hidden score moves the other way (about one molecule of ~130 at rank 1; the neural layer re-scores the final 25 after the fix and BENCH cannot evaluate that).
- **A0V1** (W3 .5, labelled variant) pushed 21:58 UTC (v1).
- **A0V1** committed (receipt ok, 595 assets, 611 s quota; 8,887 / 21,600 s used), submitted 22:09 UTC = 57783797 (5 of 5 submissions for 2026-10-29). In flight: A0M, A0V1. A0V2 (W3 2.0) after the UTC day rolls over and a slot frees.
- **A0M scored .464** (2026-10-30 ~00:30 UTC, 57780744): -.013 vs A0. **Rule D fails** (public >= base - .003 not met; probe bound fails): NOH-MIR is not adopted.
- **A0V2** (W3 2.0, labelled variant, packaged and proved before any score) pushed 00:35 UTC (v1); the weight dose-response (.5 / 1 / 2) then reads out the mechanism.
- **A0V2** committed (receipt ok, 337 s quota; 9,204 / 21,600 s used), submitted 2026-10-30 00:41 UTC = 57787313. No further submissions are planned: A0 (.477) is the base; A0V1 and A0V2 are pending variants.
