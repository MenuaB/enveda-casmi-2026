# EXP016 status

Updated: 2026-10-07 (Asia/Yerevan)

## Overall

- Stage: execution — reference scoring, fragment annotation, and fusion data freeze running;
  model training queued
- Branch/worktree: `exp/016-model-sprint-20261007` / `/mnt/weka/mbedrosian/code/enveda-casmi-2026/wt-exp016`
- Bootstrap commit: `cd75163`
- Running/queued jobs: `314808` (16-shard Mirror annotation array, CPU),
  `314809` (annotation merge), `314818` (Judge, 4 H100, queued),
  `314819` (Mirror, 4 H100, waits for annotation merge and B3), `314820` (B3, 1 H100),
  `314821` (Judge C2 evaluation), `314822` (Mirror ISO evaluation), `314824` (Mirror C2 evaluation),
  `314825` (fusion data freeze), `314826`/`314827` (fusion neural scorers), and
  `314828` (fusion LTR fit/evaluation)
- Blockers: none

## Arms

| Arm | Stage | Job IDs | Best result so far |
|---|---|---|---|
| A — Mirror | 500,000-spectrum balanced subset ready; fragment annotation running; fine-tune/evaluations dependency-gated | 314808, 314809, 314819, 314822, 314824 | B4 ISO v1.1 HOST top-1 .576 (counts 3), .696 (counts 6) |
| B — Judge | 212,339-molecule / 1.57M-spectrum audited index ready; 4-H100 training queued for resources | 314818, 314821 | not run |
| C — learned prior | training and full/pool fold-0 evaluation complete | 314795 (CPU) | Full C2 MRR: HOST .174, EXT .332; pool C2 MRR: HOST .172, EXT .317 |
| Fusion | candidate universe/queries freezing; neural feature scoring and LTR dependency-gated | 314825, 314826, 314827, 314828 | not run |

## Resources

- GPU-hours used: 0.13 / 150 H100-hours (completed jobs; running jobs excluded)
- Peak concurrent H100s: 2 / 8
- EXP016 disk used: 7.9 GB / 250 GB
