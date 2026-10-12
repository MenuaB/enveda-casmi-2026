# EXP018 B1 — what the public notebooks change, against V18 and our F3

Sources (hashes in `manifests/public_sources.json`; cell-alignment summaries in `manifests/public_diffs/`; full unified diffs
under `CASMI_Experiment_018/diffs/`). V18 is the common ancestor and our F3 already ports its promotion rule, so each change
is classed against both. Method: cells aligned by similarity; "AST-identical" = same parse tree ignoring bare-string statements
(the public notebooks turned `#` comments into docstrings). Samanyu vs V18: 7 of 9 matched cells byte-identical.

| # | Source | Change | Scientific? | In F3? | Ported to |
|---|---|---|---|---|---|
| 1 | canqiang, samanyu | RDKit 2026.3.3 wheel pin with hard asserts | no (infrastructure) | yes: official RDKit in the main path | — |
| 2 | canqiang | simulator RDKit 2025.3.6 wheel chosen by interpreter tags | no | yes: EXP013 cp313 repair | — |
| 3 | canqiang | engine 2, PubChem worker, gated merge, engine-1 cells | no: AST-identical to V18 | same code | — |
| 4 | canqiang, samanyu | `BASE_TAIL_CANDIDATES`, `FUSION_OVERFLOW`, `PREFUSION_LISTS` capture | feeds 5 and 6 | no (F3 dump keeps base top-25 only) | G1 safe tail (overflow from the fused list; base ranks 26-60 unavailable) |
| 5 | samanyu (v13) | GLACIER/fusion window `FUSE_N` 40 → 80 | **yes** | no | **G1 `window=80`** |
| 6 | samanyu (v14), canqiang E006 | ICEBERG rerank on the fused list where the molecule has no GLACIER score | **yes** | no | **G1 `ice_fallback`** (no-op on SHADOW: ICEBERG has no score where the Mirror has none) |
| 7 | canqiang (v80 overlay, nursrijan) | `metric_fusion`: one vote per metric identity per engine, ranks compacted | **yes** | no | **G1 `metric_fusion`** |
| 8 | samanyu (V1.1) | official-identity dedup + monotone backfill of vacant ranks from overflow/engine/PubChem lists | **yes** (tail) | no | **G1 `safe_tail`** |
| 9 | samanyu (V1.1) | DreaMS mass-window fill when a list has < 25 identities | yes (tail) | no | **not ported**: dataset `hengck23/...dreams...` not held locally; affects only short lists |
| 10 | canqiang | E004 observers, T4/py3.12 preflight asserts, E006 factorial wrapper | no (diagnostics) | — | — |
| 11 | alexchilton | none: markdown only, 17 cells; credits the PubChem join | — | — | pointer to 12 |
| 12 | huseyinemreaksoy 0.421 (pulled in addition) | PubChem join: top-50 PubChem-only proposals into engine 1, `lib_max < 0.7`, plus `pc_join.py` | **yes** | no | **G2** (embedded byte-for-byte, hash in `manifests/build_g2j.json`) |

G1 = rows 5-8 as replay settings; the packaged fusion cell with those settings equals the replay and, with F3's settings,
reproduces F3's real output (`manifests/cell_replay_*.json`). Rows 5-8 are the whole of the .433 → .438 public delta that the
two code notebooks contain beyond V18; the .438/.436 scores themselves are the authors' claims or alexchilton's re-runs (CI-037).
