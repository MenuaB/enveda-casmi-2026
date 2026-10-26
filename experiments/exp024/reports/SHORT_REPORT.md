# EXP024 — base refresh to the public frontier, then Mirror adduct coverage

**Verdict (to be finished when the scores are in).** B0, a faithful reproduction of `ahmedberatozer/casmi26-v22-n1-challenger`, scored **.463** on the hidden public split (submission 57669743), the source's own public score and +.024 over R (.439): rule 1 is met and **B0 is the new base** (R stays the fallback).
Part B (the Mirror where GLACIER is blind) and Part C (BENCH evidence) are filled in below as they finish.

## Part A — choosing and reproducing a frontier source

**Pull and hash.** `kaggle kernels pull owner/slug/VERSION` returns 403, so versions 16 (dmitriigluzdov) and 47 (flexonafft) could not be pulled; only the latest versions came back, and neither is the version that scored:
dmitriigluzdov's latest ran on Oct 24 (v16 is from Oct 21-22), flexonafft's latest (Oct 26) is a different recipe ("Neural RRF - Offset One", a new `sanpier/casmi-spectrum-model-v1` checkpoint of unaudited provenance), `amrkhalid124/casmi26-upstream-data-v16` is 403 (its current slug is `...-v18`).
`ahmedberatozer/casmi26-v22-n1-challenger` is a single-version kernel (last run Oct 21 15:29) and was pulled and hashed verbatim (sha256 `6ed28d3c...`).
**Leak audit** (static: `scripts/audit_sources.py`, AST and string scan, nothing executed, plus the decoded inner notebook of flexonafft's latest): no hard-coded molecule or spectrum ids (0 of 400 visible), no InChIKey or SMILES literals, no id-to-structure tables in any of the three. The only id use is a run-size switch (md5 of the visible spectrum_id set decides smoke vs full run), as in our own commit switch.
**Assets and licences** (`manifests/dataset_inventory.json`): 15 datasets, 12 already in R; new: sergiomalv ChEBI/LMSD (CC BY 4.0), franciscoangulo PubChemLite (CC0), dmitriigluzdov popularity prior (licence "other"; the four arrays the pipeline reads are byte-identical to our pinned copy). prvsiyan's datasets are CC-BY-NC-SA and ahmedberatozer's / dmitriigluzdov's "other": flagged for the final eligibility review, as for R.
**Selection, recorded before any score** (`manifests/source_selection.json`, commit 86fc354): ahmedberatozer v22, because it is the only candidate whose stated version could be pulled and hashed, it is pipeline-only on R's own lineage (so B0 can be a faithful reproduction with packaging-only changes), and .463 vs .464 / .462 is noise.

**B0 = the source plus packaging-only deviations** (`scripts/build_b0.py`; every anchor replacement is asserted and every wrapped cell is AST-checked equal to its source): D1 integrity layer (205 mounted files / 13.45 GB verified by size and sha256, fail closed, private pinned snapshots of the two new datasets), D2 recording-only preflight (the source asserted Python 3.12 and a T4), D3 uniform full-input execution with canonical input order and the visible-fixture fast path instead of the 12-molecule commit smoke (a commit still proves the forward-model environment: site preparation, ICEBERG and GLACIER on toy molecules), D4 engine 2, the PubChem channel and the main engine fail closed with receipts and engine 2 must report both catalogue additions (the source silently skips PubChemLite on any error), D5 receipt and optional stage dump, D6 every later cell under the fast-path switch. The science (engines, ICEBERG / GLACIER, N1 proxies, E006 window 40, v7c, E2R2) is the source's text.
**Rehearsals.** 48-molecule BENCH slice (33 min) and the visible fixture (92 min, 400 molecules; ICE 371/371, GLACIER 366 + N1 2, E2R2 inserted 3, receipt ok) on an H100; fast-path proof 4/4 scenarios (fixture and re-encoded fixture fast, altered ids and rerun env full); a hidden-like 400-molecule SHADOW slice (303 without [M+H]+) under a 29 GB job cap: 9,564 s, no OOM, N1 171/171, receipt ok. Whole-tree memory (process-tree sampler): peak anonymous PSS about 10 GB (the cgroup peak of 21-31 GB is reclaimable page cache of the 13 GB asset set).
**Kaggle.** Committed as `menoobedrosian/exp024-b0` v1 (306 s of quota; commit receipt: fast path, 205 assets verified, forward smoke ok on **Python 3.13.15**), submitted 2026-10-26 14:43 UTC. **Public .463**; COMPLETE about 4.0 h after submission (polled; includes queueing).

## Part B — the Mirror where GLACIER is blind

*(to be completed)*

## Part C — BENCH v1

*(to be completed)*

## Decision rules, applied

*(to be completed)*

## Resources and limits

*(to be completed)*
