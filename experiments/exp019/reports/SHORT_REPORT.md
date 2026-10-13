# EXP019 — a stratified benchmark, an audit of G1, and two candidates (R, R+U2)

**Verdict.** BENCH v1 passes its leakage tests and its sanity check, and the replay reproduces G1 and P exactly. The audit finds one component of G1 whose removal significantly
helps a stratum without hurting any: the **library gate**. **R** (G1 minus the library gate) passes the pre-registered acceptance rule on half C (PUBCHEM +.0042, 95% CI +.0015
to +.0078; no stratum worse). **R+U2** (R plus a gated, deeper PubChem channel) also passes the rule on the Mirror-clean population (PUBCHEM +.0105, +.0036 to +.0182) but has
a significant POOL loss on all molecules (−.0299, −.0684 to −.0002). Both were submitted on the fast path; **both scored .439 on the public split, the same as G1 (.439), and both pass the guard (≥ .419).** The public score cannot tell the three systems apart (SE ±.016; differences under .005 are not evidence), so the choice of base rests on BENCH.

## What BENCH is, and what it is not

1,135 molecules, 3,442 spectra (mean 3.03 per molecule), formatted like `test.parquet`, labels separate, halves T and C by scaffold, leakage tests including a deliberate-overlap test
(all pass). **LIB 83, POOL 112, PUBCHEM 881, ABSENT 59** (T/C: 42/41, 56/56, 441/440, 30/29). The plan's ≥150 per stratum was impossible: 99.6% of the licence-clean MoNA / GNPS /
MassBank spectra of train structures duplicate a train spectrum (142,684 of 143,319), and POOL and ABSENT are everything the clean sources hold. ABSENT scores 0 for every system.
Strata are confounded with instrument (POOL, LIB: public Orbitrap/QTOF records with few peaks; PUBCHEM, ABSENT: Enveda-180 timsTOF). The visible `test.parquet` is not a picture of the
hidden set: every one of its 1,213 spectra is byte-identical to a `train/enveda-180` spectrum. Details: [BENCH_V1.md](../BENCH_V1.md), [PREREG.md](../PREREG.md).

## A2/A3 — instrumented runs, exact replay, sanity check

