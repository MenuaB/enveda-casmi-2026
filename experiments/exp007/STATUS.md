# EXP007 status

2026-09-26: **analysis and plan ready; execution not started**.

- Evidence base: completed EXP006 revision `c06589e`; input hashes in
  `manifests/review_inputs.json`. Corrected retrospective auxiliary metrics are
  in `tables/exp006_draw_metric_review.csv`; original MRR is unchanged.
- Branch: `exp/007-multiview-plan-20260926`.
- Main decision: test additional spectrum evidence while fixing candidate
  construction. Historical .296 reconstruction and failed EXP004/005 arms stay closed.
- No EXP007 predictive outcomes inspected, no fitting, scheduler jobs, GPU use
  or submissions. EXP004 confirmation remains sealed.
- Budgets unspent: 8 local H100-hours, 32 summed job-wall-hours, 6 Kaggle GPU-hours.
- Runner, watcher integration and EXP007 scientific tests are not implemented.
  Do not run this config through a historical experiment's runner.
- Planning validation passed: YAML constraints, factor-column separation,
  document links, input hashes, all eight reviewed MRR values and corrected
  metric decomposition. No runtime code changed; pytest was not run for this
  documentation/retrospective aggregate-analysis task.
- Known prerequisite: cap16 changes one NP identity's historical raw input;
  rebaseline it and any affected draws uniformly before comparison.
- No planning blocker. Next action: execute [START_AGENT.md](START_AGENT.md).
  First inspection: `git status --short`, then reconcile existing job receipts.
- Latest planning commit: `git log -1 --format='%h %s' -- experiments/exp007`.
- Remote backup: none configured; local commits only.
