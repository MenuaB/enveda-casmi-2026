# N1 / N1b vs F0: what the network chain changes

F0 is alexchilton's .487 notebook on A0's packaging (EXP029, deviations D1–D9, notebook sha256 24998e46). N1 is F0 plus the one cell that
`alexchilton/casmi26-lb-0-488-peaks-to-structures-network` adds (N-1c), at the source's position, verbatim, plus a receipt (D10). N1b is N1 with `LAM` .35.
Built by `scripts/build_n1.py`; checked by `scripts/presubmit_n1.py` (24 checks).

## The cells

| | F0 (37 cells) | N1 / N1b (39 cells) |
|---|---|---|
| Header (cell 0) | EXP029 F0 description | EXP030 description |
| Guard (cell 17) | arm F0, fixture `exp029-fixture-f0` | arm N1 / N1B, fixture `exp030-fixture-n1` / `-n1b` (same file: the host's visible `sample_submission.csv`) |
| After the v8 rank-1 rule, before the extlib overlay | — | **N-1c** (pinned text, sha256 b6c76c01…, with three anchored D10 receipt lines) and the **D10 receipt cell** |
| Final receipt (cell 36 → 38) | EXP029 receipt | same + `network` field; status "degraded: network stage …" if the stage did not run |
| Everything else | — | byte-identical to F0 (frozen pipeline 28133fd2, 633 pinned assets, ten mounts, the source's docker image) |

N1b differs from N1 in one line: `def _n1c(..., LAM=0.35, ...)` (mathleteutd's edit for its ".492" claim).

## What N-1c does (read line by line; `scripts/n1c_audited.py` holds the audited copy)

- Reads `submission.csv` (the list after the rank-1 rule) and the test spectra; no label, no id list, no network access.
- Per molecule and core adduct (`[M+H]+`, `[M-H]-`): merges the spectra, drops peaks above precursor − 1.5, bins m/z to .01, keeps the top 120 peaks, square-root intensities, unit norm.
- Edges: two molecules sharing an adduct are linked if their modified cosine (direct and precursor-shifted matches, ±.0101) is ≥ `TAU` .6 with ≥ 6 matched peaks; edge weight = best cosine.
- Per linked molecule with ≥ 2 candidates: each candidate gains N = Σ over neighbours of w⁴ × Σ over the neighbour's top 5 (weights ∝ 1/rank) of Tanimoto (Morgan r2, 2,048 bits).
  New order = z(−log rank) + `LAM` × z(N), stable. Unlinked molecules keep their list.
- On any exception the list is left as it was (the cell catches it); D10 records the exception.

## Measured before any score (DECISIONS 3–4)

| Reading | N1 (`LAM` .25) | N1b (`LAM` .35) |
|---|---|---|
| F0's T4 rehearsal outputs, 400 visible molecules (preflight b) | 391 with spectra, 114 with a neighbour, 109 edges; 114 lists changed, **0 rank-1 changes**, 51 s | same network; 114 changed, **3 rank-1 changes**, 35 s |
| 48-molecule CPU replay of the notebook (preflight a) | receipt ok, stage ran (no linked pair on this slice), overlay 10 / 10 | same |
| Fast-path proof | 4 / 4 | 4 / 4 |
| Commit (fast path) | 274 s, receipt ok, output = fixture | 426 s, receipt ok, output = fixture |
| Twin-free proxy reading: Δ NPX | +.0003 [−.0003, +.0012] | −.0038 [−.0100, +.0007] |
| Twin-free proxy reading: Δ CAT2 (pooled halves) | +.0094 [+.0010, +.0183] | +.0096 [−.0043, +.0206] |
| `C_net` = .16 Δ_NPX + .31 Δ_CAT2 | **+.0030** (eligible) | **+.0024** (eligible) |
| Projected hidden runtime | F0's 5.10 h + < 1 min | same |

On the visible test every molecule is a training identity with library match ≥ .988, so the visible reading says nothing about the hidden split; the proxies are the reading.
The planning number for CAT2 (+.0102 / +.0151) was inflated by twins (each CAT2 identity is queried twice and the network links the twins); twin-free, the .25 gain
holds (+.0094) and the .35 gain shrinks (+.0096 instead of +.0151) while NPX loses −.0038.

## Licences and eligibility

No new asset. The cell is the public notebook's code (Kaggle competition notebook, no stated licence; used as a code reference, as the rest of the chain). The host
answered on 2026-10-26 that automated, unsupervised processing across test spectra at inference time is allowed (topic 752297; DECISIONS 2).
