# EXP028 — de novo generation on A0: FRIGID-style fingerprint-and-formula-conditioned generation, trained on our spectra, probed exactly, inserted only where A0 is weak

Planned 2026-11-02 on branch `exp/028-denovo-generation` (worktree `wt-exp028`, from `exp/027-credited-half-matcher` at
f879767). Runs **in parallel with EXP027** (which is executing in `wt-exp027`): EXP028 never touches EXP027's worktree,
takes at most two of the four H100s we may hold at once, and shares the Kaggle account under the coordination rules of §7.
Every rule, gate and threshold below is fixed before any score is read. Planning session: no code, no GPU job, no Kaggle
version, no submission. The compliant base, called EXP028 in older documents, becomes **EXP029**.

## 0. Why this experiment, and what it is not

**The question.** The hidden answers that no catalogue lists (about 45 of the ~130 public molecules by the record's
estimates, CI-038) earn nothing in A0 and nothing in every retrieval lever we built (EXP021–026). EXP023 measured
edit-based generation at **.010** (one or two public molecules): its candidate space was one or two chemical edits of
known structures, which held the truth for only 4 of the 59 forward-model-clean absent molecules of BENCH, and its scorer
was the Mirror. EXP023 never trained a spectrum-conditioned generative model. EXP028 does, with the strongest open
design available and measured on the right instrument, so that "de novo generation is worth X public molecules on our
system" is a measured number instead of an inference from edit-based generation.

**What changed since EXP023.** (1) FRIGID (Coley group, arXiv 2604.16648; code on disk at `external_v2/code/FRIGID`,
Apache-2.0 per its README) generates SAFE strings with a masked diffusion language model conditioned on a MIST-predicted
4096-bit Morgan fingerprint and the formula; its README reports top-1 **19.80 %** on NPLIB1 and **16.09 %** on
MassSpecGym with the known formula (DiffMS: 8.34 % / 2.30 %), and 6.6 s per spectrum on one workstation GPU. The
pretrained decoder needs no spectra; the only spectrum-trained piece is the fingerprint encoder, which we train on our
2.43 M training spectra. (2) MIST's peak-formula step is `assign_subforms` (exhaustive enumeration under the formula,
`src/mist/utils/spectra_utils.py`): **no SIRIUS**, which the record bans. (3) EXP027 built the clean sets we need:
**ABS** (59 identities absent from PubChem, COCONUT, the pool and train; 97 spectra; mass 250–408 Da; adducts
hidden-like: 97 [M−H2O+H]+, 66 [M−2H2O+H]+, 57 [M+H]+, 27 [M−H2O−H]−, 26 [M+NH4]+, 7 [M+Na]+, 2 [M−H]−) and **NPX**
(250 natural products with 1,184 Enveda-instrument spectra; `CASMI_Experiment_027/proxy/`), with an exclusion-key
manifest already applied to EXP027's training. (4) EXP027's detector and P-GATE (week of Nov 22) give the insertion
mechanism for free if they read within bound.

**Not this experiment.** Reordering A0's list (EXP027). Catalogue retrieval for any class (closed by EXP026). Edit-based
generation (EXP023). Changes to A0's stages. Retuning public thresholds. The compliant base (EXP029). Forum posts, team
actions, final-pick selection, anything keyed to visible test IDs or structures.

**Odds, stated before any number is read.** About 35 % that a generator reaches the local reach gate G1; given G1,
about 50 % that the hidden probe reads ≥ .015 (two public molecules); given that, about 50 % that an insertion arm
holds ≥ .485. So roughly one chance in ten of a base change, and a better than even chance of a measured, reusable
verdict on de novo generation at the hidden instrument.

## 1. Design in one paragraph

