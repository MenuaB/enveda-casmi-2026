# EXP016 status

Updated: 2026-10-08 (Asia/Yerevan)

## Overall

- Stage: execution — Mirror training/ISO/fusion scoring complete; Mirror C2 retry queued;
  Judge CUDA repair under smoke test with training dependency-queued
- Branch/worktree: `exp/016-model-sprint-20261007` / `/mnt/weka/mbedrosian/code/enveda-casmi-2026/wt-exp016`
- Bootstrap commit: `cd75163`
- Running/queued jobs: `317112` (Judge CUDA smoke, 1 H100), `317114` (Judge, 4 H100,
  depends on smoke), `317113` (Mirror C2 retry),
  `314821` (Judge C2 evaluation),
  `314826` (fusion Judge scorer) and
  `314828` (fusion LTR fit/evaluation)
- Blockers: none

## Arms

| Arm | Stage | Job IDs | Best result so far |
|---|---|---|---|
| A — Mirror | Eight-epoch fine-tune complete; ISO and fusion feature scoring complete; C2 retry queued after a scorer chaining bug | 314819/314822/314827 (complete), 314824 (failed at 44 s), 317113 | Best validation loss .3597; ISO HOST top-1 .612 (counts 3), .724 (counts 6): +.036/+.028 over B4, gate **FAIL** |
| B — Judge | Upstream DreaMS normalization patched to follow the input tensor's device; exact CUDA forward/backward smoke and training queued | 314818/316319/316336 failed during startup/first forward; 317112, 317114, 314821 | B3 reference full C2: HOST .075, EXT .251; pool C2: HOST .304, EXT .509 |
| C — learned prior | training and full/pool fold-0 evaluation complete | 314795 (CPU) | Full C2 MRR: HOST .174, EXT .332; pool C2 MRR: HOST .172, EXT .317 |
| Fusion | 500 internal and 2,420 evaluation queries frozen (94.7% evaluation top-100 recall); Mirror features complete, Judge features/LTR dependency-gated | 314825/314827 (complete), 314826, 314828 | not run |

## Resources

- GPU-hours used: 42.1 / 150 H100-hours (completed/failed allocations; queued jobs excluded)
- Peak concurrent H100s: 8 / 8
- EXP016 disk used: 8.0 GB / 250 GB
