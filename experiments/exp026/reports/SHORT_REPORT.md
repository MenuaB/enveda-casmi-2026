# EXP026 — candidate lists for the molecules that earn nothing: NC-RET, SIB, DISTINCT, probe-gated on A0

**Verdict.** **No arm beats A0; A0 (public .477) stays the base, B0 (.463) the fallback.** All three levers were closed by rules written before any score: SIB failed its network gate on BENCH and the visible set, DISTINCT failed its BENCH reorder test, and the no-core-adduct retrieval probes both read **.007**, the same as A0's own rows on those molecules, so **B1 (kill) fires**. One reading limit is recorded plainly: a hidden rerun gives no file size or receipt, so "NC-RET earns nothing beyond A0" and "the NC stage fell back to A0's rows" produce the same three scores and I cannot tell them apart (section 3). A0's rows earn **.007** (1.5% of .477, about 0.9 of a public molecule) on the molecules with no [M+H]+ and no [M-H]-: that group is not where the remaining public score is. Recommendation for EXP027: **MIRROR-W2 on A0, then CONSENSUS, then XENC** (Ideas 5-7; both gates failed). Final picks stay with the user; see `docs/FINAL_CANDIDATES.md`.

## 1. Probe table (hidden public split; one public molecule at rank 1 is about .0077; scores read to ±.0005)

