> Saved by the lead session from the Part F sub-agent's hand-off message (2026-11-02); the body below is the agent's text unchanged. Its branch `exp/027-partf` (HEAD ccf103d) was merged into `exp/027-credited-half-matcher`,
> so the repo files it lists under "Files" are now under `experiments/exp027/` in this worktree.

# EXP027 Part F: MIRROR-W2 on A0 — hand-off

**Branch `exp/027-partf`, HEAD `ccf103d`.** The builder, logic, tests and scripts are at `8c1de8c`. The notebooks were built from that commit, and the builder has not changed since. Nothing was pushed, uploaded, created on Kaggle or submitted. `STATUS.md`, `DECISIONS.md` and `PLAN.md` are untouched.

**`partF/REPORT_F.md` is not in the repo.** The harness refused the write ("subagents should return findings as text"), and I did not work around it. The report is below. Please save it as `experiments/exp027/partF/REPORT_F.md` unchanged. `DECISIONS_F.md` (F1-F15) is committed, and every number below is also in the committed evidence files.

## Pass/fail

| | item | result |
|---|---|---|
| (a) | unit tests | **PASS**: 22 passed (17 new in `tests/test_mw2.py`, plus 5 existing probe tests) |
| (b) | weight-0 parity, 48-slice | **PASS**: job 372789, `submission.csv` sha256 `e69a1b00fe3ec765ae12c337ee483e4d88e2c58f60ecd06e162f5503296209d4`, `cmp` byte-identical to `CASMI_Experiment_026/runs/ncm48/submission.csv`. The pipeline's own E006+E2R2 file is identical too. |
| (c) | weight-2 full run | **PASS**: job 372814. 18 of 48 rows changed (all 18 Mirror-eligible molecules), 10 rank-1 changes. 28 of 28 real-[M+H]+ rows and 2 of 2 untrained-adduct rows are byte-identical. 18 of 18 scored, 0 failed open, 0 not reached by the budget. |
| (d) | fast-path proof 4/4 | **PASS** for `mw2_final` (CPU job 372790) and `mw20_final` (372815) |
| (e) | output size | 48-slice: 68,980 B against A0's 68,880 B (+100 B). A0's "visible output" is the 400×`CCO` placeholder fixture (43,619 B), and MW2's fast-commit output is that same file. |

## Design answer: where the weight enters

**The Mirror term can be added in the E006 joint re-rank itself, not only post hoc.**

- A0 embeds the pinned pipeline as a base64 notebook (outer cell 10). `runner.py` executes all its cells in one scope.
- The E006 overlay (`_factorial_entry` → `rerank_row`, window 40) is frozen cell 52. It runs after the engines, ICEBERG/GLACIER, N1 and v7c.
- At that point the following are in scope: fused RRF `scores`, `keys`, the ICEBERG dict, the GLACIER dict (`gl_of`, including N1 proxies), `FRAG_GAP`, `_form2`, `cands`, `te`, `ice_fuse` and `gl_fuse`.
- EXP024's three text anchors occur exactly once each in A0's cell 52.
- After the overlay come E2R2 and `export_evidence`. Then the driver's neural scorer, consensus (w_top .25 / w_mid .75), fragment check and merge operate on exactly those 25 candidates.
- A Mirror-driven change therefore reaches them and is partly diluted by the neural order. On the slice the downstream layers neither undid nor added a rank-1 change: the pipeline file shows the same 18 changed rows and 10 rank-1 changes as the final file.

**Target behaviour is EXP024's `B1W20`**: arm B1 at weight 2.0, public .471 on B0 (from `exp024/STATUS.md` and `manifests/package_b1w20.json`).

- For a molecule the Mirror scored, the Mirror takes the GLACIER slot: `z(ranker) + ICE_LAM·z(ICEBERG) + MIRROR_LAM·z(Mirror)` within same-formula groups, slots preserved.
- A molecule counts as scored if it has no real [M+H]+, at least one of the 8 trained adducts, and at least 2 window candidates finitely covered.
- The N1 proxy GLACIER and v7c are not used for those molecules.
- Molecules with a real [M+H]+, molecules the Mirror did not score, and the E006 control reconstruction are never touched.
- Weight 0 gates the branch off (`MIRROR_LAM > 0` required), so weight 0 is A0's own code path, not "B1 with weight 0".

## Exact diff against A0

Full text is in `partF/diff_vs_a0_mw2.diff` (regenerate with `partF/diff_vs_a0.py`).

