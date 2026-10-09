# EXP016 status

Updated: 2026-10-10 (Asia/Yerevan)

## Overall

- Stage: v1.2 correction complete; original EXP016 results remain frozen
- Branch/worktree: `exp/016-model-sprint-20261007` / `/mnt/weka/mbedrosian/code/enveda-casmi-2026/wt-exp016`
- Bootstrap commit: `cd75163`
- Running/queued jobs: none
- Completed correction jobs: `319472` prior, `319473` SID analysis, `319478`
  fusion data, `319479` B3, `319480` Judge, `319481` Mirror, `319482` frozen
  GLACIER, `319483` fusion Judge and `319484` fusion fit/eval
- Blockers: none

## 2026-10-09 correction

- Cause: global `has_spectra` leaked held-out query availability into prior v1,
  fusion shortlists, pool filtering and multi-fragment candidate eligibility.
- Harness v1.2 derives spectral availability only from each audited view's
  allowed spectra. Prior v1 no longer includes `has_spectra`.
- Original v1.1 artifacts are immutable. Corrected models, fusion tables,
  scores and manifests use `*_corrected` paths.
- Budget: no training or Kaggle; at most 20 H100-hours and 4 concurrent GPUs.
- Harness tag/commit: `casmi_harness-v1.2` / `82ae674`.
- Current validation: 20 harness tests pass, including held-out availability
  and multi-fragment regression tests.
- SID diagnostic: 264,871/277,397 spectra-bearing structures exact-matched on
  PMID/patent counts; mean SID 11.02 versus matched 6.15 (1.79x), mean
  log1p-SID difference +.400 [.397, .403].
- Corrected prior full MRR: .004 HOST/.004 EXT; recall@100 .064/.182.
- Corrected fusion full MRR: .024 HOST/.070 EXT; fusion gate **FAIL** and the
  original PASS is withdrawn. Corrected pool fusion: .079/.316.
- Correction resources: .9069 / 20 H100-hours, peak 3 / 4 GPUs; all released.
- Outputs: `reports/CORRECTION_REPORT.md` and
  `manifests/result_correction.json`.

## Arms

| Arm | Stage | Job IDs | Best result so far |
|---|---|---|---|
| A — Mirror | Eight-epoch fine-tune and ISO/C2/fusion-feature evaluations complete | 314819/314822/314827/317113 complete; 314824 failed at 44 s | Best validation loss .3597; ISO HOST top-1 .612/.724 at counts 3/6 (+.036/+.028 over B4), gate **FAIL**. Full C2 MRR HOST .109, EXT .289; pool HOST .447, EXT .564 |
| B — Judge | Five-epoch training and full/pool C2 evaluation complete | 317129/314821 complete; 314818/316319/316336 failed during startup/first forward, 317114 cancelled after non-finite-data diagnosis | Best validation retrieval accuracy .815. Full C2 MRR HOST .039, EXT .105: below B3 on both and gate **FAIL**. Pool C2 HOST .371, EXT .388 |
| C — learned prior | training and full/pool fold-0 evaluation complete | 314795 (CPU) | Full C2 MRR: HOST .174, EXT .332; pool C2 MRR: HOST .172, EXT .317 |
| Fusion | LTR fit and full/pool C2 evaluation complete; post-run identity/label audit passed | 314825/314827/314826/314828 complete | Full C2 MRR HOST .628, EXT .705; pool HOST .618, EXT .671. HOST improvement over best B1/B3 is +.477; gate **PASS** |

## User-requested retries

| Retry | Change | Status |
|---|---|---|
| Mirror retry 1 | Continue the best eight-epoch checkpoint at LR 5e-6, seed 17; re-evaluate frozen ISO v1.1 and C2 | `317154` stopped after two complete epochs when validation improvement flattened; replacement evaluations `317571`/`317572` complete. Best validation loss .3582. ISO HOST top-1 .608/.700, below the original .612/.724 and only +.032/+.004 over B4: gate **FAIL**. Full C2 HOST .111, EXT .307; pool HOST .469, EXT .573 |
| Judge retry 1 | Continue the best five-epoch checkpoint for three epochs at half learning rates, seed 17; evaluate with a fixed-prior top-100 shortlist | `317155`/`317158` complete. Best validation retrieval .859. Full C2 HOST .063, EXT .150; pool HOST .296, EXT .431. Improved full panels but gate **FAIL** |

## Resources

- GPU-hours used: 65.1175 / 150 H100-hours (all completed, failed and cancelled allocations)
- Peak concurrent H100s: 8 / 8
- EXP016 disk used: 9,216,143,185 bytes = 9.216 GB decimal (8.583 GiB) / 250 GB
