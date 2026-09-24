# EXP004 — validation sensitivity and controlled reranking

**Execution authorized; implementation not started.**

- [START_AGENT.md](START_AGENT.md): ready-to-use execution instruction.
- [EXECUTION_HANDOFF.md](EXECUTION_HANDOFF.md): autonomy, stage execution,
  monitoring, resource limits and actual Kaggle submission workflow.
- [PROTOCOL.md](PROTOCOL.md): scientific questions, cohorts, 2x2 comparisons,
  fixed selection/confirmation gates and evidence limits.
- [configs/exp004.yaml](configs/exp004.yaml): execution settings; the executor
  must implement and validate the runner before using them.
- [STATUS.md](STATUS.md): current state and exact next action.
- [DECISIONS.md](DECISIONS.md): experiment-specific decisions and deviations.
- [Shared community register](../../docs/COMMUNITY_INSIGHTS.md): useful leads
  from all experiment tracks, including deferred and negative findings.

Directory contract (code/output directories are created when first needed):

```text
experiments/exp004/
  AGENTS.md
  START_AGENT.md
  EXECUTION_HANDOFF.md
  PROTOCOL.md
  STATUS.md
  DECISIONS.md
  configs/exp004.yaml
  casmi_exp004/       # scoped Python runner, analysis and monitoring logic
  scripts/           # thin scheduler/entrypoint wrappers
  tests/             # EXP004-specific code-logic tests
  manifests/         # compact lineage, gate decisions, jobs/submission receipts
  tables/            # compact aggregate results
  reports/           # final report and short report
  kaggle/            # account-owned notebook/metadata source, separate arm dirs
  runs/              # ignored runtime logs and watcher state
  data -> /mnt/weka/mbedrosian/data/enveda-casmi-2026/CASMI_Experiment_004
                     # optional ignored link; large/private data live at target
```

Run commands from the Git repository root, two levels above this directory.
Set `PYTHONPATH="$PWD/experiments/exp004:$PWD"` for the contained Python package
and the existing shared packages. No nested Git repository or copying legacy
packages is needed. The old experiment code/configuration remains immutable
except for a separately tested and documented necessary shared-code fix.
