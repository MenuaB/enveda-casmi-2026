# EXP016 status

Updated: 2026-10-07 (Asia/Yerevan)

## Overall

- Stage: bootstrap and implementation
- Branch/worktree: `exp/016-model-sprint-20261007` / `/mnt/weka/mbedrosian/code/enveda-casmi-2026/wt-exp016`
- Bootstrap commit: `cd75163`
- Running/queued jobs: `314795` (prior, CPU), `314808` (16-shard Mirror annotation array, CPU),
  `314809` (annotation merge, dependency), `314818` (Judge, 4 H100, queued),
  `314819` (Mirror, 4 H100, waits for annotations)
- Blockers: none

## Arms

| Arm | Stage | Job IDs | Best result so far |
|---|---|---|---|
| A — Mirror | 0.5M subset ready; CPU fragment annotation running; GPU fine-tune queued after merge | 314808, 314809, 314819 | B4 ISO v1.1 HOST top-1 .576 (counts 3), .696 (counts 6) |
| B — Judge | 212,339-molecule / 1.57M-spectrum audited index ready; 4-H100 run queued | 314818 | not run |
| C — learned prior | training complete; full/pool evaluation running | 314795 (CPU) | B1 fold-0 full C2: HOST .151, EXT .227 |
| Fusion | waiting for A/B/C | — | not run |

## Resources

- GPU-hours used: 0.13 / 150 H100-hours (completed jobs; running jobs excluded)
- Peak concurrent H100s: 2 / 8
- EXP016 disk used: 7.9 GB / 250 GB
