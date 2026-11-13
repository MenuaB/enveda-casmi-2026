# EXP029 — frontier refresh: F0 reproduces the .487 chain on our packaging (new base); both ".500" claims fail verbatim

**Verdict.**
- **F0 is the new base.** F0 is alexchilton's .487 notebook (`casmi26-lb-0-487-peaks-to-structures-scorer`) on A0's packaging. It scored **public .487** (submission 58286255), the same as the source and +.010 over A0. Rule F ("reproduced", ≥ .484) makes F0 the base, with A0 (.477) as fallback and B0 (.463) third.
- **Neither ".500" claim reproduces.** Verbatim copies of the two ".500" notebooks scored **.465** (ozertuu) and **.487** (wenbodai) against a verification bar of .497. Neither is verified, so F1 is not built.
- **Submissions:** EXP029 used 3 of its 5. Nothing was retried.

## Numbers

| Item | Reading | Receipt |
|---|---|---|
| Survey, start (11-12 18:13 UTC) | rank 1 .541; 14 teams ≥ .500; 709 ≥ .487; ours .478, rank 1,400 of 5,190 | `manifests/frontier_survey.json` "start", DECISIONS 1 |
| Survey, end (11-13 08:10 UTC) | rank 1 .541; 15 ≥ .500; 761 ≥ .487; **ours .487, rank 711 of 5,215** | same, "end"; DECISIONS 12 |
| NIST (Rule B1) | **0 rows excluded** of 200,724 (extlib) + 139,744 (MassBank-harmonized). Only NIST-named upstream library: GNPS-NIST14-MATCHES, 126 extlib rows at cosine .95 and 258 at .85, kept by B1's wording | `library_audit.json`, `extlib_upstream_allgnps*.json`, DECISIONS 3, 7 |
| Licences (Rule B2) | MassBank-harmonized CC-BY-NC-SA-4.0, 41,188 NC records (flag: non-commercial, allowed by the host's non-commercial statement). extlib "CC0", no description, no build code; 198,296 of 200,724 rows (98.8%) attributed at cosine .85 to GNPS (196,395; MULTIPLEX-SYNTHESIS 187,519 = 93.4%), MassBank 1,526, MoNA 375; 2,428 (1.2%) unattributed. v80 scorer trained on train.parquet only (sha c08d2101) | `assets_manifest.json`, DECISIONS 3, 7 |
| F0 package | notebook sha 24998e46; 633 pinned assets / 19.49 GB; frozen pipeline 28133fd2 = A0's; fast-path proof 4/4; CPU replay of this notebook: 10 of 10 overlay promotions on 48 molecules | `package_f0.json`, `fastpath_proof_f0.json`, DECISIONS 5, 8 |
| T4 rehearsal (full path, visible 400 molecules, never submitted) | 2.68 h; receipt ok; 324,884 overlay references loaded; overlay **0 hits** (the source's own run also reads 0 / 0) | `kaggle_out/f0_t4`, DECISIONS 8 |
| **F0, public** | **.487** (A0 .477; source page .487) | `score_f0.json`, `decision.json`, DECISIONS 9 |
| F0, hidden run (submission → seen COMPLETE, 5-min polls, queueing included) | **5.02–5.10 h** (A0 4.5 h; limit 9 h, target ≤ 8 h) | same |
| C1 `ozertuu/0-500-casmi26-dual-neural-physical-isomer` (b0713ceb) | page: ".500+" as a "Target", no submission id; **ours .465** (58293796); hidden run 4.43–4.51 h | `score_c1.json`, DECISIONS 11 |
| C2 `wenbodai/casmi26-apex-0500-probe` (7714a623) | page: ".500" in the title, no submission id; **ours .487** (58293808); hidden run 4.51–4.59 h | `score_c2.json`, DECISIONS 11 |

## What the numbers say and do not say

1. **The +.010 over A0 cannot be split between F0's new parts.** F0 changes four things on A0: extlib + MassBank overlay, v80 scorer, v8 mass prior, final layer. The overlay matched none of the 400 visible molecules on the T4, and the source's own run reads the same 0 / 0. Its value on the hidden set is unknown, and PLAN §8 forbids ablations.
2. **The ".500" pages are targets, not scores.** Neither page cites a submission with a .500 score; the ids they do cite are from the lineage's ≤ .480 runs.
   - C2 (`V8 = 'BOTH'`, RR8 weight .25, a library-leader promotion block, a LOTUS mount) reads the source's .487.
   - C1 (`V8 = 'BOTH'`, RR8 weight .20, its private model alone in place of the two-model z-average) loses .022. Which change costs that is not separable.
   - The end survey finds no better-documented .500 claim among the same eight title claims.
3. **Hidden runtime.** F0 took about 0.5 h longer than A0 and the two claims, but stays inside the limit. The difference is not decomposed: Kaggle exposes no stage times for a hidden rerun.

## Eligibility (for the user's decision; not a pick)

Host statements read through the API's forum endpoint (read-only; authors are not exposed, so identification is by content; DECISIONS 12):
- Intermediate data and models must be reproducible; others' intermediates are used "at your own risk" (11-04, 11-11).
- A team whose two picks are only partly reproducible is still considered on its reproducible pick: "I believe so" (11-04).
- COCONUT, ChEBI, LIPID MAPS, NPAtlas, MassSpecGym and MIST are allowed; non-commercial licences are permitted (11-10, 11-11).

F0 inherits all of A0's prize-review risks (third-party weights without training code, `docs/FINAL_CANDIDATES.md`). It adds two library tables with no published build code (extlib, MassBank-harmonized). The v80 scorer is a public kernel's own training run.

## Rules kept

- Rules F, D1 and D2, the budgets and the submission count were fixed before any score. DECISIONS 1–12 record every rule applied, before the score it concerns.
- Gate repairs, one per failure mode:
  - the T4 overlay check reads promotions on the replay of the same notebook (DECISIONS 8);
  - the CODE_PATHS scope was narrowed (DECISIONS 8);
  - the verbatim copies' title slug and the leak-audit interpreter, fixed before the first push (commit eb9d813).
- No score-based retry, no knob, no variant, no ablation.
- No visible test id or structure was used; the static leak audits passed (0 / 0 / 0) for the source and both claims. No NIST data or weights.
- Public sources were pulled into their own directories, hashed, and never executed there.
- Every push and submit went through its gate (F0 push 15/15, submit 21/21; claims push 9/9 each, submit all_ok).

**Resources:**
- H100: 0 GPU-hours. Job 384135 waited in the queue and was cancelled unstarted; the rehearsal moved to a Kaggle T4 (DECISIONS 6).
- CPU jobs on `research_cpu`.
- Disk: 11 GB of 40.
- Kaggle GPU quota: 11,754 of 21,600 s (refresh 2026-11-14 00:00 UTC).
- Competition submissions: 3 of 5, none refused.
- Code commits: a79b57b (F0), b1edd57 (claims).

## Recommendation, and what is the user's to decide

- **Picks (`docs/FINAL_CANDIDATES.md` addendum; I do not select):** robust = **F0** (.487); fallback **A0** (.477); third B0 (.463). MIRROR-W2 is retired, since a base ≥ .480 exists. Aggressive pick: **none**, because F1 does not exist.
- The clean-second-pick trigger is unchanged: a unique stage at ≥ .49 by 2026-11-28, or the host saying every entry is checked. The 11-04 answer supports its premise: one compliant pick keeps a team in the prize review.
- **What follows.**
  - Ours now sits in the 761-team block at ≥ .487. Rank 1 is .541, and 15 teams are ≥ .500, and no public notebook has a verified score at that level.
  - The public chain gives no next step: its ".500" variants are .465–.487.
  - Any further gain has to come from our own stage on F0. EXP027 measured the reorder headroom on A0 at .037; on F0 it has not been measured.
  - Next steps and deadlines are the user's: final picks, account verification, and the team-merge deadline of 2026-12-07.
