# Experiment directory map

Review entry point: [problem, data, community and full EXP001–013 handoff](docs/RESEARCH_HANDOFF_THROUGH_EXP013.md).

Project overview: [results and current state through EXP013](reports/PROJECT_SUMMARY_THROUGH_EXP013.md).
Current: EXP018 G1 .439 (kernel exp018-g1 v1) is the champion base; EXP017 F3 .434; F1 .433; EXP012 P .393 and EXP009 G .357 preserved.
EXP010 .294 and EXP011 .297 remain closed.
EXP013 P-control .393 / exhaustive E .393 is scored and closed without promotion.
Chapter 1 closes with EXP014; current working rules are in [AGENTS.md](AGENTS.md).

The current Git project root is
`/mnt/weka/mbedrosian/code/enveda-casmi-2026/CASMI_Experiment_001`.
Its historical directory name does not mean all subsequent work belongs to
EXP001. Do not relocate `.git`, environments, old results, or pinned assets just
to rename the project. New experiments live under `experiments/expNNN/` here.

| Experiment | Entry point | Layout |
| --- | --- | --- |
| EXP001 | `EXPERIMENT_001.md` | Historical root package/config/docs layout |
| EXP002 | `EXPERIMENT_002.md` | Historical `casmi_exp002/`, `configs/exp002.yaml`, `docs/EXP002*` |
| EXP003 | `reports/EXP003_REPORT.md` | Historical `casmi_exp003/`, `configs/exp003.yaml`, `docs/EXP003*` |
| EXP004 | [Completed report](experiments/exp004/reports/SHORT_REPORT.md) | [Contained experiment directory](experiments/exp004/README.md) |
| EXP005 | [Completed report: neither router passed](experiments/exp005/reports/SHORT_REPORT.md) | [Contained experiment directory](experiments/exp005/README.md) |
| EXP006 | [Completed baseline audit](experiments/exp006/reports/SHORT_REPORT.md) | [Analysis and reporting caveats](experiments/exp007/reports/EXP006_REVIEW.md) |
| EXP007 | Unexecuted; superseded as the next priority | [Preserved multiview plan](experiments/exp007/README.md) |
| EXP008 | [Completed: new public best .341](experiments/exp008/reports/SHORT_REPORT.md) | [Working baseline](experiments/exp008/manifests/champion.json) |
| EXP009 | [Completed: pretrained GLACIER wins at .357](experiments/exp009/reports/SHORT_REPORT.md) | [Preserved previous champion](experiments/exp009/manifests/champion.json) |
| EXP010 | [Closed: corrected C .294, retain G .357](experiments/exp010/correction_v1/REPORT.md) | [Preserved original plan](experiments/exp010/PLAN.md) |
| EXP011 | [Closed: MIST .297; retain G .357](experiments/exp011/reports/RESULT_REVIEW_20261003.md) | [Execution report](experiments/exp011/reports/SHORT_REPORT.md) |
| EXP012 | [Completed: P .393, new champion](experiments/exp012/reports/RESULT_REVIEW_20261004.md) | [Scored artifact](experiments/exp012/manifests/champion.json) |
| EXP013 | [Completed: exhaustive E .393 ties P-control .393](experiments/exp013/reports/SHORT_REPORT.md) | [Result manifests](experiments/exp013/manifests/result.json) |
| EXP014 | [Partial: A-TRAIN .126; B-E rejected at scoring](experiments/exp014/reports/SHORT_REPORT.md) | [Plan](experiments/exp014/PLAN.md) |
| EXP017 | [Complete: F1 .433, F3 .434 adopted](experiments/exp017/reports/SHORT_REPORT.md) | [Result manifest](experiments/exp017/manifests/result.json) |
| EXP018 | [Complete: SHADOW fails calibration; G1 .439 adopted, G2 (join) .423 not](experiments/exp018/reports/SHORT_REPORT.md) | [Result manifest](experiments/exp018/manifests/result.json) |

Keep root-level `AGENTS.md`, this index, and shared/master plans at project
scope. `docs/COMMUNITY_INSIGHTS.md` is the cross-experiment research memory;
`docs/SOURCE_LOG.md` preserves source history. Shared reusable code and pinned
legacy assets stay in place and are imported/referenced rather than copied.