**Frozen pipeline**: 59 of 61 cells are byte-identical to A0's. A decode/re-encode round trip of A0's blob reproduces its bytes (asserted).
- **E1**: one new cell before the E006 overlay. It is EXP024's `mirror_stage_cell('B1', lam)` with one substitution (`EXP012_STAGE_RECEIPTS` → `EXP025_STAGE_RECEIPTS`) and a 4-line preamble binding `MIRROR_ROOT` to the mount the driver verified.
- **E2**: overlay cell, +25/−1 lines in three places: audit fields; the B1-only Mirror branch (`if ice and gl:` → `elif ice and gl:`); an `exp027_mw2` report block.
- Blob sha256: A0 `28133fd2…` → MW2 `ff335283…` (MW20 `2ea448c8…`).

**Driver**: 22 of 26 outer cells are identical.
- **O1**: integrity cell regenerated with the Mirror mount rows. The regeneration without the extra mount is asserted equal to A0's first. 628 files, 19.14 GB (A0: 587).
- **O2**: new verification cell before the guard. It pins the manifest sha (`0f6dc57f…`) and the EXP016 source-checkpoint sha (`7dbf47c4…`), and checks at run time that the Mirror runner's `gl_fuse.py` equals A0's bundle copy (`ea390f5f…`).
- **O3**: guard arm constants and fixture mount. EXP024's commit-time Mirror smoke is appended, with names adapted.
- **O4**: receipt-merge cell after A0's receipt cell. Status becomes `degraded` unless the stage health starts with `MIRROR OK`.
- **O5**: header and kernel metadata. Datasets are A0's six plus `exp020-mirror-v2` plus `exp027-fixture-mw2`.

**Notebooks** (`CASMI_Experiment_027/package/`):
- `mw2_v0` and `mw2_final` are byte-identical, sha256 `5c22ddb6517c15cef85aebe7b1a8ca6ad39435a8f072624cfab62335feeb4598`.
- `mw20_v0` and `mw20_final` are byte-identical, sha256 `d767c4097cdd161e2931b7777b30908a114e598348ccfec5e275da533681c5d3`.

The fixture is A0's own committed fixture (`fixture_A0.csv`, sha256 `34c45718…`, the host `sample_submission`), re-labelled and never scored.

## Evidence

**Tests.** The patched `rerank_row` is extracted from A0's real cell and run on synthetic molecules.
- Weight 0 equals A0 exactly.
- A mutation test (gate removed) breaks that parity.
- Weight 2 touches only scored molecules.
- The port equals EXP024's B1 text at weight 2.0 row for row, and EXP024's B0 equals A0.
- The re-rank arithmetic is checked against an independent z-score (ddof 1, same-formula groups, slot preservation).
- The stage cell is exec'd with stub runners: selection of blind trained-adduct molecules only, groups of 8, fail-closed when nothing scores, per-molecule fail-open, run-cap skip.

**Weight-0 run (job 372789, H100, 38 min 15 s):**
- Receipt `ok`.
- Mirror stage scored 18 of 18 molecules (1,630 candidates, 72 s).
- Overlay `mirror_rows` is 0.
- Branch counts equal A0's (frag_gap 6, glacier 41, ice_fallback 1).

**Weight-2 run (job 372814, H100, 36 min 53 s, receipt `ok`):**

| 48-slice | rows | changed vs A0 | rank-1 changed | set changed | order only |
|---|---|---|---|---|---|
| all | 48 | 18 | 10 | 17 | 1 |
| real [M+H]+ | 28 | **0** | 0 | 0 | 0 |
| no real [M+H]+ | 20 | 18 | 10 | 17 | 1 |

- The "no real [M+H]+" row is 18 Mirror-eligible molecules plus 2 with no trained adduct.
- Overlay: `mirror_rows` 18, all 18 changed, 10 rank-1 changes. Branches: frag_gap 2, glacier 28, mirror_b1 18.
- Mean 3.7 replaced candidates per changed row.
- Mirror stage: 1,630 candidates, 49 spectra (NH4 23, water loss 12, [M-H]- 8, Na 4, K 2), 67.7 s, 0 runner errors.
- Output sha256 `6b891a6c26af04994015e63b80db3b93ac19a732978ff97a94417059b0754fa8`.

**Fast-path proof** (`fastpath_proof_mw2.json`, `fastpath_proof_mw20.json`): fixture and re-encoded input take the fast path, altered input and rerun environment take the full path. The fixture scenarios also ran the commit-time forward-model and Mirror smokes on CPU, and the receipt records `mirror_smoke` ok.

**Memory**: whole-job peak 28.1 GB including page cache (31.1 GB for the weight-0 run), largest process 8.2 GB RSS, no OOM event. `--mem=29G` is not enforced by the step cgroup here (`memory.max` = max).

