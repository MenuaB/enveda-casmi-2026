# EXP018 — SHADOW fails calibration; the PubChem join is the one change local data supports

**Verdict.** SHADOW v1, a leak-free 1,200-molecule hidden-like test, did **not** pass calibration: it puts F1 only
+.0055 above the EXP013 P-control (95% CI −.0018 to +.0129), against the public +.040. By the rule fixed in advance it
cannot justify a submission, so G1 and G2 were submitted directly and judged on the public score alone. Public:
G1 = __G1__, G2 = __G2__ (F3 .434). __DECISION__

## What SHADOW is

1,200 molecules (3,638 spectra, mean 3.03 per molecule) from Enveda-180 Zenodo (timsTOF, 1,075) and MassBank 2026.03
(125), none in `train.parquet` under any identity we hold (official key, shipped key, pool key, key twins, byte-identical
spectra, MassSpecGym). Formatted exactly like `test.parquet`; labels kept in a separate file; S1/S2 halves by scaffold
(595/605). All leakage tests pass, including a deliberate-overlap test that fails the checker as it should. Full design:
[SHADOW_V1.md](../SHADOW_V1.md). Things that changed the plan:

- **The Mirror in F3 saw 47% of the eligible structures** (EXP016 fine-tuned on a 500k subset of Zenodo/MassBank/train
  spectra). 125 SHADOW molecules are in it; every F3-side claim is read on the 1,075 clean ones.
- **The host's ten adducts include `[M-2H2O+H]+` and `[M-H2O-H]-`**, which EXP015's guessed list had flagged as in-source
  fragments. SHADOW uses the host list; 56% of its spectra are water-loss adducts (the visible test has none).
- **The champion fails closed on molecules it cannot process** (NaN precursor, or no pool structure within 30 ppm). SHADOW
  holds only processable ones. Four builds were rejected before any score existed; one set of runs failed after 46 minutes
  on this (8 molecules). Nothing from the rejected builds or failed runs was scored.
- SHADOW has no class-1 molecules, so it measures class-2/3 behaviour only. 79% of the clean molecules sit in strata
  where every system scores near zero (truth in the PubChem top-25 for 19.6% of PubChem-only molecules, 5.4% of
  water-loss-only molecules, 0% of the 38 absent ones).

## A2 — calibration, and what the Mirror adds

MRR on SHADOW, 1,200 molecules (clean 1,075): **P .1479 (.0937), F1 .1533 (.0944), F3 .1548 (.0997)**. Official-scorer
parity gap 0.0 for all three.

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

Reading: SHADOW is a weak instrument for the champion (most of its molecules are unreachable), and it does not reproduce
the +.040. The Mirror helps where GLACIER is blind (water-loss adducts, negative mode) and costs a little where the pool
already holds the answer; it did not look better on the molecules it was trained on.

## A3 — replay tool

[`replay/fusion_replay.py`](../replay/fusion_replay.py) rebuilds the post-forward-model stages (same-formula
re-rank, gated PubChem merge with promotion, two-engine fusion) from the stage dumps with the pinned `fuse.py` /
`gl_fuse.py`. It reproduces **exactly**: P, F1, F3 and G2J on SHADOW (1,200/1,200 each, from both the notebook's own
post-rerank dump and the raw state) and F1/F3 on the visible fixture (400/400). The packaged notebook cell with the G
settings, executed on a dump, equals the replay for four setting combinations and the F3 defaults reproduce F3's real
output. Any gate, promotion, window or re-rank setting now scores on SHADOW in about a minute on CPU.

## Part B

**Public sources** (hashed in `manifests/public_sources.json`). Alexchilton's map is markdown only. The two code notebooks
are the V18 stack plus: V1.1's official-identity dedup and backfill, nursrijan's one-vote-per-identity fusion
(.435 measured), the GLACIER window 40 → 80 and ICEBERG where GLACIER has no score (.438 claimed), and E006's
window-40 + fallback variant. Everything else is AST-identical to V18 (RDKit pins and wheel selection are
infrastructure). The PubChem join (+.011 claimed) is in none of the three; its source (`huseyinemreaksoy` 0.420 notebook)
was pulled too. Not ported: the DreaMS mass-window fill (no local data; it only fills lists under 25 identities).

