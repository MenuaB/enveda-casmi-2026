# EXP019 — a robust, stratified benchmark; audit G1; test our own components

Designed 2026-10-12.

## Principle

The final ranking is decided on the ~270 hidden molecules we never see, not
on the ~130-molecule public split (SE ±.016). We want a solution that is
robust across the kinds of molecules the hidden set contains, not one tuned
to the public split. So:

- **Selection is local and stratified.** Results are reported per stratum
  and never blended with guessed class shares.
- **The public score is a guard, not a selector.** It is only used to reject
  a large regression.
- **Every component needs a mechanism and local evidence,** including the
  ones we borrowed from public notebooks. Their thresholds were tuned by
  others on the same 130 public molecules.

Base: **G1** (`exp018-g1` v1, public .439) = EXP017 F3 (V18 recipe + Mirror
post-fusion re-rank) + window 80, ICEBERG fallback, metric fusion, safe
tail. Tools to reuse:

- EXP018's SHADOW builder, leakage tests, exact fusion replay
  (`replay/fusion_replay.py`) and fast-path packaging;
- the EXP015 harness;
- the EXP016 Mirror checkpoint.

## Part A — BENCH v1: a stratified benchmark shaped like the hidden set

### A0. More real spectra

- Ingest the licence-clean MoNA (MSnLib/CASMI) and GNPS records already in
  `external_v2` into the spectra store, as a new versioned directory.
- Fix `casmi_harness.adducts.TEST_LIKE` to **the host's ten adducts**,
  including `[M-2H2O+H]+` and `[M-H2O-H]-`, with numeric adduct matching.
  Rebuild the flags in a new versioned directory, and tag the harness
  `v1.3`.
- Drop every query spectrum that duplicates a `train.parquet` spectrum:
  byte-identical, or the same structure + adduct + CE with entropy
  similarity ≥ .99.

### A1. Strata (target ≥ 150 molecules each; report the n achieved)

| Stratum | Meaning | Source of queries |
|---|---|---|
| **LIB** (class-1-like) | Answer structure **is** in `train.parquet`. The query spectra are new, e.g. MassBank 2026.03, MoNA or GNPS records absent from train. | Real class-1 test molecules relate to the library this way, so engine training on these structures is realistic, not leakage. |
| **POOL** | Answer not in train, but in the pool / COCONUT / NP databases. Prefer NP-like. | new MassBank/MoNA/GNPS, plus Zenodo where it applies |
| **PUBCHEM** | Answer not in train, pool or COCONUT, only in PubChem | same |
| **ABSENT** | Answer in no database (class-3-like) | same (expect a small n) |

- **Per molecule:** draw 1–16 spectra (mean ~3; record the realised mean).
  Keep the host's ten adducts with their real mix, both polarities, neutral
  mass 157–1,159 Da. Record instrument, adduct, polarity and NP-likeness
  for each molecule.
