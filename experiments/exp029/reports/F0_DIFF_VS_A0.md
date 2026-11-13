# F0 vs A0: what the .487 chain changes

A0 is busyaprime's .477 notebook with packaging-only deviations (EXP025). F0 is alexchilton's .487 notebook with the same deviations plus D8 / D9 (`scripts/build_f0.py`). The comparison below is between the two source notebooks, read from their text (`manifests/source_audit.json`, cell diffs): what F0 runs that A0 does not.

## Unchanged (byte-identical)

- The frozen 0.465 pipeline. It is embedded as base64 with sha256 `d1e757c2...` in both notebooks, and A0's D2–D5 patches apply to it unchanged. It holds engine 1, engine 2, the PubChem channel, ICEBERG / GLACIER, N1, E006, v7c and E2R2.
- The eight pinned helper modules: runner, export_evidence, neural_scores, submission, ranking, bundle, consensus and outsiders.
- The neural consensus settings: `VARIANT` CUSTOM, `w_top` .25, `w_mid` .75, rescue 0, `RRF_OFFSET` 3.
- The fragment check (`_physical`, sha `eeacdcf0...`) on the V2 order, its `PHYSICAL_POST_SECONDS` 1500 budget, and the provenance reranker (off).

## Added in F0, in run order

| Layer | What it does | Constants (as in the source) | Where |
|---|---|---|---|
| Bundle finder fallback | The v80 kernel output carries a `kit_staged/` copy of the public kit. `find_bundle` therefore finds two matching bundles and asserts, and `_find_bundle_safe` falls back to the attached `casmi-spectrum-model-v1` bundle. | none | cell 13 |
| Second neural scorer | `_swap_to_ours` builds `ours_bundle` from the public kit's model.py, features.py and config.json plus the v80 `final_model.pt` (sha `c08d2101...`). The final lists are scored with both bundles, and the neural score becomes `0.5*z(public) + 0.5*z(ours)` per molecule (cos, fp and std averaged; `neural_ok` is the AND of both). | weights .5 / .5 | cell 15 |
| v8 mass prior (romanrozen) | Neutral mass from the competition's precursor m/z and adduct (median per molecule). For every final candidate it computes ppm = (exact mass − neutral) / neutral. The penalty is −`MASS_W` × ramp(\|ppm − `MASS_CENTER`\| from `MASS_FREE` to `MASS_FULL`). | `MASS_CENTER` −1.5 ppm, `MASS_FREE` 3, `MASS_FULL` 8, `MASS_W` .15 | cell 20 |
| Final layer (baidalinadilzhan / Kunal Desale MID) | Rank 1 is the fragment check's leader on V2 when it moved, else CUSTOM's. Ranks 2–25 are re-sorted by `1/(3+baseline rank) + .75/(3+neural rank) + POP_W·pop/20 + SPEC_W·[library hit]·spectral + NP_W·np + mass penalty`. When the fragment check moved the leader, the old leader is pinned at rank 2. InChIKey14 dedup with in-pool backfill, then empty slots are filled with scored outside candidates. LOTUS backfill is coded but inert: no `candidates_lotus.parquet` is mounted, as in the source. | `POP_W` / `SPEC_W` / `NP_W` .12, `LIB_HIT_GATE` .78, `PIN_OLD_LEADER`, `OUTSIDER_FILL` | cell 21 (A0's merge cell kept only the rank-1 moves) |
| v8 rank-1 rule | If the leader is more than `MASS_LEAD_OFF` ppm from the centre and the molecule's library match is below `MASS_LIB_TAU`, the first of ranks 2–3 within `MASS_FREE` takes rank 1. The learned isomer reranker (RR8) is off at `V8 = 'MASS'`. | `MASS_LEAD_OFF` 5, `MASS_LIB_TAU` .9 | cell 23 |
| extlib overlay (ozertuu, `TAU` .80) | Reference spectra come from takumuhata's extlib (200,724 rows) and MassBank-harmonized (124,160 rows after dropping CASMI subsets, rows without SMILES and rows with < 3 peaks). A reference within 10 ppm + .002 Da of the precursor, of the same ion mode, with sqrt-intensity cosine ≥ `TAU` and ≥ `K_PEAKS` matched peaks promotes its structure to rank 1, inserted if absent and truncated to 25. It does not act when the pipeline's own library match is ≥ `LIB_TAU`. | `TAU` .80, `K_PEAKS` 4, `LIB_TAU` .90, tolerance .015 Da | cell 24 |

## Wall-clock-budgeted stages (the source's own guards; a slower machine can skip them, the source's ±.002 caveat)

| Guard | Effect when it trips | Present in A0 |
|---|---|---|
| `TIME_GUARD_HOURS` 7.5 | The outside-candidate stage is skipped, which empties the final layer's outsider fill | yes (same function) |
| Fragment check: `min(PHYSICAL_POST_SECONDS 1500, 8.55 h − elapsed − 120 s)` | A shorter budget; below 180 s left it is skipped and the V2 control kept | yes |
| Provenance: 8.65 h | off in both | yes |
| RR8 budget 1,800 s, limit 8.5 h | RR8 is off at `V8 = 'MASS'` | no |
| extlib overlay | none (no time guard). Its runtime is measured in the rehearsal and in D9's receipt | no |

## New assets and flags

| Asset | Licence | Flag |
|---|---|---|
| `takumuhata/casmi26-extlib` -> `exp029-extlib` | CC0-1.0 claimed by the owner; empty description; no per-row provenance or licence column | upstream mixed (GNPS / MassBank / MoNA records under their own licences; `manifests/extlib_upstream.json`) |
| `samartalwar/casmi-2026-spectral-library-massbankharmonized` -> `exp029-massbank` | CC-BY-NC-SA-4.0 dataset. Per record: CC BY 49,317, CC BY-NC-SA 32,754, CC BY-SA 21,630, dl-de/by-2-0 20,658, CC BY-NC 8,434, CC0 6,951 | non-commercial (41,188 NC records) |
| `popwenman/casmi26-scorer-train-v80` output -> `exp029-scorer-v80` | the kit is sanpier's Apache-2.0; the output carries no licence of its own | trained by a public script on train.parquet only (sha matches ours; `external_paths` empty) |

A0's other non-commercial or unlicensed assets are unchanged: the v4g bundle (CC-BY-NC-SA-4.0) and the dmitriigluzdov "other" datasets.

extlib's upstream was named against GNPS's full export (DECISIONS 7, `manifests/extlib_upstream_allgnps_cos85.json`). At cosine .85, 98.8% of its rows are GNPS (93.4% MULTIPLEX-SYNTHESIS-LIBRARY), with MassBank 1,526 rows, MoNA 375, and 2,428 rows (1.2%) unattributed.

## Measured (2026-11-13)

| | A0 | F0 |
|---|---|---|
| Public score | .477 (EXP025) | **.487** (ref 58286255; = the source's .487) |
| Hidden run, submission to COMPLETE (includes queueing) | 4.5 h | 5.02–5.10 h (5-minute polls) |
| 48-molecule rehearsal | 37.7 min on an H100 | not run on an H100 (queue estimate Nov 16; DECISIONS 6). CPU replay of the driver cells: 63 s |
| Full path on a Kaggle T4, visible 400 molecules | — | 9,656 s (2.68 h); public pipeline 9,158 s, the two neural passes 88 + 87 s, outsiders 43 + 68 s, overlay 31 s |
| Overlay on the visible 400 | — | 324,884 refs, 0 hits, 0 promotions (the source's own run: 0 / 0) |
| Overlay on the 48-molecule bench replay | — | 10 hits, 10 promotions |

The +.010 cannot be split between the layers: the visible test gives the overlay nothing to act on, and ablations are out of scope (PLAN §4).