**G1** = F3 + window 80 + ICEBERG fallback + metric fusion + safe tail (replay settings, notebook cell verified).
**G2** = G1 + the join (top-50 PubChem-only proposals into engine 1's LightGBM when lib_max < 0.7), a full GPU run.

| SHADOW, Mirror-clean | S1 gain vs F3 | S2 gain vs F3 | Rule (S1 > 0, S2 ≥ +.005) |
|---|---:|---:|---|
| G1 | +.0012 (−.0000 to +.0036) | +.0002 (0.0000 to +.0004) | not met |
| G2 | +.0349 (+.0222 to +.0486) | +.0360 (+.0233 to +.0495) | met |

All-molecule MRR: F3 .1548, G1 .1552, G2 .1892. On SHADOW only the window change moves anything (632 lists, 15 top-1s,
+.0012). The ICEBERG fallback engages on 329 molecules but ICEBERG has no score for any of them (it scores 301 molecules,
all also covered by the Mirror), so it is an exact no-op; metric fusion changes 10 lists and the safe tail 6, none at rank 1.
The join raises the truth's reach into the final top-25 from 16.6% to 19.6% of PubChem-only molecules, and the base list now
carries the PubChem structure for 16.6% of them (0.2% before). S2 was read once per arm (`manifests/s2_ledger.jsonl`).
**Because calibration failed these numbers did not select the arms.**

## Submissions and decision

| Arm | Kernel | Submission | Public | Rule: ≥ F3 − .005 |
|---|---|---:|---:|---|
| F3 (champion) | exp017-f3 v2 | 57055215 | .434 | — |
| G1 | exp018-g1 v1 | 57082723 | __G1__ | __G1R__ |
| G2 | exp018-g2 v1 | 57084212 | __G2__ | __G2R__ |

Both committed on the fast path (G1 396 s wall, G2 277 s; 189.9 s and 234.2 s of quota). Each commit's output equals its
fixture byte for byte and the Mirror smoke test ran on the real T4. Local proofs: four fast-path scenarios per arm pass.
The G2 rehearsal on the visible test (1.08 h, 8.7 GB peak RAM) differs from the F3 visible output in 5 of 400 lists, no
top-1 (batch-composition noise in Mirror scores, as EXP017 found); on SHADOW (1,200 molecules) G2 peaks at 27.9 GB against
F3's 25.0 GB. The EXP014 probes died at scoring on RAM, so G2's memory is the risk to watch.

## Resources against caps

| | Cap | Used |
|---|---:|---:|
| Local H100-hours | ~30 | **19.3** (15.7 on the runs behind results; 3.6 on cancelled/failed ones), peak 4 GPUs |
| Disk | ~60 GB | 9.2 GB |
| New Kaggle versions | 3 | 2 (G1 v1, G2 v1) |
| Submissions | 2 | 2 |
| Implementation repair | 1 | 0 (one bug caught locally by the integration run) |
| Kaggle GPU quota | 21,600 s | 1,516.8 s used in total |

## What this supports, and what it does not

- **Supported:** SHADOW can score the whole pipeline on molecules it never saw, but only as a diagnostic: it does not track
  the leaderboard. The replay tool is exact. The join helps class-2/3 molecules locally by +.035 MRR (a gain in the pool
  of reachable molecules, not in ranking power).
- **Not supported:** that SHADOW selects champions; that the Mirror helps in general (it helps where GLACIER is blind and
  hurts slightly elsewhere); that the public delta in G1 does anything on class-2/3 molecules (+.0012, from the window
  change alone).
- **Limits:** one 1,200-molecule draw, 79% of it near-unreachable; adduct mix unlike the visible test; public score SE ≈
  ±.016, so a difference under about .005 is not evidence.

## Next

Replace the calibration target: a SHADOW-like set with class-1 molecules mixed in at the leaderboard's shares, or evaluate on
the stratum where SHADOW and the leaderboard agree (core adducts, pool/COCONUT truth). Raise candidate recall for
PubChem-only truths (19.6% in the top-25) before more reranking. If G2 holds on the public split, its join is the base.
