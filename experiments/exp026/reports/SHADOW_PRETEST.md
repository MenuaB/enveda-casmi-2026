# SHADOW pre-test of the MIR scorer at catalogue set sizes (EXP026 Part A0)

**A0.4 reading: MIR MRR@25 at set size 100 = 0.088 (95% CI 0.062–0.116, n = 264 molecules); threshold 0.10; DEMOTED.** Branch: NC-RET demoted: build Parts C and D first; S1 = P-NET-A0, P-COLL, P-NC-A0; the NC stage (Part A) only if >= 10 days remain before 2026-12-07.

Random-order MRR@25 at set size 100 is .038 and at 40 is .095. SHADOW is drug-like Enamine chemistry whose truths are mostly outside the catalogue: this measures the ranker at catalogue set sizes, not catalogue coverage; it is a prior for the hidden probes, not a verdict, and nothing is tuned on it.

## Funnel (300 sampled water-loss-only molecules unseen by the Mirror)

| Step | Molecules |
|---|---:|
| sampled (seed 26) | 300 |
| truth formula inside the k ≤ 3 hypotheses (formula recall 0.903) | 271 |
| truth retrievable in the ±10 ppm eligible universe window (scored set) | 264 |
| scored sets with 100 members | 264 |
| scored sets with fewer than 100 (whole same-formula set) | 0 |
| Mirror-covered (≥ 95% of candidates scored) | 136 |

Mirror job: 378/378 runner items scored in 225.4 s; stopped by budget: False; fatal: None.

## Rank table (molecules whose truth is in the scored set; bootstrap 1,000 resamples over molecules)

| Group | Order | n | MRR@25 (95% CI) | MRR (95% CI) | top-1 | top-5 | top-25 | random MRR@25 |
|---|---|---:|---|---|---:|---:|---:|---:|
| size-100 sets | final | 264 | 0.088 (0.062–0.116) | 0.102 (0.077–0.130) | 0.045 | 0.129 | 0.330 | 0.038 |
| size-100 sets | mirror | 136 | 0.148 (0.104–0.199) | 0.158 (0.113–0.208) | 0.081 | 0.213 | 0.419 | 0.038 |
| size-100 sets | prior | 264 | 0.038 (0.028–0.050) | 0.052 (0.042–0.063) | 0.004 | 0.042 | 0.322 | 0.038 |
| size-100 sets, 40-subsample | final | 264 | 0.155 (0.126–0.187) | 0.163 (0.133–0.193) | 0.072 | 0.189 | 0.720 | 0.095 |
| size-100 sets, 40-subsample | mirror | 136 | 0.209 (0.160–0.263) | 0.219 (0.169–0.272) | 0.110 | 0.265 | 0.669 | 0.095 |
| size-100 sets, 40-subsample | prior | 264 | 0.107 (0.089–0.128) | 0.114 (0.097–0.134) | 0.019 | 0.133 | 0.746 | 0.095 |
| all in-set (set size = min(100, same-formula set)) | final | 264 | 0.088 (0.063–0.116) | 0.102 (0.077–0.128) | 0.045 | 0.129 | 0.330 | 0.038 |
| all in-set (set size = min(100, same-formula set)) | mirror | 136 | 0.148 (0.100–0.197) | 0.158 (0.114–0.207) | 0.081 | 0.213 | 0.419 | 0.038 |
| all in-set (set size = min(100, same-formula set)) | prior | 264 | 0.038 (0.027–0.050) | 0.052 (0.042–0.064) | 0.004 | 0.042 | 0.322 | 0.038 |
| sets with ≤ 100 same-formula structures = the full set | final | 0 | | | | | | |
| sets with ≤ 100 same-formula structures = the full set | mirror | 0 | | | | | | |
| sets with ≤ 100 same-formula structures = the full set | prior | 0 | | | | | | |
| size-100 sets, Mirror-covered only | final | 136 | 0.137 (0.092–0.188) | 0.149 (0.104–0.196) | 0.081 | 0.199 | 0.382 | 0.038 |
| size-100 sets, Mirror-covered only | mirror | 136 | 0.148 (0.099–0.198) | 0.158 (0.110–0.209) | 0.081 | 0.213 | 0.419 | 0.038 |
| size-100 sets, Mirror-covered only | prior | 136 | 0.038 (0.026–0.053) | 0.051 (0.040–0.063) | 0.000 | 0.029 | 0.368 | 0.038 |

Final = z(Mirror) + 0.5·z(prior), prior = log1p(SID) + log1p(PMID) + 1.0 for COCONUT / LOTUS / NPAtlas membership; z-scores are recomputed inside each set. Mirror-only and prior-only orders are the other rows.
The full same-formula set was scored only where it has ≤ 100 members (DECISIONS.md item 4).

Receipts: `manifests/pretest.json`, `manifests/pretest_molecules.json`, `manifests/decision.json`; Mirror receipt `CASMI_Experiment_026/pretest/mirror_receipt.json`.
