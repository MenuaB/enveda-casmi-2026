# EXP023 status (kept current)

Worktree `/mnt/weka/mbedrosian/code/enveda-casmi-2026/wt-exp023`, branch `exp/023-class3-generation-20261021` (from `exp/022-deep-probes-20261020`). Data: `/mnt/weka/mbedrosian/data/enveda-casmi-2026/CASMI_Experiment_023/`.
Base: R (`exp019-r` v1, public .439). Kaggle quota at start: 5,419 of 21,600 s used, refresh 2026-10-24 00:00 UTC.

## 2026-10-22 (day 1 of the build)

- Plan and brief committed (fc10e3b); machinery committed (f9acbf4, unscored).
- **Part A built:** `stage/genlib.py` (formula arithmetic, edit set v1.0 = `casmi_harness/edits.py` verbatim + v1.1 additions, sanity filter, official-key novelty filter, reverse-edit seeds, forward expansion, GA operators,
  scorer), `stage/gen_stage.py` (standalone stage, fail open, V1-V5), `stage/mf_stage.py` (EXP020 file: formula hypotheses, runner call, FPNet logits). 8 unit tests pass
  (`PYTHONPATH=. <EXP015 venv python> experiments/exp023/tests/run_tests.py`): edit set equals harness v1.0, formula deltas of every edit (v1.0 and v1.1) on a 12-molecule panel, novelty filter definition and end-to-end
  identity test (universe / R-list / tautomer variants / duplicates / unparseable), scorer drops sparse parts without fill-ins.
- **Dev set facts (Part B):** C3-time has 228 of 350 molecules with usable host-adduct high-resolution spectra, C3-absent 344 of 350, BENCH ABSENT 59 (total 631). The C3 molecules come from `train.parquet` sources
  (GNPS, spectraverse, MassBank): the deployed FPNet / Mirror / engines have seen them (Mirror-seen: 101/228 and 115/344). Dev runs therefore hide each truth from engine 1 (simulated absence) and the
  novelty universe / seed rows exclude the truth, its key twins and (C3-time) every post-cutoff structure. BENCH ABSENT (59) is the only forward-model-clean set; weights are judged on it first.
- Running / queued: edit-prior job (COCONUT pairs), stage smoke on BENCH ABSENT (V1-V3), mini rehearsal of the dump notebook, then the two dev dump runs (R + engine-1 analogue capture).

## 2026-10-22 (UTC), later

- **Dev runs done (V1/V2/V3/V5 on all three sets, V4 on C3-absent; V4 at the hidden GA budget on C3-time / BENCH ABSENT still running).** MRR@25 with the fixed weights, V1 / V2 / V3 / V5: C3-time .19 / .25 / .26 / .31, C3-absent .17 / .38 / .39 / .41 (V4 .34);
  BENCH ABSENT (forward-model clean) 0 for V2-V5, V1 .002. One-edit reach ceiling with the true formula: BENCH ABSENT 4/59, C3-time 96/228 (NP databases only 26), C3-absent 195/344 (NP databases only 19).
  Reach with NP-database seeds only (11% / 5.5%) matches EXP015 (9-11% / 6%); the pool and train library add most of the dev reach (GNPS series), so dev overstates the hidden case.
