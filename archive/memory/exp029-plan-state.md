---
name: exp029-plan-state
description: "EXP029 FINISHED 2026-11-13: F0 (alexchilton .487 chain on A0 packaging) = public .487 → new base (A0 fallback, B0 third, MIRROR-W2 retired); '.500' claims verbatim C1 ozertuu .465 / C2 wenbodai .487 (bar .497) not reproduced, no F1; ours rank 711/5,215; 3 of 5 submissions"
metadata:
  node_type: memory
  type: project
  originSessionId: 735dfc0c-39b7-45b0-984a-fc369cea5651
  modified: 2026-11-13T08:17:39.930Z
---

EXP029 = reproduce alexchilton's .487 chain on our packaging (see [[project-public-frontier-2026-11-12]]). Worktree `/mnt/weka/mbedrosian/code/enveda-casmi-2026/wt-exp029`, branch `exp/029-frontier-refresh-20261112` (last commit 4e59b2d); data `/mnt/weka/mbedrosian/data/enveda-casmi-2026/CASMI_Experiment_029/` (11 GB; ledger.jsonl there). Records: `experiments/exp029/DECISIONS.md` 1-12, `STATUS.md`, `reports/SHORT_REPORT.md`, `manifests/result.json`; docs addendum in `docs/FINAL_CANDIDATES.md`, CI-046.

**Results (2026-11-13):**
- F0 `menoobedrosian/exp029-f0` v1, submission 58286255: public **.487** (= source; A0 +.010); hidden run 5.02-5.10 h (A0 4.5 h). Rule F "reproduced" → **F0 is the base**, A0 fallback, B0 third; MIRROR-W2 retired; aggressive pick none.
- Claims (verbatim copies, measurements only): C1 ozertuu `0-500-casmi26-dual-neural-physical-isomer` b0713ceb **.465** (58293796); C2 wenbodai `casmi26-apex-0500-probe` 7714a623 **.487** (58293808). Bar .497 → neither verified, F1 not built. Pages state .500 as a "Target", no submission id.
- Audit: B1 excludes 0 NIST rows (258 extlib rows match GNPS-NIST14-MATCHES at cos .85, kept by B1 wording); extlib 98.8% GNPS/MassBank/MoNA (93.4% GNPS MULTIPLEX-SYNTHESIS), no build code; MassBank-harmonized CC-BY-NC-SA, 41,188 NC records; v80 trained on train.parquet only.
- Overlay matches 0 of the 400 visible molecules (source too); fires 10/10 on the 48-bench replay. The +.010 is not split between layers (no ablation).
- End survey 2026-11-13 08:10 UTC: rank 1 .541, 15 >= .500, 761 >= .487; ours .487 rank 711 of 5,215.
- Forum host statements (Kaggle API `competition_list_topics` / `competition_list_topic_messages`, read-only, authors not exposed): intermediates must be reproducible (753662 11-04, 756893 11-11); one reproducible pick keeps a team in prize review ("I believe so", 748065 11-04). Script `experiments/exp029/scripts/read_forum.py`.
- Resources: 0 H100-h (queue held days; rehearsal moved to a Kaggle T4, `exp029-f0-t4-rehearsal`, 2.68 h on visible 400), Kaggle quota 11,754/21,600 s (refresh 2026-11-14).

**How to apply:** nothing is running. Open for the user: final picks (recommendation F0 robust, A0 fallback), clean-second-pick trigger (unchanged), account verification, Dec 7 team merge. Any next experiment builds on F0 (reorder headroom on F0 not measured; A0's was .037). Kaggle forum is readable through the API (useful for future host-statement checks). See [[feedback-preflight-watchers-submit-gate]], [[feedback-survey-frontier-regularly]].
