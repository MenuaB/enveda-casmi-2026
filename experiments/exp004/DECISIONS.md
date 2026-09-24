# EXP004 decisions

## 2026-09-24 — S0 pin and fresh-cohort freeze

- Pinned the host-linked `metric/casmi-mean-reciprocal-rank` notebook at
  SHA-256 `3ae26d3b9664679ac4c93d356b353a90499ceb0af8162923cb5c9cee75318a25`
  in the private EXP004 data root. Executed its actual scorer source against
  synthetic fixtures. It strips empty list entries, rejects duplicate IDs/NaNs
  and >25 entries, and agrees with the RDKit 2026.03.3 project identity on the
  stereo fixture. This resolves the prior null scorer pin without changing the
  historical EXP003 result.
- Locked new source-balanced fresh cohorts after unioning EXP001/manual,
  EXP002 and EXP003 identities (4,602 identities). The selection used only
  audited source/identity metadata and deterministic hashes; it did not read
  candidate survival, formulas or prediction outcomes. Confirmation remains
  sealed.
- The union leaves no non-fit source-metadata NP identity. The configured
  target-domain safety condition cannot be evaluated, and will be reported as
  untested rather than substituted with broad data.
- Existing EXP003 feature files are not reused: their reference-exclusion set
  differs. The scheduled core regenerates the frozen shared feature path for
  EXP004. The profile's 1.619 serial CPU-hour conservative estimate fits the
  32-hour ceiling, so the frozen core was not downscaled.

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

## 2026-09-24 — development gate closes EXP004

- The committed, pinned five-draw development receipt is
  `manifests/core_results.json` (execution revision `2003772`). All selectable
  factorial arms beat A in primary R2 but each was below the matched B00 refit:
  B10 -0.00179, B01 -0.00045, B11 -0.00237 MRR@25. The precommitted +0.005
  versus-B00 condition fails for every challenger.
- Leave the 512-identity confirmation cohort sealed. Do not select H2, refit an
  arm, change a threshold, or use the public leaderboard to choose a model.
  Skip packaging and submission because there is no eligible challenger.
- The fresh-development all-view taxonomy places 142/256 identities in actual
  mass-window answer absence. This is diagnostic context, not authorization to
  change candidate or mass handling in this closed factorial study.
- The precommitted one-view and retrospective exposed-trace diagnostics were
  subsequently completed without changing the closed selection. The optional
  fixed-all-view-candidate isolation diagnostic remains unrun because it cannot
  open confirmation or alter a deployment decision.

## 2026-09-24 — focused diagnostic closure handoff

- Following report review, the user requested instructions to finish up.
  `WRAPUP_HANDOFF.md` and `START_WRAPUP.md` define the remaining work.
- Correct classification of candidate-source versus mass-window failures;
  distinguish prior inspection from project fitting for NP diagnostic eligibility;
  complete factorial effects/interaction and paired uncertainty from saved data.
- The original no-selection result remains closed. No new fit, confirmation,
  model selection, deployment package or submission is part of this wrap-up.
- Preserve historical artifacts and append correction receipts. The original
  142-mass-window and no-non-fit-NP interpretations need reconciliation, not
  silent replacement or an unsupported new causal explanation.
- Use remaining original resources within additional wrap-up caps of 2 H100
  GPU-hours, 8 job-wall-hours and 5 GiB. Handoff preparation starts no jobs and
  leaves the frozen scientific configuration unchanged.

## 2026-09-24 — wrap-up correction complete

- Preserve the original no-selection decision and sealed confirmation cohort.
- Use the corrected fresh R2/A taxonomy: 142 candidate-source exclusions, 6
  true mass-window misses, and 14 true encoder/view failures.
- Treat 250 NP identities as exposed-but-non-fit diagnostic evidence only;
  their frozen scores do not enter selection or confirmation.
- The factorial intervals are descriptive and do not support a new arm,
  threshold, or causal claim.
