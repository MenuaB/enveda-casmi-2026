# Decision log

Append entries. Mark superseded decisions explicitly rather than rewriting history.

## D000 — protocol handoff

- Date: 2026-09-16
- Status: proposed defaults; no server measurements
- Decision: diagnose coverage, ranking, multiview evidence and input support before new model training.
- Rationale: published examples and public baselines do not determine which bottleneck dominates on clean local evaluation.
- Alternatives: immediately train a set conditioner or generator; deferred until a measured failure motivates it.
- Consequences: CPU-first core, capped optional pretrained inference, separate R1/R2/R3 regimes.
- Evidence: supplied literature/pilot snapshots and linked public sources; independent data audit pending.
- Falsifier: local results show a different dominant failure and justify revising the proposed next experiment.

## D001 — initialize a standalone local experiment repository

- Date: 2026-09-16T15:00:02Z
- Status: implemented administrative setup; no predictive outcome examined
- Decision: initialize this delivered handoff as its own Git repository on `exp/001-data-baseline-20260916`, and add a conservative `.gitignore` before acquisition.
- Rationale: neither the experiment directory nor its accessible parent was a Git repository. The protocol requires local commits and explicitly permits initialization. The delivered pack manifest referenced a missing `.gitignore`; raw data, private credentials, model assets, and row-level outputs must remain untracked.
- Alternatives: initialize a parent repository or commit raw artifacts; rejected because the parent has no repository and the protocol requires manifest-based provenance for large/private data.
- Consequences: the initial commit will pin only supplied/procedural files and tracking templates. Raw evidence remains recoverable through manifests and exact commands.
- Evidence: locally observed Git errors and directory inventory; this is a locally measured administrative fact, not scientific evidence.
- Falsifier: discovery of an intended enclosing Git worktree before the first commit; none was present at initialization.

## Entry template

- ID and UTC:
- Code commit / related run IDs:
- Decision and status:
- Observation (with table/path, denominator, uncertainty):
- Alternatives considered:
- Why this option:
- Scope, budget and comparability consequences:
- What would reverse the decision:
- Confirmation already examined? If yes, label subsequent analysis exploratory:
