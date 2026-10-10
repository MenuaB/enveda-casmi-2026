# Execute EXP014 — five attribution probes on the .393 champion

Work in `/mnt/weka/mbedrosian/code/enveda-casmi-2026/CASMI_Experiment_001`.
Read root `AGENTS.md`, then `experiments/exp014/PLAN.md` and `config.json`.
For the base package, read `experiments/exp013/scripts/build_control_deployment.py`
and `experiments/exp013/manifests/deployment_control_build.json`.

The user authorizes five competition submissions today (2026-10-06), one per
probe, plus one repair if a probe errors during scoring for an implementation
reason. Goal: get all five submitted today. Keep the work proportionate: this
is post-processing on a pipeline that has already scored, not a new system.

## Steps

1. **Branch.** Work on `exp/014-attribution-probes-20261006` (the design was
   committed there).

2. **TRAIN key set.** Canonicalize every unique `train.parquet` SMILES with
   `chem.score_key` logic under RDKit 2026.03.3 (`.venv` has it), eight
   workers. Reuse an existing identity cache only if it was built with the
   same tautomer-canonical InChIKey14 and RDKit version. Save as a sorted
   newline file or `.npy` under the EXP014 artifact root, and record count and
   SHA-256 in `manifests/assets.json`.

3. **Provenance capture.** Find where the P arm's final list is frozen in the
   scientific notebook (P is snapshotted before E replays). Capture, for each
   molecule from the P arm: `lib_max`, the set of generated keys
   (`pid == -1`, plus any engine-2 generator), the PubChem-channel candidate
   keys, and the engine-1 pool key set (`P.key`). Do not let E overwrite these.

4. **Probe cell.** Append one cell after the existing control alias cell. It
   reads the final `submission.csv` (P-control), classifies each candidate by
   the class order in PLAN.md, writes `probe_A-TRAIN.csv`, `probe_B-PUBCHEM.csv`,
   `probe_C-GEN.csv`, `probe_D-TOP1.csv`, `probe_E-LIBGATE.csv`, copies
   `probe_<EXP014_PROBE>.csv` to `submission.csv`, and writes
   `exp014_probe_receipt.json` with per-class candidate counts, per-probe row
   counts, the unmasked P-control SHA-256 and the selected probe. Validate:
   one row per sample-submission ID in order, 1–25 guesses per row, valid
   RDKit SMILES.
   No duplicate identities in a row, placeholders included (see PLAN.md).

5. **Fast commit path.** Add an early guard: if `KAGGLE_IS_COMPETITION_RERUN`
   is unset and both the canonical test SHA-256 and the molecule-ID SHA-256
   equal the visible fixture (values are in the EXP012/013 receipts), verify all
   asset hashes, write the locally rehearsed fixture output for the selected
   probe as `submission.csv`, and skip inference. Any other input runs the full
   path. Implement the skip so it ends the run successfully (wrap heavy cells
   in a guard, or another method you have tested); an exception that fails the
   commit is not acceptable. Ship the fixture outputs and TRAIN keys in one
   private dataset, e.g. `menoobedrosian/exp014-probe-assets`.

6. **Tests (official scorer from EXP004's pinned notebook).**
   - Synthetic solutions: A+B+C+OTHER equals the full score exactly; D equals
     top-1 accuracy; E plus its complement equals the full score.
   - No placeholder ever matches, and none collides with a real candidate's
     key in the same row.
   - Classes are disjoint and cover every candidate.
   - Fast-path guard: fixture → fast; altered fixture (one row dropped, IDs
     renamed) → full path; rerun env var set → full path.

7. **Local rehearsal.** One full run on one H100 with
   `KAGGLE_IS_COMPETITION_RERUN=1` (forces the full path) on the visible
   fixture, using the EXP013 local runner/slurm pattern. Check the unmasked
   P-control output matches EXP013's local control output and all five probe
   files pass step 6's partition checks against it. Then one fast-path run to
   confirm it exits successfully and quickly.

8. **Package.** Build five kernels, `menoobedrosian/exp014-probe-a-train` …
   `-e-libgate`, from the same notebook bytes except `EXP014_PROBE`. Reuse the
   EXP013 control `kernel-metadata.json` plus the new private dataset. Byte-diff
   the five notebooks. Commit before pushing.

9. **Kaggle.** Read live quota. Push the five versions. If GPU version creation
   is refused, stop, save the exact error to `manifests/` and `STATUS.md`, and
   tell the user it resumes after 2026-10-10 00:00 UTC. Don't fall back to CPU.
   When each version is COMPLETE, submit it with a message naming the probe.
   Record kernel, version, notebook SHA-256 and submission ID per probe.

10. **Monitor and report.** Hidden scoring took about 4.3 hours per submission
    in EXP013. When all five score or error, write
    `manifests/result.json` and `reports/SHORT_REPORT.md`: the five scores,
    derived OTHER and weak-branch credit, ranks 2–25 credit, and which reading
    in PLAN.md applies. State that scores are rounded public-split values.
    Update `docs/STATUS.md`, `EXPERIMENTS.md`, `docs/DECISIONS.md`. Commit.

## Caps

6 local H100-hours, 1 GPU, 8 workers per job, 5 GiB new private-dataset bytes.
No retraining, no change to any score/threshold/weight/candidate upstream of
the final P-control lists, no extra arms. EXP012 P remains champion regardless
of probe scores.
