# EXP016 status

Updated: 2026-10-08 (Asia/Yerevan)

## Overall

- Stage: execution — both model runs and all GPU scoring are complete; final
  CPU-only fusion LTR fit/evaluation is running
- Branch/worktree: `exp/016-model-sprint-20261007` / `/mnt/weka/mbedrosian/code/enveda-casmi-2026/wt-exp016`
- Bootstrap commit: `cd75163`
- Running/queued jobs: `314828` (fusion LTR fit/evaluation, CPU)
- Blockers: none

## Arms

| Arm | Stage | Job IDs | Best result so far |
|---|---|---|---|
| A — Mirror | Eight-epoch fine-tune and ISO/C2/fusion-feature evaluations complete | 314819/314822/314827/317113 complete; 314824 failed at 44 s | Best validation loss .3597; ISO HOST top-1 .612/.724 at counts 3/6 (+.036/+.028 over B4), gate **FAIL**. Full C2 MRR HOST .109, EXT .289; pool HOST .447, EXT .564 |
| B — Judge | Five-epoch training and full/pool C2 evaluation complete | 317129/314821 complete; 314818/316319/316336 failed during startup/first forward, 317114 cancelled after non-finite-data diagnosis | Best validation retrieval accuracy .815. Full C2 MRR HOST .039, EXT .105: below B3 on both and gate **FAIL**. Pool C2 HOST .371, EXT .388 |
| C — learned prior | training and full/pool fold-0 evaluation complete | 314795 (CPU) | Full C2 MRR: HOST .174, EXT .332; pool C2 MRR: HOST .172, EXT .317 |
| Fusion | 500 internal and 2,420 evaluation queries frozen (94.7% evaluation top-100 recall); both neural feature passes complete; CPU LTR running | 314825/314827/314826 complete; 314828 running | pending |

## Resources

- GPU-hours used: about 44.7 / 150 H100-hours (all allocations complete; exact
  Slurm accounting will be frozen in the report)
- Peak concurrent H100s: 8 / 8
- EXP016 disk used: 8.0 GB / 250 GB
