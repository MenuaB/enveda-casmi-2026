# EXP016 status

Updated: 2026-10-07 (Asia/Yerevan)

## Overall

- Stage: execution — all CPU preparation/reference scoring complete; Mirror training running;
  Judge launcher repaired and requeued; fusion data freeze complete
- Branch/worktree: `exp/016-model-sprint-20261007` / `/mnt/weka/mbedrosian/code/enveda-casmi-2026/wt-exp016`
- Bootstrap commit: `cd75163`
- Running/queued jobs: `314819` (Mirror, 4 H100, running), `316336` (Judge replacement,
  4 H100, queued after `314818`/`316319` failed before training on cloned-environment launcher issues),
  `314821` (Judge C2 evaluation), `314822` (Mirror ISO evaluation), `314824` (Mirror C2 evaluation),
  `314826`/`314827` (fusion neural scorers), and
  `314828` (fusion LTR fit/evaluation)
- Blockers: none

## Arms

| Arm | Stage | Job IDs | Best result so far |
|---|---|---|---|
| A — Mirror | 500,000 spectra annotated (90.5% with an assignment; mean assigned intensity 75.9%); four-H100 fine-tune running | 314808/314809 (complete), 314819, 314822, 314824 | Epoch 1 validation loss .3915 (improved from .4165); B4 ISO HOST top-1 .576 (counts 3), .696 (counts 6) |
| B — Judge | Cloned-environment launcher repaired; checkpoint-load and end-to-end CPU forward smoke tests passed (97.95M parameters); same run requeued | 314818 (46 s) / 316319 (4 min) failed before training; 316336, 314821 | B3 reference full C2: HOST .075, EXT .251; pool C2: HOST .304, EXT .509 |
| C — learned prior | training and full/pool fold-0 evaluation complete | 314795 (CPU) | Full C2 MRR: HOST .174, EXT .332; pool C2 MRR: HOST .172, EXT .317 |
| Fusion | 500 internal and 2,420 evaluation queries frozen (94.7% evaluation top-100 recall); neural scoring/LTR dependency-gated | 314825 (complete), 314826, 314827, 314828 | not run |

## Resources

- GPU-hours used: 19.0 / 150 H100-hours allocated to date (0.83 completed/failed + 18.2 running)
- Peak concurrent H100s: 8 / 8
- EXP016 disk used: 7.9 GB / 250 GB
