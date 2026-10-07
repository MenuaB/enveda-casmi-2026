#!/usr/bin/env python3
"""reports/SHORT_REPORT.md from manifests/result.json (numbers are pulled from the file, narrative is fixed text)."""
import json, os
D = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
R = json.load(open(D + "/manifests/result.json"))
f = lambda x, n=3: "-" if x is None else f"{x:.{n}f}"
pc = lambda x: f"{100*x:.0f}%"
ci = lambda c: f"[{f(c[0])}, {f(c[1])}]"
order = {"B0_library_entropy": 0, "B1_prior": 1, "B2_fp": 2, "B3_fp_plus_prior": 3}
rows = sorted(R["baselines"], key=lambda b: (b["regime"], b["panel"], order.get(b["baseline"], 9), b["counts_target"]))
L = []
L.append("# EXP015 short report: data foundation, harness, baselines, class-3 reachability\n")
L.append(f"Branch `exp/015-foundation-harness-20261007`, harness tag `casmi_harness-v1.0`, commit `{R['git_sha'][:10]}`. No Kaggle versions, uploads or submissions. All numbers below are local and come from `manifests/result.json`.\n")
L.append("## What exists\n")
d = R["design"]; u = R["usage"]
L.append(f"- **Spectra store v1**: train 2,539,608 spectra + MassBank 2026.03 (CC0/BY/BY-SA records only, 71,079) + Enveda-180 Zenodo structures absent from train (14,341). MoNA MSnLib/CASMI and GNPS-LIBRARY are downloaded and licence-checked but **not yet ingested**. Shipped `inchikey14` disagrees with the official key on 71,341 train rows.")
L.append(f"- **Universe v1**: 94,465,992 structures by official key (PubChem 94.4M; COCONUT 2026, COCONUT 2021/2022, LOTUS 2022, NPAtlas, PubChemLite, train structures), with first CID, PMID/patent/SID counts, source flags. Multi-fragment PubChem entries (salts, mixtures) were not canonicalised and are not in it.")
L.append(f"- **Design**: {d['n_structures']:,} structures with spectra, {d['n_np_like']:,} NP-like (NP-database member or RDKit NP-likeness ≥ {d['np_threshold']:.2f}, which gives ≈1% false positives on synthetic Enveda compounds), {d['n_query_eligible']:,} query-eligible; 5 scaffold-grouped folds; panels HOST {d['panel_counts'].get('HOST'):,} and EXT {d['panel_counts'].get('EXT'):,} structures.")
c3 = R["c3_time"]
L.append(f"- **C3-time**: cutoff {c3['cutoff_date']} (PubChem CID {c3['cutoff_cid']:,.0f}), {c3['n_queries']} queries. All but 2 are EXT (spectraverse/GNPS/MassBank), not timsTOF.")
L.append("- **Timeline**: harness v0.9 (C1/C2, HOST/EXT, B0/B1) was tagged `casmi_harness-v0.9` about 5 h after the start (Oct 7 04:16 host time), with `HARNESS_READY.md`; everything else was done about 11 h after the start (Oct 7 10:30), so both milestones were met.")
L.append("- **Harness**: `casmi_harness/` with README, 16 tests (identity/scorer parity, folds, counts, leakage audit incl. a deliberate-overlap fixture that must fail, C3 cutoff checks). `Harness.evaluate()` runs the pinned official scorer notebook and reports its parity gap against the key-based MRR.\n")
L.append("## Baselines (official scorer MRR@25, 5 draws, ≤600-query subsample per cell, 95% bootstrap CI over structures)\n")
L.append("| regime | panel | baseline | counts 3 | counts 6 | hit@1 (3) | cand. recall | realised spectra (3 / 6) |")
L.append("|---|---|---|---|---|---|---|---|")
seen = {}
for b in rows: seen.setdefault((b["regime"], b["panel"], b["baseline"]), {})[b["counts_target"]] = b
for (reg, pan, bl), v in seen.items():
    pan = "ALL" if pan == "None" else pan
    a, b = v.get(3.0), v.get(6.0)
    cell = lambda x: "-" if x is None else f"{f(x['mrr_official'])} {ci(x['mrr_ci95'])}"
    L.append(f"| {reg} | {pan} | {bl} | {cell(a)} | {cell(b)} | {f(a['hit1']) if a else '-'} | {f(a['candidate_recall']) if a else '-'} | {f(a['realised_mean_spectra'],2) if a else '-'} / {f(b['realised_mean_spectra'],2) if b else '-'} |")
