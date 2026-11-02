# EXP027 Part F (MIRROR-W2 on A0) decisions and deviations

Every entry is written before the result it concerns is read. Format: number, decision, reason. Branch `exp/027-partf` (cut from 57d873f). Nothing here touches
Kaggle: no push, no dataset or kernel creation, no submission.

## 2026-11-02 — design readings fixed before any build, test or run output exists

F1. **Where the weight enters (read from the frozen cells, not guessed).** A0's notebook embeds the pinned 0.465 pipeline as a base64 notebook (outer cell 10, 60 cells after A0's
    own receipt cell); `runner.py` executes all of its code cells in ONE scope, then `export_evidence.export` copies the final `submission.csv` to `submission_baseline0465.csv`.
    The E006 overlay (`_factorial_entry` -> `rerank_row`, window 40, `ice_fallback=True`) is frozen cell 52, run in that same scope, so `ICE_SCORES`, `GL_SCORES` / `gl_of`,
    `N1_GL_MIDS`, `FRAG_GAP`, `cands`, `te`, `ice_fuse`, `gl_fuse`, `_form2`, the fused RRF `scores` and the candidate `keys` are all in scope when it runs. The Mirror term can therefore
    be added at exactly the place EXP024's `rerank_row` edit put it (the joint re-rank), not only post hoc. Checked: EXP024's three anchors (`OVERLAY_AUDIT_OLD`,
    `OVERLAY_BRANCH_OLD`, `OVERLAY_REPORT_OLD`) each occur exactly once in A0's frozen cell 52. The downstream layers (neural scorer, leader-safe consensus at w_top .25 / w_mid .75, fragment
    check, merge) read the E006 + E2R2 file, so Mirror-driven order and membership changes in the top 25 reach them and are partly diluted by the neural order; that is a property of the arm on A0,
    not a design choice.
F2. **Target behaviour = EXP024's B1 arm at weight 2.0 (`B1W20`, public .471 on B0, submission 57682979).** Source: `experiments/exp024/STATUS.md` ("B1W20 ... weight 2.0 ... .471") and
    `manifests/package_b1w20.json` (logic B1, `mirror_lam` 2.0). B1 = for every molecule the Mirror scored (no real [M+H]+ spectrum, >= 1 Mirror-trained-adduct spectrum, >= 2 candidates of the
    window finitely covered) the Mirror takes the GLACIER slot of the joint re-rank: `z(ranker) + ICE_LAM z(ICEBERG) + MIRROR_LAM z(Mirror)` in same-formula groups; the N1 proxy GLACIER and the
    v7c fragment gap are not used for those molecules. B2 (Mirror added to B0's own re-scorers) is not ported. The weight is 2.0, fixed.
F3. **Weight 0 = the Mirror branch is gated off (`MIRROR_LAM > 0` required)**, so the E006 code path is A0's own; it is not "B1 with weight 0" (that would still drop the N1 proxy GLACIER
    for Mirror-scored molecules and would not be byte-identical to A0). The weight-0 notebook (`mw20`) still runs the Mirror stage cell, the dataset verification and the receipt cells, so the
    parity test also proves the stage's side effects (the memory pops, the GPU use, the receipts) do not change A0's output.
F4. **Edits to the frozen pipeline, all of them (each anchor asserted, each cell AST-parsed, an unmodified round trip of the blob reproduces its bytes):**
    (E1) one inserted cell before the E006 overlay cell = EXP024's `mirror_stage_cell('B1', lam)` with the single substitution `EXP012_STAGE_RECEIPTS` -> `EXP025_STAGE_RECEIPTS` and a preamble that takes
    `MIRROR_ROOT` from the verified mount (env `EXP027_MIRROR_ROOT`, set by the driver's verification cell; absent -> raise);
    (E2) frozen cell 52 patched in three places (audit fields; the B1-only Mirror branch with the `MIRROR_LAM > 0` gate; one `exp027_mw2` report block). Every other frozen cell is byte-identical
    to A0's. Inserting a cell shifts later cell indices by one; nothing indexes cells by number (the runner's stage-name table only labels progress lines; `outsiders.py` finds the identity cell by content).
F5. **Memory pops kept as in EXP024** (`P`, `POOL_POP`, `mols`, `bank` removed from the pipeline scope before the stage): an AST scan of A0's frozen cells 30-59 shows no read of those names after
    cell 41 (`bank` is already deleted there; `P`, `POOL_POP`, `mols` are read only in cells 37 and 39). The weight-0 parity run exercises this.
