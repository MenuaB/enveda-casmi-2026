# EXP020 — Mirror-first retrieval over the whole same-formula candidate set

**Verdict (before the public scores).** The plan's bet, *let a forward model choose the candidates*, is only weakly true. A formula-restricted candidate list scored by fingerprint, prior and
(optionally) the Mirror, added to R as a **third reciprocal-rank fusion engine** and applied to molecules without a strong library match (`lib_max < .7`), raises BENCH's PUBCHEM
stratum by +.04 to +.06 MRR on half C, no stratum significantly worse. **Most of that gain does not need the Mirror**: the same list ordered by fingerprint + prior only (**FP**) gives
about 75% of it (+.045 of +.052 on half T) and costs no GPU stage; the Mirror adds about +.007 (n.s.). Pre-registered acceptance on half C: **FP passes all numeric rules**; the Mirror-first
candidate **MF** passes rules 1-2 but fails rule 3 (LIB −.0176: one list of 17). Both were submitted on the fast path (FP1 as the accepted candidate, MF1 labelled "variant"). Public scores:
PUBLIC_PLACEHOLDER. R stays the base unless FP1 passes the guard (≥ R − .02 = .419); DECISION_PLACEHOLDER.

**What it does not do.** Half of BENCH's PUBCHEM molecules (those whose spectra are all [M+NH4]+, [M+Na]+, water-loss or formate/chloride adducts) are at MRR ≈ .02 for R and stay there for
every variant here: FPNet and the Mirror are both uninformative on them, and re-labelling the adduct for the models ([M+NH4]+ → [M+H]+ …) does not repair it. The whole gain sits in the
core-adduct molecules ([M+H]+ / [M-H]-, MF +.111 [+.068, +.160], n = 101, half T).

## Part A — formula hypotheses (half T, 5-fold CV by scaffold cluster)

Hypotheses = universe formulas inside ±10 ppm (median 45 per molecule). Label-free score (conditional logit, fitted on half T): log formula population, library/NP membership of the formula,
votes of the base list, the PubChem channel and engine 2, sub-formula explanation of the peaks (two tolerances), adduct feasibility, mass error. **First version used the harness `has_spectra`
flag, which is true for every BENCH truth (the harness ingested the BENCH spectra): removed** (`manifests/leak_check_has_spectra.json`); the numbers below are the deployable score.

| Stratum | n | recall@1 | @2 | @3 | @5 |
|---|---:|---:|---:|---:|---:|
| LIB | 42 | .976 | 1.000 | 1.000 | 1.000 |
| POOL | 56 | .929 | .982 | 1.000 | 1.000 |
| PUBCHEM | 441 | .914 | .982 | .991 | .995 |
| ABSENT | 30 | .867 | .967 | .967 | .967 |

