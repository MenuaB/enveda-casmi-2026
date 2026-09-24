# EXP004 decisions

Append dated entries with evidence, reason, consequences and artifact/run links.
Preserve superseded choices. Scientific changes must be committed before their
outcomes; no post-confirmation tuning belongs to this experiment.

## 2026-09-24 — contained execution and standing authorization

- User requested a concrete agent execution handoff, experiment directories,
  autonomous submissions/monitoring, low token use and only major chat updates.
- Keep the current Git repository and historical EXP001–003 assets in place.
  Move EXP004 plan/config/status into `experiments/exp004/`; future code/tests/
  scripts/manifests/reports and notebook source live alongside them. Shared
  community memory and project-level indexes remain outside the experiment.
- Supersede design-only and old EXP001 submission restrictions for the executing
  agent. After scientific/integrity/parity gates, submit both frozen arms and
  monitor to actual scores without another routine permission request.
- Add bounded failure recovery and persisted job/submission intents to avoid
  duplicates. Use a lightweight watcher with compact state-change snapshots;
  normal logs/progress stay in files. No new agent workers are required.
- Freeze all-view deployment for both arms, matching existing EXP003 inference;
  five three-view draws are the local stress endpoint, not a deployment ensemble.
- Set explicit operational ceilings inside the six-hour Kaggle budget: four
  accepted submission attempts total/two per arm (retry only unscored execution
  failure), four non-submitting notebook executions, two scored scientific arms.
- Scientific cohort sizes, factorial definitions, endpoints, seeds and gates
  are unchanged from `c677734`. No experimental outcomes were generated here.
