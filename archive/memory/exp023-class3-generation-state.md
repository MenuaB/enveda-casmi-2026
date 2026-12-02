---
name: exp023-class3-generation-state
description: "EXP023 (class-3 generation + hidden probes) FINISHED 2026-10-26: generators reach 1-2 hidden molecules (V2 .010), I-TAIL/I-GATE .440, R stays base; worktree, facts, pitfalls"
metadata:
  node_type: memory
  type: project
  originSessionId: 53d8b2d7-7b1b-4eb7-8394-06046267a9aa
  modified: 2026-10-21T20:45:43.606Z
---

EXP023 runs in worktree `/mnt/weka/mbedrosian/code/enveda-casmi-2026/wt-exp023` (branch `exp/023-class3-generation-20261021` from exp/022). Plan/brief: `experiments/exp023/{PLAN,START_AGENT}.md`; live status `experiments/exp023/STATUS.md`. Data: `/mnt/weka/mbedrosian/data/enveda-casmi-2026/CASMI_Experiment_023/` (assets/, dev/, runs/, package/, logs/). Kaggle quota at start 5,419/21,600 s, refresh 2026-10-24.

Design facts (found 2026-10-22):
- Stage = standalone subprocess (like EXP020 mf_stage) appended after R in the notebook as cell 25: `experiments/exp023/stage/{genlib.py,mf_stage.py,gen_stage.py}`; builder `scripts/build_notebooks.py dump|final`; python for the stage/GPU: `.uv-analogue`, CPU/tests: EXP015 venv.
- Dev set: BENCH ABSENT 59 (clean forward models) + C3-time 228 + C3-absent 344 (of 350 each; usable host-adduct hi-res spectra). The C3 molecules come from train.parquet (FPNet/Mirror/engines have seen them; Mirror-seen 44%/33%): dev dump runs hide each truth from engine 1 (`EXP023_SIM_PATH`), seeds/novelty universe exclude truth+twins (+post-cutoff for C3-time). Weights judged on ABSENT-59 first.
- BENCH ABSENT 59: R/engine seeds give ZERO formula-reachable forward edits to the true formula (V1 yields nothing there); NP reverse seeds exist (mean 864 per molecule). Official key costs 14 ms, raw_fingerprint 4.5 ms, ECFP4-only 0.25 ms; Mirror ~600/s H100, ~250/s T4.
- Kaggle datasets existing: exp020-universe-v1, exp020-mirror-v2, exp017-mirror-v1; new ones to create: exp023-gen-assets (keys_sorted 1.3 GB + NP model + edit prior + formula model; `scripts/package_assets.py`) and exp023-probe-assets (fixtures).
- Local jobs/launcher: `scripts/launch_dev_dumps.sh` submits obsA/obsB/obsVis dump runs after the mini rehearsal (job 352182) passes; edit-prior job 352122 (-> manifests/edit_prior.json), stage smoke 352171 (absent59 V1-V3 with a uniform stand-in prior).

How to apply: continue from STATUS.md; never use visible IDs as predictions; commit before any hidden probe; quota read before every push (`scripts/kaggle_ops.py quota`).

**ROUND 1 SUBMITTED 2026-10-22 01:53 UTC (commit 724dc7b):** V1 57505246, V2 57505251, V3 57505256, V4 57505263, V5 57505265 (kernels menoobedrosian/exp023-v{1-fwd-r,2-rev-np,3-rev-all,4-ga,5-union-2} v1). Fixed settings: weights Mirror 1 / fz 4 / edit .5 / GLACIER 0 / NP 0, n_gen 400, V4 GA 300+2x60. Dev MRR@25 (leaky sets): C3-time V1/V2/V3/V5 .19/.25/.26/.31, C3-absent .17/.38/.39/.41; BENCH ABSENT ~0. Quota 9,182/21,600 before submitting. Next: scores (~8-20 h), rule 1, round 2 next UTC day; Part D detector (scripts/detector_fit.py), I-TAIL/I-GATE.
Pitfalls found: Kaggle decompresses *.gz uploads (ship .bin); RDKit tautomer canonicalisation hangs are not interruptible (key pre-screen + imap_unordered); `pkill -f` pattern matched my own shell; kaggle_ops submit needs owner/slug.

**ROUND 1 RESULT (2026-10-22): V1 .001 valid; V2-V5 .439 INVALID (their submission.csv = R's own lists: file sizes 562 KB match R's; the stage never overwrote it, most likely out of memory inside the hidden container).** Fix: groups of 8 / 2 runner workers (stage peak 12.7 vs 16.9 GB), placeholder-first, run cap 6.4 h.
**ROUND 1b SUBMITTED 2026-10-24 12:09 UTC (commit 7b9044a):** V2 57593691, V3 57593697, V4 57593704, V5 57593710, DISP 57593725 (displacement probe, detector quantile .85). Quota refreshed Oct 24 (next refresh Oct 31). Check: score AND submission file size (R-sized ~562 KB with score .439 = the stage failed again). Part D code ready: stage/integrate.py, detector in manifests/detector.json, kernels built in package/probes_final (ITAIL/IGATE/V1 included, gen_variant V5).

**FINISHED 2026-10-26 (commit 833d04f on exp/023-class3-generation-20261021):** hidden probe scores V1 .001, V2 .010, V3 .010, V4 .009, V5 .009 (round 1b, memory-fixed), EDITG1 generic edits .009 / EDITG2 decorations .001, V2B (edits v1.1) .009, DISP q.85 .015 / DISP2 q.92 .000, I-TAIL .440, I-GATE .440 (R .439). Rule 1 met (one molecule), rule 2 not met, R stays the base; I-TAIL = aggressive option. Reports experiments/exp023/reports/{SHORT_REPORT,CLASS3_PROFILE}.md; docs updated. 21.7 H100-h, 16 submissions, quota 4,175/21,600 (refresh 2026-10-31). Suggested next: spectrum handling for non-core-adduct molecules (R .435 core adducts vs .004 others). No jobs pending.