k = 1 gives 91.7% overall, so the rule keeps formulas until the posterior reaches .99 (at most 3): recall **.982** (PUBCHEM .980), 1.7 formulas and ~7.3k candidates per molecule
(median 5.8k, p90 14k; the true formula's group alone has a median of 6.6k structures in PUBCHEM).

## Part B — candidates, preselection, Mirror scoring (half T, Mirror-clean, per stratum)

Truth in the preselected top N by the PubChem channel's fingerprint score (+ popularity), PUBCHEM n = 441: **.63 @1k, .77 @3k, .96 @10k** (the formula-restricted set holds the truth for .98).
The Mirror (exp020-mirror-v2 runner, bit-identical to v1 at batch 32, 1.9× faster) scored 272 clean molecules × N = 10k × every spectrum. Combination `z(forward) + a z(prior) + b z(fingerprint)`:
a plateau over a ∈ [−.5, 1], b ∈ [2, 6], mean/max/z-mean, N ∈ {1k, 3k, 10k} (MRR .322-.327 on 221 molecules); frozen a = .5, b = 4, mean, **N_max 500** (flat above 500), two-step preselection
(ECFP4 top 4,000, then the full fingerprint score), ≤ 4 spectra.

| Stratum (clean) | n | truth in scored set | recall@25 | MRR Mirror-first list (non-pool) | channel MRR (recall@25) | paired diff vs channel |
|---|---:|---:|---:|---:|---:|---|
| LIB | 18 | 1.00 | 1.00 | (pool answer: all-candidate list .74) | — | — |
| POOL | 11 | 1.00 | .91 | (all-candidate list .61) | — | — |
| **PUBCHEM** | **224** | .56 | .442 | **.336** (all candidates .324) | .273 (.402) | **+.063 [+.034, +.095]** |
| ABSENT | 19 | 0 | 0 | 0 | 0 | 0 |

Frozen GLACIER as the forward model on the 127 molecules it covers: standalone ≈ Mirror (.669 vs .681 MRR on the covered PUBCHEM subset), integrated +.063 vs Mirror +.053 (n.s.).

## Part C — integration into R (replay, half T, Mirror-clean; R replayed on the same scores; per stratum paired molecule-level CI)

| Variant | PUBCHEM (n = 224) | LIB (18) | POOL (11) |
|---|---|---|---|
| I1 replace the channel list | +.015 [−.008, +.040] | 0 | +.030 |
| I2 third engine, all candidates (w = 1.5) | +.073 [+.049, +.099] | **−.093** (4 lists) | −.009 |
| I2 third engine, non-pool only | +.104 | **−.51** | **−.28** |
| **I3 (lib_max < .7) + I2 (w = 1.5, k = 25) = MF** | **+.0514 [+.031, +.075]** | 0 (0 lists) | −.009 (5 lists) |
| I4 U2-style guarded insertion | +.002 [−.007, +.014] | 0 | 0 |
| I4 guard on MF (≤ 1-3 new entries) | +.046 … +.050 | 0 | −.007 |

Selection rule (fixed before reading): the largest PUBCHEM gain among I2/I3 variants with LIB ≥ −.005 and no stratum harmed. Ablation of the third-engine list (same I3 + I2): full +.0514; **no forward
evidence +.0449 [+.028, +.064]**; forward only +.006. The N sweep is flat from N = 500 (+.052; N = 200 +.046, N = 100 +.037). Mechanism diagnostics (half T, applied to 188 of 224): the truth enters R's
top-25 for 11 more molecules (lost 1), rises within the list for 23 (worse for 3), top-1 34 → 47; every gained truth comes from the added list's top 25.

## Acceptance on half C (read once per candidate, `manifests/c_ledger.jsonl`; reference R replayed; rule population = Mirror-clean)

| Candidate | PUBCHEM n = 221 | recall@25 | LIB (17) | POOL (15) | ABSENT (18) | numeric rules |
|---|---|---|---|---|---|---|
| **FP** (no Mirror stage, w = 1.0) | .1663 → .2052, **+.0389** [+.0213, +.0586] (cluster [+.0222, +.0582]) | .317 → .339 | **0.0000** (0 lists) | +.0273 [−.073, +.122] | 0 | **pass** |
| MF (Mirror-first, w = 1.5) | .1663 → .2252, **+.0590** [+.0356, +.0836] (cluster [+.0358, +.0851]) | .317 → .357 | **−.0176** [−.053, 0] (1 list) | −.0060 [−.140, +.110] | 0 | rules 1, 2 pass; **rule 3 fails** |

Companions. All molecules: FP PUBCHEM +.0354 [+.0231, +.0491] (n = 440), LIB +.0329, POOL +.0118 (recall@25 .982: one pool truth pushed out); MF PUBCHEM +.0470 [+.0311, +.0641], LIB +.0186, POOL +.0013.
Mirror-seen molecules (reported separately): FP PUBCHEM +.0319 (n = 219), MF +.0349. Per BENCH subgroup (half T): core adducts +.111 (MF) / +.083 (FP); NH4 / water-loss groups ≈ 0.
**Mechanism (rule 4).** The third engine adds structures that carry strong fingerprint evidence *within the right formula* (FPNet's fingerprint is good on [M+H]+ / [M-H]- spectra: truth rank median 48 in its
formula group, but ranks beyond 25 in R's channel list for 18% of core molecules because the channel ranks across ~45 formulas); reciprocal-rank fusion lifts them into R's list, and R's own same-formula
ICEBERG/Mirror re-rank then orders them. The Mirror in the list adds a small second opinion. The library gate keeps it away from molecules whose answer is a library structure.

## Part D — runtime and the hidden-run limit

Limit (competition page, Code Requirements): **GPU notebook ≤ 9 h run-time**, internet off, `submission.csv`, 5 submissions/day. R's hidden run ≈ 4.0 h (R+U2 ≈ 6.4 h). Mirror throughput: v1 ~90 predictions/s on an H100
(87% of its time was single-process featurisation); v2 (worker-pool featurisation, adduct-independent cache, prefetch) 1.9× wall. **Kaggle T4 measurements**: ~220-270 predictions/s at batch 32 (4 vCPUs);
the stage run on the T4 (python 3.13, 16 molecules, N = 500) took 240 s = 14 s per molecule → **~1.6 h for 400 molecules** (FP-first: CPU only, ~0.9 h). Budget: stage hard limit 9,000 s, so the
whole run stays ≥ 2.9 h under 9 h even if R takes 4.5 h. **Fail open**: a molecule not reached before the budget, or whose stage errors, keeps R's list; a half-scored molecule drops the forward term; the
receipt counts them (tested: tiny budget, broken runner, no-forward). The notebook run was rehearsed on a 48-molecule slice and **reproduced exactly by the replay (48/48 for MF1 and FP1)**; the first
rehearsal exposed a missing `import gc` in the stage block (it failed open, as designed, and was fixed).

## Submissions (fast path for every version; quota read before each push)

| Candidate | kernel | submission | role | public | guard ≥ .419 | hidden-run time |
|---|---|---:|---|---:|---|---|
| FP1 | exp020-fp1 v1 | 57150200 | accepted candidate | PUBLIC_FP1 | GUARD_FP1 | TIME_FP1 |
| MF1 | exp020-mf1 v1 | 57150345 | variant (fails rule 3) | PUBLIC_MF1 | GUARD_MF1 | TIME_MF1 |
| GF1 | exp020-gf1 | GF1_SUB | variant (frozen GLACIER retrieval) | PUBLIC_GF1 | GUARD_GF1 | TIME_GF1 |

The public split (~130 molecules, SE ±.016) cannot see an effect of this size and is only a guard.

## Limits and what to read with care

BENCH strata are small (LIB 17, POOL 15 clean molecules per half) and confounded with instrument; the hidden set's adduct and class mix is unknown and the gain is in the core-adduct group; ABSENT is uninformative; the replay
does not model ICEBERG for the new candidates (no effect on half T: +.0514 with vs +.0521 without); two candidates were read on one confirmation half (shared R); selection among ~70 variants was on half T. The
BENCH-PUBCHEM truths are commercial screening compounds, so the popularity prior is optimistic (weight a = .5 only).

## Resources

GPU ≈ 11 H100-h of 30-40 (half-T scoring 4.5, GLACIER 1, half-C scoring 1, runner/ICE/benchmarks 1, rehearsals 3.5); ≤ 4 GPUs at once; disk 15 GB of 150 GB; Kaggle: 5 versions (2 benchmark kernels, FP1, MF1, GF1), quota used by EXP020 ≈ 1,300 s,
submissions 3 of the day's 5 (+ none refused).
