# Kaggle backlog for after the 2026-10-10 quota refresh

Not an experiment yet. When quota returns: finish EXP014 probes, then run this base fix (it becomes EXP017).

## Base fix: ICEBERG off, V18 promotion, PubChem join

Designed 2026-10-06. Small, parallel to EXP015. Up to two submissions.

## Why

Public measurements (CI-035; `docs/NOTEBOOK_SURVEY_20261006.md` §c2–c4)
show three steps:

| Step | Measured by | Change in public score |
|---|---|---|
| Healthy ICEBERG re-ranking after two-engine fusion | lszlst | costs ~.024 (.393 → .417 when it's switched off on the base list and after fusion, leaving GLACIER on [M+H]+) |
| V18 OR-promotion | bobthebot369 | +.008 (.417 → .425), within noise but positive twice |
| PubChem join | huseyinemreaksoy | +.011 (.409 → .420) on a different base |

Our .393 receipts show healthy ICEBERG and GLACIER, matching lszlst's
"both healthy" .393. Nobody has combined all three. This is the floor every
chapter-2 engine fuses into. It's not the bold part, and it shouldn't take
more than two days.

## Base

The EXP013 P-control package: notebook `f15716d2…`, which pins scientific
notebook `ae501819…`, Python 3.13, the cp313 forward-model wheel, the
immutable popularity snapshot, and healthy simulators. Reuse the EXP014
fast-commit mechanism once EXP014 has it, either by importing it or copying
it with attribution. Don't break EXP014's package.

Remove the E (exhaustive) arm from the scientific path. It added runtime and
measured zero. The P-control path is what we keep.

## Arms

Pull the exact source of
`bobthebot369/enveda-casmi-2026-v18-sovereign-zenith` and
`huseyinemreaksoy/casmi26-v4n-fusion-pubchem-on-public-0-421` and port
their logic verbatim. Record source hashes.

- **F1 = V18 on our stack:**
  - `BASE_ICE=False`: no ICEBERG/GLACIER re-rank of the engine-1 base list;
  - post-fusion re-rank uses `z(RRF) + 1.0·z(GLACIER)` on [M+H]+ only, with
    no ICEBERG;
  - V18 promotion: when `lib_max < 0.9`, move the top PubChem proposal to
    rank 1 if `(S > 6.0 and pop_top >= 5.0) or rel > 250.0`, where
    `rel = fz_top − best_pool_fz` and a NaN `best_pool_fz` gives
    `rel = 1e9`. Take `S` and `pop_top` exactly as V18 defines them.
  - v29 also has a PubChem-list ICEBERG path ("PubChem-list ICEBERG kept"
    when BASE_ICE is off). Port whatever V18 actually does there. Skip
    computing ICEBERG only if V18 makes no use of its scores, and keep a
    receipt saying so.
- **F2 = F1 + PubChem join:** when `lib_max < 0.7`, build full engine-1
  candidate records for the top 50 PubChem-only proposals, append them last,
  and score them with engine 1's LightGBM. Turn PubChem popularity
  re-ranking off for joined rows, as the source does. Keep the gated merge
  for 0.7 ≤ lib_max < 0.9.

## Validation

- Local full rehearsal on one H100 of both arms on the visible fixture.
  Health receipts must show:
  - GLACIER covering every [M+H]+ molecule with non-null scores;
  - ICEBERG used or skipped exactly as V18 does;
  - join counts matching the gate.
  The visible fixture is all library-protected, so expect few changes
  there. That isn't a veto.
- Use the EXP015 harness only if it's ready. It can't evaluate the public
  engines cleanly (they were trained on all identities), so don't wait for
  it.

## Submissions and decision rule (fixed now)

Submit F1 and F2, each as its own kernel with the fast-commit path,
**after EXP014's five probes have been submitted**, within the 5/day limit
and the GPU quota.

- Adopt **F2** as the new base if F2 ≥ F1 − .005. The join has independent
  support, and the public SE is about ±.016.
- Otherwise adopt F1.
- If both score below .405, check health receipts before concluding
  anything.

## Outputs

`manifests/result.json`, `reports/SHORT_REPORT.md`, and the adopted base's
pinned package, which is what EXP018+ fuse into. Also save per-stage dumps
for the visible rehearsal: engine-1 list, engine-2 list, PubChem proposals,
GLACIER scores. That allows a later CPU replay of fusion.
