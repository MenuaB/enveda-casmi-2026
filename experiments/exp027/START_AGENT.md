# Execute EXP027 — credited-half matcher (headroom probes, proxy, cross-encoder, reorder and gated replacement on A0)

**Work autonomously from start to finish. Never stop to wait for user input.** While Kaggle runs or queues, keep working
locally. If something truly needs the user (a final-pick question, a forum post, a licence decision, the Kaggle quota),
write it in `experiments/exp027/STATUS.md` and continue with everything else.

Read in order:

1. root `AGENTS.md` (working rules) and `docs/HANDOFF_THROUGH_EXP025.md` (the whole record; §8 pitfalls)
2. `experiments/exp026/reports/SHORT_REPORT.md` and `experiments/exp026/DECISIONS.md` (what closed, the reading limit, the
   process rules: replay on a finished run and one full local probe run before any scored push; probes never keep base rows)
3. `docs/EXP026_IDEAS.md` §1.5 and §4 (host eligibility statements; licences)
4. this directory's `PLAN.md` — every rule, gate and threshold is fixed; do not change them after a score is read
5. `experiments/exp026/`: `stage/nc_stage.py`, `stage/nc_rows.py`, `scripts/build_nc.py`, `scripts/replay_nc_cell.py`,
   `scripts/run_local.slurm`, `scripts/decide.py`, `manifests/a6_timing.json` (the stage, builder, replay and timing you
   extend for P-CAT-FWD and the arms)
6. `experiments/exp021/scripts/build_probes.py` and `exp021_probe.py` (mask mechanism, fillers, placeholder-first)
7. `experiments/exp023/stage/detector_features.py` and `reports/SHORT_REPORT.md` (the label-free detector; q .92 →
   displacement .000 on R)
8. `experiments/exp019/scripts/build_bench.py`, `make_bench_inputs.py`, `run_bench_leakage.py`, `realism_probe3.py` (fixture
   format, mounts, leakage tests, spectral twins); `casmi_harness/README.md` (folds, regimes, twins, identity, scorer)