F6. **Fail-closed / fail-open (unchanged from EXP024):** the stage raises, and the notebook fails, if Mirror-eligible molecules exist and the stage scored none (a dead Mirror must not be scored as
    "MIRROR-W2"); molecules the stage did not reach (budget) or did not score keep A0's logic (per-molecule fail-open, counted in the receipt). The post-receipt merge cell sets the receipt status to
    `degraded: ...` unless the stage health starts with `MIRROR OK`. Budget, groups of 8, 2 workers and the 27,000 s run cap are EXP024's, unchanged.
F7. **Driver edits to A0's outer notebook (all documented in the notebook header):** (O1) the D1 integrity cell regenerated with the Mirror mount's own MANIFEST.json rows (the regeneration without
    the extra mount is first asserted equal to A0's cell, as `build_probe.py` does); (O2) one new verification cell before the guard cell (single mount, manifest sha pin, source-checkpoint sha pin,
    sets `EXP027_MIRROR_ROOT`; both paths); (O3) the fast-path guard's arm constants and fixture, and EXP024's commit-time Mirror smoke appended to the guard's smoke block (names adapted to A0's guard:
    `_te` -> `_te_fix`, the receipt path); (O4) the frozen blob and `FROZEN_SHA256` in the pinned-sources cell; (O5) one receipt-merge cell after A0's receipt cell; (O6) header and kernel metadata.
    Not changed: every other A0 cell.
F8. **Fixture = A0's own committed fixture** (`CASMI_Experiment_025/package/a0_final/fixture_a0/fixture_A0.csv`, byte-identical, sha256 34c45718... = the host's `sample_submission.csv`, the placeholder A0's
    visible commit outputs; never scored), re-labelled as dataset `exp027-fixture-mw2` / `-mw20`. The hidden rerun takes the full path (EXP026 DECISIONS 29). Consequence for item (e): "A0's visible output"
    is 43,619 B (400 rows of 25 x `CCO`), so the size comparison that carries information is A0's real 48-slice output (68,880 B) against the MW2 48-slice output.
F9. **Rehearsal pass rules (fixed now):**
    (a) the unit tests pass;
    (b) the `mw20` full local run on `inputs/mini48_pt1`'s sibling root: `submission.csv` sha256 equals A0's 48-slice output (`CASMI_Experiment_026/runs/ncm48/submission.csv`,
        e69a1b00fe3ec765ae12c337ee483e4d88e2c58f60ecd06e162f5503296209d4); any difference is a defect to find, never something to adjust around;
    (c) the `mw2` full local run: rows of molecules with a real [M+H]+ are byte-identical to A0's; Mirror stage `MIRROR OK`, 0 eligible molecules unscored, 0 failed open, not stopped by the budget;
        changed rows are reported as counts (rows changed, rank-1 changed, overlay `mirror_rows`, rows changed after the neural / consensus / fragment layers), without a judgement of whether they are good:
        the 48-slice is BENCH, its labels are not read here;
    (d) fast-path proof 4/4 for the final notebook (`run_proofs.sh` scenarios) and for `mw20`'s own notebook only if it is also built final;
    (e) output file size against A0's visible output (43,619 B for 400 rows) and A0's 48-slice output (68,880 B).
    An output that is "worse" or "better" on BENCH labels does not change the weight, the arm or the rules: the weight is 2, fixed.
