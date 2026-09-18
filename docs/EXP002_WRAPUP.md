# Experiment 002 wrap-up — runtime and deployment parity

Authorized 2026-09-18 by the user: continue the runtime/parity investigation as
Experiment 002 wrap-up, including additional Kaggle submissions to conclude.
This supersedes the original one-submission limit for this extension only.

## Questions and boundaries

1. Why did notebook v7 take 5,976 seconds to write its visible-fixture CSV?
2. Which preprocessing/features differ between local fitting and deployment?
3. Can an accelerated implementation preserve predictions, and can a separately
   identified parity repair improve the frozen model's public result?

Keep the original protocol, model bytes, confirmation results, and v7 notebook
unchanged. The original submission 56326260 is COMPLETE with public MRR 0.265;
the baseline submissions score 0.296 (full) and 0.280 (without analogue evidence).
The previous report's pending status is historical, not current.

Use existing development/dummy fixtures for engineering checks. Do not tune on
the opened confirmation cohort, refit on it, or infer hidden answers. Additional
public scores are exploratory wrap-up evidence, not a new clean confirmation.

## Sequence and budget

- Profile the preserved notebook with stage timers on a fixed engineering subset.
- Audit candidate, feature, numerical scorer, and ranking parity separately.
- Make output-preserving performance changes first; require rank-for-rank checks.
- Preregister each scientific variant and its exact artifact hashes before its
  scored run. Infrastructure-only checks use non-submitting notebook runs.
- At most two additional scored submissions in this extension. Check pending
  submissions before retrying; retain failed runs and unfavorable results.
- Reserve at most one local H100 / 8 CPU workers / 48 GiB RAM at once, through
  Slurm. Initial extension caps: 4 local GPU-hours, 12 local job-hours, 4 Kaggle
  GPU-hours, 10 GiB extra artifacts. Do not use the A6000.
- Record actual device, stage durations, visible-fixture output hashes, Kaggle
  version, submission ID/status/public score, and any unresolved parity gaps.

Completion requires a clear speed/accuracy comparison and an explicit statement
of which pipeline is recommended. No new encoder training, catalog expansion,
or broad model search belongs to this wrap-up.
