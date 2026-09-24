# EXP004 status

Updated 2026-09-24. **Design complete; no implementation or execution yet.**

- User request: preserve community insights separately, including off-track
  ideas, and design several controlled comparisons for EXP004.
- Branch: `exp/004-design-20260924`.
- Source/evidence revision: `e4ba5fa3a58397b3e1205df8b4fb554616c2c55a`.
  This status is included in the subsequent planning commit; get its exact
  revision with `git log -1 --format=%H -- docs/EXP004_PROTOCOL.md`.
- Design: `docs/EXP004_PROTOCOL.md`; planning-only config: `configs/exp004.yaml`.
  No `casmi_exp004` runner exists and the config must not be passed to EXP003.
- Community record: `docs/COMMUNITY_INSIGHTS.md`, 15 stable entries with sources,
  dates, evidence labels, follow-up checks and off-track backlog. `AGENTS.md`
  now requires maintaining/reviewing this record in subsequent work.
- Tracks: D1 candidate-failure taxonomy; D2 paired count sensitivity; M a 2x2
  same-formula-mining/three-agreement-feature comparison with a matched refit.
- Limitations: no untouched test-like NP cohort established; previous NP data
  are diagnostic only; public encoder exposure remains unknown. Official scorer
  source was linked by the host, but bytes/version and executable parity remain
  prerequisites. None of these is concealed by a new random split.
- Jobs launched by this task: none. New fits/predictions/submissions: zero.
  No training data/model downloads; public documentation/API reads only.
- Proposed, unused execution ceilings: 8 local H100 GPU-hours, 32 summed job
  wall-hours, 25 GiB incremental disk, 2 GiB downloads. They are EXP004 planning
  caps, not a reconciliation of historical compute usage. Public extension is
  separate and optional.
- Validation: documentation/config consistency and local links checked; YAML
  parsing and diff whitespace checks are recorded in the planning commit.
  No runtime code was changed, so no new model accuracy or test-suite result is
  claimed. Implementation must run the required project tests before scoring.
- Preserved unrelated untracked files: `slurm-271403.out`, `slurm-271452.out`.
- Git remote: none configured; planning commit is local-only.
- Next command from this repository: `cat docs/EXP004_PROTOCOL.md`.
  Next implementation step: implement S0 official-scorer parity/exposure audit
  and metadata-only feasibility profiling, then resolve and freeze the actual
  run manifest before any new predictive outcome.