L.append("\n**Reading these.** B0 library search gives 0.89–0.91 on C1 (forum: .907–.93) and 0.00–0.01 on C2, as it should. B1 (a fixed PubChem-count prior, measured today) is strong on C1 HOST (0.62) because np-examples are heavily documented. It falls to 0.12 (HOST) and 0.22 (EXT) on C2. B2, our fold-trained fingerprint model, reaches only 0.08 (HOST) and 0.23–0.24 (EXT) on C2: **below B1 on HOST and about equal on EXT**. B3 (B2 + prior, weights fit on B2's held-out validation structures) is ≥ B2 on C2 as required but within the intervals, and below B1 on HOST. So the target for EXP018 is low: a Judge has to clear roughly 0.12 (HOST) / 0.25 (EXT) MRR on C2 to matter. C1 B2/B3 use the C2-trained model and are not a like-for-like C1 model. Candidate recall is 96–99%, so recall is not the limit.")
L.append("\n**The \"counts 6\" setting does not reach 6 spectra per molecule.** The realised means (column above) are 2.1–4.2, because many structures have fewer query-eligible spectra than the draw asks for. Differences between the 3 and 6 settings are therefore small and mostly not significant.\n")
L.append("**C3-time and C3-del** are 0.000 for every database ranker, with candidate recall 0.000, by construction (the truth is removed from the universe). They exist to define the regimes; the informative C3 numbers are the reachability results below.\n")
L.append("## Candidate windows (±10 ppm, union over per-spectrum neutral masses)\n")
L.append("| regime/panel | median | p90 | mean | truth inside window |"); L.append("|---|---|---|---|---|")
for k, w in R["candidate_windows"].items():
    k = k.replace("/None", "/ALL")
    L.append(f"| {k} | {w['median']:,.0f} | {w['p90']:,.0f} | {w['mean']:,.0f} | {pc(w['candidate_recall'])} |")
rc = R["reachability"]; t, dd, ab = rc["c3time"], rc["c3del"], rc["c3abs"]
L.append("\n## Class-3 reachability and the deletion overstatement\n")
L.append("Edit set: hydroxylation, O/N/C-methylation, hexose/pentose/deoxyhexose glycosylation, acetyl, malonyl, coumaroyl, galloyl, O/C-prenyl, sulfate, dehydration, ±2H, lactonisation (`casmi_harness/edits.py`, version 1.0). Reachable = a retro-edit of the truth (1 or 2 steps) is in the pre-cutoff universe by official key.\n")
L.append("| query set (n) | 1 edit, whole universe | 2 edits, whole universe | 1 edit, NP-database seeds | 2 edits, NP seeds | 1 edit, specific edits only* | MCS edit-bound ≤ 4 / ≤ 8 |"); L.append("|---|---|---|---|---|---|---|")
for nm, x in (("C3-time (post-cutoff)", t), ("C3-del (answer deleted, mass-matched)", dd), ("C3-absent (no PubChem record)", ab)):
    L.append(f"| {nm} ({x['n']}) | {pc(x['reach1_universe'])} | {pc(x['reach2_universe'])} | {pc(x['reach1_np_seeds'])} | {pc(x['reach2_np_seeds'])} | {pc(x['reach1_specific_edit_only'])} | {pc(x['mcs_bound']['le_4'])} / {pc(x['mcs_bound']['le_8'])} |")
o = rc["c3del_over_c3time"]
L.append(f"\n*glycosyl, acyl, prenyl, sulfate and lactone edits (excludes ±2H, methyl, hydroxyl). The MCS bound is an upper bound on edit distance (differing heavy atoms + bonds), not exact MCES.\n")
L.append(f"**C3-del overstates reach about {o['reach1_universe']:.1f}× at one edit against the whole universe and {o['reach1_np_seeds']:.1f}× against NP-database seeds** ({pc(dd['reach1_universe'])} vs {pc(t['reach1_universe'])}; {pc(dd['reach1_np_seeds'])} vs {pc(t['reach1_np_seeds'])}). At two edits the ratios are {o['reach2_universe']:.1f}× and {o['reach2_np_seeds']:.1f}×. Median MCS bound to the nearest of 10 Tanimoto neighbours: {t['mcs_bound']['median']:.0f} (C3-time) vs {dd['mcs_bound']['median']:.0f} (C3-del).")
sb = t["search_burden_1step_np_seeds"]
L.append(f"\n**Search burden** (one edit from pre-cutoff NP-database seeds, exact formula): median {sb['median']:.0f} candidate structures per query (mean {sb['mean']:.0f}, p90 {sb['p90']:.0f}); {pc(sb['zero_fraction'])} of queries have none, and the truth is among them for {pc(sb['truth_in_forward_set'])}.")
L.append(f"\n**What this says for EXP020.** Only {pc(t['reach1_np_seeds'])} of genuinely new structures are one edit from an older NP-database structure, and {pc(t['reach2_np_seeds'])} within two. Counting all of PubChem as seeds gives {pc(t['reach1_universe'])}/{pc(t['reach2_universe'])}, but that figure includes generic edits (±2H, methyl, hydroxyl) on a 94M-structure universe and is partly chance. A small-edit virtual NP universe would reach a small minority of class 3. Caveat: the C3-time queries come from spectraverse (152), GNPS (126) and MassBank (73 from the train copy, 75 from the 2026.03 release) rather than from Enveda's timsTOF measurements, and I have not inspected their chemistry. Reachability for the dark natural products Enveda measures could differ. The C3-absent set shows the same pattern (NP-seed reach {pc(ab['reach1_np_seeds'])}).\n")
iso = R["iso"]["b123"]; b4 = R["iso"]["b4"]
L.append("## ISO panel (truth + 30 same-formula decoys; 500 structures, 250 HOST / 250 EXT; median same-formula pool 2,232)\n")
L.append("| ranker | counts | top-1 (ALL) | pairwise accuracy | MRR | top-1 HOST | top-1 EXT |"); L.append("|---|---|---|---|---|---|---|")
for r in (iso or []) + (b4 or []):
    a = r["ALL"]; L.append(f"| {r['ranker']} | {r['counts']:g} | {f(a['top1'][0])} {ci(a['top1'][1:])} | {f(a['pairwise'][0])} | {f(a['mrr'][0])} | {f(r['HOST']['top1'][0])} | {f(r['EXT']['top1'][0])} |")