Build the generator **G** = our MIST fingerprint encoder (trained on train.parquet + MassSpecGym, scaffold-fold held
out, evaluation identities excluded) → FRIGID decoder (G-A: released FRIGID-base weights if eligible; G-B: the same
architecture continued or trained on a natural-product corpus we assemble) → formula-constrained SAFE sampling under the
stage's formula hypotheses → official-key deduplication → novelty filter (never a universe member, never an A0 row,
never an engine row) → ranking by sample frequency with a fixed tie-break. Measure reach locally on ABS, NPX and the
MassSpecGym test fold; apply gate **G1**; if it passes, submit the exact probe **P-GEN** (generator rows only,
placeholder-first, fillers as fall-back, reading **H_gen**). If H_gen ≥ .015, build **Arm G**: on the molecules EXP027's
detector flags (operating point fixed, P-GATE ≤ .004), the generator's top candidates take slots 1–5 and A0's rows
1–20 follow; every other molecule keeps A0's 25 untouched. Adopt only at public ≥ .485.

## 2. Part A — assets, environment, data (Nov 3–6; CPU, one H100 for the sanity run)

A1. **Environment.** `CASMI_Experiment_028/venv` (Python ≥ 3.10, torch 2.6.0, lightning 2.5.1, safe-mol 0.1.13, FRIGID
`pip install -e`, `ms-pred` at FRIGID's pin e446eeb with its patch; RDKit 2026.03.3 for every identity operation; record
every version in `manifests/env.json`). The Kaggle image must run the inference path: test it in A6.