G1 (with an observation-only pre-rerank dump) and P ran on BENCH (5.1 and 5.3 H100-h). The replay (EXP018's tool, extended; regression-tested against EXP018's on SHADOW: identical)
reproduces **G1 and P exactly, 1,135/1,135 lists, from both the raw and the post-rerank state**. A separate observation stage scored every fused-list candidate per spectrum with
ICEBERG, frozen GLACIER and the Mirror (4.4 H100-h) so variants can be replayed on one score source ("G1_OBS"; it differs from the real G1 in 558 lists, top-1 in 19, because the
pipeline scores only same-formula groups formed before fusion).
**Sanity check (F1 replayed from P's dump − P; F1-from-P matches a real F1 run in 1,199/1,200 SHADOW lists):**

| Stratum | n | P MRR | F1 − P | 95% CI (molecule) | 95% CI (cluster) |
|---|---:|---:|---:|---|---|
| LIB | 83 | .7958 | +.0445 | +.0036 to +.0849 | +.0112 to +.0788 |
| POOL | 112 | .8162 | −.0189 | −.0640 to +.0261 | −.0654 to +.0246 |
| PUBCHEM | 881 | .2119 | +.0055 | −.0049 to +.0162 | −.0043 to +.0159 |
| ABSENT | 59 | 0 | 0 | | |

No stratum shows F1 significantly worse than P: passed (not calibration; it reproduces the sign of the public +.040 in LIB and PUBCHEM, not the size).

## Part B — audit of G1 (half T; replay variants vs G1_OBS; full table `manifests/audit_T.csv`, half-C table read once `audit_C.csv`)

| Component | variant | PUBCHEM (n = 441) | POOL (56) | LIB (42) | reading |
|---|---|---|---|---|---|
| V18 promotion | off | **−.0345** | **+.0292** | +.0118 | mixed: kept |
| ICEBERG on the PubChem list | off | **−.0216** | +.0050 | +.0119 | supported |
| ICEBERG fallback | off | 0 | 0 | 0 | exact no-op on BENCH |
| window 80 | 40 | −.0003 | +.0006 | 0 | neutral (5 lists) |
| metric fusion / safe tail | off | 0 | 0 | 0 | exact no-ops on BENCH |
| **library gate** | **off** | **+.0096** (cluster +.0044 to +.0158) | 0 | +.0028 | **harmful: removed → R** |
| ICEBERG on base list / after fusion | add | −.0093 / **+.0210** | +.0050 / +.0019 | **−.0456** / −.0157 | additions are outside the rule; local ICEBERG-after-fusion gain contradicts the public evidence |

**R = G1 minus the library gate** (frozen on half T before any half-C read, `manifests/R.json`). Sensitivities (±30% thresholds, α, k, gates, slots) are in `audit_T.csv`; none was adopted.

## Part C — our components

- **U1** (GLACIER where it scores, Mirror elsewhere; U1b: z-average on [M+H]+): on the Mirror-clean half T, R+U1 has LIB −.0185 (n = 18) and no stratum better: fails the rule. R+U1b passes only
  through POOL (n = 11, 4 changed lists, +.117) and lowers PUBCHEM relative to R (−.0092, n.s.): not read on C.
- **U2** (gated deeper PubChem channel): truth is in the channel's top 25 for 44.4% of PUBCHEM half-T molecules and in ranks 26-200 for 7.7% (ceiling +.039); the forward model puts the truth first
  among ~175 tail candidates in 11 of 31 molecules. Rules defined on half T (v1 grid of 48: best +.0014; v2 grid of 288, defined after v1 and a half-T diagnostic: +.0046 clean) and frozen
  (`manifests/u2_rules.json`) before any half-C read. Extra T4 runtime: estimated 1.5-2 h (H100 ~12 s/molecule × 1.7), **measured ~2.4 h** from the hidden-run window of the R+U2 submission against R's (below).

## Acceptance on half C (read once per candidate; `manifests/c_ledger.jsonl`)

| Candidate | population | LIB | POOL | PUBCHEM | ABSENT | verdict |
|---|---|---|---|---|---|---|
| **R** | all molecules (n = 41/56/440/29) | +.0183 (0 to +.0549) | 0 | **+.0042** (+.0015 to +.0078) | 0 | **acceptable** |
| **R+U2** | Mirror-clean (17/15/221/18) | +.0265 (−.0529 to +.1324) | **−.0667** (−.1667 to 0.0000) | **+.0105** (+.0036 to +.0182) | 0 | numeric rules pass |
| R+U2 (companion) | all (41/56/440/29) | +.0091 (−.0220 to +.0530) | **−.0299 (−.0684 to −.0002)** | +.0073 (+.0027 to +.0124) | 0 | would fail rule 1 |

Two candidates were read on half C; they share R, and the multiplicity is disclosed. The mechanism for R is the decoy-driven false confidence of the library gate (61% of PUBCHEM spectra have a ≥ .99
twin in train under another structure); for U2 it is forward-model rescue of PubChem-only answers beyond rank 25, at the price of decoys displacing pool answers. **What BENCH does not price:** R's
effect on library-confident molecules (BENCH has ~72 gate-closed molecules; on the visible fixture R changes the top-1 of 11 of 400 lists).

## Submissions and decision

| Candidate | kernel | submission | public | rule: ≥ G1 − .02 (.419) |
|---|---|---:|---:|---|
| R | exp019-r v1 (fast path) | 57114944 | **.439** | passes (≥ .419) |
| R+U2 | exp019-ru2 v1 (fast path) | 57116194 | **.439** | passes (≥ .419) |

Both committed on the fast path (receipt `fast_commit`, output equal to the fixture); the notebooks are reproduced exactly by the replay from their own dumps (R on the visible fixture: 400/400; R+U2 on a
48-molecule BENCH slice with U2 active: 48/48). The public split (~130 molecules, SE ±.016) only guards against a large regression; it did not choose between candidates.
**Decision.** Both pass the guard and tie G1 publicly. Following the plan (new base = the acceptable candidate with the strongest half-C evidence that passes the guard), **R becomes the new base**: it is the one with no stratum worse on either population (PUBCHEM +.0042, 95% CI +.0015 to +.0078, on all 440 half-C molecules). R+U2 is kept as the aggressive candidate and **not adopted**: its PUBCHEM gain is larger on the clean molecules, but POOL is significantly worse on all molecules (−.0299), its public score adds nothing, and its hidden run was longer. The base change is small and rests on BENCH alone; the risk BENCH cannot price (library-confident molecules, where R changes 11 of 400 visible top-1s) is untested by the public score because G1 and R tie.

**Hidden-run time (measured, coarse).** From submission to COMPLETE (polled every 10 min): R about 4.0 h (17:53 → between 21:51 and 22:01 UTC), R+U2 about 6.4-6.5 h (18:49 → between 01:12 and 01:22 UTC). U2 therefore added roughly **2.4 h** on the Kaggle T4, above my 1.5-2 h estimate and about equal to its stage budgets (3,000 s + 4,800 s = 2.2 h): the stage probably ran to its budgets. The hidden logs are not visible, so whether it completed (and changed any list) or failed open to R's lists is not observable; identical public scores are consistent with either a tiny effect or a fail-open.

## Resources against caps

| | Cap | Used |
|---|---:|---:|
| Local H100-hours | ~25 | **18.4** (G1i + P 10.4, observation stage 4.4, R visible rehearsal 1.4, R+U2 integration runs 2.2, fast-path proofs 0.1; the first integration job was disturbed by my renaming its output directory) |
| GPUs at once | 4 | 4 |
| Disk | ~50 GB | 4.6 GB |
| Kaggle versions | 2 | 2 (R v1, R+U2 v1) |
| Submissions | 2 | 2 |
| Implementation repair | 1 | 0 (one bug caught locally by the integration run, fixed before packaging) |
| Kaggle GPU quota | 21,600 s | 510 s used by EXP019 (2,027 s in total this week) |

## Limits

BENCH has 83 / 112 / 59 molecules in three strata and its strata are confounded with instrument; ABSENT is uninformative; the replay uses full-coverage forward scores while the pipeline scores only same-formula
groups; ICEBERG fallback, metric fusion and safe tail cannot be tested locally; R+U2's T4 time is a coarse measurement and its hidden-run outcome (completed or fail-open) is unobservable; two candidates were read on one confirmation half.
