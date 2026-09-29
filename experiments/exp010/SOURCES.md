# EXP010 evidence and implementation references

Reviewed 2026-09-29. Existing reports contain measurements. C has not been fitted.

- [History](../../reports/PROJECT_SUMMARY_THROUGH_EXP009.md) and
  [community register](../../docs/COMMUNITY_INSIGHTS.md): catalog effects,
  local/public reversals, domain limitations and multiview evidence.
- [EXP008 champion](../exp008/manifests/champion.json) and
  [EXP009 champion](../exp009/manifests/champion.json): immutable B/G inputs.
- [EXP009 report](../exp009/reports/SHORT_REPORT.md): G .357, T .353, missing
  labeled diagnostics and bounded-cache deployment repair.
- [K32 runtime decision](../exp009/manifests/runtime_decision.json): selected
  under dated quota constraints, not an established accuracy optimum. Query
  current service limits and quotas during execution.
- [Exposure implementation](../exp004/casmi_exp004/run.py),
  [EXP004 cohorts](../exp004/manifests/cohorts.json), and
  [EXP009 split receipt](../exp009/manifests/adaptation_split.json): reuse known
  identity memberships/hashes, keeping sealed outcomes closed.
- [Reference masks](../../casmi_exp003/reference.py) and
  [cache semantics](../../casmi_exp003/shared.py): port exclusions to actual B;
  do not replace it with historical A/H2 inference.
- [GLACIER runtime](../exp009/casmi_exp009/glacier_runtime.py) and
  [matching](../exp009/casmi_exp009/scoring.py): preserve scientific semantics.
  Runtime function defaults still permit workers; explicitly configure zero.
- [Official XGBoost learning-to-rank documentation](https://xgboost.readthedocs.io/en/stable/tutorials/learning_to_rank.html),
  accessed 2026-09-29: candidate rows are grouped by query; `rank:pairwise` is
  a pairwise logistic surrogate, not direct MRR optimization. Install and pin
  the actual version in preflight; no dependency or fitting run occurred here.

Do not acquire new spectral-model weights or duplicate public datasets for this
cycle. MSG source/checkpoint provenance remains pinned to EXP009.
