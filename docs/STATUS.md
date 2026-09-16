# Experiment 001 execution status

Status: **in progress — full official-release acquisition and implementation**.

- Last updated UTC: 2026-09-16T15:54:34Z
- Current stage: acquisition; current full `train.parquet` transfer is resumable on private Weka storage.
- Latest working commit: `399c2d6 storage: enforce private Weka project data link`; audit/split code and baseline implementation are pending their next commits.
- Data mode: current full official release; interface files verified, `train.parquet` is 2,841,640,960 bytes and still has its Kaggle partial marker.
- GPU-hours consumed / cap: 0 / 12 (no allocation requested or inference run).
- Incremental disk and download use: 2.65 GiB staged on Weka / 20 GiB transfer cap; 39 TiB Weka free, above the 15 GiB headroom requirement.
- Running job IDs: no Slurm allocation; active Kaggle CLI resume session, with its marker retained until footer/hash validation.
- Blockers: no essential authorization blocker. Completion of the current authoritative file transfer is required before any labeled audit; model inference remains gated by GPU allocation, compatible inputs, and remaining budget.
- Next command: `.venv/bin/python -m casmi_exp001.run --stage acquire --config configs/exp001.yaml --workers 1` after the partial marker is removed.

## Execution update (2026-09-16T15:54:34Z)

- The repository `data` entry is a local symlink to `/mnt/weka/mbedrosian/data/enveda-casmi-2026/CASMI_Experiment_001`; the configured stage runner validates that it is an exact private, project-specific Weka target before every stage. The symlink itself is intentionally ignored because it is user-specific.
- The prior 1.63 GB resumable official train staging directory was moved unchanged to that target. Its interface companions retain SHA-256 values `34c45718efeb03b9d130c7f1ed5a1a72f92c8818479a49d5feef08b5a9f18e04` (submission interface) and `2fa29c4aa06e93b48e0cd6619fd2de3f4e956f0019d242141678b7287f2b43e0` (dummy test).
- The dummy interface schema was inspected only for parser compatibility (1,213 rows; `ms2_mzs`, `ms2_normalized_intensities`, `collision_energy_ev`, and `ionization_mode`). It supplies no labels and has not been used for accuracy, cohort selection, or tuning.

## Timestamped execution plan (2026-09-16T15:00:02Z)

1. Pin the supplied protocol/configuration and a project-local bootstrap environment; run preflight, inspect Slurm allocation, and record non-sensitive resource facts.
2. Verify current official competition pages, CLI semantics, file listing, scoring behavior, rules/access state, and the water-loss correction. Download only verified official files that fit the 20 GiB transfer and 100 GiB disk caps; otherwise use the protocol fallback without relabeling it as CASMI evidence.
3. Build a manifest-backed data layer: schema inventory, molecule/row/group identity index, official-compatible normalization, peak/adduct audits, source overlap, deterministic cohorts, and R1/R2 exclusion assertions.
4. Implement a resumable local stage runner and consequential integrity tests. Commit scoring/split code before any scored baseline output.
5. Run B0/B1 and the clearly labelled analogue-propagation fallback/reproduction path on 64 development identities, then broaden only when timing and data integrity allow. Measure P0/P1 coverage/pruning/ranking separately.
6. Freeze development choices; run the controlled multiview ablation and one confirmation pass where eligible. Audit FRIGID/MSFlow compatibility, attempting only small inference that remains within dependencies and resource caps.
7. Reconcile the append-only ledger, provenance manifests, aggregate tables, reports, and a final reproducibility check; commit the completed handoff.

## Stage checklist

- [x] Read protocol and inspect repository state, including both context documents
- [x] Commit protocol, configuration and environment choice
- [x] Verify credential presence/access and list current official files
- [ ] Acquire/hash/validate data or record fallback
- [ ] Build identity index and audit sources/ions/energy
- [ ] Validate scorer, exclusions and frozen cohorts
- [ ] Run baseline smoke profile, then required diagnostics
- [ ] Run controlled multiview comparisons
- [x] Audit model compatibility; optional inference remains gated and unrun
- [ ] Freeze selected comparison; evaluate confirmation once
- [ ] Write decision/full reports; verify values and reproducibility
- [ ] Commit final handoff and record remaining work

## Resume note

Update with the exact environment activation, working directory, stage command, input manifest, and job-monitoring command. A new agent should resume from here without searching the entire chat history.
