# EXP027 — credited-half matcher: exact headroom probes on A0, a hidden-like proxy on Enveda's instrument, and a spectrum–candidate cross-encoder inserted by reorder and detector-gated replacement

Designed 2026-11-01 (branch `exp/027-credited-half-matcher`, worktree `wt-exp027`, from `exp/026-unique-approach-plan`
at 00876bc). Deadline 2026-12-14 23:59 UTC; team merge 2026-12-07; two final picks. Base: **A0** (`menoobedrosian/exp025-a0`
v2, submission 57773927, public .477); fallback B0 (.463). Every rule, threshold and probe below is fixed before any EXP027
score exists. Read `docs/HANDOFF_THROUGH_EXP025.md` and `experiments/exp026/reports/SHORT_REPORT.md` first.

## 0. Why this experiment (the diagnosis it answers)

- Since EXP020 every experiment went after the zero-credit molecules; every probe said their answers are not in anything we
  search (EXP022 deep lists ≤ .002, EXP023 generation .010, EXP025 NOH lists lost, EXP026 no-core .007 = A0). That half is
  novel structures and is a floor for everyone.
- The credit we have never attacked with a strong model sits in two places: (a) molecules whose answer is in A0's list below
  rank 1 (R's ranks 2–25 held .038 = the leader's margin; A0's share is unmeasured), and (b) molecules whose answer is a
  same-formula **catalogue** structure the engines never surface for the forward models to score. EXP022 measured (b) only
  in the engines' own deep order; EXP026 measured a forward-model order only for the no-core molecules. For core-adduct
  molecules, a forward-model order over the full same-formula catalogue set has **never been probed**.
- A0's layer for (a) is one transformer trained from scratch in a week (`sanpier/casmi-spectrum-model-v1`, +.007). Our own
  EXP016 contrastive model beat the fingerprint baseline at pool-universe set sizes (.371 / .388 HOST / EXT) and failed only
  on the full PubChem universe. A matcher trained for the real decoys (same-formula isomers; spectral twins on this
  instrument) is plausible and has never been built here.
- The first cause of every failure is the absence of a local instrument that predicts the hidden set. Part Q builds one from
  data we already hold, on the right instrument, without touching the public assets: the frozen pipeline **builds its
  spectral library from the mounted `train.parquet` at run time** (EXP025 audit, frozen cells c35 / c36), so held-out train
  spectra can be removed by mounting a filtered copy.
- The measured failure mode (four candidate-injection losses) is new candidates fused by reciprocal rank into rows that
  already earn credit, then re-scored by the neural layer. EXP027 never does that: Arm R reorders A0's 25 only; Arm X
  replaces rows only where a label-free detector says A0 is wrong, with a displacement bound read by a probe first.

## 1. Part P — exact headroom probes on A0 (days 1–2; two submissions)

Masked probes partition a submission's credit exactly (EXP021 mechanism; placeholder rows = `C`; fillers = EXP021's 24 valid
molecules under 143 Da, below the hidden set's lowest mass). One public molecule at rank 1 ≈ .0077; scores read to ±.0005.

- **P-TOP1** (`exp027-p-top1`): post-processing cell after A0's last cell: every row keeps A0's rank 1, slots 2–25 are
  fillers. Placeholder-first write (the probe file is written before any computation; a failed cell can never leave A0's
  file, EXP026 DECISIONS 24). Reading: **H_in = .477 − P-TOP1** = A0's credit at ranks 2–25 (R's was .038).
- **P-CAT-FWD** (`exp027-p-cat-fwd`): the EXP026 NC stage (`experiments/exp026/stage/nc_stage.py`, builder
  `scripts/build_nc.py`, scorer MIR = Mirror v2 on native adducts + 0.5·z(prior)) with three changes fixed here: (1) the
  molecule filter is **every molecule with ≥ 1 Mirror-scorable spectrum** (the eight adducts the Mirror was trained on),
  not the no-core filter; (2) rows = the top 25 of the MIR order over the CAT-tier same-formula set (formula hypotheses
  k ≤ 3, N_max 300 by prior) **after removing every official key in A0's 25**; fewer than 25 → fillers; (3) **no A0 row is
  ever kept**: a molecule the stage cannot score, or a stage failure, gives fillers only, so a hidden fall-back reads .000
  and is distinguishable from a null result (the EXP026 reading limit). Reading: **H_out = P-CAT-FWD** = new credit of the
  Mirror-ordered catalogue set beyond A0's list. Budget 4,500 s, groups of 8, 2 workers (EXP026: 3.0 s per molecule on an
  H100 at 500 molecules, 10.8 GiB; ~400 hidden molecules ≈ 1.1 h on a T4; A0 4.5 h → < 7 h of the 9 h limit).
