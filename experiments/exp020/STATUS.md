# EXP020 status (kept current)

Updated 2026-10-13 ~15:20 UTC. Branch `exp/020-mirror-first-20261013` (worktree `wt-exp020`). Plan: [PLAN.md](PLAN.md). Base: R (`exp019-r` v1, public .439).

| Part | State |
|---|---|
| Workspace | done |
| A formula hypotheses | **done, frozen on half T** (5-fold CV by scaffold cluster): deployable score `full_noR`, keep formulas to cumulative posterior >= .99 (kmax 3) -> truth-formula recall .982 (PUBCHEM .980, n = 441), ~7.3k candidates per molecule (k = 1 gives .917). A first version used the universe `has_spectra` flag, which every BENCH truth carries: removed (manifests/leak_check_has_spectra.json). |
| B candidates + Mirror scoring | **done on half T** (272 Mirror-clean molecules, N = 10k per molecule, per spectrum). Truth in the preselected top N (PUBCHEM, n = 441): .63 @1k, .77 @3k, .96 @10k. Mirror-first list standalone on 224 clean PUBCHEM molecules: MRR .336 (non-pool) vs channel .273, recall@25 .446 vs .402; plateau over (a, b, N). Frozen: a .5, b 4, mean, N_max 500, two-step preselection X 4000 (manifests/frozen_T.json). |
| C integration | **frozen on half T** (manifests/frozen_C_integration.json): I1 ~0, I2 +.04..+.09 PUBCHEM but LIB -.09, I3 (lib_max < .7) + I2 (w 1.5, k 25): PUBCHEM +.052 [+.031, +.076], LIB 0, POOL -.009; I4 guards no better. Ablation: the same list WITHOUT forward evidence gives +.045, so most of the gain is the formula-restricted fingerprint list; the Mirror adds ~+.007 (GLACIER +.017, n.s.). |
| C half-C scoring / acceptance | Mirror scores for half C (clean + seen, N = 500) running (jobs 330645-6); acceptance reads (MF and FP, once each) next. |
| D runtime / limit | hidden-run limit **9 h** (GPU notebook); R ~4.0 h. T4 benchmark done (manifests/t4_bench.json): ~220-270 Mirror predictions/s at bs 32. Model (manifests/runtime_model_T4.json): N_max 500 -> stage ~1.2 h (total ~5.2-5.7 h), N_max 1000 -> ~2 h. Fail-open tests pass (tiny budget, broken runner, no-forward). |
| E submissions | none yet; notebook packager + tests ready; mini-slice rehearsal job 330660 queued |

Resources: GPU-h used ~13 of ~30-40 (half-T scoring ~5, GLACIER ~1, benchmarks ~0.5, ICE 0.1, half-C scoring ~1.5 so far); disk ~35 GB of 150; Kaggle: 1 benchmark kernel version (not a submission), quota 2,495 s of 21,600 s used this week.
