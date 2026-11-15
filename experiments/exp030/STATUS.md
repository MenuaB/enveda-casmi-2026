# EXP030 status

- 2026-11-15: planned (`PLAN.md`, `START_AGENT.md`, `HANDOFF_PROMPT.md`); worktree `wt-exp030`, branch `exp/030-network-refresh-own-reranker-20261115` from `exp/029-frontier-refresh-20261112` at 4e59b2d. Not started: no fit, no GPU job, no Kaggle version, no submission.
  - Planning survey (15:56 UTC): rank 1 .549, 26 teams ≥ .500, rank 100 .492, 992 teams ≥ .487; ours .487, rank 892 of 5,331 (`manifests/frontier_survey_plan.json`).
  - Pinned public copies of 2026-11-15 in `CASMI_Experiment_030/sources/` (`manifests/pulled_sources_plan.json`): alexchilton .488 = the .487 notebook + one cell (N-1c); mathleteutd ".492" = that with `LAM` .35 + a published logistic reranker.
  - Planning measurement, evaluation only (`manifests/plan_measurement_{npx,cat2abs}.json`): the published reranker reads NPX .943 → .324 and CAT2 .776 → .073 on A0's lists; N-1c reads NPX ±0 at `LAM` .25 and −.004 at .35; its CAT2 reading is inflated by twins and is re-measured twin-free in Part B.
  - Kaggle GPU quota 0 / 21,600 s (refresh 2026-11-21 00:00 UTC); about 100 H100 jobs pending on the cluster.
  - Open for the user (not blocking): select F0 and A0 as final picks on Kaggle (the default would take F0 and the verbatim copy C2); Kaggle account verification; the Dec 7 team merge.