- Receipts: molecules kept / masked / scored / failed-open, stage seconds, file size versus A0's visible output; commit SHA.
- **Rules (fixed):**
  - **P1 stop.** If H_in < .015 **and** H_out < .008: EXP027 ends at Part P. The remaining public credit is novel
    structures. Write the report, set `docs/FINAL_CANDIDATES.md` (robust A0; aggressive = MIRROR-W2 if ≥ A0, Part F), and
    recommend the user's three options (hedge, merge, compliant base) without starting Part M.
  - **P2 Arm R eligible** if H_in ≥ .015 (two public molecules of in-list credit).
  - **P3 Arm X eligible** if H_out ≥ .008 (one public molecule reachable with the Mirror as scorer; a better matcher can
    exceed it, so Part M's retrieval gate also uses the local truth-in-CAT rate of Q5).
  - Parts Q and M start on day 1 in parallel with the probe pushes; P1 is applied the moment both scores are read and, if it
    fires, stops Part M before its first training run (data preparation may already be done; that is accepted).

## 2. Part Q — the proxy (week 1; CPU plus two local A0 runs)

Q0. **Pre-checks** (CPU, no score): confirm from the EXP025 audit decode (`CASMI_Experiment_025/audit/frozen_cells`) that
the library the engines search is built from the mounted `competition/train.parquet` (c35 "builds the spectral library from
train.parquet", c36 "spectrum cache from train.parquet") and list every mounted asset that could hold spectra of train
molecules (the v4g bundle holds structures, FPNet fingerprints and fragment tables, not spectra: verify by listing). Record
in `manifests/proxy_leakage.json` which A0 components remain leaky for held-out train identities (expected: the sanpier
checkpoint, `fpnet-full1`, the fold-safe FPNet; all trained on every train identity).

Q1. **NPX** (class-1-like, 250 molecules, 1,184 spectra): the `enveda-np-examples` library of train.parquet. Queries = their
Enveda spectra (BENCH fixture format: `test.parquet` with molecule_id, spectrum_id, peaks, adduct, ionization_mode,
instrument_type, precursor_mz, collision energy; labels in a separate file; `experiments/exp019/scripts/build_bench.py` and
`make_bench_inputs.py` patterns). The mounted `train.parquet` for this run = train **minus those 1,184 rows** (and minus any
other-library row that is a byte-identical peak list of one of them). Their spectra from riken / gnps / massbank / mona /
pluskal / msdial stay in the library (all 250 have them): this is hidden class 1, identity known and matched across
instruments. Leak status: library-clean; the learned layers remain leaky (Q0), so NPX is **conservative** for anything that
competes with them.

Q2. **CAT2** (class-2-like, 224 molecules): the 112 SHADOW molecules with `stratum_truth == pool_coconut`
(`CASMI_Experiment_018/shadow_v1/strata.parquet`; Enveda timsTOF spectra, identities absent from train, in COCONUT and the
pipeline pool; all core adducts) plus BENCH's 112 **POOL** molecules (`CASMI_Experiment_019/bench_v1`; public-library natural
products absent from train, Orbitrap / QTOF spectra). Unmodified train.parquet. Leak status: **clean** of every A0 component
(identities absent from train.parquet); exclude from Part M training any MassSpecGym entry with one of these official keys.
CAT2 is the deciding set.

Q3. **ABS** (class-3-like, 97): SHADOW `absent` (38) + BENCH ABSENT (59). No system can score them; used only to measure the
detector's false-positive rate and to confirm that Arm X changes nothing worth having on hopeless rows.

Q4. **Two local A0 runs** (H100 on `research`, `--gres=gpu:h100:1`, EXP026 `scripts/run_local.slurm`, `EXP025_DUMP=1`,
29 GB cap): NPX with the filtered train mount; CAT2 ∪ ABS with the normal mount. Each run needs ≥ 1 GLACIER-scorable
molecule (A0's cell-59 health check; EXP026 DECISIONS 28); both sets have core adducts. Outputs: `submission.csv`, the
stage dump (BASE / PC / ENG / final rows), receipts. About 1.5 h each.

Q5. **Profile and acceptance** (one read, recorded in `reports/PROXY_PROFILE.md`, `manifests/proxy_profile.json`): per set,
MRR@25; share of credit at rank 1; credit by `lib_max` band (≥ .9, .7–.9, < .7); by adduct group; in-list headroom
(MRR@25 − rank-1 credit); truth-in-A0-25 rate; truth-in-CAT-set rate (k ≤ 3 hypotheses, CAT tier, the local retrieval
ceiling for Arm X). Compare with the hidden profile (EXP021: rank 1 = 91% of credit; weak band = 67%; EXP026: no-core
.007 / .477). **Acceptance (fixed):** on CAT2, rank-1 share of credit in [.75, .97], weak-band share ≥ .50, in-list headroom
≥ .02. If CAT2 fails, the proxy is "not hidden-like": Part M's gates are then read on the harness C2 panels and on BENCH POOL
/ PUBCHEM reorder tests instead, the public paired reads carry the decision, and `FINAL_CANDIDATES.md` says the evidence is
weaker. The proxy is never tuned to pass.

Q6. Leakage tests as BENCH (`experiments/exp019/scripts/run_bench_leakage.py` pattern): no label file inside any mount; no
proxy identity in Part M's training, validation or early stopping; a deliberate-overlap fixture that fails the check.

## 3. Part M — the matcher (weeks 2–3; ≤ 4 training runs, ≤ 100 H100-hours)

M1. **Data.** Spectra: train.parquet (2.54 M rows, 274 k identities) and MassSpecGym (`external_v2/massspecgym`, MIT card,
host-allowed). Exclusions by official key: NPX identities and their harness twins (`casmi_harness` `twin`), CAT2 and ABS
identities (absent from train; remove from MassSpecGym), anything the harness leakage audit flags. Folds: the harness's five
scaffold-grouped folds (`casmi_harness`, `fold_scaffold`, twins in one fold); fold 0 is validation for early stopping; the
proxy is never used for training, early stopping or model selection.

M2. **Training instances.** One instance = all spectra of one molecule (≤ 8, adduct priority as EXP025) + a candidate set of
64 same-formula structures: the truth, 31 nearest to the truth by Morgan-count Tanimoto (hard), up to 8 **spectral twins**
(structures with a train spectrum of cosine ≥ .99 to any query spectrum under a different identity and the same formula;
harness twin map / EXP019 `realism_probe3.py`), the rest random same-formula structures from the EXP020 universe index
(`CASMI_Experiment_020/universe_idx`, eligible flags only; never the global `has_spectra` column). Formula: the truth's for
70% of instances, the union of the EXP020 formula model's top-3 hypotheses for 30% (test conditions). Loss: listwise softmax
cross-entropy over the 64, plus in-batch negatives. Nothing from the v4g bundle, FPNet logits or the sanpier model enters.

M3. **Model.** A spectrum–candidate cross-encoder, ≤ 30 M parameters so a T4 scores ≥ 200 pairs/s. Spectrum side: per
spectrum the 64 most intense peaks as tokens (Fourier features of m/z and of the neutral loss to the precursor, log
intensity) plus tokens for adduct, polarity, instrument, collision energy and precursor m/z, with a spectrum-index
embedding; ≤ 8 spectra concatenated (≤ 520 tokens). Candidate side: a 6-layer 2D GNN over atoms and bonds (≤ 64 atom tokens)
plus one Morgan-count projection token and the formula. Four cross-attention blocks (d 384, 6 heads), candidate tokens
attending to spectrum tokens, pooled to a score. Two configurations only: **M-A** from random weights (as sanpier's);
**M-B** spectrum encoder initialised from the DreaMS SSL checkpoint (`CASMI_Experiment_016/models/dreams/ssl_model.ckpt`;
host-allowed; licence recorded). Runs: M-A, M-B, a seed repeat of the better, and one twin-negatives-off ablation of the
better; ≤ 24 h each on ≤ 2 H100s (`research`, `--gres=gpu:h100:2`). Start from `experiments/exp016/arm_b/` (data pipeline)
rather than from nothing.

M4. **Evaluation** (labels for scoring only; fold-disjoint):
- Harness C2 HOST / EXT panels at pool and catalogue universes (compare with EXP016: Judge .371 / .388 pool; fingerprint
  baseline .304 / .509; Mirror .447 / .564).
- CAT2 (deciding) and NPX (conservative), from the Q4 dumps: (i) **reorder** = fused order F(w) = reciprocal-rank fusion of
  A0's final order and the matcher's order over A0's 25, w ∈ {.5, 1, 2}, chosen once on CAT2 and recorded; (ii)
  **retrieval** = matcher order over the CAT-tier same-formula set (k ≤ 3, N_max 300) ∪ A0's 25, MRR@25, against the
  Mirror-ordered set (EXP026 scorer) on the same molecules.
- BENCH 500-slice dumps (EXP026, water-loss and other adducts) for adduct coverage and sanity only.

M5. **Gates (fixed; one read each).**
- **G-R (Arm R):** on CAT2, ΔMRR@25 of F(w) over A0's order ≥ **+.020** with the 95% paired bootstrap interval above 0
  (1,000 resamples, seed 27), no adduct group with ≥ 20 molecules significantly worse, and NPX Δ ≥ −.010 (NPX is leaky in
  A0's favour; a large loss there would still mean the fusion harms library-backed answers).
- **G-X (Arm X):** on CAT2, matcher-ordered retrieval MRR@25 ≥ **.25** and ≥ Mirror-ordered + .05, on the molecules whose
  truth is in the CAT set.
- Both fail → EXP027 ends at Part M: report, keep the matcher and the proxy as assets (they are the compliant base's two
  missing pieces), no submission beyond Part P and Part F.

M6. **Licences / reproducibility.** train.parquet (competition); MassSpecGym (MIT per HF card; spectra from open libraries);
DreaMS SSL weights (host-allowed, CI register; licence recorded from the repository); EXP020 universe (CC0 / CC BY); our
code. The training script, seeds, data manifest and checkpoints' sha256 go in `manifests/matcher_manifest.json` so a
winner's package could reproduce the weights (the host's Oct 27 requirement). No NIST.

## 4. Part I — insertion (week 4)

I1. **Arm R** (`exp027-a0-r`): one post-processing cell after A0's last cell (EXP026 pattern: stage as a subprocess, receipt,
budget 1,800 s): the matcher scores A0's 25 per molecule with all its spectra; the row becomes F(w). The set of 25 is
asserted unchanged per row (reorder only). Fail-open per molecule to A0's row (arms may fall back; probes never do).
I2. **Detector** for Arm X: EXP023's label-free features (`experiments/exp023/stage/detector_features.py`: lib_max, engine
agreement, rank-1 presence in each engine's top 5, forward-model margins, PubChem-channel summary) recomputed from A0's dump
(BASE / PC / ENG; the generation features are absent and set to 0). Fit on the Q4 dumps (CAT2 ∪ NPX ∪ BENCH-500) with labels
(diagnosis use), operating point fixed before any hidden read: flag ≤ 8% of molecules at the quantile where A0's local
credit on flagged molecules is ≤ 1% of its total; record in `manifests/detector.json`.
I3. **P-GATE** (`exp027-p-gate`): A0's rows only on flagged molecules, `C` elsewhere. **Arm X proceeds only if P-GATE ≤
.004** (half a public molecule of displacement at risk).
I4. **Arm X** (`exp027-a0-x`, or `exp027-a0-rx` with Arm R): flagged rows = matcher order over (CAT set ∪ A0's 25) → 25
slots; every other row = Arm R's order if G-R passed, else A0's. No reciprocal-rank fusion of new candidates into unflagged
rows, ever.
I5. **Runtime.** ≤ 400 molecules × (25 + ≤ 300) candidates ≤ 130 k pairs; at ≥ 200 pairs/s on a T4 ≤ 11 min; the matcher
weights and stage code ship in one private Kaggle dataset (< 500 MB). A0 4.5 h + stage ≤ 0.5 h.
I6. **Rehearsals (EXP026 rules, all before any push):** stage off = A0 byte-identical on the 48-slice; the cell replayed on a
finished run directory; one full local run of every probe and arm notebook including receipt and merge cells; fast-path
proof 4 / 4; `submission.csv` size against A0's visible output; commit SHA in the receipt.

## 5. Part S — submissions and decision rules

| Day | Submissions | Purpose |
|---|---|---|
| S1 (day 2) | P-TOP1, P-CAT-FWD | headroom; applies P1–P3 |
| F (week 1, any day with a free slot) | MIRROR-W2 on A0 | aggressive-pick filler (Part F) |
| S2 (week 4, day 1) | P-GATE (if Arm X eligible), Arm R (if G-R) | displacement bound; reorder confirmation |
| S3 (week 4, day 3) | Arm X or Arm R+X (if G-X and P-GATE ≤ .004) | replacement confirmation |
| reserve | 2 | one packaging repair per failure mode, evidenced by receipts |

Total ≤ 8 submissions, ≤ 9 kernel versions on the fast path. Read the quota before every push (1,840 of 21,600 s used on
2026-11-01; refresh 2026-11-07 00:00 UTC).

- **S-adopt.** An arm becomes the base only if its public score ≥ .477 + .008 **and** CAT2 predicted a positive delta. A
  public read in [.477, .485) lists the arm as the aggressive option only. Below .474 (A0 − .003): the arm is dead; one
  repair only for a packaging fault evidenced by receipts; no score-based retry.
- No weight, threshold, operating point or candidate tier changes after a score is read. Variants never become the base on
  their own score. Every deviation goes in `DECISIONS.md` before the score it concerns.
- **Final picks** (recommendation only, in `docs/FINAL_CANDIDATES.md`): robust = the adopted base; aggressive = the best
  arm or MIRROR-W2 at ≥ A0. The user selects.

## 6. Part F — fillers run alongside (no decision depends on them)

- **MIRROR-W2 on A0** (`exp027-a0-mw2`; EXP026_IDEAS Idea 5): port EXP024's B1 weight-2 arm into A0's E006 overlay; weight-0
  parity byte-identical to A0 on the 48-slice; one submission; aggressive pick only if ≥ A0; never the base (public
  dose-response on B0: .464 / .466 / .471; BENCH POOL harm grows with the weight).
- **Kaggle quota** (user): the account's 6 h / week GPU quota is a fifth of the standard 30 h; ask the user to check account
  verification. The agent never changes accounts or buys quota.

## 7. Budget

| Resource | Amount |
|---|---|
| Local H100 (`research`, `--gres=gpu:h100:N`, N ≤ 2, never more than 4 at once) | ≤ 110 GPU-hours: Part P rehearsals 2; Q4 runs 4; Part M ≤ 96; Part I rehearsals 6 |
| CPU (`research_cpu`) | proxy build, data preparation, replay, proofs, detector fit |
| Disk | ≤ 60 GB under `/mnt/weka/mbedrosian/data/enveda-casmi-2026/CASMI_Experiment_027/` (tokenised spectra ≈ 15 GB, checkpoints ≤ 2 GB each, A0 run dirs ≈ 10 GB; delete intermediates). /mnt/weka is 97% full |
| Kaggle | ≤ 8 submissions, ≤ 9 versions; one new private dataset (matcher weights + stage code) |
| Calendar | Nov 2–3 Part P and S1; Nov 2–8 Part Q (and F); Nov 8–21 Part M (data to Nov 11, runs to Nov 19, gates Nov 21); Nov 22–28 Part I, S2, S3; report by Nov 29; buffer to Dec 6; team merge Dec 7 |
| Hidden run | A0 ~4.5 h + stage ≤ 1.1 h (P-CAT-FWD) or ≤ 0.5 h (arms) < 9 h |

## 8. Out of scope (recorded so nobody drifts)

Networks over the hidden spectra (spectral twins make inter-molecule similarity meaningless on this instrument); class-3
generation; any change to A0's own stages; third-engine reciprocal-rank injection; PubChem-only candidates (CAT tier only in
Arm X); retuning public thresholds; retraining the Mirror; the compliant base itself (EXP028 if the user orders it; Part M's
matcher and Part Q's proxy are its first two pieces); forum posts; team actions; selecting final picks; anything keyed to
visible test IDs or structures.

## 9. Risks and what is done about them

| Risk | Handling |
|---|---|
| The proxy is not hidden-like (Q5 fails) | pre-registered fallback evidence set; stated as weaker in the report; never tuned to pass |
| Some A0 asset holds held-out spectra besides train.parquet | Q0 lists every mount; if one does, NPX is dropped and CAT2 alone decides |
| The matcher fails G-R and G-X | EXP027 ends at Part M with two reusable assets; ≤ 100 H100-h spent |
| T4 too slow for the cross-encoder | parameter cap, 200 pairs/s target measured on the visible fixture before any push; candidate cap 300 |
| Detector mis-calibrated on A0 | P-GATE reads the displacement bound on the hidden set before Arm X exists |
| Hidden fall-back indistinguishable | probes never keep A0 rows; arms report fall-back counts in the receipt |
| Kaggle quota or session limits | read before every push; ≤ 2 GPU sessions; fast path only |

## 10. Reporting

`STATUS.md` current throughout (stage, jobs, blockers, next command); `DECISIONS.md` for every reading and deviation;
`manifests/{proxy_leakage,proxy_profile,detector,matcher_manifest,decision,result}.json`; per-probe receipts;
`reports/PROXY_PROFILE.md`, `reports/MATCHER.md` (data, model, folds, gates, licences), `reports/SHORT_REPORT.md` (verdict
first; the probe table with H_in and H_out; the gates; resources); `docs/FINAL_CANDIDATES.md`; `docs/COMMUNITY_INSIGHTS.md`
(CI-044: the headroom facts); `docs/STATUS.md`; `EXPERIMENTS.md`. Report plainly: "H_in .009, H_out .003: the remaining
public credit is novel structures" is a complete result.
