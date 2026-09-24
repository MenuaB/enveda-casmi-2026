# EXP004 status

## Wrap-up complete

The frozen-model reporting correction is complete. Confirmation remains sealed;
no model was fit/refit/reselected, no threshold changed, and no Kaggle action
was taken. Corrected receipts are in `manifests/wrapup/` and `tables/wrapup/`.

- Candidate-source exclusions account for 142 fresh R2/A identities; true
  mass-window misses are 6 and true encoder/view failures are 14.
- The independent NP audit found 250 exposed-but-non-fit canonical identities
  (zero project-training overlap); their frozen diagnostic did not reopen selection.
- Five-draw factorial effects and 5,000-resample paired uncertainty are in
  `tables/wrapup/factorial_effects.csv`.
- Wrap-up jobs 284924 (CPU 2:58) and 284967 (one H100 1:24:20) completed.

## Recorded original execution status

Updated 2026-09-24. **S0--S4 completed; the frozen development selection gate
closed S5--S7.**

- Execution branch: `exp/004-execution-20260924`. S0/S1 were frozen at
  `c503639`; the completed core receipt used execution revision `2003772`.
  The official scorer notebook is pinned privately at SHA-256
  `3ae26d3b9664679ac4c93d356b353a90499ceb0af8162923cb5c9cee75318a25`.
- S0 executed host-metric synthetic parity, including empty entries, duplicate
  IDs, NaNs, and maximum-rank rejection. S1 froze 2,048 training, 256 fresh
  development, and 512 sealed confirmation identities without reading
  candidate/outcome fields; the prior-exposure union contains 4,602 identities.
- S4 primary five-draw three-view R2 MRR@25 (n=256): A 0.29021, B00 0.31445,
  B10 0.31266, B01 0.31400, B11 0.31208, H2 0.32233. B10/B01/B11 all missed
  the required +0.005 gain over B00. `selected_arm` is null.
- Confirmation remains sealed. No package build, Kaggle notebook run, accepted
  submission, or public score exists. The local stopping rule makes these stages
  inapplicable; no gate was weakened or retuned.
- The fresh-development R2/all-view A failure taxonomy has 20 no usable
  view/encoder, 1 full-pool absence, 142 actual mass-window absences, 2 ranks
  over 25, 24 ranks 2--25, and 67 rank 1 (complete denominator 256). The NP
  safety condition is untested because no non-fit NP identity remained after
  the exposure union.
- Completed jobs: `284296`, `284421`, `284465`, `284500`, `284512`. `283777`
  failed before output (missing private runtime directory), `283782` was the
  cancelled parent superseded by resumable draws, and `284510` failed before
  output (repaired `defaultdict` import). Diagnostic job `284598` completed the
  precommitted one-view A/H2 check in 9:03. One-view R2 MRR@25 is A 0.28714 and
  H2 0.32371 (n=256). CPU jobs `284777` and `284789` completed the exposed
  retrospective D1 taxonomy after `284770` failed before output and was repaired.
  None of these diagnostics opens confirmation or alters the closed selection.
- Accounted Slurm job-wall time across `283777`, `283782`, `284296`, `284421`,
  `284465`, `284500`, `284510`, and `284512`, plus `284598`, `284770`, `284777`,
  and `284789`, is 2:20:38. The four resumed draw
  jobs plus consolidation total 0:31:59. GPU jobs requested one H100 and eight
  CPUs; retrospective jobs used the CPU partition. No Kaggle GPU allocation was
  used.
- Results: `manifests/core_results.json`, `tables/development_matrix.csv`, and
  `reports/REPORT.md`. The ledger is append-only at
  `manifests/experiment_ledger.jsonl`.
- No Git remote is configured; commits are local-only. Unrelated preserved
  files remain `slurm-271403.out` and `slurm-271452.out`.
- Terminal reconciliation command:
  `sacct -n -X -j 283777,283782,284296,284421,284465,284500,284510,284512 --format=JobIDRaw,State,ExitCode,Elapsed,AllocTRES`.
