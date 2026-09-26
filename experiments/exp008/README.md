# EXP008 — submission sprint

**Complete:** A .278, legacy adapter .293, public reproduction **.341** (new
project best; previous .296). See [short report](reports/SHORT_REPORT.md) and
[working baseline manifest](manifests/champion.json). No jobs remain.

Authorized 2026-09-26 by the user's “do this” after the proposal to stop EXP007,
submit the EXP006 legacy adapter against shared A, and reproduce a strong public
implementation. This supersedes earlier retrospective superiority/reconstruction
gates for these new submissions. EXP004 confirmation remains sealed.

Frozen arms, before any new scores:
1. A: exact EXP003 shared-A dynamic deployment, current matched reference.
2. L_adapter: EXP006 legacy view/encoder/fallback semantics with the same frozen
   A ranker, s2 checkpoint, candidate assets and reference exclusions. This is a
   new candidate, not a reconstruction of the historical .296 model.
3. Public reproduction: highest-ranked accessible dynamic implementation among
   inspected sources; source and any deployment-only deviations recorded before
   its run. No score-directed tuning in this sprint.

Only deployment/integrity gates: dynamic inputs/new IDs and variable row counts,
valid output schema/rank lists, source/checkpoint hashes, adapter feature parity,
and successful notebook execution. No fresh scientific confirmation cohort.
Submit each valid arm and monitor to a numeric score or explicit terminal error.
Retry verified infrastructure failures at most twice, never tune from scores.

Budget: <=3 scored arms, <=5 accepted attempts total; <=6 notebook runs and
12 Kaggle GPU-hours; <=4 local H100 hours, one GPU/8 CPUs/48 GiB per job.
Kaggle quota at start: 30 GPU-hours remaining. Check daily submission quota on
API refusal; do not bypass limits. Up to 2 GiB downloads, 25 GiB incremental disk.

Code/docs remain here. Downloaded notebooks, predictions, runtime logs and
large assets: /mnt/weka/mbedrosian/data/enveda-casmi-2026/CASMI_Experiment_008.
Use existing shared data/assets; preserve historical experiments. Local commits
are required; no Git remote is configured. Routine progress belongs in STATUS.md.
