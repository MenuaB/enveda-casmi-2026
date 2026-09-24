# EXP005 status

2026-09-24: **completed negative result at S1; no fresh inference authorized**.

- Evidence base: completed EXP004 revision `4875f19`, verified frozen A/H2
  caches, and the EXP005 retrospective receipt.
- Design branch: `exp/005-reference-routing-design-20260924`.
- S1 decision: G_any failed the broad all-view R2 +.005 gain gate (+.00000);
  G_top passed broad (+.01143) but failed all four NP safety comparisons. No
  router survived, so S2–S5 are closed by protocol.
- EXP004 confirmation remains sealed and is excluded from new cohorts.
- No Slurm jobs, fresh predictions, Kaggle notebooks, or submissions were
  launched. Actual GPU usage is 0.0 hours.
- Execution budget remaining: 8 local H100-hours / 32 summed job-wall-hours;
  6 Kaggle GPU-hours / two scored arms. Other caps are in the config.
- Implemented `casmi_exp005.run` S0/S1 cache evaluator, immutable routing
  primitives, persistent watcher, and routing tests. The S1 control metrics
  reproduced historical A/H2 values within 1e-10.
- A completion audit added answer-admitted conditional metrics,
  source/ion/admitted strata with the prespecified minimum denominator,
  H2-side route wins/losses, and a clearly non-selectable A/H2 oracle ceiling.
  These diagnostics leave the failed gates unchanged.
- A first cache evaluator attempt failed due to a corrected draw-route
  invariance assumption; its ledger receipt is retained. No scientific outcome
  was reused from that attempt.
- Required result: [short report](reports/SHORT_REPORT.md),
  [full report](reports/REPORT.md), [S1 manifest](manifests/retrospective.json),
  and [resource receipt](manifests/resource_receipt.json).
- Blockers: none; the protocol gate, not infrastructure, terminates the work.
- Next command: `PYTHONPATH="$PWD/experiments/exp005:$PWD" .venv/bin/python -m pytest -q tests experiments/exp004/tests experiments/exp005/tests`
- Latest execution commit is recorded in the S1 manifest; final reporting commit
  follows this status update.
- Remote backup: none configured; local commits only.
