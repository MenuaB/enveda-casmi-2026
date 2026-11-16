# EXP030 status

- 2026-11-16 13:10 UTC: **COMPLETE.** Everything in PLAN §9 exists and is committed (see `reports/SHORT_REPORT.md`, `manifests/result.json`).
  - **Base after Rule N: N1b, public .492** (`exp030-n1b` v1 / 58422208); fallback F0 (.487); third A0 (.477). N1 .488 (58422179).
  - **Rule V:** V1 = .099 (58422548; expected about .19): the instrument's direction holds.
  - **R1 not built:** gates read once; G1 +.045 [+.034, +.057] pass, G2 pass, **G3 fails on CAT2 (6 of 151 base rank-1 answers lost, bar 2 %)**, G4 pass (0 ties), G5 pass. Nothing refitted.
  - Submissions 3 of 6 (no repair or reserve used). Kaggle GPU quota 10,680 of 21,600 s (refresh 2026-11-21 00:00 UTC). H100 0 h. Disk 1.3 GB under `CASMI_Experiment_030`.
  - Deviations (DECISIONS 8, 9): held-out identities removed from the overlay's references for the evaluation (the libraries hold the CAT2 query spectra); replay-only Kaggle-NumPy shim for the fragment check (reproduces the NIT Kaggle run byte for byte).
  - End survey 12:51 UTC: ours .492, rank 384 of 5,386; rank 1 .549; 28 teams ≥ .500; 417 ≥ .490.
- **For the user (not blocking; I do not decide these):**
  - Final picks: recommended **N1b + F0**, selected by hand. Kaggle's default would take N1b + N1 (the same chain one constant apart). The verbatim copies (V1, EXP029 C1 / C2) are never picks.
  - Host statement 2026-11-16 00:52 UTC (topic 756893): public weights are fine only with the code and permitted data that produced them. It reads on the chain's third-party weights without training code (A0 / F0 / N1b alike; `docs/FINAL_CANDIDATES.md`).
  - Clean-second-pick trigger unchanged (R1 was not built, so its first condition is not met). Team merge deadline 2026-12-07; Kaggle account verification.
- 2026-11-16 08:05 UTC: executing. Part A done; Part B submitted; Part C data in progress.
- 2026-11-15: planned (`PLAN.md`, `START_AGENT.md`, `HANDOFF_PROMPT.md`); worktree `wt-exp030`, branch `exp/030-network-refresh-own-reranker-20261115` from `exp/029-frontier-refresh-20261112` at 4e59b2d.
