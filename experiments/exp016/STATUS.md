# EXP016 status

Updated: 2026-10-07 (Asia/Yerevan)

## Overall

- Stage: execution — reference scoring complete and fragment annotation running; model training queued;
  fusion data freeze complete
- Branch/worktree: `exp/016-model-sprint-20261007` / `/mnt/weka/mbedrosian/code/enveda-casmi-2026/wt-exp016`
- Bootstrap commit: `cd75163`
- Running/queued jobs: `314808` (16-shard Mirror annotation array, CPU),
  `314809` (annotation merge), `314818` (Judge, 4 H100, queued),
  `314819` (Mirror, 4 H100, waits for annotation merge),
  `314821` (Judge C2 evaluation), `314822` (Mirror ISO evaluation), `314824` (Mirror C2 evaluation),
  `314826`/`314827` (fusion neural scorers), and
  `314828` (fusion LTR fit/evaluation)
- Blockers: none

## Arms

| Arm | Stage | Job IDs | Best result so far |
|---|---|---|---|
| A — Mirror | 500,000-spectrum balanced subset ready; fragment annotation running; fine-tune/evaluations dependency-gated | 314808, 314809, 314819, 314822, 314824 | B4 ISO v1.1 HOST top-1 .576 (counts 3), .696 (counts 6) |
| B — Judge | 212,339-molecule / 1.57M-spectrum audited index ready; 4-H100 training queued for resources | 314818, 314821 | B3 reference full C2: HOST .075, EXT .251; pool C2: HOST .304, EXT .509 |
| C — learned prior | training and full/pool fold-0 evaluation complete | 314795 (CPU) | Full C2 MRR: HOST .174, EXT .332; pool C2 MRR: HOST .172, EXT .317 |
| Fusion | 500 internal and 2,420 evaluation queries frozen (94.7% evaluation top-100 recall); neural scoring/LTR dependency-gated | 314825 (complete), 314826, 314827, 314828 | not run |

## Resources

- GPU-hours used: 0.51 / 150 H100-hours (completed jobs; running jobs excluded)
- Peak concurrent H100s: 2 / 8
- EXP016 disk used: 7.9 GB / 250 GB
