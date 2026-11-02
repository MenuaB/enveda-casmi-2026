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
- Open for the user (none blocks the executor): Kaggle account verification (6 h / week GPU quota); final picks when the arms are read (recommendation in `docs/FINAL_CANDIDATES.md`); the ABS-spectra finding above.
- Next commands: read the T4 timing (`kaggle kernels output menoobedrosian/exp028-t4-test`), write `manifests/t4_timing.json` and the C2 budget settings; when A6a runs, read its top-1 against 16.09 %.