| Probe / arm | What it submits | Kernel / submission | Code commit | Public | Reading |
|---|---|---|---|---:|---|
| P-NC-A0 v1 | A0 rows on NC molecules, `C` elsewhere | `exp026-p-nc-a0` v1 / 57853274 | f8e0478 | .477 | **not a probe reading**: the NC cell raised a NameError (`find` was local to A0's guard cell; the fast path never reaches the cell, so the commit run could not show it) and failed open to A0's unmasked file. Known before the score (DECISIONS 24) |
| **P-NC-A0 v2** | same, repaired cell | `exp026-p-nc-a0` v2 / 57856386 | db5b7f9 | **.007** | credit A0 earns on the no-core molecules |
| **P-NC-MIR** | NC rows (catalogue tier CAT, Mirror + prior, 20 NC slots + A0's top 5 at 21-25) on NC molecules, `C` elsewhere | `exp026-p-nc-mir` v1 / 57856491 | db5b7f9 | **.007** | = P-NC-A0 |
| **P-NC-FPM** | same with the FPNet-logit fingerprint score added (measurement only; v3 weights not eligible) | `exp026-p-nc-fpm` v1 / 57856767 | db5b7f9 | **.007** | = P-NC-A0 |
| P-COLL, P-NET-A0, P-SIB, A0+NC-best, NC-CAT+ | not run | | | | D1 failed (P-COLL was filler); Part C gate failed (SIB, P-NET-A0); B1 fired (NC arm, CAT+ is B5 only). DECISIONS 14-16, 29 |

Every probe: fast-path proof 4/4 scenarios on CPU (`manifests/fastpath_proof_*.json`), commit-run receipt, ledger rows in `CASMI_Experiment_026/ledger.jsonl`. File size and hidden receipt could not be checked (the competition API exposes neither; DECISIONS 26). The masking took effect in all three repaired kernels (.477 → .007), so the NC cell ran at least to its placeholder-first write.

## 2. Rules that fired (`manifests/decision.json`, applied mechanically; thresholds fixed before any score)

| Rule | Reading | Outcome |
|---|---|---|
| A0.4 (SHADOW pre-test of the MIR scorer at catalogue set size 100) | MRR@25 **.088** (95% CI .062-.116, n = 264 molecules), threshold .10; 128 of 264 in-set molecules have no Mirror-scorable spectrum; on the Mirror-covered ones Mirror .148 / final .137; random .038 | **NC-RET demoted** (C and D first; NC stage built afterwards: 36 days left > 10) |
| D1 (DISTINCT, BENCH, B0 lists) | 15 collision groups, 5 resolved, 5 rows changed, ΔMRR@25 **-.0009** (CI -.0022 to 0) | **fails**: no DISTINCT arm; P-COLL filler only (not run) |
| C gate (SIB network) | no τ_c in .5-.9 gives BENCH edge precision ≥ .6 with ≤ 10% of visible molecules connected; best τ .9: precision .393, connected share .125; anchors with lib_max ≥ .9: BENCH precision .431 (31/72) vs the plan's .9 | **SIB stopped**; P-NET-A0, P-SIB dropped (the user is asked whether the gates were mis-specified; I did not relax them) |
| **B1** (kill) | max(P-NC-MIR, P-NC-FPM) = .007 < .008 | **fires: NC-RET dead**; B2, B5, B6 do not (FPM = MIR) |

## 3. What the NC result can and cannot say

- **A0's own credit on the no-core molecules is .007** (P-NC-A0 v2), against .004 estimated for R in EXP021 and .075 for the wider "no [M+H]+" group of EXP025 (that group includes [M-H]-). One public molecule is .0077, so the whole group is worth about one public molecule; probes measure credit, not molecule counts (EXP021 caveat).
- **The two NC arms equal P-NC-A0 to three decimals.** If the stage ran, the catalogue lists earned the same credit as A0's rows (within ±.0005) and the group is mostly class 3 or unreachable. If the stage failed open at the hidden rerun, `apply_arm` keeps A0's rows and both arms *are* P-NC-A0 by construction. Nothing observable separates the two (no hidden file size, no receipt; DECISIONS 26).
- **Why I do not read it as certainly "ran":** on the local 500-molecule replay (`manifests/nc_overlap_slice500.json`, no labels, nothing tuned) the NC row's rank-1 equals A0's rank-1 for only 7.8% of molecules, A0's rank-1 sits at slots 21-25 of the NC row for 61.6%, and the top-25 overlap is .444. A working stage usually changes an A0 hit's rank, so two exactly equal scores make a fall-back less unlikely than a coincidence. The stage did run correctly everywhere I could observe it (A6 below), and the same runner worked at the hidden rerun in EXP025.
- **Rule followed:** no score-based retry (DECISIONS 26, 29). If the user wants the ambiguity closed, one diagnostic submission could do it: NC rows only, no A0 rows kept, `C` elsewhere; a fall-back would then score .000 and a working stage its own credit. It costs one submission and about 5 hours of hidden run and changes no decision unless it reads above .008.

## 4. Machinery and rehearsals (A6)

- **NC stage** (`stage/nc_stage.py`, derived from the NOH stage by `scripts/make_nc_stage.py`; row writer `stage/nc_rows.py`; builder `scripts/build_nc.py`): formula hypotheses (k ≤ 3) → same-formula candidates restricted to tier CAT (pipeline pool | train library | COCONUT | LOTUS / NPAtlas | ChEBI / LIPID MAPS; CAT+ adds PubChemLite) → N_max 300 → per-spectrum Mirror → z(Mirror) + 0.5 z(prior) [+ 4 z(fingerprint) for FPM]. NC = no [M+H]+ and no [M-H]- spectrum with a 10 ppm numeric mass check. HAS_H and NEG_ONLY rows are byte-unchanged (asserted in the receipt); with the stage off the output is byte-identical to A0 (48-slice, 16 NC molecules).
- **Sanity on catalogue answers** (NEG_ONLY POOL / LIB molecules, machinery only): truth in CAT 40/40, MIR MRR@25 .685 (threshold .25).
- **Timing / memory.** 48-slice FPM probe: stage 72 s, receipt merged. A0 on a 500-molecule BENCH slice: 82.5 min to the execution receipt, max RSS 9.43 GB, cgroup peak 16.0 GB incl. page cache, no OOM at 29 GB; the run then stopped in A0's own health check because the slice has no GLACIER-scorable molecule (DECISIONS 28). The NC stage replayed on that run: **500 of 500 NC molecules scored, 0 failed open, 1,522 s on one H100 (3.0 s per molecule), 10.8 GiB, budget 2,700 s not reached** (`manifests/a6_timing.json`). Not measured on a T4 (Kaggle); about 400 molecules in the hidden set, so even all-NC is about 1,220 s at the H100 rate.
- **One process failure, one repair (DECISIONS 24).** P-NC-A0 v1 was pushed before the NC cell had ever executed. Repaired once (`_nc_find`), verified by replaying the cell on a finished run and one full local probe run; the rule "replay on a finished run and one full local probe run before any scored push" is now in the record.
- Assets: tier flags `CASMI_Experiment_026/assets/tier.npy` and Kaggle dataset `menoobedrosian/exp026-nc-assets`, licences in `manifests/assets_manifest.json` (CC0 / CC BY 4.0 / ours; no NIST; no visible test id or structure used).

## 5. Adopted base

**A0 unchanged** (`menoobedrosian/exp025-a0` v2 / 57773927, public .477); B0 `exp024-b0` v1 (.463) is the fallback. No EXP026 arm is a candidate; the three probes are instruments (masked files, not submissions to select).

## 6. Recommendation for EXP027 (both gates failed → Ideas 5-7 per START_AGENT; the NC and network levers are closed unless the user orders the diagnostic)

1. **MIRROR-W2 on A0** (Idea 5, about a day, no training): port the B1 weight arm to A0's E006 overlay with a weight-0 parity check (byte-identical to A0), one submission, kill if below A0 - .003; it can only be an aggressive pick (weight tuned on a public dose-response; BENCH POOL harm grows with the weight). It is the only own-model change with a consistent positive public sign (.464 / .466 / .471 on B0).
2. **CONSENSUS** (Idea 6, 2-3 days, no training): one consensus spectrum per molecule, reorder-only on A0's final 25, BENCH reorder test (HAS_H / NEG_ONLY, paired CI > 0, no stratum harmed) before any submission.
3. **XENC** (Idea 7, 30-60 H100-hours, 6-8 days) only if CONSENSUS shows reorder headroom on BENCH; it is also the compliant stand-in for the neural layer if the user decides one final pick must be clean.
Expected gains are small (mid +.004 to +.006 each; one public molecule is .0077), so none of them should be read from a single public score.

## 7. Resources and deviations

About 3.6 H100-hours of 26 (8 GPU jobs on `research`; CPU jobs on `research_cpu`), 8.1 GB under `CASMI_Experiment_026`, 4 kernel versions pushed, **4 competition submissions of 9-12 planned** (S2-S4 were not needed after B1 and the gates), Kaggle GPU quota 1,840 of 21,600 s (refresh 2026-11-07), none refused. Deviations are in `DECISIONS.md` items 1-29: A0.4 readings, D1 and gate definitions, the PLAN's 467-molecule slice replaced by all 500 BENCH `waterloss_only` + `v7_other` molecules (not reproducible from the repository), the NameError repair (24), hidden-output check limitation (26), the failed 500-slice run and the NC-stage replay (28), Part B and what was not run (29).

## 8. For the user (not decided here)

(1) Whether to order the one-submission diagnostic in section 3. (2) The clean-base trigger (recommendation unchanged: build B-clean as the second final pick only if a unique stage reaches public ≥ .49 by 2026-11-28 or the host says every entry is checked; nothing in EXP026 moves it). (3) Whether to post the forum question on thread 752297 (cross-molecule use of hidden spectra; moot unless SIB is revived). (4) Whether the two SIB network gates were mis-specified for this data (BENCH has almost no analog families; 12.5% of the visible molecules connect even at τ .9); I did not relax them. (5) Final picks.
