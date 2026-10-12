# EXP018 — SHADOW fails calibration; G1 (.439) is adopted on the public rule, the PubChem join (.423) is not

**Verdict.** SHADOW v1, a leak-free 1,200-molecule hidden-like test, did **not** pass calibration: it puts F1 only +.0055
above the EXP013 P-control (95% CI −.0018 to +.0129), against the public +.040. By the rule fixed in advance it cannot
justify a submission, so G1 and G2 were submitted directly and judged on the public score alone:

- **G1** (F3 + the public frontier delta) **.439**, +.005 over F3 (.434). It meets the rule (≥ F3 − .005 = .429) and
  **becomes the new base**. The +.005 is inside the public noise (SE about ±.016) and SHADOW sees almost nothing in it
  (+.0012 on S1, +.0002 on S2), so this is adoption by non-inferiority, not evidence that it is better.
- **G2** (G1 + the PubChem join) **.423**, −.011 against F3 and −.016 against G1. It fails the rule and is **not adopted**.
  SHADOW had said the opposite (+.035 MRR): the local gain did not transfer, which is what a failed calibration predicts.

## What SHADOW is

1,200 molecules (3,638 spectra, mean 3.03 per molecule) from Enveda-180 Zenodo (timsTOF, 1,075) and MassBank 2026.03
(125), none in `train.parquet` under any identity we hold (official key, shipped key, pool key, key twins, byte-identical
spectra, MassSpecGym). Formatted exactly like `test.parquet`; labels in a separate file; S1/S2 halves by scaffold
(595/605). All leakage tests pass, including a deliberate-overlap test that makes the checker fail as it should
([SHADOW_V1.md](../SHADOW_V1.md)). Things that changed the plan:

- **The Mirror in F3 saw 47% of the eligible structures** (EXP016 fine-tuned on a 500k subset of Zenodo/MassBank/train
  spectra). 125 SHADOW molecules are in it; every F3-side claim is read on the 1,075 clean ones.
- **The host's ten adducts include `[M-2H2O+H]+` and `[M-H2O-H]-`**, which EXP015's guessed list had flagged as in-source
  fragments. SHADOW uses the host list; 56% of its spectra are water-loss adducts (the visible test has none).
- **The champion fails closed on molecules it cannot process** (NaN precursor, or no pool structure within 30 ppm), so
  SHADOW holds only processable ones. Four builds were rejected before any score existed, and one set of runs failed after
  46 minutes on this (8 molecules). Nothing from rejected builds or failed runs was scored.
- SHADOW has no class-1 molecules: it measures class-2/3 behaviour only. Where the truth is reachable at all: pool/COCONUT
  100%, PubChem-only 19.6% (top-25 PubChem list), water-loss-only 5.4%, absent (38) 0%. 79% of the clean molecules are in
  strata where every system scores near zero.

## A2 — calibration, and what the Mirror adds

