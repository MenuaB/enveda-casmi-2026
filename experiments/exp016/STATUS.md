# EXP016 status

Updated: 2026-10-07 (Asia/Yerevan)

## Overall

- Stage: bootstrap and implementation
- Branch/worktree: `exp/016-model-sprint-20261007` / `/mnt/weka/mbedrosian/code/enveda-casmi-2026/wt-exp016`
- Bootstrap commit: `cd75163`
- Running jobs: `314793` (ISO v1.1 build, CPU)
- Blockers: none

## Arms

| Arm | Stage | Job IDs | Best result so far |
|---|---|---|---|
| A — Mirror | ISO v1.1 build running; implementing training-data preparation | 314793 (CPU) | not run |
| B — Judge | verifying DreaMS checkpoint and implementing contrastive training | — | not run |
| C — learned prior | CPU LambdaRank implementation ready to run | — | not run |
| Fusion | waiting for A/B/C | — | not run |

## Resources

- GPU-hours used: 0.0 / 150 H100-hours
- Peak concurrent H100s: 0 / 8
- EXP016 disk used: ~7.6 GB / 250 GB (environment plus DreaMS download in progress)