- **Mark "Mirror-seen" molecules** (structures in Mirror's training subset).
  Judge Mirror comparisons only on the clean ones.
- **Format:** exactly like `test.parquet`, labels in a separate file,
  scaffold-split halves T (tune) and C (confirm).
- **Leakage tests** as in EXP018, plus a deliberate-overlap test that must
  fail.

### A2. Instrumented runs

Run on BENCH, locally:

- **G1**, with an observation-only stage that also computes frozen GLACIER,
  Mirror and ICEBERG scores for every fused-list candidate and every
  spectrum the model supports. The replay can then switch forward models
  per spectrum without new GPU runs.
- **P** (EXP013 P-control path, public .393) for the sanity check below.

Prove the replay reproduces G1 exactly on BENCH.

### A3. Sanity check, not calibration

Only one public difference is large enough to trust: P .393 → F1 .433
(about 2.5 SE).

- BENCH must not show the **opposite** (F1 significantly worse than P) in
  any stratum.
- It doesn't have to reproduce +.040, and it is never tuned to match small
  public differences.
- If it fails, investigate the benchmark and report. Don't use it for
  selection until that's resolved.

## Part B — robustness audit of G1 (replay, CPU)

Remove or vary each borrowed component one at a time. Report each stratum's
paired difference with a 95% CI on halves T and C:

| Component | Settings |
|---|---|
| V18 promotion | off; thresholds (S, pop_top, rel) moved ±30% |
| ICEBERG on base list / post-fusion | on vs off |
| ICEBERG fallback | on vs off |
| GLACIER/Mirror window | 40 vs 80 |
| Metric fusion | on vs off |
| Safe tail | on vs off |
| Fusion α / k | ±30% |
| Library gate | .85 / .9 / .95 |
| Relative gate / insertion slots | as in v29 vs alternatives |

Classify each component as supported, neutral, harmful, or untestable
locally (say why). **Robust variant R** = G1 minus any borrowed component
that significantly hurts at least one stratum and significantly helps
none. Keep components that are neutral locally but backed by a large
public difference, e.g. ICEBERG off. Don't move thresholds to their locally
best values. Only removals are allowed, so we don't tune to BENCH either.

## Part C — our own components

- **U1 — forward-model routing (replay, CPU).** Per spectrum:
  - GLACIER where GLACIER can score ([M+H]+);
  - Mirror where GLACIER is blind (negative mode, water-loss and other
    adducts Mirror supports).
  Variant U1b averages GLACIER and Mirror z-scores on [M+H]+.

  Mechanism: EXP018 found Mirror +.025 on negative mode and +.006 on
  water-loss (CIs above zero), but −.040 where the answer is in the pool.
- **U2 — gated deeper PubChem channel (GPU).** For molecules with
  `lib_max < gate` and **no confident pool candidate**: score the top 200
  PubChem window candidates (by the existing fingerprint score) with
  Mirror/GLACIER per U1 routing, and allow at most k (≤ 3) insertions,
  placed by a forward-model margin rule. Define the confidence and margin
  rules **on half T only**, before looking at half C.

  Mechanism: the champion finds PubChem-only answers in its top 25 only
  19.6% of the time, and EXP018's ungated join cost .016 publicly by adding
  decoys.

  Measure the extra T4 runtime and keep it inside the hidden-run budget.

## Robustness acceptance rule (fixed now)

A candidate (R, R+U1, R+U1+U2, …) is acceptable when, on half C:

1. no stratum is significantly worse than G1 (CI upper bound < 0 fails);
2. at least one stratum is significantly better (CI lower bound > 0);
3. LIB does not lose more than .005 in point estimate;
4. a written mechanism explains the gain.

## Part D — submissions

- Submit at most **two** acceptable candidates with the fast path:
  - the most complete acceptable one;
  - the most conservative acceptable one.
- **Public guard:** reject a candidate only if public < G1 − .02
  (~1.25 SE). Otherwise the public score doesn't choose between candidates.
- **New base:** the acceptable candidate with the strongest half-C evidence
  that passes the guard. If none is acceptable, G1 stays and no submission
  is made.
- Start `docs/FINAL_CANDIDATES.md`: the systems we'd consider for the two
  final picks, with their per-stratum evidence. Planned picks: one "robust",
  one "aggressive".

## Budget

| Resource | Amount |
|---|---|
| Local H100 | ~25 GPU-hours (instrumented G1 and P runs on ~1,000–1,500 molecules, U2 scoring, repairs); at most 4 GPUs at once |
| CPU | ingestion, dedup, replay audit, bootstrap |
| Disk | ~50 GB under `CASMI_Experiment_019/` |
| Kaggle | at most 2 new versions (fast path) and 2 submissions; 1 implementation repair |

## Out of scope

Retraining Mirror or any engine; class-3 generation (BENCH's ABSENT stratum
is measured, not attacked yet); anything keyed to the visible test IDs.
