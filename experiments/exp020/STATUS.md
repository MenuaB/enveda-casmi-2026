# EXP020 status (kept current)

Updated 2026-10-13 ~13:40 UTC. Branch `exp/020-mirror-first-20261013` (worktree `wt-exp020`). Plan: [PLAN.md](PLAN.md). Base: R (`exp019-r` v1, public .439).

| Part | State |
|---|---|
| Workspace | done (worktree, first commit, scaffolding) |
| A formula hypotheses | **done on half T** (cross-validated): deployable score `full_noR`; keep formulas to cumulative posterior >= .99 (kmax 3): truth-formula recall .98 (PUBCHEM .98, n = 441), mean 1.7 formulas / ~7.3k candidates per molecule. k=1 gives .917 only. A first version used the universe `has_spectra` flag, which every BENCH truth carries: removed (manifests/leak_check_has_spectra.json). |
| B candidate sets + preselection | candidate sets built for all 1,135 molecules (fingerprint score fz = the PubChem channel's pass-2 quantity, per-block partials, popularity). Truth in the preselected top N (PUBCHEM, half T, n = 441): .63 @1k, .77 @3k, .96 @10k (candidate set holds the truth for .98). |
| B Mirror scoring | **running**: half-T Mirror-clean molecules (272), N = 10k per molecule, per spectrum, runner v2 (bit-identical to v1 at bs 32, 1.9x faster). Shards 0-3 (jobs 330508-11). |
| C integration I1-I4 | replay tooling done (replay20 reproduces R exactly 1,135/1,135); waits for Part B scores |
| D runtime / limit | hidden-run limit **9 h** (GPU notebook, competition page); R ~4.0 h, R+U2 ~6.4 h. T4 benchmark kernel `exp020-t4-bench` v1 queued on Kaggle. |
| E submissions | none yet |

Resources: GPU-h used ~0.5 of ~30-40 (benchmark + parity); disk ~25 GB of 150; Kaggle versions 1 (benchmark kernel, not a submission); quota 2,027 s of 21,600 s used this week at 13:30 UTC.
