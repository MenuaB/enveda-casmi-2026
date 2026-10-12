# EXP019 pre-registration — fixed before any pipeline score on BENCH v1 existed

Committed together with BENCH v1's build receipts, the leakage report and the instrumented notebooks. Nothing below was changed after a BENCH score
was seen. Where the data forced a departure from `PLAN.md` it is listed in `BENCH_V1.md`.

## Measurement

- Metric: reciprocal rank of the official key (stereo-strip → RDKit 2026.03.3 tautomer-canonical InChIKey14) in the 25-structure list, per molecule;
  per-cell MRR is the mean over molecules. The same function EXP018 used (`replay/evaluate.py`), wrapped by `experiments/exp019/replay/evaluate_bench.py`.
- Cells: stratum (LIB / POOL / PUBCHEM / ABSENT) × half (T = tune, C = confirm). Every contrast is **paired** (same molecules, per-molecule difference)
  and reported with n and two 95% intervals (10,000 percentile-bootstrap resamples, seed 19):
  molecule-level (narrow) and scaffold-cluster (wide; halves are scaffold-disjoint and analogue series share errors).
- No pooled headline: the hidden set's class shares are unknown, and BENCH's strata sizes are set by data availability, not by those shares.
- Mirror-involving contrasts are also reported on the Mirror-clean molecules (`mirror_seen == False`); the Mirror was fine-tuned on a 500k-spectrum subset
  that contains 48/83 LIB, 86/112 POOL, 22/59 ABSENT and 854/1,867 PUBCHEM candidate structures.

## Asymmetric significance rule (so evidence needed to *change* the system is demanding, evidence of *harm* is sensitive)

- `harm(cell)`    = the molecule-level CI of (candidate − reference) has its **upper** bound < 0.
- `benefit(cell)` = the scaffold-cluster CI of (candidate − reference) has its **lower** bound > 0.

## Half T versus half C

- Half T: every choice, rule definition and threshold. Half C: acceptance reads only, appended to `manifests/c_ledger.jsonl` **before** the numbers are
  computed (`evaluate_bench.log_c_read`; the evaluator refuses a half-C cell without a candidate name and a purpose).
- Exactly one acceptance read per candidate. The only other half-C reads declared in advance: (i) the A3 sanity check (F1 vs P; neither is a
  candidate), (ii) the Part-B audit table, read once **after** R is frozen and committed (descriptive; it cannot change R).

## A3 sanity check

BENCH fails the sanity check (and is not used for selection until resolved) iff `harm` holds for F1 − P in any stratum, on all molecules of that stratum.
It does not have to reproduce the public +.040 and is never tuned to it. F1 is replayed from P's pre-rerank dump (Settings.for_arm("F1")); the replay's
error against a real F1 run is quantified on SHADOW (where both exist).

## Part B — audit classification (half T only)

Variants are removals or ±30% moves of one G1 component at a time, replayed from observation-stage scores (one consistent score source, "OBS").
For each component X and stratum s, d = MRR(variant) − MRR(G1_OBS):

- `X helps s`   : harm(d) in s (removing X significantly lowers s).
- `X hurts s`   : benefit(d) in s (removing X significantly raises s).
- **supported** = helps ≥ 1 stratum and hurts none; **harmful** = hurts ≥ 1 stratum and helps none; **mixed** = both; **neutral** = neither;
  **untestable** = the replay cannot exercise it (stated with the reason).
- **R** = G1 minus every borrowed component classified **harmful**. Only removals; no threshold is moved to its locally best value.
  Components that are neutral locally but backed by a large public difference (ICEBERG off on the base list and after fusion) stay.
- Moves of ±30% (thresholds, α, k, gates, slots) are sensitivity probes: reported, never adopted.

## Part C — our components

- **U1** (replay, no tuning): per spectrum, frozen GLACIER where it scores (positive [M+H]+ / [M+Na]+), the Mirror otherwise; a candidate's score is the
  mean over the molecule's spectra. **U1b**: on molecules with a GLACIER-covered spectrum, the GL slot is the average of z(GLACIER) and z(Mirror) over those
  spectra (weights ½, ½ inside `rerank_multi`); other molecules as G1.