A2. **Assets and licences → `manifests/assets_manifest.json`** (hash, source URL, licence, eligibility note, what it is
used for). Fixed rules:
- FRIGID code: Apache-2.0 (README §License). FRIGID-base DLM weights, MIST-MSG weights, NGBoost length models, ICEBERG
  MSG weights: download from the sources the README names (the local clone has no `checkpoints/`); record the licence
  stated at the source. **Eligibility rule (from the host's Oct 17 / Oct 27 statements as recorded in EXP026_IDEAS §4):**
  a third-party weight is usable only if its licence is open (NC allowed) **and** its training code is public. FRIGID
  publishes `scripts/train.py` and the configs; if the weights' licence is open, G-A is allowed. If they cannot be
  downloaded, or the licence is not open, **G-A is dropped and G-B trains from scratch** (A5); no waiting.
- ICEBERG: only MassSpecGym-trained weights (MIT, CI-020). NIST-trained ICEBERG, NIST, SIRIUS / CSI:FingerID, METLIN:
  never. FRIGID's refinement is optional (§3 B5) and uses MSG ICEBERG only.
- Structures for the decoder corpus: COCONUT 2026 (CC0, `external_v2/coconut_latest`), LOTUS (CC0, `external_v2/
  lotus_frozen`), NPAtlas (CC BY 4.0, `external_v2/npatlas`), the pipeline pool and the EXP015 universe's natural-product
  subset (`CASMI_Experiment_015/universe_v1`, PubChem CC0). HMDB and DSSTox (DiffMS's pretraining sources) are not used.
- Spectra: train.parquet (`CASMI_Experiment_001/raw/release-9423f90ec08b941a/train.parquet`, 2,539,608 rows) and
  MassSpecGym 1.5 (`external_v2/massspecgym/MassSpecGym1.5.tsv`, 231,104 rows; MIT code, data per its card).
- Nothing from the v4g bundle, the FPNet logits, the ranker features or the sanpier checkpoint enters EXP028.

A3. **Identity and exclusions → `manifests/exclusions.json` and `manifests/leakage.json`.** Identity = official InChIKey14
under RDKit 2026.03.3 tautomer canonicalisation (`casmi_harness.identity`). Excluded from every training set, every decoder
corpus and every fitted model: ABS (59), NPX (250), CAT2 (112; EXP027's `proxy/exclusion_keys.json`), MassSpecGym test
and val identities (FRIGID's `data/exclude_inchikeys.csv` plus the `fold` column), the G-HOLD fold (A4), and their key
twins (`casmi_harness.design.key_twins`). The leakage check recomputes the counts **from the written files** (EXP027
decision 24), must read 0 everywhere, and ships with a deliberate-overlap fixture that fails. The visible test's
structures are never used as predictions or as evaluation truths; training on train.parquet is allowed as is.

A4. **Evaluation sets (built once; never used for training, early stopping or selection except G-HOLD).**

| Set | Queries | Identities | Role | Truth in universe |
|---|---:|---:|---|---|
| **G-ABS** | 97 spectra (ABS of EXP027) | 59 | deciding reach set: absent chemistry, hidden-like adducts, timsTOF + Orbitrap | no |
| **G-NPX** | 1,184 Enveda spectra | 250 | generation ability on natural products at the hidden instrument | yes (no novelty filter here) |
| **G-MSG** | MassSpecGym test fold (803 spectra, known formula) | — | external sanity against FRIGID-base's 16.09 / 18.19 | n/a |
| **G-HOLD** | 2,000 spectra sampled from scaffold fold 0 of train.parquet | ≤ 2,000 | early stopping and model selection only | yes |

Scaffold folds: `casmi_harness.design.assign_folds` on Murcko generic scaffolds (twins in one fold), seed 28.
Per-molecule queries use every spectrum of the molecule, as the stage will on the hidden set.

A5. **Decoder corpus (for G-B) → `CASMI_Experiment_028/corpus/`.** SAFE strings (stereo removed) of: COCONUT 2026 +
LOTUS + NPAtlas + pool + universe natural-product subset, deduplicated by official key, minus A3's exclusions, within
the hidden mass window ± 20 % (200–530 Da) plus a 20 % random sample outside it; target 2–4 M structures. Hash and
counts in the manifest.

A6. **Sanity and timing before any training.** (a) With the released MIST-MSG + FRIGID-base weights, run
`scripts/benchmark_spec2mol.py` on G-MSG: top-1 must land within 3 points of 16.09 %, else the environment or the
evaluation is wrong and nothing proceeds until it is fixed (one repair, documented). (b) Kaggle T4 stage test (EXP023's
`kaggle_stage_test` pattern, no submission): seconds per molecule for MIST featurisation + sampling at top_k 100, batch 16,
on 24 visible-fixture molecules under the Kaggle image; result → `manifests/t4_timing.json`. The stage budget rule in
§4 C2 is set from this number.

## 3. Part B — the generator (Nov 6–13; ≤ 2 H100s; ≤ 120 H100-hours)

B1. **MIST-ours (fingerprint encoder).** FRIGID's MIST config for MSG (hidden 640, 4096-bit radius-2 Morgan output,
`spec_features: peakformula`, `cls_type: ms1`), trained on train.parquet + MassSpecGym train (A3 exclusions applied),
subformulae assigned by `assign_subforms` under the molecule's true formula and the spectrum's adduct, instrument and
collision-energy tokens on (`embed_instrument: true` is the one config change; record it). Validation on G-HOLD
(fingerprint cosine and the DLM top-25 rate on 500 of its spectra); early stop by G-HOLD only. **One run, ≤ 30 H100-h**,
plus one repeat with a different seed if the first diverges (same hyper-parameters). Water-loss adducts: train.parquet
holds 33 such spectra, MassSpecGym none; the encoder sees the adduct token and the subformulae of the neutral formula.
No augmentation is invented for them; their reach is reported by adduct group (B4).

B2. **G-A decoder** = released FRIGID-base DLM (if A2 allows), NGBoost length model retrained on our corpus formulas
(`token_models/`), fingerprint threshold .187 as released. No training.

B3. **G-B decoder** = FRIGID's architecture (12-layer BERT, d 768) **continued** from FRIGID-base on the A5 corpus for
30,000 steps at global batch 2048 (bf16, EMA .9999; ≤ 40 H100-h), or, if G-A was dropped, **trained from scratch** on the
A5 corpus for 150,000 steps (≤ 60 H100-h). Same NGBoost model as B2.

B4. **Sampling and ranking (fixed).** For a molecule: formula hypotheses from EXP020's Part A scorer in `mf_stage.py`
(top 2; the formula-restricted set holds the truth for .98 of BENCH PUBCHEM molecules, EXP020); per spectrum (≤ 4 per
molecule, host-adduct spectra first): subformulae → MIST-ours fingerprint → DLM sampling (top_k 100, randomness 10,
formula filter n_required 10 / max_attempts 100, as released) → SAFE → SMILES → official key. Pool over spectra and
hypotheses; rank by **sample frequency**, ties by hypothesis rank then first appearance. Local metrics per set: top-1 /
top-10 / top-25 exact (official key), MCES-free Tanimoto to truth of the top 1, per adduct group, under (a) oracle formula
and (b) stage hypotheses; novelty-filtered variants on G-ABS (truth absent, so the filter keeps it). Bootstrap CIs over
identities. Report → `reports/GENERATOR.md`, `manifests/generator_eval.json`.

B5. **Optional refinement (only if time and budget remain after B4):** FRIGID's ICEBERG-guided scaling with MSG ICEBERG
weights, 5 rounds, batch 128, evaluated on G-ABS and G-NPX only as a labelled variant; it enters the stage only if it
fits C2's budget on the T4. ≤ 20 H100-h.

B6. **Selection (fixed):** between G-A and G-B by the G-HOLD top-25 rate; the chosen one is read once on G-ABS / G-NPX /
G-MSG. Nothing is tuned on G-ABS or G-NPX.

B7. **Gate G1 (local, before any Kaggle action):** under stage hypotheses, **G-ABS top-25 exact ≥ 3 of 59 identities
and G-NPX top-25 exact ≥ 25 of 250**. If G1 fails, EXP028 ends at Part B with `reports/GENERATOR.md` and the short
report: no probe, no submission, and the measured reach is the result. The G-MSG number is reported next to FRIGID's as a
sanity check, not a gate.

## 4. Part C — the exact hidden probe P-GEN (Nov 13–21; 1 submission)

C1. **Definition.** Kernel `exp028-p-gen` on A0's packaged notebook (EXP027's `scripts/build_probe.py` pattern: A0
untouched upstream, one driver cell with `EXP025_DUMP=1`, one stage cell after A0's last cell, one receipt-merge cell).
For every molecule the stage reaches: rows = the generator's top 25 after the novelty filter (official key not in the
EXP020 universe index, not among A0's 25, not among engine 1 / engine 2 / PubChem-channel rows from the dump); molecules
the stage does not reach, and all remaining slots, are **fillers** (EXP021's 24 valid molecules under 143 Da; read .000).
**No A0 row is ever kept.** `submission.csv` is written placeholder-first (all `C`) before the stage. Reading:
**H_gen = P-GEN** = credit of novel generated structures on the hidden public split.

C2. **Budget and order (fixed from A6).** Stage wall-clock ≤ 3.0 h on the T4; A0 ≈ 4.5 h; total < 9 h. Molecules are
processed in order of EXP023's label-free detector score on A0's dump (weakest A0 first: a molecule whose truth is in the
universe cannot be credited by a novel row, so the tail that the budget cuts is the part worth least); hypotheses 2 and
spectra 3–4 are dropped first if the measured seconds per molecule exceed the budget at 400 molecules. Groups of 8,
placeholder-first, progress breadcrumbs, fail-open per molecule (fillers), counts in the receipt.

C3. **Rehearsals (all before the push, EXP026/027 rules):** stage off = A0 byte-identical on the 48-slice; the cell
replayed on a finished EXP027 run directory (`CASMI_Experiment_027/runs/full48_pcf`); one full local run of the probe
notebook including receipt and merge cells; fast-path proof 4 / 4; `submission.csv` size against A0's visible output;
commit SHA in the receipt; the T4 stage test of A6 repeated with the final assets.

C4. **Rules on H_gen (fixed):**
- **H_gen < .008:** de novo generation is dead on this system (≤ one public molecule); report; no arm.
- **.008 ≤ H_gen < .015:** one molecule; report; no arm (an arm cannot beat the SE of .016).
- **H_gen ≥ .015:** Arm G is built (Part D).
- A P-GEN of .000 is a failed stage or nothing reached, not distinguishable on the hidden set; the local full run, the
  T4 stage test and the receipt in the visible output are the evidence that the stage runs. No score-based retry; one
  packaging repair evidenced by receipts.

## 5. Part D — Arm G, insertion where A0 is weak (Nov 22 – Dec 3; ≤ 2 submissions)

D1. **Detector and bound.** Arm G uses **EXP027's detector** (`experiments/exp027/manifests/detector.json`, EXP023 features
on A0's dump, operating point fixed there) and **EXP027's P-GATE reading** (credit of A0's rows on the flagged molecules;
planned for EXP027's S2 around Nov 22). Arm G is built only if P-GATE ≤ .004. If EXP027 has not read P-GATE by Nov 28,
EXP028 submits its own P-GATE copy (`exp028-p-gate`, same detector file, same definition; one of the two submissions)
and applies the same bound. The detector's flag rate on G-ABS (where A0 is wrong by construction) is reported as the
recall on absent molecules, with the share of H_gen it can carry.

D2. **Definition.** Kernel `exp028-a0-g`: on flagged molecules, slots 1–5 = the generator's top 5 novel candidates
with sample frequency ≥ f_min, then A0's rows 1–20; if fewer than 5 candidates pass f_min, the free slots go to A0's rows
in order (so the arm never has fewer A0 rows than it displaces, and never a filler). Unflagged molecules keep A0's 25
byte-identical. **f_min is fixed on G-NPX before any hidden score** as the frequency at which the top-1 novel candidate
is exact for ≥ 30 % of the molecules that pass it. Set asserted: every row is either A0's or the generator's; the receipt
counts flagged molecules, replaced slots, fall-backs.

D3. **Rehearsals** as C3, plus arm-off parity (flag none → A0 byte-identical).

D4. **Adoption (fixed, EXP027's S-adopt):** Arm G becomes the base candidate only at **public ≥ .485** (A0 + .008) with
H_gen ≥ .015 and P-GATE ≤ .004 already read. [.477, .485): aggressive option only. < .474: dead; one packaging repair
only. No weight, operating point or candidate rule changes after a score is read. Final picks: recommendation only, in
`docs/FINAL_CANDIDATES.md`.

## 6. Budget

| Resource | Amount |
|---|---|
| Local H100 (`research`, `--gres=gpu:h100:N`, N ≤ 2 per job; EXP028 ≤ 2 at once; **EXP027 + EXP028 ≤ 4**) | ≤ 180 GPU-hours: A6 2; B1 ≤ 30 (+ 30 repeat); B3 ≤ 40 (≤ 60 from scratch); B4 evaluations ≤ 20; B5 ≤ 20; C/D rehearsals ≤ 10 |
| CPU (`research_cpu`) | subformula assignment for 2.6 M spectra (parallel, ≤ 8 workers per job), corpus build, folds, leakage checks, replays, proofs |
| Disk | ≤ 40 GB under `/mnt/weka/mbedrosian/data/enveda-casmi-2026/CASMI_Experiment_028/` (/mnt/weka is 98 % full: delete intermediates; checkpoints ≤ 2 GB each, keep two) |
| Kaggle | ≤ 3 competition submissions (P-GEN, Arm G, one reserve or P-GATE copy); ≤ 5 kernel versions on the fast path plus the T4 stage-test kernel (no submission); one private dataset `exp028-gen-assets` (≤ 3 GB: MIST-ours, DLM, NGBoost, code) |
| Calendar | Nov 3–6 Part A; Nov 6–13 Part B (G1 read by Nov 13); Nov 13–19 Part C build and push; Nov 20–21 H_gen; Nov 22 – Dec 1 Part D build and push; Dec 2–3 read; report by **Dec 5**; buffer to Dec 10; final deadline Dec 14 |
| Hidden run | A0 ≈ 4.5 h + stage ≤ 3.0 h (P-GEN) or ≤ 1.5 h (Arm G, flagged molecules only) < 9 h on a T4, ~29 GB RAM |

## 7. Coordination with EXP027 (same account, same cluster; fixed)

- **GPUs.** Before every `sbatch` with `--gres=gpu:h100:N`: count the H100s of my running and pending jobs
  (`squeue -u mbedrosian -t RUNNING,PENDING -o "%j %b"`); submit only if EXP027's + EXP028's + N ≤ 4 and EXP028's + N ≤ 2;
  otherwise wait (`--begin` or a watcher), never cancel anyone's job, never `research8`, never RTX A6000. On 2026-11-02
  EXP027 holds four (its four matcher runs, ~22 h each): Part A's CPU work goes first and A6's GPU run waits for a slot.
- **Kaggle.** Before every push: read the quota (`kaggle_ops.py quota`), list running kernels (`kaggle kernels list
  --mine` and `kaggle kernels status`), and count today's submissions (`kaggle_ops.py submissions`); push only if
  running GPU sessions ≤ 1 (so both experiments stay ≤ 2) and today's submissions ≤ 4; append every action to
  `CASMI_Experiment_028/ledger.jsonl`. The weekly quota is 21,600 s (refresh Fridays 00:00 UTC; 2026-11-07 next); version
  creation counts, hidden scoring does not. Never buy quota or change accounts.
- **Git.** EXP028 lives in `wt-exp028` on `exp/028-denovo-generation`; never edit `wt-exp027`. To pick up EXP027's
  detector file and P-GATE reading at Part D: `git merge exp/027-credited-half-matcher` into this branch (keep both
  entries on any conflict in `EXPERIMENTS.md` / `docs/STATUS.md`).
- **Slurm scripts and inputs** live under the repo or the data tree, never `/tmp`.

## 8. Out of scope (recorded so nobody drifts)

Reordering A0's rows (EXP027); catalogue retrieval of any kind; edit-based generation and the EXP023 genetic search;
retraining the Mirror; changes to A0's stages; reciprocal-rank injection of generated rows into unflagged molecules;
public-split tuning of any weight or threshold; a compliant base (EXP029); DiffMS (slower by 20× at inference, weaker on
both benchmarks); SIRIUS / CSI:FingerID in any role; NIST data or NIST-trained weights; forum posts; team actions;
selecting final picks; anything keyed to visible test IDs or structures.

## 9. Risks and what is done about them

| Risk | Handling |
|---|---|
| FRIGID weights unavailable or not eligible | G-B from scratch on our corpus (≤ 60 H100-h); G1 unchanged |
| The released pipeline cannot be reproduced on G-MSG (A6a) | one documented repair; otherwise the track stops before training and says why |
| Water-loss precursors (60 % of the hidden-like SHADOW set; 66 + 97 + 27 of 282 ABS spectra) defeat the fingerprint encoder | reach reported by adduct group; the core-adduct absent molecules alone decide nothing: G1 counts identities whatever their adducts |
| Formula hypotheses wrong on absent molecules | oracle-formula and hypothesis readings both reported; the gap is the formula cost |
| T4 too slow (A6b) | top_k 100 → 50, hypotheses 2 → 1, spectra 4 → 2 in that order, fixed before the push; weakest-A0-first order; stage budget 3.0 h |
| Generated structures are universe members (not novel) | they are removed by the novelty filter; the share is reported (it is EXP027's territory) |
| Detector recall on absent molecules is low | reported on G-ABS before Arm G; Arm G's expected gain = H_gen × recall |
| EXP027's P-GATE not read in time | EXP028's own P-GATE copy (one submission) |
| GPU or Kaggle contention with EXP027 | §7 rules; EXP027 has priority on the Kaggle calendar in its week 4 (S2 Nov 22, S3 Nov 24) |
| /mnt/weka at 98 % | ≤ 40 GB; corpus and subformula caches deleted after the manifests record their hashes |

## 10. Reporting

`STATUS.md` current throughout (stage, jobs, blockers, next command); `DECISIONS.md` numbered, every reading and
deviation before the score it concerns; `manifests/{env,assets_manifest,exclusions,leakage,t4_timing,generator_eval,
decision,result}.json`; `reports/GENERATOR.md` (data, folds, model, runs, the four evaluation tables by adduct group,
licences, checkpoint hashes), `reports/SHORT_REPORT.md` (verdict first: the probe table with H_gen; G1; Arm G if any;
resources); `docs/FINAL_CANDIDATES.md`; `docs/COMMUNITY_INSIGHTS.md` (CI-045: de novo reach measured at the hidden
instrument); `docs/STATUS.md`; `EXPERIMENTS.md`. Report plainly with denominators. "G1 failed: top-25 exact 1 of 59 on
ABS, 14 of 250 on NPX" is a complete, valuable result.
