# CASMI Experiment 001 — Decision Memo

Generated UTC: 2026-09-16T19:49:19.840834+00:00
Renderer: `exp001-report-v4`
Report run ID: `report-20260916T194918Z-7922463a`
Repository revision at render: `fd5d54c31bc06cfbbd5992b1ee8eff990e470cad`

This memo renders saved local evidence. It does not create scientific measurements, infer missing values, or treat a context-document claim as a local result.

## Verdict

Candidate coverage is the most defensible immediate premise: the R2 B0 control retains 0.5098 of the frozen `confirmation` cohort after the P0 shortlist (N=512). This is below the configured 0.7000 survival screen; the saved multiview/ranking evidence does not establish a deployable alternative.

Confidence and scope: limited to manifest/table evidence available at render time. A missing value is shown as **not run** or **not reported**, never as zero.

## Actual evidence

| Stage | Locally observed status |
| --- | --- |
| acquire | completed (verified checkpoint) |
| audit | completed (verified checkpoint; expected derived/append-only artifacts advanced) |
| audit_validate | completed (verified checkpoint) |
| split | completed (verified checkpoint) |
| baseline | completed (verified checkpoint) |
| multiview | completed (verified checkpoint; expected derived/append-only artifacts advanced) |
| compatibility | completed (verified checkpoint) |

### Cohort-specific execution inventory

| Stage | Evaluation cohort | Observed producing run / regime / cap |
| --- | --- | --- |
| baseline | smoke | baseline-20260916T173856Z-b28b8db8/R1/200; baseline-20260916T173856Z-b28b8db8/R2/200; baseline-20260916T180203Z-d2e5f054/R1/200; baseline-20260916T180203Z-d2e5f054/R2/200; baseline-20260916T194505Z-f3c2a357/R1/200; baseline-20260916T194505Z-f3c2a357/R2/200 |
| baseline | development | baseline-20260916T180648Z-9af9fa5c/R1/1000; baseline-20260916T180648Z-9af9fa5c/R1/200; baseline-20260916T180648Z-9af9fa5c/R2/1000; baseline-20260916T180648Z-9af9fa5c/R2/200 |
| baseline | confirmation | baseline-20260916T185319Z-3d0b005e/R1/200; baseline-20260916T185319Z-3d0b005e/R2/200 |
| multiview | smoke | not run |
| multiview | development | multiview-20260916T183006Z-df9e3074/R2/1000; multiview-20260916T183006Z-df9e3074/R2/200 |
| multiview | confirmation | multiview-20260916T190439Z-17df04b1/R2/200 |

Data version, query identities, reference-index size, candidate sources, official-scorer fidelity, and baseline fidelity are asserted only where their producing artifact exists.

## Audit-artifact validation gate

**Audit-artifact validation gate: passed.** Recorded audit key `e3ea00987d0c19b9`, validation key `47fb467601a4d5bb`, usable labeled rows 2,539,608, and auxiliary release-identity alignment `incompatible_auxiliary_identity_mismatch (2,468,267 auxiliary-field matches; 71,341 auxiliary-field mismatches)`. The auxiliary field is audit-only and does not replace the documented scorer identity. This gate verifies locally saved audit-artifact/release consistency; it does **not** compare with an executable official scorer, validate submission behavior, or establish official scorer fidelity.

## Five protocol decision numbers

| Quantity | Value | Source / limitation |
| --- | --- | --- |
| Candidate coverage (full / shortlist) | 0.5742 / 0.5098 | `tables/baselines.csv` row 29 (neutral_mass_absolute_distance_deterministic, confirmation, R2). |
| R2 MRR@25 | 0.3394 | `tables/baselines.csv` row 29 (neutral_mass_absolute_distance_deterministic, confirmation, R2). |
| Conditional Hit@1 after shortlist survival | 0.5326 | `tables/baselines.csv` row 29 (neutral_mass_absolute_distance_deterministic, confirmation, R2). |
| Paired multiview Δ MRR@25 | Δ -0.0098; 95% interval -0.0301 to 0.0103; N=308 | `tables/paired_comparisons.csv` row 80 (manifest-selected confirmation pair). |
| Generator incremental exact hits | not run | `tables/model_support.csv` when an executed result is recorded. |

## Supported initial premise

Evidence category: **locally measured evidence plus explicitly marked inference**.

[Locally measured] P0 shortlist survival is 0.5098 for the source-blind R2 B0 control. [Inference] Expanding or repairing the candidate universe is the first intervention most likely to expose headroom. This does not establish that any particular P1 source or generator will improve accuracy.

| Hypothesis | Evidence status |
| --- | --- |
| H1 ranking | inconclusive |
| H2 multiview | inconclusive |
| H3 coverage | direct P0 shortlist-survival shortfall; expansion benefit remains untested |
| H4 pipeline | inconclusive |

## What does not follow

- No claim about hidden-test composition, leaderboard outcome, or scientific novelty follows from these local aggregates.
- No diffusion-versus-flow conclusion follows: compatibility metadata is not model inference.
- An author-reported notebook or context claim remains author-reported until reproduced locally.
- A missing stage is not a measured zero, and an integrity fixture is not a labeled-validation result.
- Conditional R3 generator recovery: **Not run.** R3 deliberately removes candidates to test generator recovery. No compatible pretrained generator/input/checkpoint path was runnable within this experiment’s cap, so a retrieval-only forced-zero R3 run would not add generation evidence and was not substituted.

