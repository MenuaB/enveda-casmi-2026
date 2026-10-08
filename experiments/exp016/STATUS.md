# EXP016 status

Updated: 2026-10-08 (Asia/Yerevan)

## Overall

- Stage: retry requested 2026-10-08 — original EXP016 is complete and frozen;
  one controlled continuation each for the failed Mirror and Judge gates is being prepared
- Branch/worktree: `exp/016-model-sprint-20261007` / `/mnt/weka/mbedrosian/code/enveda-casmi-2026/wt-exp016`
- Bootstrap commit: `cd75163`
- Running/queued jobs: `317154` (Mirror retry 1, 4 H100), `317156` (Mirror ISO
  evaluation), `317157` (Mirror C2 evaluation)
- Blockers: none; retries preserve the original models/manifests under separate paths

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
| Mirror retry 1 | Continue the best eight-epoch checkpoint for four epochs at LR 5e-6, seed 17; re-evaluate frozen ISO v1.1 and C2 | `317154` running on 4 H100s; `317156`/`317157` dependency-queued |
| Judge retry 1 | Continue the best five-epoch checkpoint for three epochs at half learning rates, seed 17; evaluate with a fixed-prior top-100 shortlist | `317155`/`317158` complete. Best validation retrieval .859. Full C2 HOST .063, EXT .150; pool HOST .296, EXT .431. Improved full panels but gate **FAIL** |

## Resources

- GPU-hours used: 44.6856 / 150 H100-hours (all completed, failed and cancelled allocations)
- Peak concurrent H100s: 8 / 8
- EXP016 disk used: 8,763,209,634 bytes = 8.76 GB decimal (8.16 GiB) / 250 GB
- Retry projection: approximately 21 additional H100-hours and less than 2 GB;
  projected cumulative use approximately 66 / 150 H100-hours
