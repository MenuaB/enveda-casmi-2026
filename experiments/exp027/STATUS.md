# EXP027 status

- 2026-11-01: planned (`PLAN.md`, `START_AGENT.md`, `HANDOFF_PROMPT.md`); worktree `wt-exp027`, branch
  `exp/027-credited-half-matcher` from 00876bc.
- 2026-11-01 (executing, user said "start Part P"): **S1 submitted 2026-11-01 22:39 UTC, scores pending.** All gates passed at code commit 95d2e79: unit tests, cell replays,
  one full local run of each probe notebook on the 48-slice (H100; stage 179.5 s for 46 molecules), fast-path proof 4/4 for both (`manifests/fastpath_proof_{pt1,pcf}.json`),
  Kaggle commit runs took the fast path with outputs byte-identical to the fixtures. DECISIONS 1-10 were written before any score.
  - P-TOP1: kernel `menoobedrosian/exp027-p-top1` v1, submission **57885720**. P-CAT-FWD: `menoobedrosian/exp027-p-cat-fwd` v1, submission **57885722**.
  - Kaggle GPU quota: 1,840 of 21,600 s used before the pushes (refresh 2026-11-07 00:00 UTC); ledger `CASMI_Experiment_027/ledger.jsonl`.
  - Submissions used: 2 of 8.
  - Reading rules (fixed): H_in = .477 - P-TOP1, H_out = P-CAT-FWD; `scripts/decide.py --top1 X --catfwd Y` writes `manifests/decision.json["P"]` (P1 stop if H_in < .015 and H_out < .008).
    A P-TOP1 of .000 or a P-CAT-FWD of .000 would mean a failed cell (placeholder-first), not a result; the hidden file size and receipt cannot be read (EXP026 DECISIONS 26).
- Q0 findings so far (CPU, no score; the formal `manifests/proxy_leakage.json` is still to be written in Part Q):
  - Confirmed: frozen cells c35 / c36 build the spectral library and the spectrum cache from the mounted `competition/train.parquet` (c36: `build_spec_cache(os.path.join(COMP, 'train.parquet'), 'work')`).
  - **Row-index hazard for the NPX mount (new, must be resolved before Q1):** two mounted tables are indexed by the row of the original `train.parquet` (2,539,608 rows each):
    `casmi26-natural-product-knowledge-table/sugar_and_acyl_units/training_observed_losses.parquet` (`spectrum_row`; per-spectrum loss features computed from the training spectra) and
    `casmi26-natural-product-panel-benchmark/casmi26-identity-disjoint-validation-folds/spectra_folds.parquet` (`row`, inchikey14, fold ids; identities only, no peaks). A filtered `train.parquet`
    (1,184 rows removed) shifts every later row index, so any A0 code reading these by row would silently misalign; and `training_observed_losses` still carries features of the removed Enveda
    spectra (a leak path for NPX if A0 uses it). Next step: find which A0 stage reads them (grep the frozen cells / pinned sources), then either keep row alignment (blank the removed rows' peaks instead of
    deleting them) or drop NPX and let CAT2 decide (PLAN §9 row 2). No NPX mount is built before this is settled.
  - Spectra-bearing or spectra-derived mounts to list in the manifest: `casmi-spectrum-model-v1` (sanpier's checkpoint, trained on every train identity; its `spectrum_split_manifest.parquet` lists 2,430,327 train spectra by original ids) and
    the two tables above. The v4g bundle holds fingerprints, pools and fragment tables (largest files `pool_fp.npy`, `fe_D.pt`, `coco_fp.npy`); the PubChem prior holds `pc_*.npy`; neither holds peak lists (listing only; contents not opened).
- Open for the user: (1) Kaggle account verification (6 h / week GPU quota vs the standard 30 h); (2) the clean-base trigger from EXP026 (unchanged);
  (3) final picks when the arms are read.
- Next command: read the two scores (`kaggle_ops.py submissions`), then `scripts/decide.py`.