L.append("\nChance is top-1 0.032 and pairwise 0.50. **The decoys were chosen as B3's 30 highest-scoring same-formula candidates, so B2 and B3 are tested against their own favourites and score below chance (pairwise ≈ 0.38). Do not read that as a fair estimate of B2/B3.** B1 and B4 are less affected. B4 (frozen MassSpecGym GLACIER, entropy similarity of predicted vs observed spectra, positive-mode adducts only) beats B1 (top-1 0.34 vs 0.24 at counts 3; 0.47 vs 0.24 at counts 6); for B4, queries without any supported positive-mode spectrum (26% at counts 3, 10% at counts 6) are ranked by tie-break and count as failures. B4 is the reference EXP017's Mirror has to beat on this panel.\n")
L.append("## Licence ledger\n")
ls = R["licence_ledger_summary"]
L.append(f"Items by status: {', '.join(f'{k} {v}' for k, v in ls.items())} (`manifests/licence_ledger.json`, with bytes and SHA-256 per file). Excluded or quarantined: MassBank records under CC BY-NC(-SA), govdata dl-de/by-2-0 and without licence field; MoNA libraries with no per-record licence (40, quarantined), GNPS third-party libraries (61, quarantined), MoNA ReSpect (CC BY-NC, deleted). Not downloaded: NIST-derived data and weights, HMDB, METLIN, CFM-ID, FRIGID checkpoints (CC BY-NC), DreaMS NIST20 heads, ICEBERG atlas. Tier-2 repos cloned as code only (licence heads in the ledger). The MoNA/GNPS keep/quarantine calls come from a subagent's report and were not independently re-verified.\n")
L.append("## Disk and compute\n")
L.append(f"- Disk: {u['disk_bytes']['CASMI_Experiment_015']/1e9:.0f} GB under `CASMI_Experiment_015` + {u['disk_bytes']['external_v2']/1e9:.0f} GB under `external_v2` = {u['disk_tb']:.3f} TB (budget 3 TB).")
L.append(f"- Compute: {u['slurm_jobs']} Slurm jobs, {u['cpu_hours']:,.0f} CPU-hours (mostly PubChem tautomer canonicalisation, ≈9 ms/molecule), {u['gpu_hours']:.1f} GPU-hours allocated over {u['gpu_jobs']} jobs ({u['gpu_node_days_h100x8']:.2f} node-days of 8×H100; budget about 1; the GPUs were often idle while CPU-bound fingerprinting ran). B2 training took ≈90–130 s per fold on one H100.\n")
L.append("## Things that look wrong or limit the results\n")
L.append("- B2 is weak (C2 HOST 0.08) and fits below the simple prior on HOST. I did not tune it (one architecture, 8 epochs, no sweep, per the plan's \"keep it simple\"). It is the baseline to beat, but it may be a weak one.")
L.append("- B3's fitted weights are very large (log-likelihood ≈ 3,000–5,700 vs priors ≈ 100–380) because the listwise fit is nearly separable; only ratios matter for ranking, but the fit is under-regularised.")
L.append("- B1 uses today's PubChem counts. For C3-time they carry post-cutoff information on pre-cutoff candidates.")
L.append("- Results use a 600-query subsample per cell (1000 for C3-time); the eligible pool is 44k. Intervals are over structures and ignore fold-to-fold model variance.")
L.append("- NP-likeness threshold and the ten test adduct types are my choices (DECISIONS D-004, D-015). 7.2k NP-like structures with spectra are absent from PubChem (mostly GNPS and spectraverse entries; I looked at a sample under an earlier, looser threshold and they looked synthetic), which is why C3-absent is reported separately.")
L.append("- The leaderboard-calibration hook (PLAN G) is a note only: EXP014 scores were not available, so no mapping from harness regimes to LB shares was made.")
L.append("- Unfinished vs the plan: MoNA/GNPS ingestion into the spectra store, NP-likeness/Murcko columns for the full 94M universe (computed only for structures with spectra), `fold_key` variant evaluation, and a B4 comparison restricted to positive-mode queries.")
open(D + "/reports/SHORT_REPORT.md", "w").write("\n".join(L) + "\n"); print("\n".join(L)[:600])
