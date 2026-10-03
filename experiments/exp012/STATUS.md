# EXP012 status

- 2026-10-03: designed, not executed. Primary: pinned public Wang v29;
  fallback: pinned public .409 source for source-specific integration failure.
- All 14 declared asset metadata/file lists accessible; 15,370,477,622 listed
  bytes. Selected documentation/manifests downloaded; no bulk model acquisition.
- Remaining: verify binary content/runtime compatibility and complete the private
  scored reproduction. No observed acquisition access blocker.
- No inference, fit, GPU jobs, uploads or submissions; running jobs: none.
- Local GPU budget 12 hours, Kaggle 24 allocation-hours, both unspent. Planning
  used only source/metadata reads; exact local audit bytes are in the asset manifest.
- Champion remains EXP009 G .357. EXP010 .294 and EXP011 .297 stay closed.
- Next on execution invocation: `cat experiments/exp012/START_AGENT.md`.
- Latest design commit: `git log -1 --oneline -- experiments/exp012`.
- Local Git only; no remote backup configured. Two old untracked Slurm logs
  are unrelated and remain untouched.

- 2026-10-03 execution started on branch `exp/012-reproduction-design-20261003`.
  The pinned source hash still matches `092249f5...237f`; no predictive outcome
  has been examined. Current Kaggle limits are five submissions today and six
  GPU-hours through the 2026-10-10 quota refresh. The competition remains open
  and notebook-only.
- Built primary P with deployment-only repairs: exact dataset routing, one
  full-input path, eight-worker/thread caps, fatal component health checks and
  strict output validation. The visible fingerprint, 12-query truncation and
  short ICEBERG budget are absent. Seven focused deployment tests pass,
  including an exit-zero/all-null simulator fixture.
- The 14 current dataset versions are pinned in `manifests/preflight.json` and
  are downloading to the private EXP012 cache for binary audit and local H100
  smoke/stress/full rehearsal. Kaggle GPU quota remains unspent.
- Exact next command after acquisition:
  `python experiments/exp012/scripts/audit_assets.py` (then run smoke/stress).

- Binary audit complete: all 216 declared files / 15,370,477,622 bytes match
  dataset listings; four upstream manifests verify. Popularity shapes are
  105,875,489 tier rows and 710,701 pool rows, with 32 fixed structure/key/count
  samples checked for each store. Packaged GLACIER has all 264 tensors exactly
  equal to G's pinned MSG checkpoint and 41 common hyperparameters equal.
- Deterministic 16 regular + 16 metadata-stress inputs, a reordered replay and
  the full 400-molecule interface are prepared without labels. The local main
  environment has RDKit 2026.03.3, torch 2.11.0+cu128 and LightGBM 4.6.0;
  forward packages retain their isolated RDKit 2025.03.6 site.
- Exact next command: `sbatch experiments/exp012/scripts/local_validation.slurm`.
