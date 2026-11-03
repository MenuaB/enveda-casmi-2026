# EXP028 status

- 2026-11-02: planned (`PLAN.md`, `START_AGENT.md`, `HANDOFF_PROMPT.md`); worktree `wt-exp028`, branch `exp/028-denovo-generation` from `exp/027-credited-half-matcher` at f879767.
- **2026-11-02 evening: executing, Part A.** DECISIONS 1–15 written before any generator number exists.
  - Done (CPU): venv `CASMI_Experiment_028/venv` (Python 3.10, torch 2.6.0, lightning 2.5.1, safe-mol 0.1.13, RDKit 2026.03.3; `manifests/env.json`); FRIGID weights from Zenodo 19685145
    (CC-BY-NC-4.0, md5 verified, **G-A allowed** under the eligibility rule, non-commercial flagged; the release holds no NGBoost token models and no MassSpecGym data files, both built here);
    exclusions (ABS 59, NPX 267 with twins, CAT2 112, MassSpecGym test 3,289 / val 3,537 keys, FRIGID list 9,495, hold fold 56,592; 64,548 keys in all);
    training index 1,097,851 spectra / 191,977 identities (986,624 train.parquet + 111,227 MassSpecGym train-fold after exclusions and the peak-level exclusion of 80 rows);
    evaluation sets G-ABS (97 molecules, 59 identities, 282 spectra), G-NPX (250 / 1,184), G-MSG (803 test molecules, one spectrum each), G-HOLD (2,000 identities, 1,260 timsTOF);
    MIST subformula shards (32, MIST's own `assign_subforms`, 20 ppm, no SIRIUS); decoder corpus 2,157,318 structures; token-length models (MassSpecGym-train: NLL 2.67; corpus: NLL 2.42);
    stage hypotheses for G-ABS / G-NPX (EXP020 scorer on A0's proxy dumps, 97 / 250 molecules all with hypotheses); `manifests/{exclusions,leakage,assets_manifest,env,corpus_manifest,peak_overlap,prep_drops}.json`.
  - **Leakage check (file-based, with failing fixtures): all items 0.** Its first run found 80 training rows byte-identical in peaks to evaluation spectra under another structure label
    (68 for G-ABS: 40 of the 97 G-ABS molecules have a spectrum that train.parquet holds under an isobaric different structure, e.g. truth C18H26N2O2 as `[M+NH4]+` vs
    C18H29N3O2 as `[M+H]+`); those rows are removed (DECISIONS 9). **For the user / EXP027** (not acted on here): EXP027's exact-equality peak check missed them (float32 rounding),
    and A0's library, built from train.parquet, holds those spectra under the other structure.
  - Kaggle: env probe (CPU) read the image: Python 3.13.15, torch 2.11.0, numpy 2.1.3, transformers 5.16.1, no RDKit / safe-mol / hydra / datamol / ngboost; the inference path is vendored for cp313
    (transformers 4.56.2, lightning 2.5.1, safe-mol, datamol, ngboost, bionemo-moco, hydra, RDKit 2026.3.3) and rehearsed locally in a Python 3.13 / torch 2.11 / numpy 2.1.3 venv.
    Private dataset `menoobedrosian/exp028-gen-assets` created (1.6 GB, 10 files verified by listing); **T4 stage-test kernel `menoobedrosian/exp028-t4-test` v1 pushed** (no submission). Ledger: `CASMI_Experiment_028/ledger.jsonl`.
    Kaggle GPU quota 2,646 of 21,600 s used before the push (refresh 2026-11-07 00:00 UTC).
  - GPU: A6a (released MIST-MSG + FRIGID-base on G-MSG, job 373822, 1 H100) is queued behind other users; EXP027 holds three H100s, so EXP028's cap is one until two of theirs end.
    MIST-ours training (`gen/train_mist.py`, CPU smoke passed) starts after A6a (PLAN A6: sanity before any training).
- **2026-11-03 (early): A6a FAILED the numeric gate** (released MIST-MSG + FRIGID-base on G-MSG: top-1 9.52 % vs FRIGID's 16.09 %, outside +-3 points; DECISIONS 24). J1 stopped by its own rule. Diagnosis done before any
  repair: weights load completely, the featurisation equals the reference release (Zenodo 15008938), `[M+Na]+` 0 / 48, the stand-in sampled one spectrum per molecule (plan says spectra) and used a generic token-length model. **One repair
  (fixed in DECISIONS 24 before the re-run): 803 spectra drawn uniformly from the 17,556 test spectra, reference inputs, FRIGID's PubChem-auxiliary token-length model (built from the EXP015 universe); 24 CPU shards
  (`exp028-a6a2-NN`, no GPU free under the sharing rule).** Same gate; if it fails the track stops before MIST-ours is read and EXP028 ends at Part A with this finding.
  J2 (G-B continuation, repaired to micro-batch 128 after an OOM, 22,000 steps at 5.84 s/step, node gpu05) keeps running and is discarded if the repaired A6a fails (decision 24).
- Open for the user (none blocks the executor): Kaggle account verification (6 h / week GPU quota); final picks when the arms are read (recommendation in `docs/FINAL_CANDIDATES.md`); the ABS-spectra finding above.
- **2026-11-03: FINISHED (ended at Part A).** Repaired A6a read: top-1 11.17 % (87 of 779), `[M+H]+` 14.26 %, `[M+Na]+` 1.58 %: **gate failed** (band 13.09-19.09 %); DECISIONS 25. Decoder-only diagnostic with the true fingerprint: 15 of 24. G-B cancelled and discarded, no MIST-ours, G1 not evaluated, no P-GEN, no submission.
  Reports: `reports/SHORT_REPORT.md`, `reports/GENERATOR.md`; `manifests/{a6a,decision,result,t4_timing,peak_overlap,leakage,assets_manifest,assets_addendum}.json`. Data tree 16 GB; no jobs running or queued.
- Open for the user: lift the A6a gate and run `scripts/chain_j1b.sh` + `chain_j2.sh` (about 65 H100-h; they are written, tested on CPU where possible, not submitted), or leave closed; the ABS-spectra-in-train finding for EXP027.
- Next command if the gate is lifted: `experiments/exp028/scripts/submit_gpu.sh 1 --job-name=exp028-j1b experiments/exp028/scripts/chain_j1b.sh` (its first step re-applies `gen/a6a2_gate.py`, so the gate file must be lifted explicitly in DECISIONS first).
- **2026-11-03 (later): GATE LIFTED BY THE USER, FULL EFFORT (DECISIONS 26-27, commit 52b3dbe).** The user ordered "a full effort to make something real out of this de novo thing". The failed A6a readings stay on record; every other rule
  (G1, H_gen, f_min, P-GATE, adoption .485, data rules, budgets) is unchanged. Chains edited: `chain_j1b.sh` no longer applies A6a; `chain_j2.sh` no longer reads G-ABS / G-NPX (the one read moves to `chain_j3.sh`, after all variants are selected on G-HOLD, or 2026-11-14).
  - Submitted (guard passed, EXP027 h100 0): **J1b = job 374522** (MIST-ours E1 -> threshold -> G-A on G-HOLD), **J2 = job 374523** (G-B restart from step 0, <= 36 H100-h, then G-HOLD selection). Both pending: every H100 is allocated on `research`.
  - Pre-registered builds (DECISIONS 27): E2 = DreaMS-initialised fingerprint encoder and EE = mean(E1, E2) chosen on G-HOLD mean Tanimoto; G-HOLD-M + `--fusion mean`; Mirror re-rank of the top 50 (weight chosen on G-HOLD-M; **leakage of the Mirror on fold 0 is being checked and may force a rule change, written before any score**);
    own detector + a fixed two-level placement for Arm G (EXP027 built no detector); optional ICEBERG scaling. Three builders were started in the background (E2 + `fp_metrics.py`; G-HOLD-M + fusion; Mirror re-rank), no GPU, no commits by them.
  - **Cap raised from 2 to 4 concurrent H100s by the user (DECISIONS 28, commit 9daf708)**; the guard script is updated; the 180 H100-h budget is unchanged. E2 can now train beside E1 and G-B once its code is ready.
- **2026-11-03: G-HOLD-M and fusion built (checked by me).** `manifests/g_hold_m.json`: 500 identities, 1,799 spectra (2 / 3 / 4 spectra: 45 / 111 / 344 molecules), fold 0, same exclusions as G-HOLD, recomputed check clean, 20 identities shared with G-HOLD (fine: both are G-HOLD-style selection sets); G-ABS / G-NPX / G-MSG not read.
  `gen/evaluate.py --fusion {pool,mean}` (17-line diff; `pool` byte-identical to before once the two wall-clock fields are masked); `tests/test_fusion.py` re-run by me: 5 of 5 pass in 76 s on CPU. With one spectrum `mean` equals `pool`.
- **2026-11-03: Mirror re-rank built; leakage found and the rule amended (DECISIONS 29, commits e87a634, f67843e).** The Mirror's EXP016 fine-tune never saw G-HOLD (0 of 2,000 identities, 0 spectra), but its MassSpecGym base saw 235 of 2,000 (11.75 %): w is chosen on the Mirror-clean molecules only
  (1,765 of G-HOLD, 434 of G-HOLD-M). Scores only from the reference Python 3.12 environment (the FRIGID venv differs by up to .17); the CLI now fails closed without it; 8 unit tests pass (re-run by me); T4 numerics and speed unmeasured until Part C.
  Still running: the E2 encoder builder. Jobs 374522 / 374523 pending.
