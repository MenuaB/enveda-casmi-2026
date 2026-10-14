# EXP021 — measure the hidden set: control + attribution probes on R

Designed 2026-10-15. Base: **R** (`exp019-r` v1, public .439). No new
models. This experiment exists to replace guesses about the hidden set with
measurements.

## Why

Three times, a change that brings more PubChem candidates into
weak-library molecules has looked good locally and lost publicly:

| Experiment | Change | Local | Public vs base |
|---|---|---|---|
| EXP018 G2 | PubChem join | SHADOW +.035 | −.016 |
| EXP020 FP1 / GF1 / MF1 | third engine | BENCH half-C +.039 … +.059 | −.022 / −.023 / −.024 |
| EXP013 E | exhaustive retrieval | — | ±0 |

Our benchmarks' PubChem-only stratum is Enveda-180 Zenodo screening
compounds. The hidden set is Enveda's natural products. We don't know:

- where the hidden catalog-only answers live (pool/COCONUT vs PubChem-only);
- how much of R's score sits below rank 1;
- how the hidden molecules spread over library-match levels and adducts.

EXP014 measured only one quantity: on the .393 system, .126 came from
training-identity answers. Its other probes died on RAM, caused by the
memory-heavy E arm that R no longer has.

The public split is ~130 molecules: one molecule ≈ .0077, and each probe
score is rounded to .001. That is coarse, but these are **partitions of
R's own lists**, so they add up exactly and need no noise model across
systems.

## Part A — the EXP020 control (1 submission)

The EXP020 FP1 notebook with the third-engine stage disabled (`MF_W3 = 0`,
empty third-engine lists), everything else byte-identical.

- **Expected: .439.**
- If it is ≥ .435: the EXP020 drop was real harm on the hidden mix.
- If it is lower: the patching or environment changes scores. Stop and
  diagnose before any further packaging work. That would be a bigger
  problem than any model.

## Part B — attribution probes on R

Every probe is R's final lists with a post-processing mask. The mechanism
and placeholders are EXP014's (ordinary molecules under 157 Da, distinct
per row), and the fixed fast path is EXP017's. Port EXP014's
`exp014_probe.py` to R's notebook, capturing provenance from R's own
stages:

- the training-identity key set (EXP014 asset);
- the engine-1 pool keys;
- the per-molecule PubChem-channel keys;
- generated keys (`pid == -1`);
- engine-2 catalogue keys;
- `lib_max`;
- the molecule's adduct set.

The adduct set is read from the runtime test file; it is metadata, not
labels.

**Candidate classes** (disjoint, in this order): TRAIN → GEN → PUBCHEM
(channel-only, not pool) → OTHER (pool/COCONUT/engine-2 non-train).

| Probe | Keeps | Score = |
|---|---|---|
| **P1 TRAIN** | TRAIN candidates at their positions | credit from training-identity answers (redo on R) |
| **P2 PUBCHEM** | PUBCHEM candidates | credit from the PubChem tier |
| **P3 OTHER** | pool/COCONUT/engine-2 non-train candidates | credit from catalogue NP answers |
| **P4 GEN** | generated candidates | credit from class-3 generation |
| **P5 TOP1** | first candidate of each row | top-1 accuracy; R − P5 = credit from ranks 2–25 |
| **P6 LIB-HI** | full rows with lib_max ≥ .9 | credit from library-confident molecules |
| **P7 LIB-MID** | full rows with .7 ≤ lib_max < .9 | credit from the middle band; R − P6 − P7 = the weak band (lib_max < .7, where the EXP020 stage acted) |
| **P8 CORE-ADDUCT** | full rows for molecules with at least one [M+H]+ or [M−H]− spectrum | credit from core-adduct molecules; R − P8 = molecules with only other adducts |

**Closure check:** P1 + P2 + P3 + P4 must equal R's .439 to within
rounding (±.003). If it doesn't, the probe mechanism is broken; stop and
diagnose before reading anything else.

Memory: EXP014's probes died on RAM with the E arm present. Measure the
probe cell's peak RAM in the local rehearsal and keep it well under
R's peak plus 1 GB. Free large structures before building the masks.

## Part C — use the numbers (CPU, same day the scores land)

Write `reports/HIDDEN_PROFILE.md`:

1. **Decomposition of R's .439:** TRAIN / PUBCHEM / OTHER / GEN, top-1
   vs ranks 2–25, by lib_max band, core vs other adducts.
2. **Implied composition:** combine each stratum's hidden credit with R's
   BENCH MRR for the matching stratum to estimate roughly how many hidden
   public molecules each class holds. Give ranges, not point claims.
3. **BENCH v2 weights:** stratum weights derived from (2) for any future
   blended BENCH number, and a list of the BENCH strata that **do not
   represent** the hidden set, to drop from selection.
4. **Decision table, written before the scores are read:**

   | If | Then |
   |---|---|
   | PUBCHEM credit ≤ .02 | Stop all PubChem-expansion work; drop BENCH PUBCHEM from selection. |
   | R − TOP1 ≥ .06 | Ranking inside existing lists is the target: same-formula isomer ordering, where Mirror is strong. |
   | The weak band (lib_max < .7) carries ≥ .10 | Weak-library molecules are worth new work, but on the OTHER class, not PubChem. |
   | GEN credit ≈ 0 and the ABSENT share is non-trivial | Class 3 is untouched by anyone, so it's an option for a dedicated experiment. |
   | Non-core-adduct molecules carry little credit and are many | A model for those adducts is a target, since both FPNet and Mirror fail on them locally. |

5. Recommend the next experiment from the table, with a gate.

## Submission plan (Kaggle 5/day; uses about two days)

- **Day 1:** control, P2 PUBCHEM, P3 OTHER, P1 TRAIN, P5 TOP1. The first
  four give the closure check and the key decision.
- **Day 2:** P4 GEN, P6 LIB-HI, P7 LIB-MID, P8 CORE-ADDUCT.
- Each probe is its own kernel; the kernels differ only in the probe
  constant. Fast path for every version. Read the quota before each push.
- If a hidden run errors, apply one implementation repair per failure mode
  and resubmit it the next day.

## Budget

| Resource | Amount |
|---|---|
| Local H100 | ~4 GPU-hours (one full R + probe rehearsal on the visible fixture, fast-path proofs); at most 2 GPUs |
| CPU | probe tests with the official scorer on synthetic labels |
| Disk | ~10 GB |
| Kaggle | ~9 versions at ~200–300 s of quota each; 9 submissions over two days |

## Tests before any push

- Official-scorer arithmetic on synthetic labels: partition closure, TOP1
  equals top-1 accuracy, and each band and its complement add up to R.
- Placeholders never match and are distinct per row.
- Every class is disjoint, and the classes cover every candidate.
- Fast path: fixture → fast; altered fixture → full; rerun env → full.
- The probe cell's peak RAM is measured.
