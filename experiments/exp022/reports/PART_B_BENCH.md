# EXP022 Part B — what R's deep orders hold on BENCH v1

Written 2026-10-20 ~15:00 UTC, before any EXP022 hidden score exists (the five probes are committed on Kaggle but not submitted).
Run: R + observation stage (`OBS` notebook) on BENCH v1, local H100, 20,271 s (5.6 h), 1,135 / 1,135 molecules, job 347814. Numbers: `manifests/bench_deep.json`,
per molecule `manifests/bench_deep_per_molecule.csv` (script `scripts/bench_deep.py`). Every deep order excludes R's final 25, so a deep credit is credit R misses.
Key matching was checked against the official per-molecule evaluator: R's BENCH MRR .3188 both ways, 0 of 1,135 per-molecule disagreements
(EXP019's replayed R on the same BENCH: .320; run-to-run drift).

## Truth positions for the molecules R misses (truth not in R's final 25)

| Cell | n | R MRR | missed by R | CAT 1–25 | CAT 26–50 | CAT 51–100 | GEN 1–25 | PC 1–25 | PC 26–100 | in no deep list |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| all | 1,135 | .319 | 578 | 0 | 0 | 0 | 0 | 30 | 39 | 509 |
| weak band (lib_max < .7) | 927 | .302 | 529 | 0 | 0 | 0 | 0 | 27 | 34 | 468 |
| LIB | 83 | .815 | **0** | – | – | – | – | – | – | – |
| POOL | 112 | .773 | **0** | – | – | – | – | – | – | – |
| PUBCHEM | 881 | .236 | 519 | 0 | 0 | 0 | 0 | 30 | 39 | 450 |
| PUBCHEM core adduct | 428 | .472 | 77 | 0 | 0 | 0 | 0 | 25 | 27 | 25 |
| PUBCHEM non-core | 453 | .012 | 442 | 0 | 0 | 0 | 0 | 5 | 12 | 425 |
| ABSENT | 59 | 0 | 59 | 0 | 0 | 0 | 0 | 0 | 0 | 59 |
| half T / half C | 569 / 566 | .317 / .321 | 287 / 291 | 0 / 0 | 0 / 0 | 0 / 0 | 0 / 0 | 17 / 13 | 22 / 17 | 248 / 261 |

**R lists every LIB and POOL truth in its top 25** (in-list 100%, as in EXP019's replay). BENCH therefore holds **no molecule whose catalogue or generated answer
falls below R's cut**: CAT and GEN never contain a missed truth, and D1, D2, D3, D5 score exactly 0 on BENCH. PUBCHEM truths are not catalogue structures by
construction, so they cannot appear in CAT. The only deep credit on BENCH is PubChem (30 molecules in PC 1–25, mostly core-adduct PubChem molecules).
88% of BENCH's misses (509 / 578) are in no deep list at all (non-core PubChem and ABSENT).

## Probe scores BENCH would give

| Cell | D1 CAT-A | D2 CAT-B | D3 GEN | D4 PC | D5 CAT-A weak |
|---|---:|---:|---:|---:|---:|
| all | 0 | 0 | 0 | .0061 | 0 |
| weak band | 0 | 0 | 0 | .0062 | 0 |
| PUBCHEM core / non-core | 0 / 0 | 0 / 0 | 0 / 0 | .0127 / .0032 | 0 / 0 |

**Expectation for the hidden scores, fixed now.** With EXP021's implied hidden composition (LIB .165, POOL .314, PUBCHEM .114 of molecules; the zero group scores 0),
BENCH predicts **D1 = D2 = D3 = D5 = 0 and D4 ≈ .001**. Any hidden CAT or GEN credit therefore comes from a class of molecule that BENCH does not contain
(catalogue answers that R ranks below 25: the weak-library, timsTOF, natural-product case EXP021 flagged as missing from BENCH).

## Conversion: probe score → molecules

A hidden probe score s on N ≈ 130 public molecules is about **s · N / c** credited molecules, where c is the mean credit (mean of 1 / slot) of a credited molecule.

| Probe | c from BENCH events | c used (range) | molecules per .001 | one molecule scores |
|---|---|---|---|---|
| D4 PC | .230 all, .214 weak band, .218 PubChem core, .197 core + weak (30 events) | .197–.230 | 0.57–0.66 | .0015–.0018 |
| D1, D2, D3, D5 | none (0 BENCH events) | .153–.354, model-based: truth uniform over slots 1–25 (.153), BENCH's PubChem deep shape (.230), R's own rank 2–25 shape on LIB + POOL (.354) | 0.37–0.85 | .0012–.0027 |

Model-free bounds: c between 1/25 and 1, i.e. 0.13–3.3 molecules per .001. Public scores are rounded to .001 (±.0005), so **one molecule is at the resolution limit**;
read differences under .003 as noise. **BENCH cannot serve as the instrument for a catalogue deep re-ranker (the CAT rule's EXP023):** it has no missed catalogue answers to
re-rank. If CAT fires, EXP023 needs a new instrument first (catalogue answers that R misses), not BENCH v1.

## Observation-stage cost on BENCH

Cell 25: 796 s for 1,135 molecules (0.70 s per molecule; 250,650 official keys on 8 workers, no timeouts); the rebuilt PubChem walk reproduces the channel's own 25
for 1,135 / 1,135 molecules (37 molecules needed the extension rounds past 150 raw entries). Process peak RAM 12,658 → 13,225 MB (+567 MB); whole-tree PSS peak 38.0 GB
for 1,135 molecules (16.0 GB on the 400-molecule visible fixture). Hidden-run estimate: about 400 molecules × 0.7 s × ~3.4 (half the CPUs, slower host) ≈ 16 min on Kaggle.
