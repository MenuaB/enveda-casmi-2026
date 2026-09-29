# EXP009 status

2026-09-29 — **COMPLETE. PRETRAINED G WINS AT .357.**

| Arm | Public MRR@25 | Submission | Terminal state |
| --- | ---: | ---: | --- |
| B | .341 | 56576504 | Frozen EXP008 reference |
| G | **.357** | 56675553 | Complete, version 4 |
| T | .353 | 56672232 | Complete, version 2 |

G is the working champion: +.016 over B and +.004 over T. T adaptation retained
most of the learned-fragmentation gain but did not improve the pretrained model.
See [the final report](reports/SHORT_REPORT.md) and
[champion manifest](manifests/champion.json).

G changed 387/400 visible-fixture lists and six top candidates relative to B; T
changed 388 and six. G and T differed on 386 rows but only four top candidates.
The visible fixture has no labels, so these are deployment/output diagnostics,
not local MRR. No broad/NP labeled B/G/T diagnostic was run in EXP009.

The official MSG checkpoint, not NIST weights, was used. T trained for ten
epochs on 3,823 available training rows and selected validation loss .436903.
All final notebooks, outputs, checkpoints, source archives and receipts are
hash-pinned in manifests and private EXP009 storage.

Two first scored notebook outputs were rejected by Kaggle's grader for excessive
RAM. The repaired versions bound the graph cache and use no DataLoader subprocess.
A separate diagnostic comparison bug was corrected before final interpretation.
Final owned-suite validation recorded 135 passing tests plus ten subtests.

Resource closure: 4.485 allocated local H100-hours, approximately 3.487 Kaggle
GPU-hours over six notebook executions, four accepted submission attempts, and
about 4.7 GiB private storage. No owned Slurm jobs, notebook monitors, pending
submissions or unresolved execution blockers remain.

Next development-cycle handoff: [EXP010](../exp010/START_AGENT.md), a
GLACIER-aware candidate scorer built from G .357. Do not repeat the same
adaptation or tune the frozen fusion weight against the public leaderboard.
