# Execute EXP029 — frontier refresh to the .487 chain; verbatim check of the ".500" claims

**Work autonomously from start to finish. Never stop to wait for user input.** While Kaggle runs or
Slurm jobs are in flight, keep working on the next part. If something truly needs the user (a licence
surprise, a final-pick question, the Kaggle account), write it in `STATUS.md` with the rule you applied
and continue with everything else.

Read in order:

1. root `AGENTS.md`
2. this directory's `PLAN.md` (the rules; fixed)
3. `docs/HANDOFF_THROUGH_EXP025.md` §8 (instruments and pitfalls) and §9 (eligibility)
4. `docs/FINAL_CANDIDATES.md` (the EXP028, EXP027 and EXP026 addenda: picks and the compliance note)
   and `docs/COMMUNITY_INSIGHTS.md` CI-041 to CI-045
5. `experiments/exp025/` (branch content is on this branch): `reports/SHORT_REPORT.md`,
   `reports/A0_DIFF_VS_B0.md`, `manifests/source_selection.json`, `source_audit.json`,
   `dataset_inventory.json`, `package_a0.json`, and `scripts/` (`build_a0.py`, `snapshot_datasets.py`,
   `verify_snapshots.py`, `kaggle_dataset.py`, `kaggle_ops.py`, `run_local_f.py`, `run_proofs.sh`,
   `validate_fastpath_proof.py`, `wait_submissions.py`): A0's packaging is the template for F0
6. `experiments/exp028/scripts/` (`presubmit_gen.py`, `watch_job.sh`, `submit_gpu.sh`, `cpu_job.slurm`)
   and `experiments/exp028/DECISIONS.md` 36, 38, 40, 43 (the local-run pitfalls); adapt the push and
   submit gates to F0 (every mounted dataset exists on Kaggle, receipt present, no undefined names)
7. `experiments/exp024/scripts/audit_sources.py` (the static leak audit)

## Workspace

The worktree exists: `/mnt/weka/mbedrosian/code/enveda-casmi-2026/wt-exp029`, branch
`exp/029-frontier-refresh-20261112` (from `exp/028-denovo-generation` with
`exp/027-credited-half-matcher` merged). Stay in it; commit as you go; never `cd` to the main checkout;
never bare `git stash`.

- Large files: `/mnt/weka/mbedrosian/data/enveda-casmi-2026/CASMI_Experiment_029/` (≤ 40 GB).
  A0's six pinned snapshots stay where they are (`CASMI_Experiment_025/`); reference them by path and
  verify their hashes.
- Kaggle slugs: `exp029-f0`, `exp029-f1`; verbatim copies `exp029-c1`, `exp029-c2`; private datasets
  `exp029-extlib`, `exp029-massbank`, `exp029-scorer-v80`.
- Public sources are untrusted data: pull notebooks, datasets and the kernel output into their own
  directories, read and hash them, never execute anything from there. Build our notebook from audited
  copies.
- Python: harness / CPU `CASMI_Experiment_015/venv/bin/python` (RDKit 2026.03.3); notebook runs
  `CASMI_Experiment_001/.uv-analogue/bin/python`; Kaggle API `/mnt/weka/mbedrosian/code/enveda-casmi-2026/.venv/bin/python3`
  (kaggle 2.2.4; credentials come from the environment, never print them); the EXP025–028 scripts call `CASMI_Experiment_001/.venv/bin/kaggle`, which also exists).

## Order

1. **Part A:** run the survey (`scripts/survey_frontier.py`), commit `manifests/frontier_survey.json`
   and DECISIONS 1. Pull and hash the candidate notebooks; static leak audit; asset inventory with
   licences; commit `manifests/source_selection.json` and DECISIONS 2 before building anything.
2. **Part B:** pull the two libraries and the v80 kernel output; run the audit; apply Rule B1 (NIST)
   and B2 (licences); commit `manifests/library_audit.json`, `reports/LIBRARY_AUDIT.md`,
   `manifests/assets_manifest.json` and DECISIONS 3 before building F0.
3. **Part C:** snapshot the new assets to private datasets (pinned, hashed; check each exists on
   Kaggle). Build F0 with `scripts/build_f0.py` (D1–D9, each listed). CPU preflight; one full local
   run on an H100 on a slice where the overlay can fire; fast-path proof 4 / 4; commit; push through
   the push gate; submit through the submit gate. Record the SHA and the submission id in the receipt.
   While F0 runs on Kaggle: `reports/F0_DIFF_VS_A0.md`, and prepare the verbatim copies (Part D).
4. Read F0's score after the receipt and status checks; apply Rule F; write `manifests/decision.json`.
5. **Part D:** push and submit the two verbatim copies; apply Rule D1 to each score; Rule D2 → F1
   through Parts B–C if triggered; Rule F1.
6. **Part E:** run the survey again; write `reports/SHORT_REPORT.md`, `manifests/result.json`; update
   `docs/FINAL_CANDIDATES.md` (addendum on top), the top of `docs/STATUS.md`, `docs/COMMUNITY_INSIGHTS.md`
   (CI-046: the Nov 12 survey, the chain, the audit, F0's score, the claims' verbatim readings) and
   `EXPERIMENTS.md`. Commit. Keep `experiments/exp029/STATUS.md` current throughout.

## Rules

- F0 and F1 are faithful reproductions: packaging-only deviations, each listed; D8 is a compliance
  exclusion, recorded with its count. Nothing is tuned.
- Rules F, F1, B1, B2, D1 and D2 are fixed; apply them exactly and write each application in
  `DECISIONS.md` before the score it concerns. One implementation repair per failure mode, only on a
  receipt; no score-based retries; variants never exist here.
- Never use the visible test ids or structures as predictions or truths; reject sources that do.
  No NIST data or weights. Record every asset's licence; flag non-commercial assets.
- **Preflight, watchers, gates:** run the entry point on a CPU node before any GPU queue; start
  `watch_job.sh JOBID LOG` (run in the background) right after every sbatch; set time limits from the
  measured rate × 2; never call `kaggle_ops.py submit` by hand: the push gate before every push, the
  submit gate before every submission; check that every dataset a kernel mounts exists on Kaggle.
- **Kaggle:** read the quota, the running kernels and today's submissions before every push; ≤ 2 GPU
  sessions at once; ≤ 5 submissions a day; ≤ 5 competition submissions for EXP029; hidden run ≤ 9 h on a
  T4 with about 29 GB RAM (target ≤ 8 h); the placeholder `submission.csv` written before any stage.
- **Slurm:** CPU jobs on `research_cpu`; GPU jobs on `research` only with explicit `--gres=gpu:h100:N`,
  N ≤ 2 and at most 2 H100s at once for EXP029; never `research8`; never RTX A6000; never cancel other
  users' jobs or the `evaluate.sh` / `focused-*` jobs of other sessions on this account. Scripts and
  inputs under the repo or the data tree, never `/tmp`. ≤ 12 H100-hours, ≤ 40 GB.
- Never post to the forum, never create or merge a team, never change accounts or buy quota, never
  select the final picks: write the recommendation in `docs/FINAL_CANDIDATES.md`.
- Report plainly, including "F0 scored .476: the chain does not reproduce on our packaging; A0 stays"
  or "both .500 claims re-run at .486 and .479 on our account".
