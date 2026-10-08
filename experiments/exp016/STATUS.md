# EXP016 status

Updated: 2026-10-08 (Asia/Yerevan)

## Overall

- Stage: execution — Mirror training, ISO/C2 evaluation and fusion scoring complete;
  repaired Judge training is running and its evaluation/fusion dependencies are queued
- Branch/worktree: `exp/016-model-sprint-20261007` / `/mnt/weka/mbedrosian/code/enveda-casmi-2026/wt-exp016`
- Bootstrap commit: `cd75163`
- Running/queued jobs: `317129` (Judge, 4 H100), `314821` (Judge C2 evaluation),
  `314826` (fusion Judge scorer) and
  `314828` (fusion LTR fit/evaluation)
- Blockers: none

## Arms

| Arm | Stage | Job IDs | Best result so far |
|---|---|---|---|
| A — Mirror | Eight-epoch fine-tune and ISO/C2/fusion-feature evaluations complete | 314819/314822/314827/317113 complete; 314824 failed at 44 s | Best validation loss .3597; ISO HOST top-1 .612/.724 at counts 3/6 (+.036/+.028 over B4), gate **FAIL**. Full C2 MRR HOST .109, EXT .289; pool HOST .447, EXT .564 |
| B — Judge | Final repaired five-epoch run in progress; epoch 0 validation retrieval accuracy .609 | 317129 running; 314818/316319/316336 failed during startup/first forward, 317114 cancelled after non-finite-data diagnosis; 314821 queued | B3 reference full C2: HOST .075, EXT .251; pool C2: HOST .304, EXT .509 |
| C — learned prior | training and full/pool fold-0 evaluation complete | 314795 (CPU) | Full C2 MRR: HOST .174, EXT .332; pool C2 MRR: HOST .172, EXT .317 |
| Fusion | 500 internal and 2,420 evaluation queries frozen (94.7% evaluation top-100 recall); Mirror features complete, Judge features/LTR dependency-gated | 314825/314827 (complete), 314826, 314828 | not run |

## Resources

- GPU-hours used: 42.7 / 150 H100-hours completed/failed, plus the live `317129`
  allocation (4 H100s; about 0.5 H100-hours as of this update)
- Peak concurrent H100s: 8 / 8
- EXP016 disk used: 8.0 GB / 250 GB
