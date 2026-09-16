# Experiment 001 execution status

Status: **in progress — preflight and acquisition**.

- Last updated UTC: 2026-09-16T15:00:02Z
- Current stage: preflight; local repository initialized on branch `exp/001-data-baseline-20260916`.
- Latest working commit: pending initial protocol/environment commit.
- Data mode: unresolved (full official release preferred; no local data located in the handoff pack).
- GPU-hours consumed / cap: 0 / 12 (no GPU visible from initial command-path check; preflight will record its inventory).
- Incremental disk and download use: 0 GiB / unmeasured; shared filesystem reports 39 TiB free, well above the 15 GiB headroom requirement.
- Running job IDs: not yet queried; Slurm client commands are present.
- Blockers: Kaggle CLI is not currently on `PATH`; credential presence and competition-rule access remain unverified. The pack manifest lists `.gitignore`, but it was absent from the delivered directory; a conservative replacement was added before raw-data acquisition.
- Next command: `python3 scripts/preflight.py --output manifests/preflight.json`

## Timestamped execution plan (2026-09-16T15:00:02Z)

1. Pin the supplied protocol/configuration and a project-local bootstrap environment; run preflight, inspect Slurm allocation, and record non-sensitive resource facts.
2. Verify current official competition pages, CLI semantics, file listing, scoring behavior, rules/access state, and the water-loss correction. Download only verified official files that fit the 20 GiB transfer and 100 GiB disk caps; otherwise use the protocol fallback without relabeling it as CASMI evidence.
3. Build a manifest-backed data layer: schema inventory, molecule/row/group identity index, official-compatible normalization, peak/adduct audits, source overlap, deterministic cohorts, and R1/R2 exclusion assertions.
4. Implement a resumable local stage runner and consequential integrity tests. Commit scoring/split code before any scored baseline output.
5. Run B0/B1 and the clearly labelled analogue-propagation fallback/reproduction path on 64 development identities, then broaden only when timing and data integrity allow. Measure P0/P1 coverage/pruning/ranking separately.
6. Freeze development choices; run the controlled multiview ablation and one confirmation pass where eligible. Audit FRIGID/MSFlow compatibility, attempting only small inference that remains within dependencies and resource caps.
7. Reconcile the append-only ledger, provenance manifests, aggregate tables, reports, and a final reproducibility check; commit the completed handoff.

## Stage checklist

- [x] Read protocol and inspect repository state (context-document extraction pending)
- [ ] Commit protocol, configuration and environment choice
- [ ] Verify credentials/access and list actual files
- [ ] Acquire/hash/validate data or record fallback
- [ ] Build identity index and audit sources/ions/energy
- [ ] Validate scorer, exclusions and frozen cohorts
- [ ] Run baseline smoke profile, then required diagnostics
- [ ] Run controlled multiview comparisons
- [ ] Audit model compatibility and optional inference
- [ ] Freeze selected comparison; evaluate confirmation once
- [ ] Write decision/full reports; verify values and reproducibility
- [ ] Commit final handoff and record remaining work

## Resume note

Update with the exact environment activation, working directory, stage command, input manifest, and job-monitoring command. A new agent should resume from here without searching the entire chat history.
