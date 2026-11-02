# Execute EXP028 — de novo generation on A0 (FRIGID-style generator trained on our spectra; exact probe; insertion where A0 is weak)

**Work autonomously from start to finish. Never stop to wait for user input.** Every decision point has a fixed answer
in `PLAN.md`; apply it and continue. If something would normally need the user (a licence surprise, a final-pick
question, the Kaggle account), write the fact and the rule you applied in `experiments/exp028/STATUS.md` and go on.
While GPU jobs or Kaggle runs are in flight, keep working on the next part.

Read in order:

1. root `AGENTS.md` (working rules) and `docs/HANDOFF_THROUGH_EXP025.md` §8 (pitfalls)
2. `experiments/exp023/reports/SHORT_REPORT.md` and `CLASS3_PROFILE.md` (what edit-based generation reached, the probe
   design, the round-1 memory failure, the T4 stage test)
3. `experiments/exp027/PLAN.md` §1–§2 and `DECISIONS.md` 11, 21, 23, 24 (the probes' reading rules, the proxy sets ABS
   and NPX, the exclusion defect and the file-based leakage check), `experiments/exp027/STATUS.md` (what EXP027 is doing
   right now; its jobs and Kaggle calendar)
4. this directory's `PLAN.md` — every rule, gate and threshold is fixed; do not change them after a score is read
5. `docs/EXP026_IDEAS.md` §4 (licence register and the host's eligibility statements) and `docs/COMMUNITY_INSIGHTS.md`
   CI-020, CI-038
6. FRIGID on disk: `external_v2/code/FRIGID/README.md` (architecture, checkpoints, usage, results), `configs/
   spec2mol_benchmark_msg.yaml`, `configs/fp2mol_pretraining.yaml`, `scripts/benchmark_spec2mol.py`,
   `scripts/spec2mol_scaling.py`, `scripts/train.py`, `src/mist/utils/spectra_utils.py` (`assign_subforms`), `token_models/
   README.md`, `env/` (patches for ms-pred)
7. `experiments/exp027/scripts/build_probe.py`, `replay_probe_cell.py`, `run_local.slurm`, `decide.py`,
   `validate_fastpath_proof.py`, `stage/probe_rows.py` (the probe builder, replay, local run, fast-path proof, fillers and
   row writer you extend); `experiments/exp027/matcher/build_manifest.py`, `leak_probe.py` (file-based leakage check)
8. `experiments/exp023/stage/gen_stage.py`, `genlib.py` (`official_key`, `KeySet`, `novel_keys`, `UniverseView`,
   `novelty_pass`: the novelty filter and key utilities), `mf_stage.py` (formula hypotheses, spectrum items),
   `detector_features.py` (the label-free detector), `kaggle_stage_test/stage_test.py`
9. `experiments/exp021/scripts/build_probes.py`, `exp021_probe.py` (mask mechanism, fillers, placeholder-first)
10. `casmi_harness/README.md`, `identity.py`, `design.py` (official key, scaffolds, folds, twins)
11. `docs/FINAL_CANDIDATES.md`

## Workspace

Branch `exp/028-denovo-generation` in `/mnt/weka/mbedrosian/code/enveda-casmi-2026/wt-exp028` (from
`exp/027-credited-half-matcher` at f879767). Stay in it; commit as you go; never `cd` to the main checkout or to
`wt-exp027`; never bare `git stash`.

- Large files: `/mnt/weka/mbedrosian/data/enveda-casmi-2026/CASMI_Experiment_028/` (≤ 40 GB; delete intermediates).
- Data: train `CASMI_Experiment_001/raw/release-9423f90ec08b941a/train.parquet`; EXP027 proxy sets
  `CASMI_Experiment_027/proxy/{cat2abs,npx}/` (`labels.parquet`, `strata.parquet` with `set` ∈ {CAT2, ABS, NPX},
  `test.parquet` with the spectra) and `proxy/exclusion_keys.json`; universe index `CASMI_Experiment_020/universe_idx/`;
  EXP015 universe `CASMI_Experiment_015/universe_v1/`; MassSpecGym `external_v2/massspecgym/MassSpecGym1.5.tsv`;
  COCONUT / LOTUS / NPAtlas under `external_v2/`; FRIGID, ms-pred, DreaMS code under `external_v2/code/`; A0 package
  `CASMI_Experiment_025/package/a0_final/`; EXP027 run dirs `CASMI_Experiment_027/runs/` (`full48_pcf` has a dump).
- Kaggle: account `menoobedrosian`; CLI `CASMI_Experiment_001/.venv/bin/kaggle`; `kaggle_ops.py` (quota | push | wait |
  submit | submissions) in `experiments/exp027/scripts/`. Kernel slugs = title slugs: `exp028-t4-test` (stage test, no
  submission), `exp028-p-gen`, `exp028-p-gate` (only if EXP027's is not read by Nov 28), `exp028-a0-g`. Private dataset
  `exp028-gen-assets`.
- Python: harness / CPU `CASMI_Experiment_015/venv/bin/python` (RDKit 2026.03.3); a new venv `CASMI_Experiment_028/venv`
  for FRIGID (torch 2.6.0, lightning 2.5.1, safe-mol 0.1.13, ms-pred at e446eeb with FRIGID's patch); Kaggle CLI
  `CASMI_Experiment_001/.venv/bin/kaggle`. Record versions in `manifests/env.json`.
- Slurm: CPU on `research_cpu`; GPU on `research` only with explicit `--gres=gpu:h100:N` (N ≤ 2; EXP028 ≤ 2 at once;
  EXP027 + EXP028 ≤ 4: count with `squeue -u mbedrosian -t RUNNING,PENDING -o "%j %b"` before every sbatch); never
  `research8`; never RTX A6000; never cancel others' jobs. Scripts and inputs under the repo or the data tree, never `/tmp`.

## Order

0. **Day 1 (Nov 3).** Environment (A1); assets downloaded, hashed, licences recorded, eligibility rule applied (A2: if the
   FRIGID weights are not open or not downloadable, write the decision and switch to G-B from scratch); exclusions and the
   file-based leakage check with its failing fixture (A3); evaluation sets (A4); corpus build started (A5, CPU). Commit.
1. **Day 1–3.** A6a sanity run on G-MSG when a GPU slot is free (within 3 points of 16.09 % top-1); A6b Kaggle T4 stage
   test → `manifests/t4_timing.json` and the C2 budget settings written in `DECISIONS.md`. Subformula assignment for
   train.parquet + MassSpecGym on `research_cpu` (≤ 8 workers per job, several jobs).
2. **Nov 6–13.** B1 MIST-ours (one run, ≤ 30 H100-h; repeat once only on divergence); B2 / B3 decoders; B4 evaluation on
   G-HOLD → B6 selection → one read of G-ABS / G-NPX / G-MSG → **G1** → `manifests/decision.json["G1"]`,
   `reports/GENERATOR.md`. If G1 fails: write `reports/SHORT_REPORT.md`, update the docs (step 5) and stop; no Kaggle action.
3. **Nov 13–19.** Part C: stage code (`stage/gen028_stage.py`, novelty filter, row writer), the probe notebook from
   `build_probe.py`, rehearsals C3 in full, private dataset upload, **P-GEN** push and submit (read the quota and the
   running kernels first; §7). Read H_gen → `scripts/decide.py` → `manifests/decision.json["P"]`.
4. **Nov 22 – Dec 3.** Part D only if H_gen ≥ .015: merge `exp/027-credited-half-matcher` for the detector file and the
   P-GATE reading (or submit `exp028-p-gate` if not read by Nov 28); f_min fixed on G-NPX; Arm G cell; rehearsals D3;
   push and submit **Arm G**; apply D4.
5. Write `reports/SHORT_REPORT.md`, `manifests/result.json`; update `docs/FINAL_CANDIDATES.md`, `docs/STATUS.md`,
   `docs/COMMUNITY_INSIGHTS.md` (CI-045), `EXPERIMENTS.md`. Keep `STATUS.md` current throughout. Commit before every
   scored run and record the SHA in the receipt.

## Rules

- A0 is untouched upstream; EXP028 adds cells after A0's last cell. Stage off = A0 byte-identical on the 48-slice.
- P-GEN never keeps an A0 row; its fall-back is fillers (reads .000). Arm G replaces slots only on detector-flagged
  molecules, only with candidates at frequency ≥ f_min, and only if P-GATE ≤ .004; unflagged molecules keep A0's 25.
- Generated rows must be novel: official key not in the universe index, not among A0's 25, not among the engine rows.
- Labels are for training and scoring only. G-ABS, G-NPX and G-MSG never train, early-stop or select a model; G-HOLD does.
  Nothing is tuned to pass G1. Exclusions are verified from the written files, with a fixture that fails.
- Decision rules, gates, f_min, budgets and probe definitions are fixed before any score; one implementation repair per
  failure mode; no score-based retries; variants never become the base on their own score. Every deviation goes in
  `DECISIONS.md` before the score it concerns.
- Never use the visible test IDs or structures as predictions or as evaluation truths. No NIST data or weights. No SIRIUS /
  CSI:FingerID. Record every asset's licence; flag non-commercial ones; third-party weights only with public training code.
- Kaggle: fast-path commits; quota, running kernels and today's submissions read before every push; ≤ 2 GPU sessions
  across EXP027 and EXP028; ≤ 5 submissions a day across both; hidden run < 9 h on a T4 with ~29 GB RAM; placeholder
  `submission.csv` written before any stage; file size and receipt checks. EXP027 has the Kaggle calendar on Nov 22–24.
- Never post to the forum, create or merge a team, change accounts, buy quota, or select final picks.
- Report plainly, with denominators. A negative result is a result.

## What done looks like

- `manifests/assets_manifest.json`, `exclusions.json`, `leakage.json` (all zero, fixture fails), `env.json`,
  `t4_timing.json`.
- `reports/GENERATOR.md`: data, folds, MIST-ours run, decoders, the evaluation tables (G-HOLD, G-ABS, G-NPX, G-MSG; by
  adduct group; oracle vs hypothesis formulas; novelty-filtered on G-ABS), G1 reading, licences, checkpoint hashes.
- If G1 passed: P-GEN public score with receipt and SHA, H_gen and the C4 rule applied in `manifests/decision.json`.
- If H_gen ≥ .015: the detector's recall on G-ABS, f_min, P-GATE used, Arm G public score with receipt and SHA, D4 applied.
- `reports/SHORT_REPORT.md` (verdict first), `manifests/result.json`, `docs/FINAL_CANDIDATES.md` with robust / aggressive
  picks and the compliance note, and the recommendation for what follows (EXP029 compliant base; or nothing).
