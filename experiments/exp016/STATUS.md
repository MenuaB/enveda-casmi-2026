# EXP016 status

Updated: 2026-10-08 (Asia/Yerevan)

## Overall

- Stage: execution — both model runs are complete; Judge C2 evaluation is running,
  with Judge fusion scoring and the final CPU LTR dependency-queued
- Branch/worktree: `exp/016-model-sprint-20261007` / `/mnt/weka/mbedrosian/code/enveda-casmi-2026/wt-exp016`
- Bootstrap commit: `cd75163`
- Running/queued jobs: `314821` (Judge C2 evaluation, 1 H100),
  `314826` (fusion Judge scorer, 1 H100 pending resources) and
  `314828` (fusion LTR fit/evaluation)
- Blockers: none

## Arms

| Arm | Stage | Job IDs | Best result so far |
|---|---|---|---|
| A — Mirror | Eight-epoch fine-tune and ISO/C2/fusion-feature evaluations complete | 314819/314822/314827/317113 complete; 314824 failed at 44 s | Best validation loss .3597; ISO HOST top-1 .612/.724 at counts 3/6 (+.036/+.028 over B4), gate **FAIL**. Full C2 MRR HOST .109, EXT .289; pool HOST .447, EXT .564 |
| B — Judge | Five-epoch training complete; C2 evaluation running | 317129 complete; 314818/316319/316336 failed during startup/first forward, 317114 cancelled after non-finite-data diagnosis; 314821 running | Best validation retrieval accuracy .815; best checkpoint SHA-256 `c76ed55f998fb93dba2fdaf6260da5f9176c448ce6e6d324ac5f6b4201cb0225` |
| C — learned prior | training and full/pool fold-0 evaluation complete | 314795 (CPU) | Full C2 MRR: HOST .174, EXT .332; pool C2 MRR: HOST .172, EXT .317 |
| Fusion | 500 internal and 2,420 evaluation queries frozen (94.7% evaluation top-100 recall); Mirror features complete, Judge features/LTR dependency-gated | 314825/314827 (complete), 314826, 314828 | not run |

## Resources

- GPU-hours used: about 44.4 / 150 H100-hours completed/failed, plus live
  one-H100 scoring allocations (exact Slurm accounting will be frozen in the report)
- Peak concurrent H100s: 8 / 8
- EXP016 disk used: 8.0 GB / 250 GB
