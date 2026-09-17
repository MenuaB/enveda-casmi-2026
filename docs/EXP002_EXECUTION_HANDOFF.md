# Experiment 002 — prompt for the executing agent

Execute the experiment in `EXPERIMENT_002.md` and `configs/exp002.yaml`. The intended result is our own trained spectrum-conditioned reranker on the **existing P1 catalog**, with saved model artifacts, clean local evaluation, and one Kaggle submission if the predefined evidence gate passes. Start training after the minimum split/feature integrity work; do not require the deferred P0/P1/P2 catalog study first.

## Authorization and supersession

The user stated on 2026-09-17: “you have full access to run models on GPUs, do inference, do training, create your own environment, download any models, access research on the internet, and submit to Kaggle directly.” This is authorization to execute the experiment, including its necessary private model/dependency uploads and private notebook runs. Do not ask for these permissions again. Use existing credentials without displaying them; schedule shared compute normally.

Read `AGENTS.md` and preserve it. The user's newer instruction overrides its historical Experiment 001 training/submission boundary for Experiment 002. The ChEBI/P2 plan in `docs/EXP001_STAGE2_PLAN.md` is superseded as the immediate next experiment. No public publication or remote push is requested. Submit at most one scored scientific change, after local gates; infrastructure notebook runs do not count as submissions and must not be submitted.

## Read first

1. `AGENTS.md`
2. `EXPERIMENT_002.md` — complete protocol, metrics, gates, failure handling and packaging
3. `configs/exp002.yaml` — exact defaults and required new runner interface
4. `manifests/exp002/input_snapshot.json` — verified/pinned input paths, hashes, environment and reuse map
5. `docs/EXP001_HANDOFF_20260917.md` and `docs/KAGGLE_SUBMISSION_RUNBOOK.md`
6. `docs/EXP002_STATUS.md`

## Existing state

- Code repository: `/mnt/weka/mbedrosian/code/enveda-casmi-2026/CASMI_Experiment_001`; do not create a nested repository.
- Planning was prepared on `exp/001-data-baseline-20260916`. Create a new execution branch from the committed handoff. No training has been performed for EXP002 and no new runner exists yet.
- Preserve full baseline `ec8487169405a226242fd7a3b99eaa34fe92347c`, tag `exp001-full-baseline-v2-ec84871`. Current `kaggle_submission/` is v5 without analogue search; use a new `kaggle_submission_exp002/` directory.
- Full public score 0.296, no COCONUT 0.153, no analogue 0.280. These are historical public results, not private-generalization evidence.
- Existing data symlink points to `/mnt/weka/mbedrosian/data/enveda-casmi-2026/CASMI_Experiment_001`. Write all new bulky data/models to sibling `CASMI_Experiment_002`; reuse source inputs read-only.
- `.uv-analogue/bin/python` has the working model stack (Python 3.12.3/Torch 2.11.0+cu128/RDKit 2026.03.3/sklearn 1.9.1). It lacks pytest and Kaggle. `.venv/bin/kaggle` works as the CLI. Existing freezes are recorded in the snapshot.
- Slurm `research` H100 and `research_cpu` partitions were visible during preparation. Recheck availability. Request at most one GPU, 8 CPUs, 48 GiB. Do not occupy a GPU for HGB or CPU analogue work.
- No Git remote is configured; local commits do not establish remote backup.

## First commands — these exist now

```bash
cd /mnt/weka/mbedrosian/code/enveda-casmi-2026/CASMI_Experiment_001
git status --short --branch
cat AGENTS.md EXPERIMENT_002.md configs/exp002.yaml
cat manifests/exp002/input_snapshot.json docs/EXP002_STATUS.md
git show --no-patch exp001-full-baseline-v2-ec84871

# Use a unique suffix if this execution branch already exists; do not reset it.
git switch -c exp/002-p1-ranker-20260917

sinfo -h -o '%P %a %l %D %G'
.uv-analogue/bin/python -c 'import torch,rdkit,sklearn; print(torch.__version__,rdkit.__version__,sklearn.__version__)'
.venv/bin/kaggle competitions submit --help
.venv/bin/kaggle kernels push --help
.venv/bin/python -m pytest -q tests
```

No secret/environment-variable dump is needed. Bare pytest may collect optional third-party FRIGID tests and fail on missing torch in the audit environment; repository-owned tests are the relevant existing scope. Install pytest in an isolated model environment for new EXP002 tests as needed.

## Execute in this order

1. Validate/pin reused inputs, create EXP002 artifact namespaces and environment record. Implement `casmi_exp002.run` and a scoped validator. **Do not pass exp002.yaml into casmi_exp001.run**: its validator forbids training/submission and its stage outputs are EXP001-specific.
2. Freeze fresh 2,048 train / 256 development / 512 confirmation identities, excluding old selected/fitted/manual query identities. Pilot uses 128 training identities; smoke uses 64 development identities. Confirmation remains sealed.
3. Adapt v2 into a shared label-free feature provider. Normalize identities correctly; enforce R1/R2 source/content/fold exclusions. Preserve the actual deployed 436,389-entry COCONUT asset rather than substituting the larger coverage-study resource. Keep candidate lists identical across models.
4. Compute a small real feature pilot and save pilot U/H models early. Then compute resumable full training features and fit the fixed 25-feature uniform/hard-negative rankers. GPU is useful for the frozen encoder; HGB fits on CPU. No P2 acquisition, encoder fine-tuning, or architecture search is required.
5. Evaluate raw fingerprint F, author-derived A, and project U/H on development. Log coverage, conditional ranking, failures and costs from the same run. Freeze one eligible U/H model or finish with a negative result and untouched confirmation.
6. Evaluate the frozen selection once on confirmation. Apply all scientific/deployment/R1/runtime gates without relaxation. Serialize and deploy the exact confirmed model; do not refit on confirmation/development afterward.
7. If eligible, prepare private EXP002 model dependencies/notebook, verify offline compatibility and CSV schema, run the exact notebook version, explicitly submit that completed version, and verify the competition submission ID and score. A completed notebook alone is not a submission.
8. Update `docs/EXP002_STATUS.md`, append the EXP002 ledger, save `reports/EXP002_REPORT.md`, validate and commit. Record exact code/asset/model hashes, resource usage, stopped/live jobs and next command.

## Non-negotiable scientific details

- Candidate memberships come from the permitted catalog, never injected labels; candidate-absent queries stay in evaluation with zero credit.
- Training negatives are drawn **after computing candidate-relative features on the full admitted list**. Otherwise training and inference differ.
- Deduplicate by scored identity; emitted SMILES must normalize back to that identity; fingerprints must correspond to the selected representative.
- The public archive has 25 columns; fail on 31-column inputs. Keep `fp_bits.npy` even if experimenting with source toggles in future work.
- Raw release `inchikey14` is not the authoritative exclusion key. Use the audited normalized identity map.
- Fix peak/metadata alignment if empty views are removed. Do not silently omit fragmentation or analogue features in one environment.
- Public model/archive exposure remains unknown; this limits claims but does not block training our own cleanly split ranker.
- `EXPERIMENT_002.md` defines the submission gate and default budgets. A negative result is valid completion. A missing trainer/model or unresolved integrity failure is partial work, not a completed training experiment.

The next agent should execute this protocol, not write another planning document in place of the first real fit.
