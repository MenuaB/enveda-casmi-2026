# EXP027 — the credited half: probes, proxy, and a spectrum–candidate matcher

**Verdict.** **No arm exists; A0 (`menoobedrosian/exp025-a0` v2, public .477) stays the base, B0 (.463) the fallback.** Part P did not stop the experiment (H_in **.037**, H_out **.013**, so reordering A0's 25 and retrieving outside them both had measurable headroom on the hidden split), but the matcher built to use that headroom **fails both gates by large margins**: re-ordering A0's list with it loses −.162 MRR@25 on the CAT2 proxy (needed +.020) and −.287 on NPX, and as a retriever of the catalogue set it is .189 below the Mirror on CAT2 (needed +.05). By the rule fixed before any score, **EXP027 ends at Part M**: no Arm R, no Arm X, no detector, no P-GATE. The one Part F submission, **MIRROR-W2 on A0, scored .478** (+.001 over A0, which is inside what one public score can resolve): it does not hurt, it is not evidence that it helps, and by the plan it can only be listed as the aggressive pick, never the base. Final picks stay with the user (`docs/FINAL_CANDIDATES.md`). One finding with value beyond this experiment: the training logs' validation MRR was **tie-inflated** (logged .548, honest .410), see section 3.

## 1. Probe and Part F table (hidden public split; one public molecule at rank 1 is about .0077; scores read to ±.0005)

| Submission | What it submits | Kernel / submission | Code | Public | Reading |
|---|---|---|---|---:|---|
| P-TOP1 | A0's rank 1 in every row, fillers at 2–25 | `exp027-p-top1` v1 / 57885720 | 95d2e79 | **.440** | **H_in = .477 − .440 = .037**: the credit A0 earns at ranks 2–25 of its own list (ceiling for any reorder of the 25) |
| P-CAT-FWD | Mirror-ordered CAT same-formula set minus A0's 25, no A0 row kept | `exp027-p-cat-fwd` v1 / 57885722 | 95d2e79 | **.013** | **H_out = .013**: the credit available outside A0's 25 from the catalogue tier through the Mirror |
| MIRROR-W2 (Part F) | A0 + Mirror weight 2 in the E006 overlay (non-[M+H]+ molecules only) | `exp027-a0-mw2` v1 / 57921943 | notebook from 8c1de8c | **.478** | +.001 vs A0; listed as the aggressive-pick candidate (decision 27 rule: ≥ .477); never the base |

P1 (stop if H_in < .015 and H_out < .008) did not fire; P2 / P3 (Arm R / Arm X eligible) did (`manifests/decision.json`). All probes: fast-path proof 4/4, commit-run receipts, ledger rows in `CASMI_Experiment_027/ledger.jsonl`. A hidden rerun exposes no file size or receipt (EXP026 DECISIONS 26), so for MIRROR-W2 I checked the commit-run receipt (`ok`, fast path, GPU smokes ok) and the output hash (A0's fixture, 43,619 B) before submitting, and the hidden run itself is unobserved.

## 2. Proxy (Part Q; `reports/PROXY_PROFILE.md`)

CAT2 = 112 independent identities (224 queries: SHADOW timsTOF + BENCH Orbitrap spectra of the same identities), ABS = 59 identities (97 queries), NPX = 250 `enveda-np-examples` identities (class-1-like, with their spectra removed from the filtered `train.parquet` mount). **Accepted as hidden-like** by the pre-set tests: A0 on CAT2 .776, rank-1 share of credit .858 (needed .75–.97), weak-band share .978 (≥ .50), in-list headroom .110 (≥ .02); parity of the key-based MRR with the official scorer exact (NPX .9428 / .9428). Leakage: `manifests/proxy_leakage.json` all clear (0 signature candidates and 0 exact matches against the filtered `train.parquet`). The truth is in the CAT set for 224/224 CAT2 queries (NPX 243/250, ABS 0/97). Caveats: 112 identities only; 80% of CAT2 spectra are Orbitrap while the hidden set is timsTOF only (the SHADOW half agrees throughout); CAT2 has one adduct group; the truth is in A0's 25 for every CAT2 query, so any Arm R gain would have been an upper bound; NPX is easy for A0 (.943) and can only show harm.

## 3. The matcher and the gates (Part M; `reports/MATCHER.md`)

**Model.** Cross-encoder of one identity's spectra (DreaMS SSL encoder, 95.5 M parameters, initialised from the EXP016 checkpoint; M-A is a 4-layer random-init encoder for comparison) with a 6-layer GINE candidate graph and four cross-attention blocks, 107.6 M parameters in all; trained with a listwise loss over 64 hard candidates (spectral twins, near neighbours, wrong-adduct-formula decoys) on `train.parquet` only, 120,000 steps, 6.2 H100-hours. Proxy identities are excluded from every training list (checked per run by `matcher/build_manifest.py`; 0 hits for the four clean runs).

**Gate readings (final; `mb_c27/best.pt`, thresholds fixed in PLAN M5):**

| Gate | Set | A0 / Mirror | Matcher result | Needed | Outcome |
|---|---|---|---|---|---|
| G-R, fusion delta MRR@25 at w = .5 (w chosen once on CAT2) | CAT2 (224 q) | A0 .776 | **−.162** [−.213, −.112]; w 1: −.229, w 2: −.308; matcher alone .339 | ≥ +.020, interval > 0 | **fails** |
| | core adduct group (only group ≥ 20 q) | | −.162, significantly worse | none significantly worse | fails |
| | NPX (250 q) | A0 .943 | **−.287** [−.329, −.245]; matcher alone .153 | ≥ −.010 | fails |
| G-X, MRR@25 over the CAT set | CAT2, truth in set (224) | Mirror **.824** | matcher **.635** (−.189 [−.259, −.123]) | ≥ .25 and ≥ Mirror + .05 | **fails** (level met, margin missed by .24) |
| | NPX, truth in set (243) | Mirror .842 | matcher **.169** (−.673) | same | fails |

Same direction in both instrument halves and for every weight. **Replication (read 2026-11-03, DECISIONS 37).** Both completed repeats fail both gates in the same direction and at the same size. Seed repeat `mb_c28`: CAT2 fusion −.158 [−.211, −.107], NPX −.303, G-X CAT2 .621 and NPX .172 against the Mirror's .824 / .842. No-twins ablation `mb_c27_notwins`: CAT2 fusion −.183 [−.242, −.127], NPX −.331, G-X CAT2 .614 and NPX .152. Honest validation at the final checkpoints is .366 and .373 against `mb_c27`'s .410, so the choice of gate checkpoint holds. Neither would have passed a gate, so the verdict has no seed-dependence risk; the no-twins run is not read as a result about twin negatives (one history, one seed).

**What went wrong on the way, and the finding that came out of it (DECISIONS 24, 28–33).** (a) The first pools held 214 proxy identities as *negatives* (the exclusion had been applied to truths only); the manifest's leakage check caught it before any gate was read; pools were cleaned and every run retrained. (b) The first gate reading was **voided** by a validity check I had declared beforehand. The cause was the validation metric, not the model: the matcher's scores sit near −175 with a spread of 3.7 inside an instance, bf16 spacing there is 1.0, so the truth shared its exact score with a negative in **82% of instances**, and the loss's MRR counts ties as wins for the truth. **Logged validation MRR .548 is honestly .410** (final Linear in fp32, ties split: clean .387, hypothesis .433), and the same inflation sits in every run's log. The fix (resolve the output head in fp32; `Matcher.head_mode`) was chosen on validation by a rule written before it ran; the second validity check then failed on rank identity (94%) because it fed `Scorer` the spectra in a different order than training, and the third (training order) passes at 100% / 99.7%. The model is mildly order-sensitive (a spectrum-position embedding): multi-spectrum ranks move, the mean MRR does not. Both gate readings are kept; the first is void as measured, the second final. (c) No batch-size dependence (flat across batches 1 / 4 / 16).

## 4. What this means for the remaining public credit

- **The ceilings are small.** A perfect reorder of A0's 25 is worth at most **.037** (H_in) and the catalogue retrieval outside them a measured **.013** (H_out); everything beyond is novel structures, which neither lever reaches. The matcher, honest validation MRR .41 over 64 hard candidates, cannot rank better than A0's own order (CAT2 .776 over 25) and cannot beat the Mirror as a catalogue retriever (.635 against .824), so it adds no credit through either door.
- **This is a statement about this model and budget** (one 6-hour training from one initialisation, one seed gate reading plus one seed repeat), not about learned matchers as a class. What would have to change for a matcher to matter is the ranker's honest validation score, which at .41 is not close.
- The proxy is the lasting asset: CAT2 / ABS / NPX with leakage checks, the official-scorer parity, truth-in-CAT-set rates, and the paired identity-cluster bootstrap are reusable for any later reorder or retrieval idea at no further GPU cost.

## 5. Resources

49.0 H100-hours of 110 (48 `exp027` GPU jobs on `research`, from `sacct`, including the five replication jobs, 0.54 h; 2.4 h of it in cancelled or failed jobs: the NaN-gradient aborts, the cancelled dirty-pool runs and one script-path failure), 39 GB of the 60 GB under `CASMI_Experiment_027`, **3 competition submissions of 8** (S1 × 2, MIRROR-W2), 3 kernel versions pushed (one per submission), Kaggle GPU quota 7,251 of 21,600 s (refresh 2026-11-07 00:00 UTC), none refused. CPU jobs on `research_cpu`.

## 6. Deviations (all in `DECISIONS.md`, written before the readings they concern)

Q: the proxy's CAT2 is 112 identities, not 224 (SHADOW and BENCH select the same identities; bootstraps resample identities; decision 12–14). M: the cuDNN SDPA NaN fault and its fix (18–20); the exclusion defect and clean re-runs (24); patience rule switched off for the repeat and ablation (25); the failed validity check, the tie finding, the head-mode rule and the second and third checks (28–33); replication readings (35); MIRROR-W2 rules and reading (27, 36).

## 7. For the user (not decided here)

(1) **Final picks**: robust A0; aggressive MIRROR-W2 (.478, listed per the rule, difference not resolvable from A0) or nothing; see `docs/FINAL_CANDIDATES.md`. (2) The clean-base trigger from EXP026 is unchanged (recommended: build a compliant second pick only if a unique stage reaches public ≥ .49 by 2026-11-28 or the host says every entry is checked); EXP027 produced no unique stage, and its matcher is not a substitute for the neural layer. (3) **Kaggle account verification** (6 h/week GPU quota against the standard 30 h) is still open and still limits any hidden-run experiment. (4) Whether any further matcher work is worth the GPU: the evidence here says not at this size and budget.
