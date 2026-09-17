# Experiment 002 status

- Stage: restricted engineering pilot completed; the full shared 25-channel feature provider, full fit, controlled development comparison, freeze, and confirmation remain pending.
- Preparation source revision: `81e7654` on `exp/001-data-baseline-20260916`; the later handoff commit contains these files. No EXP002 execution revision exists yet.
- User authorization: local/GPU training and inference, environments/downloads/research, necessary private Kaggle artifacts, and direct gated submission already granted on 2026-09-17.
- Scope: existing P1 only; two project-trained 25-feature rankers; fresh identity splits; coverage accounting within ranking evaluation. ChEBI/P2 and new encoder training deferred.
- Inputs: exact paths/hashes in `manifests/exp002/input_snapshot.json`. Deployed COCONUT has 436,389 entries; do not substitute the separate 738,827-row raw/key snapshot.
- Implementation: `casmi_exp002.run` now provides isolated preflight, split, P1 asset, restricted pilot feature, pilot fit, and smoke-evaluation stages. It does not invoke `casmi_exp001.run`. The restricted provider intentionally has only candidate-relative frozen-fingerprint positions populated; it cannot be used for selection, confirmation, packaging, or submission.
- Completed 2026-09-17: rehashed all immutable release/audit inputs; froze 2,048 training / 256 development / 512 confirmation identities after excluding 1,018 old selected query identities; built the fixed P1 catalog with 710,435 deduplicated identities (including exactly 436,389 deployed COCONUT entries); fitted pilot U/H HGB models on 33 naturally supported training identities (522 rows total).
- Restricted 64-query development-smoke result: candidate-answer survival 13/64; MRR@25 raw F 0.05590049, U 0.05556942, H 0.05759783. This is engineering evidence only, not an EXP002 primary result: direct-library, analogue, fragment, actual frozen-encoder inference, R1/R2 construction, and full candidate-provider parity are absent. No model is eligible, confirmation is sealed, and no submission was attempted.
- Jobs started during execution: local CPU pilot feature/fitting only; no Slurm allocation, GPU-hours, downloads, Kaggle notebook runs, datasets, or submissions. The repository-owned suite still passes: 88 tests and 10 subtests.
- Live scheduled work (2026-09-17): GPU job `271108` regenerates train/development frozen-encoder logits with pinned multiview fusion on the available RTX A6000 (8 CPUs, 40 GiB); dependent CPU job `271109` computes complete R1/R2 pilot features; dependent CPU job `271110` fits pilot U/H. The unstarted H100 chain `271099`/`271102`/`271103` was cancelled before any execution because scheduler priority delayed it. Earlier GPU job `271015` completed successfully but its single-view logits are superseded and must not be used for the full experiment.
- Planned execution budget: 12 total GPU-hours including Kaggle attempts, 24 cumulative elapsed local job-hours, 8 CPUs, 48 GiB, one GPU, 25 GiB additional storage, 10 GiB additional downloads; all unspent by scientific execution at handoff.
- Required next work: implement the exact shared v2 feature adapter (library, mass-shifted analogue, fragmentation, and frozen encoder with R1/R2 exclusions), then regenerate nonrestricted pilot features before full training. Do not use the restricted models/results for scientific selection, and do not start P0/P1/P2 coverage work.
- Exact next command: `.uv-analogue/bin/python -m casmi_exp002.run --stage features_pilot --config configs/exp002.yaml` only after replacing the restricted provider with the complete adapter.
- No remote Git backup configured. Preserve the v2 baseline tag and all EXP001 artifacts.

## Handoff validation

- Repository-owned suite: 88 tests and 10 subtests passed in 2.13 seconds using `.venv/bin/python -m pytest -q tests`.
- EXP002 YAML parsed in the model environment; negative counts/weights, fixed feature dimensions, gates, no-P2 scope, private single-submission settings, paths and implementation status passed consistency checks.
- Public asset/provenance hashes and deployed COCONUT shapes checked; immutable release/audit input hashes are inherited from the old manifests and explicitly marked for executor revalidation.
- Original AGENTS.md, EXP001 config/source/tests/scripts, baseline notebooks and data/audit/split manifests are unchanged. Full baseline tag still resolves to ec84871. No new model code or scientific accuracy result is claimed.