9. `experiments/exp016/arm_b/` (the EXP016 contrastive model's data pipeline and training loop; start the matcher from it)
   and `experiments/exp016/reports/SHORT_REPORT.md` (what it scored and why it failed its gate)
10. `CASMI_Experiment_025/audit/frozen_cells/c35.py`, `c36.py` (how A0 builds its spectral library from the mounted
    train.parquet), `experiments/exp025/reports/A0_DIFF_VS_B0.md` (A0's layers)
11. `docs/FINAL_CANDIDATES.md`, `docs/COMMUNITY_INSIGHTS.md` (CI-038 to CI-043)

## Workspace

Branch `exp/027-credited-half-matcher` in `/mnt/weka/mbedrosian/code/enveda-casmi-2026/wt-exp027` (from
`exp/026-unique-approach-plan` at 00876bc). Stay in it; commit as you go; never `cd` to the main checkout; never bare
`git stash`.

- Large files: `/mnt/weka/mbedrosian/data/enveda-casmi-2026/CASMI_Experiment_027/` (≤ 60 GB; delete intermediates).
- Data: train `CASMI_Experiment_001/raw/release-9423f90ec08b941a/train.parquet`; SHADOW `CASMI_Experiment_018/shadow_v1/`;
  BENCH `CASMI_Experiment_019/bench_v1/`; universe index `CASMI_Experiment_020/universe_idx/`; Mirror runner
  `CASMI_Experiment_020/mirror_pkg/exp020-mirror-v2/`; A0 package `CASMI_Experiment_025/package/a0_final/`; EXP026 run dirs
  and tier flags under `CASMI_Experiment_026/`; MassSpecGym `external_v2/massspecgym/`; DreaMS SSL
  `CASMI_Experiment_016/models/dreams/ssl_model.ckpt`.
- Kaggle: account `menoobedrosian`; CLI `CASMI_Experiment_001/.venv/bin/kaggle`; `kaggle_ops.py` (quota | push | wait |
  submit | submissions) in `experiments/exp026/scripts/`. Kernel slugs = title slugs: `exp027-p-top1`, `exp027-p-cat-fwd`,
  `exp027-p-gate`, `exp027-a0-r`, `exp027-a0-x`, `exp027-a0-rx`, `exp027-a0-mw2`.
- Python: harness / CPU `CASMI_Experiment_015/venv/bin/python` (RDKit 2026.03.3); notebook / forward models / training
  `/home/mbedrosian/code/enveda-casmi-2026/CASMI_Experiment_001/.uv-analogue/bin/python` (add torch-geometric or an
  equivalent to a new venv under `CASMI_Experiment_027/venv` if the GNN needs it; record versions).
- Slurm scripts and their inputs live under the repo or the data tree, never `/tmp` (node-local).

## Order

0. **Day 1.** Build P-TOP1 (post-processing only) and P-CAT-FWD (the NC stage with the PLAN §1 changes) from EXP026's
   builder; unit tests (filler set, no A0 row ever kept, mask counts, fall-back = fillers); replay on a finished EXP026 run
   dir; one full local run of each probe notebook; fast-path proof 4 / 4; push and submit **S1** (read the quota first;
   ≤ 2 GPU sessions). In parallel start Part Q (Q0 pre-checks, fixture builds) and Part M data preparation.
1. **Day 2–3.** Read S1; apply P1–P3 with `scripts/decide.py` (extend EXP026's) → `manifests/decision.json["P"]`. If P1
   fires, stop Part M, write the report and `FINAL_CANDIDATES.md`, run Part F only.
2. **Week 1.** Part Q: Q0 → Q1 / Q2 / Q3 fixtures → Q6 leakage tests → Q4 runs → Q5 profile and acceptance
   (`reports/PROXY_PROFILE.md`). Part F: MIRROR-W2 on A0 with weight-0 parity; one submission when a slot is free.
3. **Weeks 2–3.** Part M: data (M1, M2) → M-A and M-B runs → M4 evaluation → G-R / G-X read once →
   `manifests/decision.json["M"]`, `reports/MATCHER.md`. ≤ 4 runs, ≤ 24 h each, ≤ 2 H100s.
4. **Week 4.** Part I: Arm R cell; detector fit and `manifests/detector.json`; P-GATE; rehearsals I6; **S2** then **S3**;
   apply S-adopt.
5. Write `reports/SHORT_REPORT.md`, `manifests/result.json`; update `docs/FINAL_CANDIDATES.md`, `docs/STATUS.md`,
   `docs/COMMUNITY_INSIGHTS.md` (CI-044), `EXPERIMENTS.md`. Keep `STATUS.md` current throughout. Commit before every scored
   run and record the SHA in the receipt.

## Rules

- A0 is untouched upstream; EXP027 adds cells after A0's last cell and probe constants. Stage off = A0 byte-identical.
- Probes never keep A0 rows outside their definition; a probe's fall-back is fillers (reads .000). Arms may fall back to A0
  rows per molecule and must count it in the receipt.
- Arm R reorders A0's 25 only (set asserted). Arm X replaces rows only where the detector flags, at the operating point
  fixed in `manifests/detector.json` before P-GATE, and only if P-GATE ≤ .004.
- No reciprocal-rank fusion of new candidates into unflagged rows. No PubChem-only candidates. CAT tier only.
- Labels: training and scoring only; the proxy never trains, early-stops or selects a model; nothing is tuned to pass Q5.
- Decision rules, gates, weights (w chosen once on CAT2), operating points and probe definitions are fixed before any score;
  one implementation repair per failure mode; no score-based retries; variants never become the base.
- Never use the visible test IDs or structures as predictions. No NIST. Record every asset's licence; nothing from the v4g
  bundle, the FPNet logits or the sanpier model enters the matcher.
- Kaggle: fast-path commits; read the quota before every push; ≤ 5 submissions a day; ≤ 2 GPU sessions at once; hidden
  run < 9 h on a T4 with ~29 GB RAM; placeholder `submission.csv` written before any stage; file size and receipt checks.
- Slurm: CPU on `research_cpu`; GPU on `research` only with explicit `--gres=gpu:h100:N` (N ≤ 2 here, never more than 4);
  never `research8`; never RTX A6000; never cancel others' jobs. ≤ 60 GB disk.
- Never post to the forum, create or merge a team, change accounts, or select final picks.
- Report plainly, with denominators. A negative result is a result.

## What done looks like

- S1 scores with H_in and H_out, the P-rules applied in `manifests/decision.json`.
- `reports/PROXY_PROFILE.md` with the acceptance reading and the leakage map.
- `reports/MATCHER.md`: data manifest, folds, model, runs, harness and proxy tables, G-R / G-X readings, licences,
  checkpoint hashes.
- If the gates passed: P-GATE, Arm R and Arm X public scores with receipts and SHAs; S-adopt applied.
- `reports/SHORT_REPORT.md` (verdict first), `manifests/result.json`, `docs/FINAL_CANDIDATES.md` with robust / aggressive
  picks and the compliance note, and the recommendation for what follows (compliant base from the matcher and the proxy;
  or the user's three options if Part P stopped the experiment).