F10. **GPU rule for the rehearsals:** one GPU job of mine at a time, `research` partition, `--gres=gpu:h100:1`, `--mem=29G`, never `research8`, never an RTX A6000; slurm scripts for these runs live in
    `experiments/exp027/partF/` and point at this worktree (EXP027's own scripts point at `wt-exp027`). If the GPU queue would not release a job in a reasonable time, a CPU replay on `research_cpu`
    of the post-stage code path on A0's finished 48-slice run directory is acceptable and will be labelled as such in the report; it is not a substitute for (b), which needs the notebook end to end.

## 2026-11-02 — input facts and expectations fixed before the first rehearsal result is read

F11. **Cosmetic only:** the driver's `FROZEN_STAGE` table (outer cell 11) names progress lines by frozen cell number; inserting the Mirror cell at index 52 shifts the labels of cells >= 52 by one
    in the console trace (the overlay cell is then printed as "Engine 2 rank-2 placement", etc.). Nothing else reads that table, and the full log is on disk; the table is not edited (A0 cells stay unchanged).
F12. **Mirror-eligible molecules (counted from the test files' adduct columns, no labels): the 48-slice (`CASMI_Experiment_019/bench_mini`) has 48 molecules, 28 with a real [M+H]+, 20 without, 18 of the 20 with
    a Mirror-trained adduct (49 trained spectra); the visible test file has 400 molecules, 366 with a real [M+H]+, 34 without, 32 Mirror-eligible (62 trained spectra).** Expectations written before the run
    (they are checks, not targets): in the weight-2 run the overlay's `mirror_rows` is at most 18 on the 48-slice (fewer only if a molecule has < 2 finitely covered window candidates); every changed row of the
    final file belongs to one of the 18 eligible molecules; the 28 real-[M+H]+ rows are byte-identical to A0's. On a visible-like hidden set about 8% of the rows (32 of 400) can be touched, so the arm's effect is
    bounded by that share (EXP024's B1W20 effect on B0 was +.008, about one public molecule).

## 2026-11-02 — rehearsal readings (rules F9 applied unchanged)

F13. **Weight-0 parity (F9 b), job 372789, H100, notebook `mw20_final` (sha256 d767c409...), commit 8c1de8c:** status complete, return code 0, receipt `ok`. `submission.csv` sha256
    e69a1b00fe3ec765ae12c337ee483e4d88e2c58f60ecd06e162f5503296209d4 = A0's 48-slice output (`CASMI_Experiment_026/runs/ncm48`), `cmp` byte-identical; the frozen pipeline's own output
    (`submission_baseline0465.csv`, E006 + E2R2) is byte-identical too. The Mirror stage ran inside the pipeline at weight 0 (18 of 18 eligible molecules scored, 1,630 candidates, 72 s, statuses ok,
    0 failed open, nothing left to the budget), the overlay recorded `mirror_rows` 0, the branch counts equal A0's (frag_gap 6, glacier 41, ice_fallback 1). The fast-path proof job for `mw2_final`
    (CPU 372790, 4 min 46 s) passes 4 / 4 (the commit-time Mirror smoke ran on CPU in the fixture scenarios and wrote `mirror_smoke` to the receipt).
    Memory note: the `--mem=29G` request is not enforced by the step's cgroup here (`memory.max` = max); peak whole-job memory including page cache 31.1 GB, no OOM event, largest single process 8.3 GB RSS.
F14. **Weight-2 run (F9 c), job 372814, H100, notebook `mw2_final` (sha256 5c22ddb6...), commit 8c1de8c:** status complete, return code 0, receipt `ok`, wall 36 min 52 s. Mirror stage `MIRROR OK: 18 of 18 eligible molecules scored
    (1,630 candidates)`, 67.7 s, 0 failed open, 0 not reached, 0 runner errors. Overlay: `mirror_rows` 18 (= every eligible molecule, so the expectation "<= 18" of F12 holds with equality), 18 changed, 10 with a
    new rank 1 at the E006 level. Final `submission.csv` (sha256 6b891a6c26af04994015e63b80db3b93ac19a732978ff97a94417059b0754fa8) against A0's: 18 of 48 rows differ, all 18 in the Mirror-eligible set (17 with a
    changed candidate set, mean 3.7 replaced candidates, 1 order-only), 10 rank-1 changes; the 28 rows of molecules with a real [M+H]+ and the 2 blind molecules without a Mirror-trained adduct are byte-identical
    (30 of 30); the frozen pipeline's own file (`submission_baseline0465.csv`) shows the same 18 / 10, so the neural, consensus and fragment layers neither undid nor added a rank-1 change on this slice. Size 68,980 B
    against A0's 68,880 B. No labels were read; whether the changes are good is not measured here (BENCH POOL harm grows with the weight in EXP024; the public split is the only reading that counts, F9).
F15. **REPORT_F.md is not in the repository:** the harness refused the write of that file from this (sub)agent session ("subagents should return findings as text"), so the report (design answer, exact diff, evidence with job ids and
    sha256s, runtime estimate, what is not verified) was returned in the hand-off message instead; every number in it is also in this file, `rows_mw2_48.json`, `rows_mw20_48.json`, `receipts/`, `fastpath_proof_*.json` and `diff_vs_a0_mw2.diff`.
    The owner can save the hand-off text as `partF/REPORT_F.md` unchanged. The write was not worked around.
