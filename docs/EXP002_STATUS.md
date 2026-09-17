# Experiment 002 status

- Stage: detailed protocol/config/input handoff prepared; executor implementation and all EXP002 model runs are pending.
- Preparation source revision: `81e7654` on `exp/001-data-baseline-20260916`; the later handoff commit contains these files. No EXP002 execution revision exists yet.
- User authorization: local/GPU training and inference, environments/downloads/research, necessary private Kaggle artifacts, and direct gated submission already granted on 2026-09-17.
- Scope: existing P1 only; two project-trained 25-feature rankers; fresh identity splits; coverage accounting within ranking evaluation. ChEBI/P2 and new encoder training deferred.
- Inputs: exact paths/hashes in `manifests/exp002/input_snapshot.json`. Deployed COCONUT has 436,389 entries; do not substitute the separate 738,827-row raw/key snapshot.
- Implementation: `casmi_exp002.run` not yet present. `configs/exp002.yaml` is its required specification, not a runnable EXP001 config.
- Jobs started during handoff preparation: none. EXP002 model fits/inference/submissions: zero. GPU-hours: zero. Dataset/model downloads: zero. Internet documentation and read-only scheduler/asset inspection performed.
- Planned execution budget: 12 total GPU-hours including Kaggle attempts, 24 cumulative elapsed local job-hours, 8 CPUs, 48 GiB, one GPU, 25 GiB additional storage, 10 GiB additional downloads; all unspent by scientific execution at handoff.
- Required next work: read `docs/EXP002_EXECUTION_HANDOFF.md`, create execution branch, verify inputs, implement scoped runner/splits/adapter, then produce the real pilot fit. No separate P0/P1/P2 prerequisite.
- Exact next command: `cat docs/EXP002_EXECUTION_HANDOFF.md` from the repository root.
- No remote Git backup configured. Preserve the v2 baseline tag and all EXP001 artifacts.

## Handoff validation

- Repository-owned suite: 88 tests and 10 subtests passed in 2.13 seconds using `.venv/bin/python -m pytest -q tests`.
- EXP002 YAML parsed in the model environment; negative counts/weights, fixed feature dimensions, gates, no-P2 scope, private single-submission settings, paths and implementation status passed consistency checks.
- Public asset/provenance hashes and deployed COCONUT shapes checked; immutable release/audit input hashes are inherited from the old manifests and explicitly marked for executor revalidation.
- Original AGENTS.md, EXP001 config/source/tests/scripts, baseline notebooks and data/audit/split manifests are unchanged. Full baseline tag still resolves to ec84871. No new model code or scientific accuracy result is claimed.
