# EXP022 — deep probes: R's missing answers are not in R's deeper lists

**Verdict.** Five deep probes of R (`exp019-r` v1, .439) submitted only candidates from R's own deeper orders, with R's final 25 removed. They scored **D1 CAT-A .001, D2 CAT-B .000, D3 GEN .000,
D4 PC .002, D5 CAT-A weak band .000**. Catalogue answers just below the cut are worth ≈ 1 molecule, generated ones 0, PubChem past its 25 1–2 molecules, out of the ≈ 60 public molecules on which R earns nothing.
**No pre-registered rule fires** (CAT .001 < .015, GEN .000 < .008, PC .002 < .015). **EXP023 = new candidates** (class-3 / de novo / new structure sources) behind a no-displacement gate (below). R's submitted lists are unchanged and R stays the base.
Analysis: [DEEP_PROFILE.md](DEEP_PROFILE.md); BENCH: [PART_B_BENCH.md](PART_B_BENCH.md).

| Probe | Deep order (R's final 25 removed), slots 1–25 | Submission | Public | ≈ molecules |
|---|---|---:|---:|---|
| D1 CAT-A | engine-1 pool candidates by ranker score fused with engine 2's top 100 (R's RRF α .6, k 3); generated and PubChem-only keys removed; ranks 1–25 | 57457219 | **.001** | 0.2–1.3 |
| D2 CAT-B | same order, ranks 26–50 | 57457235 | **.000** | 0–0.4 |
| D3 GEN | engine-1 generated candidates (pid < 0, not in pool) by ranker score | 57457252 | **.000** | 0–0.4 |
| D4 PC | PubChem channel order past its 25, non-pool | 57457269 | **.002** | 0.8–1.6 |
| D5 CAT-A weak | D1 where lib_max < .7, placeholder elsewhere | 57457278 | **.000** | 0–0.4 |

Molecules = score × 130 / mean credit per credited molecule (Part B conversion; ±.0005 rounding; model-free upper bounds 2–8 molecules). All five hidden runs completed.

**Part A — observation stage (R's lists unchanged).** Engine 1's full ranker order is read in cell 16 (own try block, read-only). Engine 2's runner writes its blend order to 200 raw entries after R's file. The PubChem order is rebuilt from the channel's own S0 cache, so the channel is untouched. Cell 25 computes official keys (cell 22's metric function, 8/4 workers, 120 s timeout) and builds the orders.
- **Byte-identity gate, 48-molecule BENCH slice:** passed exactly. `submission_R.csv` equals both earlier R runs, and engine 2, PubChem, BASE, ICEBERG and GLACIER stage outputs are identical.
- **Byte-identity gate, visible fixture: not testable end-to-end.** R itself is not run-to-run byte-reproducible there: two earlier plain R runs differ in 2 of 400 rows, through GPU near-ties at engine 1's top-60 cut and in the forward models. With the stage, R's output differs from them in 2 and 4 rows (top-1 always equal). The stages the observation touches are identical (engine 2 bytes, PubChem content). Cells 9 and 16 revert exactly to R's.
- **Cost:** cell 25 took 83 s (visible) and 796 s (BENCH, 1,135 molecules); process peak RAM +107 / +567 MB; whole-tree PSS 16.0 GB on visible, as in EXP021.
- **Hidden runtime:** estimated about 5.4 h against the 9 h limit (margin about 3.6 h). The rebuilt PubChem walk reproduces the channel's own 25 for 400/400 visible and 1,135/1,135 BENCH molecules.

**Part B — BENCH v1 with the observation stage** (5.6 h, committed before any hidden score). **R lists every LIB (83) and POOL (112) truth in its top 25.** BENCH therefore has no missed catalogue or generated answers.
- Of R's 578 BENCH misses, 30 sit in PC 1–25, 39 in PC 26–100, and 509 (88%) in no deep list.
- BENCH probe scores: D4 .0061, all others 0. With EXP021's hidden composition it predicted D1 = D2 = D3 = D5 = 0 and D4 ≈ .001; the hidden scores agree.
- **BENCH cannot calibrate or select a catalogue re-ranker.**

**EXP023 gate** (details in DEEP_PROFILE.md §4). All five must pass before an EXP023 submission:
1. an absent-answer instrument (≥ 150 identity-disjoint molecules whose answer is in no source we use; go / no-go within 2 days);
2. generator top-10 recall ≥ 10% on it;
3. a label-free "R is wrong" detector covering ≥ 30% of R's misses while selecting ≤ 5% of R's credit (lib_max alone fails: R misses 49–73% of molecules in every band below .7);
4. expected public gain ≥ +.01 with the displacement term's upper bound ≤ .005, and LIB / POOL top-1 unchanged;
5. optionally, one hidden mask probe pricing R's credit on the detector-selected molecules (≤ .01).

Tail slots 16–25 hold 0.2% of R's BENCH credit, so they can host new candidates almost for free. A hit there is worth only about .0004 publicly.

**Checks before any push.**
- **Unit tests (11 pass), official scorer on synthetic labels:** a probe's score equals the deep credit R misses; deep rows never repeat R's final 25; the placeholder never matches; D5 = D1 restricted to the weak band; D2 = CAT 26–50; R's `metric_fusion` and the PubChem channel's ordering arithmetic are reproduced exactly.
- **Fast-path proofs for all five kernels:** the fixture and a re-encoded fixture take the fast path; an altered fixture and the rerun environment take the full path.
- **Receipts:** all five commits match their fixtures.
- **Kernels:** they differ only in `EXP022_PROBE` and differ from the rehearsed OBS notebook only in cells 0 and 5.

**Resources.**
- **Local:** 7.6 H100-h (mini 0.5, visible 1.4, BENCH 5.6; at most 2 GPUs at once), CPU tests and proofs, 5.6 GB.
- **Kaggle:** 5 versions and 5 submissions (all on 2026-10-21 00:03 UTC, none refused); 3,556 s of GPU quota (≈ 820 s per fast-path version, more than the plan's 250 s); 5,419 of 21,600 s used, refresh 2026-10-24.
- **Repairs:** none (one diagnostic-only fix before the visible run: the PubChem prefix check read the re-ranked in-memory PC, outputs unchanged).
- **Rules kept:** the quota was read before every push (`manifests/events_ledger.jsonl`); no visible ID or structure was used as a prediction (the visible fixtures are the probe cell's own output, used only for the fast commit); probes submit only deep candidates or the placeholder `C`.
