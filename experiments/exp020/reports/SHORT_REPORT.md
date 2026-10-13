# EXP020 — Mirror-first retrieval over the whole same-formula candidate set

**Verdict. R stays the base; nothing from EXP020 enters the submission.** The plan's bet, *let a forward model choose the candidates*, is only weakly true on BENCH. A formula-restricted candidate list scored by
fingerprint, prior and (optionally) the Mirror, added to R as a **third reciprocal-rank fusion engine** for molecules without a strong library match (`lib_max < .7`), raises BENCH's PUBCHEM stratum by +.04 to +.06 MRR
on half C with no stratum significantly worse. **Most of that gain does not need the Mirror**: the same list ordered by fingerprint + prior only (**FP**) gives about 75% of it (+.045 of +.052 on half T) and needs no GPU
stage; the Mirror adds about +.007 (n.s.). Pre-registered acceptance on half C: **FP passes all numeric rules**; the Mirror-first candidate **MF** passes rules 1-2 but fails rule 3 (LIB −.0176: one list of 17).
Both were submitted on the fast path (FP1 as the accepted candidate; MF1 and GF1, the frozen-GLACIER retrieval, as variants). **All three scored below the guard (≥ R − .02 = .419): FP1 .417, GF1 .416, MF1 .415 (R .439).**
Under the pre-registered rule the guard rejects FP1, so R remains the base. The half-C gain did not transfer to the public split; see "Public scores versus half C" below.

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
| FP1 | exp020-fp1 v1 | 57150200 | accepted candidate | 0.417 | FAILS (< .419) | ~4.8 h (submission to COMPLETE; polled every 5 min) |
| MF1 | exp020-mf1 v1 | 57150345 | variant (fails rule 3) | 0.415 | FAILS (< .419) | ~6.1 h (submission to COMPLETE; polled every 5 min) |
| GF1 | exp020-gf1 | 57151100 | variant (frozen GLACIER retrieval) | 0.416 | FAILS (< .419) | ~5.5 h (submission to COMPLETE; polled every 5 min) |

## Public scores versus half C (what the result does and does not say)

BENCH half C predicted a gain (FP +.0389 PUBCHEM MRR, +.0354 over all PUBCHEM molecules); the hidden runs scored **−.022 (FP1), −.023 (GF1), −.024 (MF1)** against R. The three differences are
almost the same although the three stages differ (CPU fingerprint only, Mirror, GLACIER). That points at what they share: the formula-restricted fingerprint list entering R's fusion as a third engine, or something in the patched
notebook that is common to all three, not at the forward model.

What can be said:
- A difference between two runs of nearly the same pipeline is a paired difference: only molecules whose list changed contribute, so the unpaired ±.016 standard error of a single public score (~130 molecules) overstates the noise of
  a **−.022** drop. I do not read it as noise. It is opposite in sign to the BENCH prediction, and the stage did run (hidden-run times above are 0.8 to 2.1 h longer than R's, close to the T4 prediction of 0.9 h / 1.6 h).
- On BENCH the changed PUBCHEM molecules gain on average about +.3 MRR each (28 changed of 221 for FP). A public-split loss of this size means the hidden molecules the stage touched behave very differently from BENCH's.
- This is the same shape as EXP018's G2: a BENCH/SHADOW gain that the hidden score did not show. BENCH's PUBCHEM truths are commercial screening compounds (the popularity and fingerprint evidence is optimistic for them), and the hidden
  set's adduct, class and library-match mix is unknown. The lib_max < .7 gate was frozen on BENCH; the hidden public split's lib_max distribution is not visible (all 400 visible molecules have lib_max ≥ .988, so the visible commit never exercises the stage).

What cannot be said: which of (a) harm from the third engine on the hidden mix, (b) a difference between the notebook patch and the replay that only appears on hidden data, or (c) something in the stage's behaviour on hidden spectra
(fail-open on a subset, timing) explains the drop. The hidden logs are not visible, the replay reproduces the notebooks exactly on the 48-molecule rehearsal (48/48 for MF1 and FP1) but that slice is BENCH, not hidden data.
**The cheapest discriminating experiment (not run; the quota allows 2 more submissions today):** the same patched notebook with the stage disabled (`MF_W3 = 0`, empty third-engine lists). It should score R's .439 if the patch
and the environment are neutral, and any shortfall would be (b), a patch or environment effect. If it does score .439, (a) is the explanation and BENCH-trained retrieval gating needs a hidden-mix check before use.

The public split cannot select a base on its own (the rule was set that way), and it did not: the accepted candidate failed the guard, so R stays.

## Limits and what to read with care

BENCH strata are small (LIB 17, POOL 15 clean molecules per half) and confounded with instrument; the hidden set's adduct and class mix is unknown and the gain is in the core-adduct group; ABSENT is uninformative; the replay
does not model ICEBERG for the new candidates (no effect on half T: +.0514 with vs +.0521 without); two candidates were read on one confirmation half (shared R); selection among ~70 variants was on half T. The
BENCH-PUBCHEM truths are commercial screening compounds, so the popularity prior is optimistic (weight a = .5 only).

## Resources

GPU ≈ 11 H100-h of 30-40 (half-T scoring 4.5, GLACIER 1, half-C scoring 1, runner/ICE/benchmarks 1, rehearsals 3.5); ≤ 4 GPUs at once, none held at the end; disk 17 GB of 150 GB; Kaggle: 6 kernel versions (t4-bench, t4-stage-test, manifest-check, FP1, MF1, GF1), 3 submissions of the day's 5 (none refused); GPU quota used this week 3,694 s of 21,600 s at the last read.