Within each new experiment, keep its protocol, execution handoff, configuration,
Python package, thin launchers, tests, status, decisions, compact manifests,
aggregate tables, reports and notebook source together. Runtime logs, model
weights, raw data and row-level predictions are ignored and recorded by hash.
Large private artifacts remain under the corresponding dedicated Weka data
directory; a local ignored `data` symlink is optional, not a second dataset copy.

Do not rewrite historical run paths or commit SHAs. EXP004 planning documents
moved in Git from `docs/EXP004_PROTOCOL.md`, `docs/EXP004_STATUS.md`, and
`configs/exp004.yaml` to `experiments/exp004/`. The old Markdown paths are short
pointers; there is only one canonical EXP004 YAML. Future EXP005/EXP006 should
follow this directory convention without another legacy migration.

## EXP015 (chapter 2): data foundation, harness, baselines, reachability

`experiments/exp015/` (branch `exp/015-foundation-harness-20261007`, tag
`casmi_harness-v1.0`). Shared package `casmi_harness/`; report
`experiments/exp015/reports/SHORT_REPORT.md`; result `experiments/exp015/manifests/result.json`.

## EXP019 (chapter 2): stratified benchmark, robustness audit of G1, our own components

`experiments/exp019/` (branch `exp/019-robust-bench-20261012`, tag `casmi_harness-v1.3`: the host's ten adducts, numeric matching). BENCH v1 (`BENCH_V1.md`), pre-registration
(`PREREG.md`), replay/audit tools (`replay/`), report `reports/SHORT_REPORT.md`, result `manifests/result.json`, candidates `docs/FINAL_CANDIDATES.md`.

## EXP020 (chapter 2): Mirror-first retrieval over the whole same-formula candidate set

`experiments/exp020/` (branch `exp/020-mirror-first-20261013`, from exp/019). Plan `PLAN.md`; report `reports/SHORT_REPORT.md`; result `manifests/result.json`; frozen settings `manifests/frozen_T.json`, `frozen_C_integration.json`;
half-C ledger `manifests/c_ledger.jsonl`; candidates in `docs/FINAL_CANDIDATES.md`. Code: `formula_lib.py`, `scripts/` (formula score, candidates, Mirror scoring, packaging), `mirror_v2/gl_runner.py`, `stage/` (the hidden-run stage), `replay/`.

## EXP021 (chapter 2): measure the hidden set: control + attribution probes on R

`experiments/exp021/` (branch `exp/021-hidden-profile-20261015`, from exp/020 with exp/014's probe code). Plan `PLAN.md`; report `reports/SHORT_REPORT.md`; analysis `reports/HIDDEN_PROFILE.md`; result `manifests/result.json`;
decision thresholds `decision_rules.json` (fixed before any score was read). Control (EXP020 FP1 notebook with the stage off) scored .439 = R; eight masked probes partition R's .439 (TRAIN .146, PUBCHEM .036, OTHER .241, GEN .015; top-1 .401; weak band .294; core adducts .435).
Code: `exp021_probe.py` (classes, masks), `scripts/` (control and probe builders, local inputs, RAM-sampling runner, BENCH closure scorer, Part C numbers), `tests/`.


## EXP022 (chapter 2): deep probes to split R's zero-credit molecules

`experiments/exp022/` (branch `exp/022-deep-probes-20261020`, from exp/021). Plan `PLAN.md`; report `reports/SHORT_REPORT.md`; analysis `reports/DEEP_PROFILE.md`; BENCH profile `reports/PART_B_BENCH.md`;
result `manifests/result.json`; rules `decision_rules.json` (fixed before any probe was built). Five probes submit only candidates from R's deeper orders with R's final 25 removed: D1 CAT 1-25 .001, D2 CAT 26-50 .000,
D3 GEN .000, D4 PC .002, D5 CAT weak band .000; no rule fires -> EXP023 = new candidates with a no-displacement gate. On BENCH, R lists every LIB/POOL truth, so BENCH has no deep catalogue credit.
Code: `exp022_deep.py` (deep orders, rows, checks), `scripts/` (notebook builder, invariance check, BENCH deep profile, Part D, Kaggle and proof scripts), `tests/`.


## EXP023 (chapter 2): class-3 generation scored by hidden masked probes

`experiments/exp023/` (branch `exp/023-class3-generation-20261021`, from exp/022). Plan `PLAN.md`; status log `STATUS.md`; reports `reports/SHORT_REPORT.md`, `reports/CLASS3_PROFILE.md`, `reports/PART_B_DEV_TABLE.md`; result `manifests/result.json`.
Generators of novel candidates (reverse-edit index from NP databases / pool / train library, forward edits, GA, second edit) run after R in the notebook and are scored by probes that submit only novel candidates: V2/V3 .010, V4/V5 .009, V1 .001; edit-type split generic .009 / decoration .001; label-free detector and displacement probes (.015 at q .85, .000 at q .92); I-TAIL .440; I-GATE .440. R stays the base.
Code: `stage/` (genlib, gen_stage, integrate, detector_features, mf_stage), `scripts/` (notebook builder, dev-set builders, evaluators, Kaggle and proof scripts, detector fit), `tests/` (16 unit tests), `kaggle_stage_test/`.


## EXP024 (chapter 2): base refresh to the public frontier + Mirror adduct coverage

`experiments/exp024/` (branch `exp/024-frontier-refresh-20261026`, from exp/023). Plan `PLAN.md`; brief `START_AGENT.md`; status log `STATUS.md`; report `reports/SHORT_REPORT.md`; BENCH tables `reports/part_c/`; result `manifests/result.json`; source choice `manifests/source_selection.json` (recorded before any score).
B0 = `ahmedberatozer/casmi26-v22-n1-challenger` reproduced with packaging-only deviations: **public .463, new base** (R .439 = fallback). B1 / B2 (EXP016 Mirror in / next to the N1 proxy GLACIER slot of the joint ICEBERG re-rank for no-[M+H]+ molecules) .466 / .467 publicly, +.002 on BENCH with a significant POOL loss on all molecules: not adopted; variants B1W05 / B1W20.
Code: `scripts/build_b0.py` (+ `arms.py`) builds every arm, `audit_sources.py`, `make_inputs.py`, `run_local.slurm`, `part_c.py` / `decide.py` / `fwd_discrimination.py` (BENCH), `replay_overlay.py` / `mirror_offline.py`, `mirror_parity.py`, Kaggle and proof scripts.

## EXP025 (chapter 2): sync to the .477 frontier + fix retrieval for molecules without [M+H]+

`experiments/exp025/` (branch `exp/025-sync-and-noh-retrieval-20261029`, from exp/024). Plan `PLAN.md`; brief `START_AGENT.md`; status log `STATUS.md`; report `reports/SHORT_REPORT.md`; taxonomy `reports/NOH_TAXONOMY.md` (committed before any fix); diff vs B0 `reports/A0_DIFF_VS_B0.md`; result `manifests/result.json`, `manifests/decision.json`; source choice `manifests/source_selection.json` (recorded before any score).
A0 = busyaprime's `lb-0-477-two-0-472-fixes-merged-the-right-way` reproduced with packaging-only deviations: **public .477, new base** (B0 .463 = fallback). NOH third RRF engine for molecules without [M+H]+ (formula-restricted fingerprint + prior; MIR adds the Mirror): passes BENCH half C (+.0192 on NH4_WL + NEG_ONLY) but A0N .468 / A0M .464 / variants A0V1 .471, A0V2 .461 publicly; NOH probe .075: not adopted.
Code: `scripts/build_a0.py` (A0 and arms), `build_b0n.py`, `build_noh_probe.py`, `noh_taxonomy.py`, `noh_lists.py` / `noh_replay.py` / `noh_eval.py` (BENCH replay and ledgered half-C reads), `decide.py` / `make_result.py`, `stage/noh_stage.py`, Kaggle, asset and proof scripts.

## EXP026 (chapter 2): candidate lists for the molecules that earn nothing — no-core-adduct retrieval (NC-RET) and sibling propagation (SIB), probe-gated on A0

`experiments/exp026/` (branch `exp/026-unique-approach-plan`, from exp/025). Ideas and ranking `docs/EXP026_IDEAS.md` (11 approaches, licence register, the host's Oct 27 eligibility statements); plan `PLAN.md` (decision rules fixed before any score); brief `START_AGENT.md`; status `STATUS.md`. Planning diagnostics: `/mnt/weka/mbedrosian/data/enveda-casmi-2026/CASMI_Experiment_026/diag/`.
**Result (2026-11-01): no lever beats A0; A0 (public .477) stays the base, B0 (.463) the fallback.** SHADOW pre-test (`reports/SHADOW_PRETEST.md`): MIR MRR@25 at catalogue set size 100 = .088 (CI .062-.116, n = 264) < .10, so NC-RET was demoted and C / D ran first. DISTINCT fails its BENCH test (dMRR@25 -.0009, `reports/D1_DISTINCT.md`); the SIB network gate fails (best tau .9: BENCH edge precision .393 vs .6, visible connected share .125 vs .10; `reports/SIB_CALIBRATION.md`). NC stage (`stage/nc_stage.py`, `stage/nc_rows.py`, `scripts/build_nc.py`) built from the NOH stage, restricted to catalogue tier CAT; A6 rehearsals pass (500 NC molecules in 1,522 s on an H100, 10.8 GiB, 0 failed open). Hidden probes (public): P-NC-A0 v2 (57856386) .007, P-NC-MIR (57856491) .007, P-NC-FPM (57856767) .007 -> B1 kill fires, NC-RET dead; the first P-NC-A0 (57853274, NameError cell) scored .477 and is not a reading. A0's rows earn .007 (about one public molecule) on the no-core molecules. Reading limit: no hidden file size or receipt, so "earned the same" and "stage fell back" are not separable (no score-based retry). Report `reports/SHORT_REPORT.md`; rules and every deviation `DECISIONS.md` (items 1-29); result `manifests/result.json`; decision `manifests/decision.json`. ~3.6 H100-h, 4 competition submissions. **Next:** EXP027 = MIRROR-W2 on A0, CONSENSUS, XENC (Ideas 5-7).
## EXP027 (chapter 2): the credited half — headroom probes, a hidden-like proxy, and a spectrum-candidate cross-encoder (matcher), gated on A0

`experiments/exp027/` (branch `exp/027-credited-half-matcher`, from exp/026; worktree `wt-exp027`). Plan `PLAN.md` (rules fixed before any score); brief `START_AGENT.md`, `HANDOFF_PROMPT.md`; status `STATUS.md`; every reading and deviation `DECISIONS.md` (items 1-36); reports `reports/SHORT_REPORT.md`, `reports/MATCHER.md`, `reports/PROXY_PROFILE.md`; manifests `manifests/{decision,proxy_leakage,proxy_profile,matcher_manifest,result}.json` plus the validity-check and gate readings.
**Result (2026-11-03): no arm exists; A0 (public .477) stays the base, B0 (.463) the fallback.** Part P: P-TOP1 .440, P-CAT-FWD .013, so H_in .037 and H_out .013, P1 does not fire. Part Q: proxy CAT2 (112 identities, 224 queries) / ABS (59, 97) / NPX (250), accepted as hidden-like (A0 on CAT2 .776, rank-1 share of credit .858, weak band .978, headroom .110), leakage clear. Part M: a DreaMS-initialised cross-encoder (107.6 M parameters, trained on `train.parquet` only, 6.2 H100-h) fails both gates on the final reading: G-R CAT2 fusion delta -.162 [-.213, -.112] (needed +.020), NPX -.287; G-X CAT2 matcher .635 against the Mirror's .824 (needed Mirror + .05), NPX .169; the seed repeat and the no-twins ablation read the same way (G-R CAT2 -.158 / -.183, NPX -.303 / -.331; G-X CAT2 .621 / .614 against the Mirror's .824), so no seed-dependence risk. EXP027 ends at Part M (no Arm R, Arm X, detector or P-GATE). Part F: MIRROR-W2 on A0 scored **.478** (+.001, not resolvable from A0): aggressive-pick candidate only, never the base.
Findings worth keeping: the training logs' validation MRR was **tie-inflated** (scores near -175 with spread 3.7 in bf16, truth tied with a negative in 82% of instances; logged .548, honest .410 with the output Linear in fp32); the first pools held proxy identities as negatives (caught by the per-run leakage check before any gate was read); a spectrum-position embedding makes ranks order-sensitive on multi-spectrum queries. 48.5 H100-h of 110, 39 GB, 3 competition submissions of 8.
Code: `matcher/` (features, model, data, train, score, eval_proxy, proxy_lib, build_manifest, make_clean_inputs, score_resolution, scorer_parity, batch_dependence, slurm templates), `scripts/` (probe, proxy, MIRROR-W2 builders, Kaggle, proof and slurm scripts), `stage/` (probe rows, MW2 logic), `partF/` (MIRROR-W2 report, diff against A0), `tests/`.

| EXP028 | [Plan: de novo generation on A0 — FRIGID-style generator trained on our spectra, exact hidden probe P-GEN, insertion where A0 is weak](experiments/exp028/PLAN.md) | `experiments/exp028/` (planned 2026-11-02; executed 2026-11-02 to 2026-11-12: the A6a sanity gate failed after its one repair and the user lifted it (DECISIONS 26); encoders E1 / E2 / EE and the G-B decoder trained; G1 passed thin (G-ABS 3 of 59, G-NPX 26 of 250); **P-GEN public .000** (58243602) → rule C4: generator dead, no Arm G, **A0 .477 stays the base**. DECISIONS 48's "0 of 59 novel" audit withdrawn as circular (DECISIONS 49: every ABS truth is a universe member through its public spectrum; honest reach 3 of 59). 76.2 H100-h, 1 of 3 submissions; data 22 GB after cleanup. The de novo line is closed on two probes (EXP023 .010, EXP028 .000). `reports/SHORT_REPORT.md`, `DECISIONS.md` 1–49, `manifests/result.json`) |
| EXP029 | [Plan: frontier refresh — reproduce the .487 public chain (external spectral libraries + the 80-epoch scorer) on our packaging after a licence / NIST audit; verify the ".500" page claims verbatim](experiments/exp029/PLAN.md) | `experiments/exp029/` (planned 2026-11-12 after the first leaderboard survey since Oct 29: top .540, 675 teams ≥ .487, our .478 about rank 1,400; branch `exp/029-frontier-refresh-20261112` from exp/028 with exp/027 merged; brief `START_AGENT.md`, paste-ready `HANDOFF_PROMPT.md`; rule F: base if public ≥ .480; up to 5 submissions; executed 2026-11-12 to 11-13: B1 excludes 0 NIST rows, extlib 98.8% GNPS / MassBank / MoNA, MassBank-harmonized NC; **F0 .487 public (58286255) = source, A0 +.010 → new base** (A0 fallback, B0 third, MIRROR-W2 retired); verbatim claims ozertuu .465 / wenbodai .487 vs bar .497: not reproduced, no F1; end survey ours rank 711 / 5,215; 3 of 5 submissions, 0 H100-h; [SHORT_REPORT](experiments/exp029/reports/SHORT_REPORT.md), [result](experiments/exp029/manifests/result.json)) |
| EXP030 | [Plan: the network chain (N1 = F0 + the public test-set network rerank cell), then our own reranker of the chain's candidates (R1), fitted with nested identity-grouped cross-validation on three labelled strata and adopted through five fixed gates](experiments/exp030/PLAN.md) | `experiments/exp030/` (planned 2026-11-15 after the survey: top .549, 26 teams ≥ .500, rank 100 .492, ours .487 rank 892 of 5,331; branch `exp/030-network-refresh-own-reranker-20261115`; planning measurement on A0's EXP027 proxy lists, evaluation only: the published logistic reranker of the ".492" notebook reads NPX .943 → .324 and CAT2 .776 → .073, the network cell reads NPX ±0 at `LAM` .25 and −.004 at .35, its CAT2 reading is twin-inflated; rules N / V / R, strata weights .16 / .31 / .13, gates G1–G5, up to 6 submissions) Executed 2026-11-16: N1 .488, **N1b .492 = new base** (Rule N; F0 fallback), V1 .099 (Rule V confirms the strata instrument); R1 out of fold +.045 composite but **G3 fails on CAT2** (6 / 151 rank-1 lost) → not built; 3 of 6 submissions; [SHORT_REPORT](experiments/exp030/reports/SHORT_REPORT.md). |
| EXP031 | [Fast hidden readings: one change on N1b per submission, up to five a day, judged by the public score only](experiments/exp031/LEDGER.md) | `experiments/exp031/` (started 2026-11-17 on the user's order: lower the bar for our own ideas, no plan document, no local proxy gate; branch `exp/031-fast-readings-20261117` in worktree `wt-exp030`; data `CASMI_Experiment_031/`; day 1: OV3, OV70, NT5, R1, R1S) |