## Runtime estimate for the hidden run (9 h limit, T4, ~29 GB)

A0 is about 4.5 h (as you gave it). Added: the verification cell and 59 MB of extra hashing (seconds), plus the Mirror stage.
- About 4.0 s per eligible molecule on the H100 here (72 s / 18 molecules). EXP024's SHADOW-400 run gave 849 s / 194 molecules.
- About 7 s per molecule on a T4 at the 1.7 factor from the cluster notes.
- Eligible molecules, counted from test-file adducts: the visible set has 32 of 400 (about 4 min); a SHADOW-like set has 194 of 400 (about 25 min).
- The stage budget is capped at 3,000 s and by the 27,000 s run cap, weakest-library molecules first. Worst case is +0.83 h, and molecules not reached keep A0's logic.
- **Expected total about 4.6–5.3 h.**

## Three most important caveats

1. **The score effect is unmeasured, and nothing was run on Kaggle.** No labels were read.
   - Not exercised on Kaggle: the hidden T4 run, Python 3.13, the real 29 GB limit, and a GPU Mirror smoke at commit (only run on CPU here).
   - Not created: the `exp027-fixture-mw2` dataset. The existence of `menoobedrosian/exp020-mirror-v2` on the account is assumed from EXP024/EXP027.
   - EXP024's evidence is on B0: public .464 / .466 / .471 for weights .5 / 1 / 2, with BENCH POOL loss growing (−.010, −.0125, −.025). On A0 the neural, consensus and fragment layers sit after the Mirror, so those numbers do not transfer exactly.
2. **The 48-slice over-represents eligible rows.** 18 of 48 rows are Mirror-eligible (37.5%). On the visible test file only 32 of 400 (8%) are, so the arm can move at most that share of rows, and the hidden share is unknown. Weight-0 parity is shown on this one 48-slice (single run, GPU determinism assumed).
3. **Fail-closed rule inherited from EXP024.** The stage raises, and the notebook fails, if Mirror-eligible molecules exist and none scores. Per-molecule gaps fall open to A0's logic, and the receipt turns `degraded` unless health is `MIRROR OK`. A dead Mirror therefore fails the run instead of scoring as "MIRROR-W2", at the cost of a lost hidden run.

## Deviations and reading choices (full text in `DECISIONS_F.md`)

- B1 only; B2 is not ported.
- Gate on `MIRROR_LAM > 0`.
- The weight-0 notebook still runs the stage.
- Memory pops kept as in EXP024. An AST scan shows no later frozen cell reads `P`, `POOL_POP`, `mols` or `bank`.
- Cosmetic: the driver's `FROZEN_STAGE` console labels shift by one for cells ≥ 52. A0 cells were not edited for this.
- Slurm and proof scripts live in `partF/*_f.slurm` and `run_proofs_f.sh`. They point at this worktree, because EXP027's own scripts point at `wt-exp027`.

## Not done on purpose

No Kaggle dataset or kernel was created, pushed or submitted. Steps for you when a slot is free (not executed):
1. Upload `package/mw2_final/fixture_mw2` as private dataset `menoobedrosian/exp027-fixture-mw2`.
2. Confirm `menoobedrosian/exp020-mirror-v2` is attached.
3. Push `package/mw2_final/kaggle` with its `kernel-metadata.json`.

**Files** (repo, under `/mnt/weka/mbedrosian/code/enveda-casmi-2026/CASMI_Experiment_001/.claude/worktrees/agent-a165d0b6dfa8a09d7/experiments/exp027/`):
- `scripts/build_mw2.py`
- `stage/mw2_logic.py`
- `tests/test_mw2.py`
- `partF/DECISIONS_F.md`
- `partF/diff_vs_a0.py`
- `partF/diff_vs_a0_mw2.diff`
- `partF/analyze_rows.py`
- `partF/rows_mw2_48.json`
- `partF/rows_mw20_48.json`
- `partF/fastpath_proof_mw2.json`
- `partF/fastpath_proof_mw20.json`
- `partF/receipts/`
- `partF/run_local_f.slurm`
- `partF/fastpath_proof_f.slurm`
- `partF/cpu_job_f.slurm`
- `partF/run_proofs_f.sh`

**Data**: packages `/mnt/weka/mbedrosian/data/enveda-casmi-2026/CASMI_Experiment_027/package/{mw2_v0,mw2_final,mw20_v0,mw20_final}`, runs `…/runs/{mw20_48,mw2_48}`, proofs `…/proof/finalmw2_*` and `…/proof/finalmw20_*`.