MRR on SHADOW, 1,200 molecules (clean 1,075). "P" is the EXP013 P-control notebook (`f15716d2…`) with only its E arm removed (EXP017's removal functions; the control ran the E arm after P had written its output) plus two observation-only dump hooks, not the exact notebook that scored .393; F1 and F3 are EXP017's final notebooks, byte-identical. **P .1479 (.0937), F1 .1533 (.0944), F3 .1548 (.0997)**. The pinned official
scorer agrees with the key-based MRR to 0.0 for all three.

| Contrast | n | Difference | 95% CI (paired bootstrap) |
|---|---:|---:|---|
| **F1 − P, all** (calibration) | 1,200 | **+.0055** | −.0018 to +.0129 (**fails**; scaffold-cluster −.0021 to +.0132) |
| F1 − P, core adducts | 323 | +.0133 | −.0123 to +.0399 |
| F1 − P, pool/COCONUT truth | 112 | +.0341 | −.0167 to +.0887 |
| F3 − F1, clean | 1,075 | +.0053 | −.0019 to +.0125 |
| F3 − F1, water-loss-only | 720 | +.0059 | +.0023 to +.0102 |
| F3 − F1, clean negative-mode | 175 | +.0246 | +.0025 to +.0484 |
| F3 − F1, pool/COCONUT truth | 112 | −.0395 | −.0805 to −.0006 |
| F3 − F1, Mirror-seen | 125 | −.0319 | −.0671 to +.0001 |

SHADOW does not reproduce the +.040 and is a weak instrument for the champion (most of its molecules are unreachable).
First measurement of what the Mirror adds on catalog-only molecules: it helps where GLACIER is blind (water-loss adducts,
negative mode), costs a little where the pool already holds the answer, and did not look better on the molecules it was
trained on.

## A3 — replay tool

[`replay/fusion_replay.py`](../replay/fusion_replay.py) rebuilds the post-forward-model stages (same-formula re-rank, gated
PubChem merge with promotion, two-engine fusion) from the stage dumps with the pinned `fuse.py` / `gl_fuse.py`. It reproduces
**exactly**: P, F1, F3 and G2J on SHADOW (1,200/1,200 each, from both the notebook's own post-rerank dump and the raw state)
and F1/F3 on the visible fixture (400/400). The packaged notebook cell with the G settings, executed on a dump, equals the
replay for three non-default setting combinations, and with F3's settings it reproduces F3's real output. A fusion, gate or window
setting now scores on SHADOW in about a minute on CPU.

## Part B

**Public sources** (hashed in `manifests/public_sources.json`; per-change table in [B1_PUBLIC_DIFF.md](B1_PUBLIC_DIFF.md)). Alexchilton's map is markdown only. The two code notebooks are
the V18 stack plus: V1.1's official-identity dedup and backfill, nursrijan's one-vote-per-identity fusion (.435 measured), the
GLACIER window 40 → 80, and ICEBERG where GLACIER has no score (.438 claimed). E006 is the window-40 + fallback variant.
Everything else is AST-identical to V18 (RDKit pins and wheel selection are infrastructure). The PubChem join (+.011 claimed)
is in none of the three; its source (`huseyinemreaksoy`, 0.420 notebook) was pulled too. Not ported: the DreaMS mass-window
fill (no local data; it only fills lists under 25 identities).

**G1** = F3 + window 80 + ICEBERG fallback + metric fusion + safe tail (replay settings, notebook cell verified).
**G2** = G1 + the join (top-50 PubChem-only proposals into engine 1's LightGBM when lib_max < 0.7), a full GPU run.

| SHADOW, Mirror-clean | S1 gain vs F3 | S2 gain vs F3 | Rule (S1 > 0, S2 ≥ +.005) |
|---|---:|---:|---|
| G1 | +.0012 (−.0000 to +.0036) | +.0002 (0.0000 to +.0004) | not met |
| G2 | +.0349 (+.0222 to +.0486) | +.0360 (+.0233 to +.0495) | met |

All-molecule MRR: F3 .1548, G1 .1552, G2 .1892. On SHADOW only the window change moves anything in G1 (632 lists, 15 top-1s).
The ICEBERG fallback engages on 329 molecules but ICEBERG has no score for any of them (it scores 301, all also covered by
the Mirror), so it is an exact no-op; metric fusion changes 10 lists and the safe tail 6, none at rank 1. The join gains
**+.040 on PubChem-only molecules** (45 top-1s gained, 1 lost; truth in the final top-25 for 16.6% → 19.6%) and is **neutral
on pool/COCONUT molecules** (−.002; 4 lost, 3 gained). S2 was read once per arm (`manifests/s2_ledger.jsonl`). **Because
calibration failed these numbers did not select the arms.**

## Submissions and decision

| Arm | Kernel | Submission | Public | Rule: ≥ F3 − .005 (.429) |
|---|---|---:|---:|---|
| F3 | exp017-f3 v2 | 57055215 | .434 | previous base |
| **G1** | exp018-g1 v1 | 57082723 | **.439** | **met: new base** (SHADOW S2 gain +.0002, positive) |
| G2 | exp018-g2 v1 | 57084212 | .423 | not met |

Both committed on the fast path (G1 396 s wall, G2 277 s; 189.9 s and 234.2 s of quota). Each commit's output equals its fixture
byte for byte and the Mirror smoke test ran on the real T4; four local fast-path scenarios pass per arm. The G2 rehearsal on the
visible test (1.08 h, 8.7 GB peak RAM) differs from F3's visible output in 5 of 400 lists, no top-1 (batch-composition noise in
Mirror scores, as EXP017 found).

**Why G2 scored low is not established.** Candidates, none tested: (1) the public split's weak-library molecules are mostly ones
whose answer is in the pool or COCONUT, where 50 injected PubChem decoys cost more than the join gains (SHADOW's pool stratum
shows no gain, n = 112, and its PubChem-only gain comes from structures the leaderboard may not contain); (2) noise: a −.016
single-submission difference is about one standard error; (3) a hidden-run problem (the hidden run has no receipt we can read;
a join failure would fall back to G1 and score .439, so it is unlikely). The EXP014 probes died at scoring on RAM, and G2's
SHADOW peak was 27.9 GB against F3's 25.0 GB, but G2 did score.

## Resources against caps

| | Cap | Used |
|---|---:|---:|
| Local H100-hours | ~30 | **19.3** (16.1 on completed jobs; 3.2 on cancelled or failed ones), peak 4 GPUs |
| Disk | ~60 GB | 9.2 GB |
| New Kaggle versions | 3 | 2 (G1 v1, G2 v1) |
| Submissions | 2 | 2 |
| Implementation repair | 1 | 0 (one bug caught locally by the 32-molecule integration run) |
| Kaggle GPU quota | 21,600 s | 1,516.8 s used in total |

## What this supports, and what it does not

- **Supported:** SHADOW can score the whole pipeline on molecules it never saw, but as a diagnostic: it did not track the
  leaderboard (F1 − P) and did not predict G2. The replay tool is exact. G1 is at least as good as F3 on the public split.
  The Mirror's gain is where GLACIER is blind.
- **Not supported:** that SHADOW selects champions; that G1's components help (only the window moves anything locally, +.0012);
  that the join helps or hurts in general (it helps PubChem-only molecules locally and cost .016 publicly).
- **Limits:** one 1,200-molecule draw, no class-1 molecules, adduct mix unlike the visible test, public SE about ±.016.

## Next

G1 is the base. Do not stack the join as built. To decide whether a gated join is worth another submission, first build a
SHADOW variant with class-1 and pool-answer molecules at the leaderboard's shares (the one stratum where SHADOW and the
leaderboard may agree is core adducts with pool/COCONUT truth), then replay a gated join there. Raise candidate recall for
PubChem-only truths (19.6% in the top-25) before more reranking.

Also: `casmi_harness.adducts.TEST_LIKE` is still EXP015's guess and flags `[M-2H2O+H]+` and `[M-H2O-H]-` (1,492 Zenodo spectra) as in-source fragments, so every harness query set drops them. It should be corrected to the host's ten adducts, with numeric adduct matching, and the flags rebuilt in a new versioned directory (not done here: it belongs to another experiment's package).