- **U2** (GPU, rules defined on half T only, then frozen and written to `manifests/u2_rules.json` before half C is touched): the existing PubChem channel at
  depth 200 (`CASMI_PC_K=200`); only molecules with `lib_max < gate` (gate ∈ {0.7, 0.9} fixed now) and **no confident pool candidate**; forward models score the
  200; at most k ≤ 3 insertions placed by a forward-model margin rule. The grid of confidence thresholds and margin rules is small and fixed on T before any
  C read; T runtime on a T4-equivalent is measured and must fit the hidden-run budget.

## Acceptance on half C (once per candidate; candidates are R, R+U1, R+U1b, R+U1+U2, …)

A candidate is acceptable iff, against G1 (G1's own OBS replay, same score source): (1) no stratum has `harm`; (2) at least one stratum has `benefit`;
(3) the LIB point estimate is ≥ −.005; (4) a written mechanism explains the gain. Otherwise nothing is submitted and G1 stays.

**Population for the rule.** The hidden molecules are Mirror-clean by construction, and Mirror-seen BENCH molecules bias any Mirror-vs-GLACIER comparison toward
the Mirror. So for every candidate that changes what enters the forward-model slot (U1, U1b, U2, anything built on them) the three numeric conditions are
evaluated on the **Mirror-clean molecules of each stratum** (T/C: LIB 18/17, POOL 11/15, PUBCHEM 224/221, ABSENT 19/18); for candidates that do not touch the
forward-model slot (R alone, whose components are Mirror-independent removals) they are evaluated on all molecules. Both populations are always reported.
Audit classification (Part B) of the Mirror-independent components uses all molecules; the forward-slot variants are informational and use the clean subset.

## Submissions

At most two acceptable candidates (the most complete and the most conservative), fast path, public guard `public ≥ G1 − .02`. Read the live quota before
every push; on refusal record the exact error and stop.

## Addendum (written after the half-T results, before any half-C read of a candidate)

- **T screen.** A candidate is read on half C only if it passes the three numeric acceptance rules on half T against G1 (same population rule as above). The
  screen is `run_audit.py screen-T` (`manifests/screen_T.json`). On half T: R passes; R+U1 does **not** (LIB −.0185 on n = 18 clean molecules, no
  stratum better); R+U1b passes (through POOL clean, n = 11, 4 changed lists); R+U2 passes; R+U1b+U2 passes (through POOL clean). R+U1 is therefore not read on C.
  **Amended before any half-C read of a candidate:** R+U1b and R+U1b+U2 pass the numeric screen on half T only through POOL clean (n = 11, 4 changed lists), U1b
  lowers PUBCHEM clean relative to R (−.0092, n.s.), and it needs a second forward model (frozen GLACIER) plus per-spectrum routing inside the notebook. They are
  **not read on C** (a T-only finding, reported as such). The two candidates read on C, once each, are **R** and **R+U2**. Two reads share one confirmation half;
  they are correlated (R+U2 contains R).
- **R** was frozen from half T (`manifests/R.json`, commit "half-T audit"): G1 minus the library gate (`lib_tau → ∞`), the only borrowed component whose
  removal significantly raised a stratum (PUBCHEM +.0096, cluster CI +.0044 to +.0158) while significantly lowering none.
- **U2's rules** (`manifests/u2_rules.json`) come from the v2 grid (288 rules), defined after the v1 grid (48 rules; best half-T gain +.0014) and after the half-T
  diagnostic `u2_diag_T.json`. Both grids' half-T results are kept (`u2_T_v1.csv`, `u2_T_v2.csv`). Selection rule, fixed before either grid ran: no stratum harmed on
  the clean population, largest PUBCHEM clean gain. Half C was not read.
- **Replay score source.** G1 replayed on the observation-stage scores ("G1_OBS", full candidate coverage) differs from the real G1 output in 558 of 1,135 lists (top-1 in
  19) because the pipeline scores only same-formula groups formed before fusion. All variants are compared against G1_OBS (one score source). The real G1 versus G1_OBS
  on half T is reported in `audit_T.log` (LIB −.0250, POOL +.0156, PUBCHEM −.0007). A candidate packaged as a notebook would score the full fused list as OBS does.