- **Weights fixed (Part B):** Mirror 1.0, f.z 4.0 (centre of EXP020's clean-BENCH plateau; the leaky dev optimum is at the grid edge), edit prior 0.5, GLACIER 0 (lowered dev MRR@25 by .01-.02), NP prior 0 (no signal); NP-likeness floor -3.0;
  n_gen 400 (T4 timing), runner groups of 24, <= 2 spectra; V4 GA budget 300 + 3 x 80. Settings in `scripts/build_notebooks.py`.
- **Notebook checks:** probe notebooks V2 and V4 rehearsed end to end locally on an 8-molecule slice; the dump notebook rehearsed; five fast-path proofs pass (`manifests/fastpath_proof_v*.json`).
  Two bugs caught before any submission: cell-25 BASE tuple indexing (mini rehearsal) and Kaggle decompressing `*.gz` uploads (dataset listing check; the NP model now ships as `publicnp.model.bin`).
- Kaggle: datasets `exp023-gen-assets` (manifest sha 5cfc51a6...), `exp023-probe-assets` (placeholder fixtures), `exp023-stage-test`; T4 stage-test kernel `exp023-t4-stage-test` v1 pushed 00:53 UTC (quota 5,419 of 21,600 s before it).

## 2026-10-22 01:53 UTC - ROUND 1 SUBMITTED (code commit 724dc7b)

Kernels `menoobedrosian/exp023-v1-fwd-r`, `-v2-rev-np`, `-v3-rev-all`, `-v4-ga`, `-v5-union-2` (v1 each; commits on the fast path, receipts verified, fixtures = placeholder rows) submitted as
**V1 57505246, V2 57505251, V3 57505256, V4 57505263, V5 57505265**. Kaggle GPU quota 9,182 of 21,600 s used before the submissions (refresh 2026-10-24 00:00 UTC). Hidden runs are expected to take ~7-8 h each.
T4 stage test (24 dev molecules, Python 3.13, 4 vCPU): V2 ran ~10 s per molecule once files were cached (cold start adds ~5 min); V4 ~30 s per molecule with 3 generations (cut to 300 + 2 x 60 in the kernel); the stage budget is capped by the notebook's elapsed time (8.1 h - 10 min).
Rule 1 (best round-1 probe >= .008, else round 2 once) applies when the scores arrive. Round 2 (next UTC day) may refine the best variant (edit set v1.1, N_gen, weights).

## 2026-10-22 09:40 UTC - ROUND 1 RESULT: V1 .001 (valid); V2-V5 INVALID (all .439 = R)

Public scores: V1 57505246 **.001**; V2 57505251, V3 57505256, V4 57505263, V5 57505265 **.439 each**. The submission file sizes (V2-V5: 562,237-562,315 bytes) match R's own hidden submissions (562,148-562,300; EXP019 R, EXP021 control)
and V1's file is probe-sized (22,793 bytes): **V2-V5 submitted R's own lists**, so the generation stage's output never reached `submission.csv` in those four hidden runs. They measured nothing; rule 1 cannot be applied.
Cause not yet known (hidden-run logs are not visible). Hypotheses: RAM or wall-clock pressure when the long stage runs after R in the same container (V1's stage is short and worked); the T4 stage test ran the stage standalone, not after R.
Actions: (1) full local V2 run at hidden scale under a 29 GB / 4-CPU cap (job 353754, `runs/repro_v2`); (2) cell 25 now writes an all-placeholder `submission.csv` first (a failure can no longer leave R's lists in a probe), writes progress breadcrumbs,
and the stage budget is capped by a 6.4 h run cap (longest hidden run known to complete) instead of 8.1 h; (3) rebuild, re-prove, re-push and resubmit V2-V5 after the 2026-10-23 00:00 UTC day boundary (the five submissions of 2026-10-22 are used).

## 2026-10-24 12:09 UTC - ROUND 1b SUBMITTED (code commit 7b9044a): memory-fixed reruns of V2-V5 + displacement probe

Findings since round 1: a full V2 notebook at 400 molecules under a 29 GB / 4-CPU cap completes locally (probe written); the stage is the memory peak (whole-tree PSS 16.0 GB before cell 25, 26.3 GB during the stage);
the stage alone peaks at 16.9 GB with groups of 24 / 3 runner workers and 12.7 GB with groups of 8 / 2 workers (+22% time). Round-1 V2-V5 therefore most likely died of memory inside the hidden container (not proven).
Changes: runner groups of 8, 2 runner workers, all-placeholder `submission.csv` written first (a probe can never carry R's lists), pool / score tables freed after the dump, progress breadcrumbs, total-run cap 6.4 h.
Proofs for the five final kernels pass (`manifests/fastpath_proof_{v2..v5,disp}.json`); mini rehearsals of the final V2 and DISP notebooks pass (`runs/final_reh_*`).
Submitted 2026-10-24 12:09 UTC (Kaggle quota refreshed Oct 24: 1,230 of 21,600 s used before submitting): **V2 57593691** (kernel v2), **V3 57593697** (v2), **V4 57593704** (v2), **V5 57593710** (v3; v2 errored at commit with an empty log, a retry succeeded),
**DISP 57593725** (displacement probe: R's lists only where the label-free detector, operating point quantile .85, flags a molecule; its score is the R credit an insertion there could displace). V1 keeps its round-1 score .001 (valid).
Lost day: the Oct 23 UTC submission window went unused (the session idled ~25 h waiting for input).

## 2026-10-24 scores arriving (round 1b)

- **DISP 57593725: .015** (16:11 UTC, 4.0 h after submission; file 32,115 B => about 20 of 400 molecules selected at quantile .85): R's credit on the detector-selected molecules. Plan rule: high-slot insertion only if <= .01 -> not met; move the operating point and re-probe once.
- **V3 57593697: .010** (18:20 UTC, <= 6.2 h after submission; file 521,412 B = a real probe file, not R's 562 KB). The memory-fixed kernel completes and its stage output reaches `submission.csv`. .010 is about one molecule at rank 1 (.0077) plus a little: rule 1's .008 line is passed by V3 alone; V2, V4, V5 still pending.

## 2026-10-24 18:41 UTC - ROUND 1b COMPLETE

| Probe | Submission | Public | submission.csv bytes | after submission |
|---|---:|---:|---:|---|
| V1 FWD-R (round 1, valid) | 57505246 | .001 | 22,793 | |
| V2 REV-NP | 57593691 | **.010** | 521,413 | 6.2 h |
| V3 REV-ALL | 57593697 | **.010** | 521,412 | 6.2 h |
| V4 GA | 57593704 | **.009** | 439,301 | 6.5 h |
| V5 UNION-2 | 57593710 | **.009** | 459,206 | 6.5 h |
| DISP (displacement, q .85) | 57593725 | **.015** | 32,115 | 4.0 h |

Reading (rules fixed in PLAN.md):
- Rule 1 (best probe >= .008): passed (.010, about one hidden molecule at rank 1 = .0077 plus a little). The generator reaches 1-2 of ~130 public molecules, not the ~40-55 of the hypothesis.
- Rule 3 (win by whole molecules): V2 .010 = V3 .010 > V4 .009 = V5 .009 within one rounding step: no variant wins; prefer the simpler, cheaper generator = **V2**. V1 (.001) shows the credit comes from the reverse-edit NP / pool / train seeds, not from forward edits of R's tops.
  PubChem seeds (V3), the GA (V4) and a second edit (V5) add nothing measurable. V4 / V5 files are smaller (fewer molecules reached before the stage budget ended).
- Part D arithmetic: a tail insertion (slots 16-25) of a generator whose total credit is .010 can add ~.0005; a slot-2 insertion on ~20 detector-selected molecules ~.004 per hit with ~30% chance a hit is among them. Rule 2 (public >= R + .008) is out of reach; I-TAIL / I-GATE are measured for the record.
- DISP .015 > .01: high-slot insertion not allowed at q .85; one re-probe at a stricter point (q .92).

## 2026-10-25 - ROUND 2 COMPLETE (submitted 09:29-09:48 UTC; scored by 19:28 UTC)

| Probe | Submission | Public | submission.csv bytes | Reading |
|---|---:|---:|---:|---|
| DISP2 (displacement, detector q .92) | 57624852 | **.000** | 14,973 | R earns < .0005 on the ~7 molecules selected (file = ~4.4 KB of placeholders + ~7 R rows): displacement <= .01 holds |
| EDITG1 (V2 top-25, generic edits only: hydroxylation, O/N/C-methylation, +-2H) | 57624859 | **.009** | 440,246 | carries V2's credit |
| EDITG2 (V2 top-25, decoration edits only: glycosyl, acyl, prenyl, sulfate, dehydration, lactone) | 57625001 | **.001** | 107,836 | almost none |
| V2B (V2 with edit set v1.1) | 57624977 | **.009** | 444,637 | no gain over V2 (.010) |
| I-TAIL (R slots 1-15 + V2 candidates in 16-25) | 57625424 | **.440** | 543,805 | R .439 + .001 |

- EDITG1 + EDITG2 = .010 = V2: the hidden credit comes from generic small edits (hydroxylation, methylation, +-2H) of NP / pool / train seeds; decorations contribute ~0.
- Edit set v1.1 adds nothing measurable; round-2 refinements cannot be told apart from rounding at ~1 molecule of signal (rule 3), so none is pursued; V6 (SAFE-GPT) is not built: the plan makes it optional and conditional on signal, and the signal is ~1 molecule.
- I-TAIL .440 vs R .439: +.001, inside the public rounding; fails rule 2 (+.008): "aggressive" option only.
- DISP2 .000 <= .01: high-slot insertion is allowed at q .92 on the ~7 selected molecules (R earns nothing there, so slot 1 costs nothing): I-GATE is built with slot-1 promotion there and submitted when the Oct 26 UTC window opens.

## 2026-10-26 - EXPERIMENT COMPLETE

I-GATE 57645829 (submitted 2026-10-26 00:01 UTC): **.440** = I-TAIL. All probes scored; no jobs or submissions pending; Kaggle quota 4,175 of 21,600 s this week (refresh 2026-10-31).
Final reading in `reports/SHORT_REPORT.md`; R stays the base; I-TAIL (.440, +.001) is the aggressive option.

## Next
None for EXP023. Suggested follow-up: spectrum handling for non-core-adduct molecules (see CLASS3_PROFILE.md section 5).
