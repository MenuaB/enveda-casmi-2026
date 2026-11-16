# Final candidates after EXP030 (addendum, 2026-11-16; replaces the 2026-11-13 addendum)

**The base moves to .492.**
- **N1b** (`menoobedrosian/exp030-n1b` v1, submission 58422208) is F0 plus the public test-set network cell (N-1c, alexchilton's .488 notebook) at `LAM` .35. It scores
  **public .492**, the same as the mathleteutd page that claimed it. Rule N makes it the base; **F0 (.487) is the fallback** and A0 (.477) the third.
- N1 (the same cell at `LAM` .25) scored .488. On the proxies the two weights read about the same (twin-free `C_net` +.0030 / +.0024). The .004 public gap is one rank-2-to-1
  move, so N1 is a sibling of N1b, not an independent fallback.
- **R1, our reranker, is not a candidate.** It failed its rank-1 safety gate (G3: 6 of 151 CAT2 rank-1 answers lost) and was not built.
- V1, the ".492" page verbatim with its published logistic reranker, scored **.099**. It is a measurement, never a pick.
- End survey (2026-11-16 12:51 UTC): ours .492 is **rank 384 of 5,386**. Rank 1 is .549; 28 teams are ≥ .500, 417 ≥ .490.
- I do not select; the choice is the user's. Report: [SHORT_REPORT](../experiments/exp030/reports/SHORT_REPORT.md); decisions:
  [DECISIONS](../experiments/exp030/DECISIONS.md) 10–12; result: [result.json](../experiments/exp030/manifests/result.json).

| Item | Kernel / submission | Public | Role |
|---|---|---:|---|
| **N1b** (F0 + N-1c at `LAM` .35) | `exp030-n1b` v1 / 58422208 | **.492** | **robust pick by score**; hidden run ≤ 4.85 h |
| **F0** (alexchilton's .487 chain on A0's packaging) | `exp029-f0` v1 / 58286255 | .487 | **second pick / fallback**: N1b without the network cell |
| N1 (F0 + N-1c at `LAM` .25) | `exp030-n1` v1 / 58422179 | .488 | sibling of N1b (one constant apart); not a separate pick |
| A0 (busyaprime .477 notebook) | `exp025-a0` v2 / 57773927 | .477 | third |
| V1 verbatim `mathleteutd/casmi26-0-492-network-rerank-learned-reranker` (pinned a6f28f9a) | `exp030-v1` v1 / 58422548 | .099 | **measurement, never a candidate** |
| C1 / C2 verbatim (EXP029) | 58293796 / 58293808 | .465 / .487 | **measurements, never candidates** |

**Recommendation (the user decides; I do not select).**
- *Robust pick:* **N1b**, the highest public score in the record, built on F0's packaging with every asset pinned plus one audited public cell.
- *Second pick:* **F0**. It is N1b without the network cell, so the two picks differ in exactly the stage whose value is uncertain (proxies: about +.002 to +.003
  expected on the hidden split; public: +.005).
- **Kaggle's default selection would take N1b and N1** (the two best public scores, the same chain one constant apart), so **select N1b and F0 by hand.**
- *Clean second pick:* the trigger is **unchanged** (a unique stage at public ≥ .49 by 2026-11-28, or the host saying every entry is checked). EXP030's own stage (R1)
  was not built, so the trigger's first condition is not met.

**Compliance note (for the user's decision).**
- N1b adds no asset to F0: the network cell reads the test spectra and the list only. The host said on 2026-10-26 that automated, unsupervised processing across test
  spectra at inference is allowed.
- New host statement, 2026-11-16 00:52 UTC (forum API, identified by content): "public weights are fine to load only if the code and permitted data that produced them are
  available, so the weights can be regenerated. A statement that they were trained on train.parquet isn't enough without the training code available." This reads on the
  third-party weights without training code that A0, F0 and N1b all carry (listed below in the earlier addenda).

---

# Final candidates after EXP029 (addendum, 2026-11-13; replaces the 2026-11-12 addendum)

**The base moves to .487.**
- **F0** (`menoobedrosian/exp029-f0` v1, submission 58286255) reproduces alexchilton's .487 chain on A0's packaging and scores **public .487**: the same as the source, +.010 over A0.
- Rule F ("reproduced", ≥ .484) makes F0 the base, with A0 as fallback and B0 third.
- Both ".500" page claims were run verbatim (measurements, never candidates) and **neither reproduces**: ozertuu .465, wenbodai .487, against a bar of .497. F1 does not exist.
- End survey (2026-11-13 08:10 UTC): ours .487 is **rank 711 of 5,215**. Rank 1 is .541, 15 teams are ≥ .500 and 761 are ≥ .487.
- I do not select; the choice is the user's. Report: [SHORT_REPORT](../experiments/exp029/reports/SHORT_REPORT.md); decisions: [DECISIONS](../experiments/exp029/DECISIONS.md) 9–12; result: [result.json](../experiments/exp029/manifests/result.json).

| Item | Kernel / submission | Public | Role |
|---|---|---:|---|
| **F0** (alexchilton's .487 notebook on A0's packaging: A0's frozen pipeline + extlib / MassBank-harmonized rank-1 overlay + popwenman's v80 scorer + timsTOF mass prior + final layer) | `exp029-f0` v1 / 58286255 | **.487** | **robust pick by score**; hidden run 5.02–5.10 h |
| **A0** (busyaprime .477 notebook, packaging-only deviations) | `exp025-a0` v2 / 57773927 | .477 | **fallback**; F0's assets minus the two libraries and v80 |
| B0 (ahmedberatozer v22 reproduction) | `exp024-b0` v1 / 57669743 | .463 | third; fewer non-commercial assets than A0 |
| MIRROR-W2 (A0 + Mirror weight 2) | `exp027-a0-mw2` v1 / 57921943 | .478 | **retired**: a base ≥ .480 exists, and porting it to F0 is out of scope (PLAN §5 rule 4) |
| C1 verbatim `ozertuu/0-500-casmi26-dual-neural-physical-isomer` (b0713ceb) | `exp029-c1` v1 / 58293796 | .465 | **measurement, never a candidate**: page claim not reproduced |
| C2 verbatim `wenbodai/casmi26-apex-0500-probe` (7714a623) | `exp029-c2` v1 / 58293808 | .487 | **measurement, never a candidate**: page claim not reproduced |

**Recommendation (the user decides; I do not select).**
- *Robust pick:* **F0**, the highest public score in the record, reproduced exactly on our packaging with every asset pinned and hashed.
- *Fallback:* **A0** (.477). It is the same frozen pipeline without the two library tables and the v80 scorer, so it carries fewer intermediate artifacts that have no build code.
- *Aggressive pick:* **none**, because no F1 exists.
- *Clean second pick:* the trigger is **unchanged** (a unique stage at public ≥ .49 by 2026-11-28, or the host saying every entry is checked); EXP029 produced no unique stage. One new host answer (thread 748065, 2026-11-04) supports the trigger's premise: asked whether a team whose two picks include only one reproducible submission is still considered on it, the host replied "I believe so, unless kaggles rules say otherwise".

**Compliance note (for the user's decision).** F0 carries all of A0's prize-review risks (third-party weights and bundles without training code: v3 / v4b models, `fpnet-full1`, the v4g bundle under CC-BY-NC-SA-4.0, the popularity prior, fold-safe FPNet, sanpier's checkpoint). It adds three assets:
- **`takumuhata/casmi26-extlib`.** Claimed CC0, with no description and no build code. Our audit attributes 98.8% of its 200,724 rows to GNPS (93.4% to MULTIPLEX-SYNTHESIS-LIBRARY), MassBank and MoNA at cosine .85. 258 rows match GNPS-NIST14-MATCHES and are kept by Rule B1's wording; B1 excludes 0 rows.
- **`samartalwar/...massbankharmonized`.** CC-BY-NC-SA-4.0, with 41,188 non-commercial records. The host permits non-commercial licences.
- **popwenman's v80 scorer.** A public kernel's own training run on train.parquet (sha c08d2101).

New host statements, read 2026-11-13 through the Kaggle API's forum endpoint (read-only; the API does not expose authors, so these are identified by content):
- Intermediate data and models must be reproducible, and a solution loading artifacts that cannot be reproduced "is open to being disqualified" (threads 753662 and 756893, 2026-11-04 / 11-11).
- MassSpecGym and MIST are fine (757307).
- COCONUT, ChEBI, LIPID MAPS and NPAtlas are allowed (756064).

Under those statements the two library tables raise F0's prize-review risk above A0's; the leaderboard reading is unaffected. The visible test ids and structures were never used, the static leak audits read 0 / 0 / 0, and no NIST data or weights are used.

**What it changes for candidate selection.**
1. The public chain gives nothing beyond .487: its ".500" variants read .465 and .487.
2. F0's +.010 over A0 cannot be split between its new parts. The overlay matched 0 of the 400 visible molecules (in the source's own run too), and ablations were out of scope.
3. The reorder headroom EXP027 measured on A0 (.037) has not been measured on F0.

---

# Final candidates after EXP028 (addendum, 2026-11-12; replaces the 2026-11-03 addendum)

**EXP028 changes nothing in the picks.** The FRIGID-style generator was built and read once (G1 passed by 0 and 1 identity), and its probe P-GEN (the generator's first 25 novel structures per molecule, A0's rows removed, hidden rerun on the T4) scored **public .000** (submission 58243602, `menoobedrosian/exp028-p-gen` v1): H_gen < .008, so the pre-registered rule C4 declares the generator dead; Arm G was not built and no P-GATE copy was needed. **A0 (`menoobedrosian/exp025-a0` v2, submission 57773927, public .477) stays the base; B0 (`exp024-b0` v1, .463) the fallback.** EXP028 produced no candidate. Audit (DECISIONS 48, corrected by 49): the "universe member / 0 of 59 novel" reading was circular (every ABS truth is in the index through its public spectrum only); the generator's real local reach is 3 of 59, and .000 is a fair hidden reading (hidden molecules are unpublished; the stage ran). **The de novo line is closed on two probes (EXP023 .010, EXP028 .000): at most about .01 of public credit against an adoption bar of .485.** I do not select; the choice is the user's. Report: [SHORT_REPORT](../experiments/exp028/reports/SHORT_REPORT.md).
# Final candidates after EXP027

Written 2026-11-03 on branch `exp/027-credited-half-matcher` (worktree `wt-exp027`). **A0 (`menoobedrosian/exp025-a0` v2, submission 57773927, public .477) stays the base; B0 (`exp024-b0` v1, .463) the fallback. MIRROR-W2 on A0 scored .478 and is listed as the aggressive-pick candidate by the rule fixed before the score (never the base).** EXP027's matcher (a spectrum-candidate cross-encoder) failed both of its gates, so no reorder or replacement arm was built or submitted. Report: [`experiments/exp027/reports/SHORT_REPORT.md`](../experiments/exp027/reports/SHORT_REPORT.md); matcher: [`MATCHER.md`](../experiments/exp027/reports/MATCHER.md); decisions: [`DECISIONS.md`](../experiments/exp027/DECISIONS.md); result: [`manifests/result.json`](../experiments/exp027/manifests/result.json). The older sections below are kept unchanged.

| Item | Kernel / submission | Public | Role |
|---|---|---:|---|
| **A0** (busyaprime .477 notebook, packaging-only deviations) | `exp025-a0` v2 / 57773927 | **.477** | **robust pick by score**; eligibility risk below (unchanged) |
| **MIRROR-W2** (A0 + Mirror weight 2 in the E006 overlay, non-[M+H]+ molecules only; weight-0 parity byte-identical to A0 on the 48-slice) | `exp027-a0-mw2` v1 / 57921943 | **.478** | **aggressive-pick candidate**: +.001 over A0, which one public score cannot resolve (it did not hurt; it is not evidence that it helps); adds EXP016 Mirror weights (our fine-tune of MSG GLACIER) and one more mounted dataset (`exp020-mirror-v2`) to A0's assets |
| B0 (ahmedberatozer v22 reproduction) | `exp024-b0` v1 / 57669743 | .463 | fallback (-.014); fewer non-commercial assets than A0 |
| P-TOP1: A0's rank 1 in every row, fillers at 2-25 | `exp027-p-top1` v1 / 57885720 | .440 | **instrument, not a candidate**: H_in = .477 - .440 = **.037**, the credit A0 earns at ranks 2-25 |
| P-CAT-FWD: Mirror-ordered CAT same-formula set minus A0's 25, no A0 row kept | `exp027-p-cat-fwd` v1 / 57885722 | .013 | **instrument, not a candidate**: H_out = **.013**, the credit outside A0's 25 from the catalogue tier |

**Recommendation (the user decides; I do not select).** *Robust pick:* **A0**, the highest public score with a clean reproduction on our packaging. *Aggressive pick:* **MIRROR-W2** (.478) only if the user accepts that the +.001 is within noise (the Mirror is built from the compliant parts recorded in the EXP026 asset manifest); its dose-response on B0 (.464 / .466 / .471 for weights .5 / 1 / 2) and the BENCH POOL harm that grows with the weight (EXP024) are the reasons it is an aggressive pick and not the base. There is no EXP027 arm above A0: the matcher loses -.162 MRR@25 on the CAT2 proxy as a reranker of A0's 25 and is .189 below the Mirror as a catalogue retriever (details in the report). The clean-base question (a compliant second pick) is **unchanged** from EXP026: recommended trigger a unique stage reaching public >= .49 by 2026-11-28, or the host saying every entry is checked; EXP027 produced no unique stage and its matcher is not a substitute for A0's neural layer.

**Compliance note (for the user's decision).** Unchanged from the EXP026 section below: A0 depends on third-party weights and bundles whose training code is unpublished (v3 / v4b models, `fpnet-full1`, the v4g bundle under CC-BY-NC-SA-4.0, the popularity prior, fold-safe FPNet, sanpier's checkpoint), and the organizer's statements (Oct 14 / 27) reserve the right to remove entries not reproducible from the leaderboard. EXP027's own assets are compliant by construction: the matcher is trained on `train.parquet` only (no NIST, no visible test id or structure, no MassSpecGym), DreaMS code MIT with the EXP016 SSL checkpoint host-allowed and in the CI register, the EXP020 universe CC0 / CC BY; the matcher is not part of A0 or MIRROR-W2.

**What it changes for candidate selection.** (1) Reordering A0's 25 is worth at most .037 on the hidden public split (H_in) even if done perfectly, and retrieving outside A0's 25 from the catalogue tier .013 (H_out); everything else is novel structures. (2) A learned reranker of this size and budget (6 H100-hours, honest validation MRR .41 over 64 hard candidates) cannot beat A0's own order (CAT2 .776) or the Mirror's retrieval (.824 on the CAT set): no further matcher spend is recommended at this budget. (3) MIRROR-W2 is the only own-model change on A0 with a non-negative public sign; treat it as one public molecule at best. (4) The CAT2 / ABS / NPX proxy sets, with leakage checks and official-scorer parity, are reusable for any later reorder or retrieval idea.

---

# Final candidates after EXP026

Written 2026-11-01 on branch `exp/026-unique-approach-plan` (worktree `wt-exp026`). **No EXP026 arm is a candidate: A0 (`menoobedrosian/exp025-a0` v2, submission 57773927, public .477) stays the base; B0 (`exp024-b0` v1, .463) is the fallback.** EXP026 built and gated three levers for the molecules that earn little (no-core-adduct retrieval, sibling propagation over the hidden spectra, rank-1 collision handling); only the first reached a hidden probe (SIB and DISTINCT failed their BENCH gates), and by rules fixed before any score none produced an arm. Report: [`experiments/exp026/reports/SHORT_REPORT.md`](../experiments/exp026/reports/SHORT_REPORT.md); decision: [`manifests/decision.json`](../experiments/exp026/manifests/decision.json); result: [`manifests/result.json`](../experiments/exp026/manifests/result.json). The older sections below are kept unchanged.

| Item | Kernel / submission | Public | Role |
|---|---|---:|---|
| **A0** (busyaprime .477 notebook, packaging-only deviations) | `exp025-a0` v2 / 57773927 | **.477** | **robust pick by score**; eligibility risk below |
| B0 (ahmedberatozer v22 reproduction) | `exp024-b0` v1 / 57669743 | .463 | fallback (-.014); fewer non-commercial assets than A0 (EXP025 `A0_DIFF_VS_B0.md`) |
| P-NC-A0 v2: A0's rows on no-core molecules, `C` elsewhere | `exp026-p-nc-a0` v2 / 57856386 | .007 | **instrument, not a candidate**: the credit A0 earns on molecules with no [M+H]+ and no [M-H]- (1.5% of .477) |
| P-NC-MIR / P-NC-FPM: catalogue-restricted NC rows (Mirror / + fingerprint) on those molecules | `exp026-p-nc-mir` v1 / 57856491; `exp026-p-nc-fpm` v1 / 57856767 | .007 / .007 | instruments: B1 (kill) fires; equal to P-NC-A0, which cannot separate "earned the same" from "stage fell back" (no hidden file size or receipt) |
| P-NC-A0 v1 (NameError cell, failed open to A0's unmasked file) | `exp026-p-nc-a0` v1 / 57853274 | .477 | not a probe reading; a second hidden score of A0's output |

**Recommendation (the user decides; I do not select).** *Robust pick:* **A0**, the highest public score in the record, reproduced exactly on our packaging. *Second pick:* **no EXP026 candidate exists**; the options are (a) **B0** (.463) as a lower-risk hedge against removal for non-reproducibility (it carries fewer non-commercial assets than A0; its FPNet-derived components are not re-audited here), or (b) a compliant clean base, which is a separate week-long experiment whose trigger has **not** been met (recommended trigger: a unique stage reaches public >= .49 by 2026-11-28, or the host says every entry is checked; nothing in EXP026 moves it). *Aggressive pick:* none above A0 exists; the only own-model change with a positive public sign is the Mirror weight on B0's family (B1W20 .471 vs .463), untested on A0 (first EXP027 item, aggressive pick only).

**Compliance note (for the user's decision).** A0 depends on third-party weights and bundles whose training code is unpublished: ahmedberatozer's v3 / v4b models, `fpnet-full1` and the ranker features (the v4g bundle, CC-BY-NC-SA-4.0), the popularity prior and fold-safe FPNet ("other"), and sanpier's neural checkpoint (Apache-2.0, trained from scratch on train.parquet per its author). The host's statements, as read on 2026-10-30 through a third-party mirror of the forum (thread numbers are pointers to verify, not verified quotes): David Healey (host), Oct 9 / 17 (pinned 750330): open non-commercial data (CC-BY-NC) is allowed, proprietary data and NIST are not, train.parquet is open. Marie Killian (organizer), Oct 14 / 27: third-party weights need the original training code; **`fpnet-full1` and the ranker features dataset "are not eligible" without it; "the winner's package would need to include the training script that reproduces the v3 weights"; "we reserve the right to remove submissions that are not reproducible from the leaderboard, regardless of ranking."** Whether the checks cover only the two final picks is unanswered (threads 753502, 753662, as of Oct 28). EXP026's own stage was built from compliant parts only (our Mirror = MSG GLACIER weights + our fine-tune; PubChem / COCONUT / LOTUS / NPAtlas / ChEBI / LIPID MAPS / PubChemLite snapshots; no NIST; no visible test id or structure), except that the FPM probe arm used the v3 FPNet logits as a measurement and is not a candidate. Asset licences: `experiments/exp026/manifests/assets_manifest.json`.

**What it changes for candidate selection.** (1) The molecules with no [M+H]+ and no [M-H]- are worth about one public molecule to A0 (.007): no catalogue-retrieval or network lever there can change the pick (and if the NC stage fell back at the hidden rerun, that is the only open question; section 3 of the report). (2) A0's neural layer and engines are the leaderboard-relevant risk, not a lever: the remaining small gains are reorder-only ideas on A0's final 25 (MIRROR-W2, CONSENSUS, XENC), each worth about one public molecule at best. (3) Nothing here makes a clean pick competitive; the clean-base decision rests on the host's answer about which entries are checked.

---

# Final candidates after EXP025

Written 2026-10-30 on branch `exp/025-sync-and-noh-retrieval-20261029` (worktree `wt-exp025`). **The new base is A0 (`menoobedrosian/exp025-a0` v2, submission 57773927, public .477): busyaprime's `lb-0-477-two-0-472-fixes-merged-the-right-way` notebook reproduced with packaging-only deviations (exactly its stated score). It is the "robust" candidate; B0 (`exp024-b0` v1, .463) is the fallback and R (`exp019-r` v1, .439) the older fallback.**
No candidate scored above A0: the NOH third-engine fix (E in the loss taxonomy: truth outside the candidate set the forward models score, for molecules without an [M+H]+ spectrum) passes the BENCH half-C acceptance but lowers the hidden public score (A0N .468, A0M .464; weight variants .471 / .461), and the NOH probe shows these molecules carry .075 (16%) of the base's score, so Part D's bound (<= .005) fails.
Report: [`experiments/exp025/reports/SHORT_REPORT.md`](../experiments/exp025/reports/SHORT_REPORT.md); taxonomy (committed before any fix): [`NOH_TAXONOMY.md`](../experiments/exp025/reports/NOH_TAXONOMY.md); diff vs B0: [`A0_DIFF_VS_B0.md`](../experiments/exp025/reports/A0_DIFF_VS_B0.md); decision: [`manifests/decision.json`](../experiments/exp025/manifests/decision.json). The older sections below are kept unchanged.

| Item | Kernel / submission | Public | Role |
|---|---|---:|---|
| **A0** busyaprime .477 notebook (frozen 0.465 pipeline + richer PubChem channel + neural RRF at .25 / .75 + untrained fragment check + leader-only merge), packaging-only deviations | `exp025-a0` v2 / 57773927 | **.477** | **new base (robust pick)**; rule A (>= .470) met |
| B0 (ahmedberatozer v22 reproduction) | `exp024-b0` v1 / 57669743 | .463 | fallback (-.014 vs A0) |
| A0N: A0 + NOH-FP third engine (K 25, W3 1.0), molecules without [M+H]+ only | `exp025-a0n` v1 / 57777407 | .468 | not adopted: -.009 (public >= A0 - .003 fails); half-C acceptance passes |
| A0M: A0 + NOH-MIR (+ Mirror forward list, K 25, W3 2.0) | `exp025-a0m` v1 / 57780744 | .464 | not adopted: -.013 |
| A0V1 / A0V2 (A0N with W3 .5 / 2.0), labelled variants | `exp025-a0v1` / `exp025-a0v2` v1 / 57783797 / 57787313 | .471 / .461 | variants, never a base; the loss grows with the weight (W3 0 / .5 / 1 / 2: .477 / .471 / .468 / .461) |
| NOH probe (B0's own lists only on molecules without [M+H]+, placeholder elsewhere) | `exp025-noh-probe` v1 / 57771265 | .075 | instrument: the credit B0 earns on these molecules (16% of .463; BENCH 12%) |
| (B0 family, EXP024) B1W20 Mirror weight 2.0 on B0 | `exp024-b1w20` v1 / 57682979 | .471 | older alternative on the .463 base; not combined with A0 |

**Aggressive option.** None above A0 exists in the record. The best public alternative on A0 is A0V1 (.471, -.006), a labelled variant of a rejected fix: not recommended for a final slot.

**What it changes for candidate selection.** (1) The public chain's next step (+.014 over B0) is reproducible on our packaging (hidden rerun about 4.5 h; 587 pinned assets / 19.1 GB for A0, 595 / 25.7 GB with the NOH stage's datasets): every later experiment fuses into A0, not B0 or R.
(2) Molecules without an [M+H]+ spectrum hold .075 of the base's public score and, on BENCH, the loss on them is E (78%): the truth is in a source and in the formula hypotheses but outside the candidate set the forward models score; W (adduct arithmetic) 0, S 7.8%, F 2.4%. FPNet is not adduct-blind and relabelling does not help.
(3) The cheap fix (a formula-restricted fingerprint + prior list as a third RRF engine, tuned on BENCH half T, accepted on half C: +.0192 [+.0084, +.0321] on NH4_WL + NEG_ONLY, HAS_H rows byte-unchanged) **loses on the hidden split on a second base** (EXP020's FP1 .417 vs .439 on R; here -.009 at weight 1, -.016 at weight 2). BENCH cannot evaluate the neural layer that re-scores the final 25 afterwards, so a third engine should be judged by a hidden probe, not by BENCH.
(4) Eligibility review: A0 adds non-commercial or unlicensed assets to B0's: the v4g bundle (CC-BY-NC-SA-4.0; repackages prvsiyan / ahmedberatozer / dmitriigluzdov datasets), the popularity prior, fold-safe FPNet, NP knowledge table and NP panel benchmark ("other"), and sanpier's neural checkpoint (Apache-2.0; trained from scratch on train.parquet per the author, provenance not reproduced here). See [`A0_DIFF_VS_B0.md`](../experiments/exp025/reports/A0_DIFF_VS_B0.md).

---

# Final candidates after EXP024

Written 2026-10-27 on branch `exp/024-frontier-refresh-20261026` (worktree `wt-exp024`). **The new base is B0 (`menoobedrosian/exp024-b0` v1, submission 57669743, public .463): a faithful reproduction of `ahmedberatozer/casmi26-v22-n1-challenger` with packaging-only deviations.** It is the "robust" candidate; **R (`exp019-r` v1, public .439) is the fallback.**
B0 reproduces its source's public score exactly and is +.024 over R (about three public molecules). The EXP016 Mirror added where GLACIER is blind (B1 / B2) is **not adopted**: public .466 / .467 (+.003 / +.004 over B0, inside the rounding noise) but BENCH flags a significant POOL loss when all molecules are counted. Report: [`experiments/exp024/reports/SHORT_REPORT.md`](../experiments/exp024/reports/SHORT_REPORT.md); BENCH tables: [`reports/part_c/PART_C_TABLES.md`](../experiments/exp024/reports/part_c/PART_C_TABLES.md); decision: [`manifests/decision.json`](../experiments/exp024/manifests/decision.json). The older sections below are kept unchanged.

| Item | Kernel / submission | Public | BENCH v1 MRR (all / Mirror-clean) | Role |
|---|---|---:|---|---|
| **B0** reproduction of ahmedberatozer v22 (N1 challenger; E006 window 40, ICE fallback, v7c, E2R2, ChEBI/LMSD + PubChemLite in engine 2) | `exp024-b0` v1 / 57669743 | **.463** | .3139 / .2486 | **new base (robust pick)** |
| B1: Mirror takes the GLACIER slot of the joint ICEBERG re-rank (no-[M+H]+ molecules) | `exp024-b1` v1 / 57675568 | **.466** | .3160 / .2494 | alternative: public >= B0 - .003, but BENCH POOL -.0125 [-.0275, -.0014] (5 negative-mode molecules) fails rule 2 |
| B2: B0's re-scorers + z(Mirror), weight 1.0 | `exp024-b2` v1 / 57677454 | .467 | .3163 / .2507 | alternative on the same terms |
| B1W05 / B1W20 (B1 with Mirror weight 0.5 / 2.0), labelled variants | `exp024-b1w05` / `exp024-b1w20` v1 | .464 / .471 | .3145 / .3132 | variants, never a base on their own score: the public score rises with the Mirror weight (.464 / .466 / **.471**) while the BENCH POOL harm grows with it (-.010 / -.0125 / -.025): the instruments disagree |
| (R) | `exp019-r` v1 / 57114944 | .439 | | fallback |

**What it changes for candidate selection.** (1) The public chain's gain over R (+.024) is real and reproducible on our packaging: the new base is B0, and every later experiment fuses into B0, not R (a hidden run takes about 4 h on Kaggle, 205 pinned assets / 13.4 GB, 10 GB process-tree memory).
(2) Forward-model coverage of the no-[M+H]+ molecules (the N1 step's +.006-.008 in the public chain) is retrieval-limited: for only 65 of 498 Mirror-eligible BENCH molecules is the truth among the candidates the forward models score (NH4 / water loss 17 of 366), so replacing the GLACIER proxy by the native Mirror moves 18-20 lists and changes the score by about +.002 (BENCH) / +.003 (public). The lever for the NH4 / water-loss and negative-mode molecules is the candidate list, not the re-scorer.
(3) A Mirror re-rank on negative-mode molecules can demote library-backed answers (POOL), so any later use needs a stratum-level guard.
(4) The Mirror-weight variants (.464 at 0.5, .466 at 1, .471 at 2) are a lead, not evidence: +.008 is about one public molecule, BENCH moves the other way, and no rule lets a variant become the base. If the Mirror is used later, test weight >= 2 on a hidden-like instrument with a stratum guard first.
(5) Eligibility review: B0 adds ChEBI / LIPID MAPS (CC BY 4.0) and PubChemLite (CC0) snapshots to R's assets; prvsiyan's datasets (CC-BY-NC-SA) and ahmedberatozer's / dmitriigluzdov's ("other") are unchanged flags.

---

# Final candidates after EXP023

Written 2026-10-25 on branch `exp/023-class3-generation-20261021` (worktree `wt-exp023`). **R (`exp019-r` v1, public .439) stays the base; no candidate passes the adoption rule.** EXP023 generated novel (class-3) candidates per molecule by biosynthetic edits of known structures and measured each generator on the hidden public split with masked probes
(a probe submits only novel candidates or the placeholder, so its score is credit R does not earn). Report: [`experiments/exp023/reports/SHORT_REPORT.md`](../experiments/exp023/reports/SHORT_REPORT.md); profile: [`CLASS3_PROFILE.md`](../experiments/exp023/reports/CLASS3_PROFILE.md). The older sections below are kept unchanged.

| Item | Submission | Public | Reading |
|---|---:|---:|---|
| V2 REV-NP (reverse-edit seeds from NP databases / pool / train library, one forward edit) | 57593691 | **.010** | the generator: about one hidden molecule |
| V3 (+ PubChem seeds) / V4 (genetic search) / V5 (+ forward seeds and a second edit) | 57593697 / 57593704 / 57593710 | .010 / .009 / .009 | nothing beyond V2 |
| V1 forward edits of R's tops and analogues | 57505246 | .001 | the credit is not in forward edits of R's candidates |
| EDITG1 / EDITG2 (V2 split by edit type) | 57624859 / 57625001 | .009 / .001 | generic edits (hydroxyl, methyl, ±2H) carry it; decorations do not |
| V2B (edit set v1.1) | 57624977 | .009 | no gain |
| DISP q .85 / DISP2 q .92 (R's credit on label-free detector selections) | 57593725 / 57624852 | .015 / .000 | the displacement an insertion could cause |
| **I-TAIL** (R's slots 1-15, V2 candidates in 16-25) | 57625424 | **.440** | **aggressive option**: >= R, +.001 inside rounding, fails the +.008 margin |
| I-GATE (I-TAIL + V2's best candidate in slot 1 on ~7 detector-selected molecules) | 57645829 | .440 | = I-TAIL: the gate on ~7 molecules adds nothing measurable (no hit among them, or inside rounding); I-TAIL is the simpler of the two aggressive options |

Round 1's first submission of V2-V5 (.439 each) held R's own lists (the generation stage's output never reached the file, most likely memory); the memory-fixed reruns above are the valid measurements.

**What it changes for candidate selection.** (1) Generating candidates by small edits of known structures reaches 1-2 of ~130 public molecules (~.010 at rank 1); it cannot move a submission by the +.008 an adopted candidate must show, and a tail insertion earns ~.001.
(2) The zero-credit molecules are not mostly one-edit neighbours of known structures; more edits, PubChem seeds, a GA or a second edit did not change the score. (3) EXP021's P8 (R .435 on core-adduct molecules, .004 on the rest) and EXP020 (non-core spectra MRR ~.02 for every retrieval variant) point at spectrum handling for NH4 / Na / water-loss molecules as the lever, ahead of candidate generation.
(4) A hidden probe must be checked for the stage's output reaching the file: a 562 KB `submission.csv` with R's score is R, not a probe.

---

# Final candidates after EXP022

Written 2026-10-21 on branch `exp/022-deep-probes-20261020` (worktree `wt-exp022`). **No candidate was built or submitted; R (`exp019-r` v1, public .439) stays the base and its submitted lists are unchanged.** EXP022 measured how much of R's missing
credit sits in R's own deeper lists; the older sections below are kept unchanged. Report: [`experiments/exp022/reports/SHORT_REPORT.md`](../experiments/exp022/reports/SHORT_REPORT.md); analysis: [`DEEP_PROFILE.md`](../experiments/exp022/reports/DEEP_PROFILE.md).

| Item | Submission | Public | Reading |
|---|---:|---:|---|
| D1 CAT-A (catalogue order ranks 1-25 below R's cut) | 57457219 | **.001** | ~1 molecule: almost no catalogue answer sits just below R's 25 |
| D2 CAT-B (ranks 26-50) | 57457235 | **.000** | none |
| D3 GEN (engine-1 generated, below R's cut) | 57457252 | **.000** | the current generator's deeper candidates hold no missing answer |
| D4 PC (PubChem channel past its 25) | 57457269 | **.002** | 1-2 molecules; PubChem cannot pay |
| D5 CAT-A on lib_max < .7 only | 57457278 | **.000** | the little catalogue credit is not on weak-library molecules |

**What it changes for candidate selection.** (1) Re-ranking candidates R already produces (catalogue, generated, PubChem) has at most ~.001-.005 of public score left below R's cut; candidates of that kind are not worth building.
(2) The ~60 zero-credit public molecules need structures that no current source produces: EXP023 = new candidates (class 3 / de novo / new sources) behind the gate in DEEP_PROFILE.md Section 4 (absent-answer instrument,
generator recall, a label-free "R is wrong" detector, expected gain >= +.01 with displacement <= .005). (3) BENCH v1 cannot select such work or a catalogue re-ranker: R lists every BENCH LIB/POOL truth, so BENCH holds no
missed catalogue answers. (4) New candidates in tail slots 16-25 cost almost nothing (0.2% of R's BENCH credit) but also earn little (~.0004 per hit).

---

# Final candidates after EXP021

Written 2026-10-20 on branch `exp/021-hidden-profile-20261015` (worktree `wt-exp021`). **No candidate was built or submitted; R (`exp019-r` v1, public .439) stays the base.** EXP021 measured R and the control on the hidden public split;
the older sections below are kept unchanged. Report: [`experiments/exp021/reports/SHORT_REPORT.md`](../experiments/exp021/reports/SHORT_REPORT.md); analysis: [`HIDDEN_PROFILE.md`](../experiments/exp021/reports/HIDDEN_PROFILE.md).

| Item | Submission | Public | Reading |
|---|---:|---:|---|
| CTRL (FP1 notebook, `MF_W3 = 0`) | 57392316 | **.439** | = R: the EXP020 drop (.415-.417) was real harm of the third engine on the hidden mix, not packaging |
| P1 TRAIN / P2 PUBCHEM / P3 OTHER / P4 GEN | 57395725 / 57395702 / 57395703 / 57413274 | .146 / .036 / .241 / .015 | R's credit by candidate class; sum .438 vs R .439 (closure within +-.003) |
| P5 TOP1 | 57404187 | .401 | top-1 accuracy (~52 molecules); ranks 2-25 earn .038 |
| P6 LIB-HI / P7 LIB-MID | 57413325 / 57413341 | .023 / .122 | weak band (lib_max < .7) earns .294 (67%) |
| P8 CORE-ADDUCT | 57413350 | .435 | molecules without [M+H]+ / [M-H]- earn .004 |

**What it changes for candidate selection.** (1) The hidden credit is 33% training identities, 55% catalogue structures without training spectra, 8% PubChem-only, 3% generated; BENCH v1 credits PubChem-only answers 5-7x more.
Any future selection blend should use the BENCH v2 weights in HIDDEN_PROFILE.md (LIB .165 / POOL .314 / PUBCHEM core .076-.152 of molecules), drop PUBCHEM non-core and ABSENT, and never let BENCH PUBCHEM decide alone. (2) No BENCH stratum is a hidden-like
weak-library timsTOF catalogue-answer class; POOL had 15 clean half-C molecules, so a harm of the size EXP020 saw was inside its CI. A candidate that adds or reorders candidates for lib_max < .7 molecules needs an instrument with >= 150 such molecules
per half before it is selected. (3) PubChem expansion is capped near +.01 at the hidden composition. (4) Visible-fixture outputs say nothing about the hidden mix (all 400 visible molecules have lib_max >= .988).
**Next:** EXP022, weak-library catalogue-answer ranking with the instrument built first; gates in HIDDEN_PROFILE.md Section 7.

---

# Final candidates after EXP020

Written 2026-10-13 on branch `exp/020-mirror-first-20261013` (worktree `wt-exp020`). Evidence: BENCH v1 (EXP019; halves T/C by scaffold), per stratum with n and paired 95% intervals; rule population = Mirror-clean
molecules (the Mirror was fine-tuned on some BENCH structures), Mirror-seen molecules reported separately. Report: [`experiments/exp020/reports/SHORT_REPORT.md`](../experiments/exp020/reports/SHORT_REPORT.md); frozen
settings: `experiments/exp020/manifests/frozen_T.json`, `frozen_C_integration.json`; half-C ledger `experiments/exp020/manifests/c_ledger.jsonl` (one acceptance read per candidate: MF and FP).

## The systems (all = R + a third reciprocal-rank engine for molecules with `lib_max < 0.7`; settings frozen on half T)

| ID | Definition | Role |
|---|---|---|
| **R** | EXP019 R (`exp019-r` v1, public .439): G1 minus the library gate | base until a candidate passes the guard |
| **FP1** | `exp020-fp1` v1: formula hypotheses (Part A score) -> same-formula universe candidates -> top by fingerprint (the PubChem channel's pass-2 score) + popularity -> list of 25 as engine 3 (w = 1.0). CPU-only stage (~0.9 h on a T4). | **accepted candidate** (half-C numeric rules pass) |
| **MF1** | `exp020-mf1` v1: same, preselected to N = 500 and ordered by `z(Mirror) + .5 z(prior) + 4 z(fingerprint)` (≤ 4 spectra, exp020-mirror-v2 runner), w = 1.5. Stage ~1.6 h on a T4. | variant (fails half-C rule 3: LIB −.0176) |
| **GF1** | `exp020-gf1`: MF1 with the frozen MassSpecGym GLACIER ([M+H]+/[M+Na]+) as the retrieval forward model | variant |

## Evidence on half C (read once per candidate; Mirror-clean, reference R replayed on the same scores)

| Candidate | stratum | n | R MRR | candidate MRR | diff | molecule-level 95% CI | cluster 95% CI | recall@25 R → cand | changed |
|---|---|---:|---:|---:|---:|---|---|---|---:|
| **FP** | LIB | 17 | .9412 | .9412 | 0 | | | 1 → 1 | 0 |
| **FP** | POOL | 15 | .7082 | .7356 | +.0273 | −.0731 to +.1218 | 0 to +.0647 | 1 → 1 | 5 |
| **FP** | **PUBCHEM** | 221 | .1663 | .2052 | **+.0389** | +.0213 to +.0586 | +.0222 to +.0582 | .317 → .339 | 28 |
| **FP** | ABSENT | 18 | 0 | 0 | 0 | | | | 0 |
| MF | LIB | 17 | .9412 | .9235 | **−.0176** | −.0529 to 0 | −.0600 to 0 | 1 → 1 | 1 |
| MF | POOL | 15 | .7082 | .7022 | −.0060 | −.1398 to +.1102 | −.2500 to +.0962 | 1 → 1 | 5 |
| MF | **PUBCHEM** | 221 | .1663 | .2252 | **+.0590** | +.0356 to +.0836 | +.0358 to +.0851 | .317 → .357 | 37 |
| MF | ABSENT | 18 | 0 | 0 | 0 | | | | 0 |

Companions (all molecules, n = 41/56/440/29): FP PUBCHEM +.0354 (+.0231 to +.0491), LIB +.0329, POOL +.0118; MF PUBCHEM +.0470 (+.0311 to +.0641), LIB +.0186, POOL +.0013. Mirror-seen: FP PUBCHEM +.0319 (n = 219),
MF +.0349. Acceptance rule (PUBCHEM ≥ +.02 with CI > 0 and higher recall@25; no stratum with CI upper < 0; LIB ≥ −.005; a written mechanism): **FP passes, MF fails rule 3 by one LIB list**.

**Mechanism.** The channel ranks PubChem structures across ~45 formulas; restricting to the right formula (Part A, recall .98) and ranking by the same fingerprint score puts the truth into the top 25 where the channel's list loses it
(core-adduct molecules: truth rank median 48 inside its formula group). Reciprocal-rank fusion as a third engine lifts those structures into R's list; the existing same-formula ICEBERG/Mirror re-rank orders them. The Mirror inside
the list adds ~+.007 (n.s.): a forward model alone does not retrieve from thousands of isomers (Mirror-only list: MRR ≈ 0 for NH4 / water-loss adducts even with the truth in the scored set for 88%). The gain is in the core-adduct
molecules (half T: MF +.111 [+.068, +.160], n = 101); molecules with only [M+NH4]+ / [M+Na]+ / water-loss / formate / chloride spectra (~50% of BENCH-PUBCHEM) stay at MRR ≈ .02, adduct re-labelling does not help.

## Public scores and the picks

| Candidate | submission | role | public | guard >= .419 | hidden-run time |
|---|---:|---|---:|---|---|
| FP1 | 57150200 | accepted candidate | 0.417 | FAILS (< .419) | ~4.8 h (submission to COMPLETE; polled every 5 min) |
| MF1 | 57150345 | variant (fails rule 3) | 0.415 | FAILS (< .419) | ~6.1 h (submission to COMPLETE; polled every 5 min) |
| GF1 | 57151100 | variant (frozen GLACIER retrieval) | 0.416 | FAILS (< .419) | ~5.5 h (submission to COMPLETE; polled every 5 min) |
| (R, EXP019) | 57114944 | base | 0.439 | | ~4.0 h |

Hidden-run durations (R ~4.0 h, R+U2 ~6.4 h in EXP019): FP1 ~4.8 h (submission to COMPLETE; polled every 5 min), MF1 ~6.1 h (submission to COMPLETE; polled every 5 min), GF1 ~5.5 h (submission to COMPLETE; polled every 5 min). The T4 test predicts the stage adds ~0.9 h (FP1, CPU only) / ~1.6 h (MF1); the measured excess over R is +0.8 h / +2.1 h / +1.5 h (FP1 / MF1 / GF1), consistent with the stage having run rather than failed open. These are wall-clock times from submission and include queueing, so they are evidence, not proof (the hidden logs are not visible).

**Decision.** **R stays the base.** FP1 passed the half-C numeric rules but its public score 0.417 is below the guard (.419), so the pre-registered guard rejects it. MF1 and GF1 are variants and are not adopted; nothing from EXP020 enters the submission.

**Why the public scores are below BENCH's prediction.** The three hidden runs are .022-.024 below R although BENCH half C predicts a gain for FP and MF; the three are within .002 of each other, so the shared component (the
formula-restricted fingerprint list as a third engine, or the patched notebook) is the suspect, not the forward model. The hidden logs are not visible and the cause is open: harm on the hidden mix (as EXP018's G2), or a
patch/environment effect. The discriminating control, the same patched notebook with the stage disabled (`MF_W3 = 0`), is not run; it should score .439 if the patch is neutral. See the report, "Public scores versus half C".

**What would change the picks.** A control run at .439 would put the harm on the third engine under the hidden mix, and a BENCH-side check of the hidden lib_max / adduct mix before any retrieval stage is reused. A control run
below .439 would put it on the patch or environment, and fixing that could bring FP1 back to the guard. Until then R (`exp019-r` v1, public .439) is the base.

---

# Final candidates after EXP019

Written 2026-10-12 on branch `exp/019-robust-bench-20261012`. Evidence is BENCH v1 (1,135 molecules; LIB 83, POOL 112, PUBCHEM 881, ABSENT 59; halves T and C by
scaffold), read per stratum with n and paired 95% intervals. There is no pooled headline: the hidden set's class shares are unknown. Rules are in
[`experiments/exp019/PREREG.md`](../experiments/exp019/PREREG.md); the half-C ledger is `experiments/exp019/manifests/c_ledger.jsonl`.

**Strata that carry no information.** ABSENT (answer in no database) scores exactly 0 for every system and every variant: no component here can reach a class-3 answer. POOL
and ABSENT have 56/56 and 30/29 molecules per half, LIB 42/41; only PUBCHEM (441/440) has the power to show differences of about .01. BENCH's strata are also confounded
with instrument (POOL and LIB are public Orbitrap/QTOF records with few peaks; PUBCHEM and ABSENT are Enveda-180 timsTOF), see `BENCH_V1.md`.

## The systems

| ID | Definition | Role |
|---|---|---|
| **G1** | `exp018-g1` v1: EXP017 F3 (V18 recipe + Mirror post-fusion re-rank) + window 80 + ICEBERG fallback + metric fusion + safe tail. Public .439. | current base |
| **R** | G1 minus the library gate (`LIB_TAU` 0.9 → 1e9; replay `lib_tau`). The only borrowed component whose removal significantly raised a stratum on half T. | **robust pick** |
| **R+U2** | R + a gated, deeper PubChem channel: the channel at depth 200; for molecules with `lib_max < 0.9`, GLACIER (where it scores) / the Mirror (elsewhere) score ranks 26-200; up to 3 candidates that beat both the pool and the channel's own top-25 by a margin enter after rank 1. | **aggressive pick** |

Not carried: R+U1 (fails half T), R+U1b and R+U1b+U2 (pass the T numeric screen only through POOL-clean n = 11; not read on C), and the local-only findings below.

## Evidence for R (all molecules; difference R − G1, replayed on one score source, "G1_OBS")

| Stratum | half | n | G1 MRR | R MRR | diff | molecule-level 95% CI | scaffold-cluster 95% CI | changed lists |
|---|---|---:|---:|---:|---:|---|---|---:|
| LIB | T | 42 | .8260 | .8288 | +.0028 | 0.0000 to +.0075 | 0.0000 to +.0069 | 2 |
| POOL | T | 56 | .7577 | .7577 | 0 | | | 0 |
| **PUBCHEM** | T | 441 | .2231 | .2327 | **+.0096** | +.0047 to +.0155 | +.0044 to +.0158 | 15 |
| ABSENT | T | 30 | 0 | 0 | 0 | | | 0 |
| LIB | **C** | 41 | .8189 | .8372 | +.0183 | 0.0000 to +.0549 | 0.0000 to +.0608 | 1 |
| POOL | **C** | 56 | .7809 | .7809 | 0 | | | 0 |
| **PUBCHEM** | **C** | 440 | .2351 | .2393 | **+.0042** | +.0015 to +.0078 | +.0015 to +.0075 | 9 |
| ABSENT | **C** | 29 | 0 | 0 | 0 | | | 0 |

Acceptance on half C (read once): no stratum significantly worse; PUBCHEM significantly better; LIB +.0183 ≥ −.005. **Acceptable.** On the Mirror-clean molecules (companion
population) PUBCHEM is +.0031 (+.0003 to +.0073), n = 221.

**Mechanism.** The library gate stops the PubChem channel from entering the lists of molecules whose best library spectrum scores ≥ .9. In BENCH's PUBCHEM stratum 61% of
spectra have a ≥ .99-similar train spectrum under *another* structure (a decoy), so `lib_max` is high for molecules whose answer is PubChem-only and the gate hides it.
Removing the gate lets the channel's candidates (and V18's promotion) act on those molecules. 15 half-T and 9 half-C lists change, nearly all in PUBCHEM.

**What BENCH does not show about R.** BENCH has few gate-closed molecules (72 of 1,135 had `lib_max ≥ .9` in G1's run; 3 LIB lists change in R). On the visible fixture
(400 molecules, all with `lib_max ≥ .988` because the file is a sample of train), R puts PubChem candidates into all 400 lists at slots 4 and below and changes the top-1
of 11 (2.75%, 13 promotions). If the hidden test holds many library-confident molecules whose library answer is right, R risks losing part of those 11/400; BENCH cannot
price that. The public score is the only guard (below).

## Evidence for R+U2 (the rule's population is the Mirror-clean molecules; difference vs G1)

| Stratum | half | n | diff | molecule-level 95% CI | scaffold-cluster 95% CI | changed |
|---|---|---:|---:|---|---|---:|
| LIB | T | 18 | 0 | | | 0 |
| POOL | T | 11 | −.0051 | −.0152 to 0.0000 | | 1 |
| **PUBCHEM** | T | 224 | **+.0142** | +.0026 to +.0263 | +.0031 to +.0260 | 22 |
| LIB | **C** | 17 | +.0265 | −.0529 to +.1324 | | 2 |
| POOL | **C** | 15 | **−.0667** | −.1667 to 0.0000 | −.2222 to 0.0000 | 2 |
| **PUBCHEM** | **C** | 221 | **+.0105** | +.0036 to +.0182 | +.0037 to +.0181 | 27 |

Pre-registered rule on C: no stratum with CI upper bound < 0 (POOL's is exactly 0.0000), PUBCHEM significantly better, LIB ≥ −.005: **passes**. The companion population (all
molecules, n = 41/56/440/29) tells a less comfortable story: **POOL −.0299 (−.0684 to −.0002), which would count as significantly worse; PUBCHEM +.0073 (+.0027 to +.0124);
LIB +.0091 (−.0220 to +.0530).** U2's own increment over R is about +.003 (all) to +.007 (clean) in PUBCHEM, estimated from the two C reads' point estimates (no
second R+U2 − R read was made).

**Mechanism.** The channel's 25 proposals hold the PubChem-only answer for 44.4% of PUBCHEM half-T molecules; ranks 26-200 hold it for another 7.7% (34 of 441), a ceiling of
+.039 MRR if each were placed at rank 2. When the truth is in that tail the forward model puts it first among ~175 tail candidates in 11 of 31 molecules and in the top 3 in 15
(half T, `u2_diag_T.json`). U2 inserts a tail candidate only when its forward score is ≥ .25 and within .05 of the best pool / channel-25 score. **The same mechanism harms
POOL**: for a molecule whose answer is a pool structure, a decoy inserted at rank 2 displaces it (U2 has no confidence cap in the selected rule; the half-T rule search kept the
rule with the largest PUBCHEM clean gain, not the one with the fewest POOL insertions).

**Cost.** The notebook scores up to ~200 candidates per spectrum with GLACIER and the Mirror for every molecule below the gate (H100: ~12 s per molecule in the 48-molecule
integration run). Extrapolated to a T4 with the ratio measured on the visible fixture's forward stages (1,890 s on Kaggle vs 1,119 s on the H100, ×1.7) and ~400 hidden
molecules: roughly 1.5-2 h extra on top of a 4-5 h run. This was an estimate; the hidden runs later measured about +2.4 h (last section), roughly the stage budgets (GLACIER 3,000 s + Mirror 4,800 s = 2.2 h), which bound it; the stage fails open to R.

## Local findings that did not become candidates (half T unless stated)

- **V18 promotion is mixed:** removing it costs PUBCHEM −.0345 (T) / −.0523 (C) and gains POOL +.0292 (T, cluster CI +.0083 to +.0529) / +.0149 (C, n.s.). Kept (R only removes "harmful").
- **ICEBERG re-rank of the PubChem list is supported:** removing it costs PUBCHEM −.0216 (T) / −.0310 (C).
- **ICEBERG on the base list (off in G1) hurts when added:** LIB −.0456 (T) / −.0520 (C), PUBCHEM −.0093 / −.0025.
- **ICEBERG after fusion (off in G1) helps PUBCHEM when added** (+.0210 T, +.0201 C) and POOL on C (+.0484), but costs LIB (−.0157 T, −.0235 C). The public evidence (CI-035) says the opposite for the
  whole leaderboard (.393 → .417 with it off). Additions are outside the "removals only" rule, so this is a lead for a public probe, not a candidate.
- **ICEBERG fallback, metric fusion and safe tail are exact no-ops on BENCH** (no list changes on halves T or C), so they are untestable locally; they stay on public evidence.
- **Window 80 vs 40:** 5 changed lists on T, 8 on C, differences under .001.
- **Forward models:** removing the whole GL slot costs PUBCHEM −.0192 (T); swapping the Mirror for frozen GLACIER on [M+H]+ (U1) is not distinguishable on the clean molecules (T: PUBCHEM −.0044, LIB −.0185 with n = 18; fails the rule).
- **Sensitivities, not adopted:** lowering fusion α by 30% gives PUBCHEM +.0119 (T) / +.0090 (C) and costs LIB on C (−.0183 n.s.); "all aggressive slots" gives PUBCHEM +.0164 / +.0130 and LIB −.0163 (T, harm) / −.0028.
  Tuning these would be fitting BENCH; the plan forbids it.

## Public scores and the picks (2026-10-13)

| Candidate | submission | public | guard ≥ .419 |
|---|---:|---:|---|
| G1 (base before EXP019) | 57082723 | .439 | |
| R | 57114944 | **.439** | passes |
| R+U2 | 57116194 | **.439** | passes |

The three systems tie publicly (SE ±.016), so the public score only guards against a regression; it did not choose between them.

- **New base: R.** It is the acceptable candidate with the strongest half-C evidence that passes the guard: no stratum worse on either population, PUBCHEM +.0042 (+.0015 to +.0078, n = 440).
  The gain is small and rests on BENCH alone; the library-confident molecules, where R changes the top-1 of 11 of 400 visible lists, are not priced by BENCH or by the (tied) public score.
- **Robust pick: R.  Aggressive pick: R+U2, not adopted:** a larger PUBCHEM gain on the clean molecules (+.0105) but a significant POOL loss on all molecules (−.0299), no public signal, and a hidden run
  about 2.4 h longer than R's (R ≈ 4.0 h, R+U2 ≈ 6.4-6.5 h from submission to COMPLETE, polled every 10 min). That is about the sum of U2's stage budgets (2.2 h), so the stage probably ran to its
  budgets; whether it completed or failed open to R's lists is unobservable (no hidden logs), and identical public scores fit either.
- **What would change the picks:** a public score for ICEBERG-after-fusion (local PUBCHEM +.02, public evidence opposite) and any information on the hidden set's library-confident share.