## Next experiment

Hypothesis: a pinned, permitted P1 structure source increases answer survival by at least 0.0500 on the same frozen R2 confirmation identities without changing the primary scoring/ranking path. Compare P0 versus P0+P1 with source membership, full/mass/shortlist accounting, and a common-answer paired MRR@25 analysis. Stop if the added source is unavailable, changes the frozen identity/scorer contract, or fails to improve shortlist survival by the prespecified absolute margin.

## If this premise is wrong

A valid P1/common-answer comparison with negligible coverage gain, or a fixed-pool ranker/fusion gain on a correctly available candidate universe, would reject candidate coverage as the leading next target.

## Execution handoff

- Code revision: `fd5d54c31bc06cfbbd5992b1ee8eff990e470cad`.
- Data manifest: `manifests/data_manifest.json` (present).
- Split manifest: `manifests/splits_manifest.json` (present).
- Resource record: Ledger terminal records: 19. Summed wall elapsed: 4977.2 s across 19 terminal run record(s); reported allocated GPU time: not reported; maximum per-process peak RSS: 8.872 GiB. These are ledger fields, not inferred scheduler allocation; the current report run is not terminal at render time and is excluded.
- Blockers from terminal ledger events: Stopped before scoring after integrity review found canonical-adduct, source-specific P0 provenance, and usable-view selection gaps; archived pre-repair partial metadata is exclud….

Run from the repository root. The executable and arguments below are copied from saved terminal records when available; CPU-heavy scored stages were launched with `OMP_NUM_THREADS=8 OPENBLAS_NUM_THREADS=8 MKL_NUM_THREADS=8` in the parent shell. `--resume` is optional only when the recorded code/config/input hashes still match.

```bash
# acquire (current full release revalidation): completed (verified checkpoint)
/mnt/weka/mbedrosian/code/enveda-casmi-2026/CASMI_Experiment_001/.venv/bin/python -m casmi_exp001.run --stage acquire --config configs/exp001.yaml --workers 1 --force

# audit: completed (verified checkpoint; expected derived/append-only artifacts advanced)
/mnt/weka/mbedrosian/code/enveda-casmi-2026/CASMI_Experiment_001/.venv/bin/python -m casmi_exp001.run --stage audit --config configs/exp001.yaml --workers 8

# audit validation: completed (verified checkpoint)
/mnt/weka/mbedrosian/code/enveda-casmi-2026/CASMI_Experiment_001/.venv/bin/python -m casmi_exp001.run --stage audit_validate --config configs/exp001.yaml --cohort all --regime not-applicable --workers 8

# split: completed (verified checkpoint)
/mnt/weka/mbedrosian/code/enveda-casmi-2026/CASMI_Experiment_001/.venv/bin/python -m casmi_exp001.run --stage split --config configs/exp001.yaml --workers 8

# repaired smoke baseline: completed (verified checkpoint)
/mnt/weka/mbedrosian/code/enveda-casmi-2026/CASMI_Experiment_001/.venv/bin/python -m casmi_exp001.run --stage baseline --cohort smoke --config configs/exp001.yaml --workers 8

# development baseline: completed (verified checkpoint)
/mnt/weka/mbedrosian/code/enveda-casmi-2026/CASMI_Experiment_001/.venv/bin/python -m casmi_exp001.run --stage baseline --cohort development --config configs/exp001.yaml --workers 8

# confirmation baseline: completed (verified checkpoint)
/mnt/weka/mbedrosian/code/enveda-casmi-2026/CASMI_Experiment_001/.venv/bin/python -m casmi_exp001.run --stage baseline --cohort confirmation --config configs/exp001.yaml --workers 8

# development multiview: completed (verified checkpoint; expected derived/append-only artifacts advanced)
/mnt/weka/mbedrosian/code/enveda-casmi-2026/CASMI_Experiment_001/.venv/bin/python -m casmi_exp001.run --stage multiview --cohort development --regime R2 --config configs/exp001.yaml --workers 8

# confirmation multiview: completed (verified checkpoint; expected derived/append-only artifacts advanced)
/mnt/weka/mbedrosian/code/enveda-casmi-2026/CASMI_Experiment_001/.venv/bin/python -m casmi_exp001.run --stage multiview --cohort confirmation --regime R2 --config configs/exp001.yaml --workers 8

# compatibility: completed (verified checkpoint)
/mnt/weka/mbedrosian/code/enveda-casmi-2026/CASMI_Experiment_001/.venv/bin/python -m casmi_exp001.run --stage compatibility --config configs/exp001.yaml --workers 1

# report: running at render time
/mnt/weka/mbedrosian/code/enveda-casmi-2026/CASMI_Experiment_001/.venv/bin/python -m casmi_exp001.run --stage report --config configs/exp001.yaml --workers 8
```

Detailed evidence and numeric validation: [EXP001_FULL_REPORT.md](EXP001_FULL_REPORT.md).
