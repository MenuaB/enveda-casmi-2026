# EXP027 status

- 2026-11-01: planned (`PLAN.md`, `START_AGENT.md`, `HANDOFF_PROMPT.md`); worktree `wt-exp027`, branch
  `exp/027-credited-half-matcher` from 00876bc.
- 2026-11-01 (executing, user said "start Part P"): **S1 submitted 2026-11-01 22:39 UTC, scores pending.** All gates passed at code commit 95d2e79: unit tests, cell replays,
  one full local run of each probe notebook on the 48-slice (H100; stage 179.5 s for 46 molecules), fast-path proof 4/4 for both (`manifests/fastpath_proof_{pt1,pcf}.json`),
  Kaggle commit runs took the fast path with outputs byte-identical to the fixtures. DECISIONS 1-10 were written before any score.
  - P-TOP1: kernel `menoobedrosian/exp027-p-top1` v1, submission **57885720**. P-CAT-FWD: `menoobedrosian/exp027-p-cat-fwd` v1, submission **57885722**.
  - Kaggle GPU quota: 1,840 of 21,600 s used before the pushes (refresh 2026-11-07 00:00 UTC); ledger `CASMI_Experiment_027/ledger.jsonl`.
  - Submissions used: 2 of 8.
  - Reading rules (fixed): H_in = .477 - P-TOP1, H_out = P-CAT-FWD; `scripts/decide.py --top1 X --catfwd Y` writes `manifests/decision.json["P"]` (P1 stop if H_in < .015 and H_out < .008).
    A P-TOP1 of .000 or a P-CAT-FWD of .000 would mean a failed cell (placeholder-first), not a result; the hidden file size and receipt cannot be read (EXP026 DECISIONS 26).
- Q0 findings so far (CPU, no score; the formal `manifests/proxy_leakage.json` is still to be written in Part Q):
  - Confirmed: frozen cells c35 / c36 build the spectral library and the spectrum cache from the mounted `competition/train.parquet` (c36: `build_spec_cache(os.path.join(COMP, 'train.parquet'), 'work')`).
  - **Row-index hazard for the NPX mount (found, then narrowed; resolve fully in Q1/Q6):** two mounted tables are indexed by the row of the original `train.parquet` (2,539,608 rows each):
    `casmi26-natural-product-knowledge-table/sugar_and_acyl_units/training_observed_losses.parquet` (`spectrum_row`; per-spectrum loss features computed from training spectra) and
    `casmi26-natural-product-panel-benchmark/casmi26-identity-disjoint-validation-folds/spectra_folds.parquet` (`row`, inchikey14, fold ids; no peaks). Deleting the 1,184 NPX rows from `train.parquet` would
    shift every later row index. **Searched 2026-11-02:** neither file name nor the directory `sugar_and_acyl_units` occurs in any text source of a finished A0 run (`runs/full48_pcf`: driver script, `v43_v4code`,
    `p2s_code`, `eng`, logs) except the integrity layer's file/hash listing, so A0 does not appear to read them. Not excluded: other row-aligned arrays inside the v4g bundle (for example `casmi26-v2-pool/train_fp_sel.npy`)
    and pinned sources that are not stored as text. Settle it empirically before NPX is used: build the filtered mount, run A0 on a small slice with the unfiltered and the filtered mount, and check that the
    non-NPX molecules' outputs are unchanged (the Q6 leakage test). If they change, keep row alignment instead (blank the removed rows) or drop NPX and let CAT2 decide (PLAN §9 row 2).
  - Spectra-bearing or spectra-derived mounts to list in the manifest: `casmi-spectrum-model-v1` (sanpier's checkpoint, trained on every train identity; its `spectrum_split_manifest.parquet` lists 2,430,327 train spectra by original ids) and
    the two tables above. The v4g bundle holds fingerprints, pools and fragment tables (largest files `pool_fp.npy`, `fe_D.pt`, `coco_fp.npy`); the PubChem prior holds `pc_*.npy`; neither holds peak lists (listing only; contents not opened).
- **2026-11-02: S1 READ.** P-TOP1 **.440**, P-CAT-FWD **.013** (public split). H_in = .477 − .440 = **.037**, H_out = **.013**.
  **P1 does not fire; P2 (Arm R) and P3 (Arm X) both eligible**; `manifests/decision.json["P"]`, DECISIONS 11. Part M continues with both arms; the two GPU-heavy proxy runs (Q4) are released.
  Submissions used: 2 of 8 (6 left: S2 / S3 / MIRROR-W2 + spares).
- **2026-11-02 Part Q build done (CPU):** proxy fixtures built, `manifests/proxy_leakage.json` all_ok (DECISIONS 12-14). **Plan correction:** CAT2 = 112 independent identities (224 queries), ABS = 59 (97 queries),
  because SHADOW and BENCH select the same identities; bootstraps resample identities. NPX rows are the tail of train.parquet, so the filtered mount shifts no row. Q4 jobs 372763 (NPX) and 372764 (CAT2+ABS)
  queued on `research` H100 (pending, long queue). Part F (MIRROR-W2) is being built by a background agent on branch `exp/027-partf` (no push, no submission).
- **2026-11-02 Part M started.** Pools (273,256 training structures), twins (65,887 pairs), CAT table built (CPU); matcher code (`matcher/`: features, model 18.8 M / 11.6 M per pair, data, train, score,
  eval_proxy) passes unit tests and a GPU smoke. **M-A run `ma_s27` submitted** (job `exp027-mt-ma`, 1 H100, <= 22 h, resumable; `CASMI_Experiment_027/matcher/runs/ma_s27`). Q4 proxy runs still running.
- **2026-11-02 M-A FAILED, Part F merged.** `ma_s27` (job 372812) went NaN at step ~3050 and its checkpoints hold NaN weights (the logged val MRR 1.0 was a rank-tie artefact); cancelled, kept as
  `matcher/runs/ma_s27_nan_diverged`, no number read (DECISIONS 18). Fixed before relaunch (4a4ac25): fail-closed MRR, non-finite step guard with batch dump, finiteness checks before checkpoints; guard smoke 372839
  queued, then M-A is relaunched with the same hyper-parameters. Part F: MIRROR-W2 notebooks (weight 2 and weight 0) built by the agent on branch `exp/027-partf`, merged here; weight-0 output byte-identical to
  EXP026 `ncm48`, weight 2 changes 18 of 48 rows (all Mirror-eligible), tests 30 pass (re-verified by the lead); `partF/REPORT_F.md`. Nothing uploaded or submitted. Q4 NPX run finished (372763), CAT2+ABS (372764) running.
- **2026-11-02 (later) Cause of the NaNs found; Q5 passed; M-A and M-B retrained.** The relaunched runs aborted on the 50-skip limit: finite loss, NaN gradients from PyTorch's default cuDNN SDPA
  backward in bf16 on masked candidate-side batches (finite on CPU, fp32, EFFICIENT_ATTENTION, MATH). Fix de10db4 pins EFFICIENT_ATTENTION on CUDA; all 10 dumped batches replay clean (DECISIONS 20).
  Q5: CAT2 profile accepted as hidden-like, rank-1 share of credit .858, weak-band share .978, headroom .110, parity with the official scorer exact (DECISIONS 21). M-A (372880) and M-B (372881) restarted
  from scratch, 0 skipped steps at ~4 h; fold-0 validation is noisy (±.05 between evaluations): M-A best .416 at step 60000 then .30-.33, M-B .51-.54 at steps 68000-88000. Nothing submitted. CAT-set jobs
  (372911 CAT2+ABS, 372912 NPX) finished; the profile re-run with them adds the truth-in-CAT-set rates.
- **2026-11-03 Gates read (DECISIONS 22-27).** The first pools and decoy table held proxy identities as negatives (DECISIONS 24); the pools were cleaned and all four runs retrained (0 skipped steps).
  `mb_c27` (M-B, DreaMS-initialised, 120k steps, 6.2 h) is the selected checkpoint, validation .548 (clean .522 / hypothesis .574); M-A .317; the seed repeat and the no-twins ablation stopped early on the patience rule and were
  resumed to 120k (jobs 374008, 374009) as a replication check only. **G-R and G-X were read once on `mb_c27/best.pt` (jobs 374011, 374012) and both fail by large margins**: CAT2 fusion delta −.143 [−.189, −.099] at the
  least harmful weight (.5; −.211 at 1, −.271 at 2), NPX −.260; matcher over the CAT set .647 on CAT2 against the Mirror's .824 (−.177 [−.246, −.114]), NPX .175 against .842. Same direction in both instrument halves and the
  core adduct group. By the plan rule EXP027 ends at Part M: no Arm R, no Arm X, no detector, no P-GATE; the matcher and the proxy are kept as assets. These first readings were later **voided** (DECISIONS 28-33, below); the final readings are in the next entry.
- **2026-11-03 (later) Validity check of the matcher's inference path; FINAL gate readings: both fail (DECISIONS 28-34).** The declared check failed (training path on one instance at a time gave MRR .29 against the logged .52).
  Not batch dependence (`train.evaluate` reproduces .5225 / .5745 exactly and is flat across batch sizes 1 / 4 / 16). **The logged validation MRRs of every run are tie-inflated:** `mb_c27`'s scores sit near −175 with a spread of
  3.7, bf16 spacing there is 1.0, so the truth shared its exact score with a negative in 82% of instances and `train.listwise_loss` counts such ties as wins for the truth. Honest MRR (final Linear in fp32, `Matcher.head_mode`
  `fp32_last`): **.387 clean / .433 hypothesis (mean .410), not the logged .548**; M-A .291; resumed `mb_c28` .336 and `mb_c27_notwins` .353 at their current best steps; `mb_c27` stays the gate checkpoint, M-B above M-A holds.
  Check v3 (spectra in the training order) passes: truth rank identical on 100% / 99.7%, max score difference .033 / .049; the first failure was the check's own spectrum ordering (the model adds a spectrum-position embedding,
  so ranks move on multi-spectrum instances, MRR does not: .384 against .388). **Final gate re-read** (`mb_c27`, `fp32_last`, production order): G-R CAT2 −.162 [−.213, −.112] at w .5 (required +.020), NPX −.287 (floor −.010);
  G-X CAT2 matcher .635 against Mirror .824 (−.189 [−.259, −.123], required +.05), NPX .169 against .842. **EXP027 ends at Part M** (plan rule): no Arm R, Arm X, detector or P-GATE; matcher and proxy kept as assets.
  Reports written 2026-11-03 (`reports/MATCHER.md`, `reports/SHORT_REPORT.md`, `manifests/{matcher_manifest,result}.json`, `docs/FINAL_CANDIDATES.md`, `docs/STATUS.md`, `docs/COMMUNITY_INSIGHTS.md` CI-044, `EXPERIMENTS.md`).
- **2026-11-03 FINAL: MIRROR-W2 read .478 (DECISIONS 36); EXP027 closed.** A0 stays the base; MIRROR-W2 is the aggressive-pick candidate by the pre-set rule (+.001, not resolvable). Submissions 3 of 8, 49.0 H100-h of 110 (incl. the replication jobs), 39 GB of 60.
  **Replication readings are in (2026-11-03, DECISIONS 37; jobs 374382–374386 ran 10:15–10:31 UTC, not on the 11-04 estimate).** Both `mb_c28` and `mb_c27_notwins` fail G-R and G-X on every line, same direction and size as `mb_c27` (G-R CAT2 −.158 / −.183, NPX −.303 / −.331; G-X CAT2 .621 / .614 against Mirror .824); honest validation .366 / .373 against .410, so `mb_c27` stays the gate checkpoint. `manifests/result.json` regenerated, `reports/MATCHER.md` §5 and `reports/SHORT_REPORT.md` filled. **No jobs are queued or running for EXP027.**
  Open for the user: final picks (`docs/FINAL_CANDIDATES.md`), the clean-base trigger (unchanged), Kaggle account verification (6 h/week GPU quota), whether any further matcher work is worth the GPU.
- **2026-11-03 Part F: MIRROR-W2 pushed** (DECISIONS 27; `menoobedrosian/exp027-a0-mw2` v1, fixture dataset `menoobedrosian/exp027-fixture-mw2` created; Kaggle GPU quota 6,674 of 21,600 s before the push). Commit run COMPLETE (610 s, quota 7,251 of 21,600 s after it):
  receipt `ok`, fast path (all three checks true), forward / Mirror smokes ok on cuda, `submission.csv` 43,619 B = A0's visible output, sha256 `34c45718…`. **Submitted 2026-11-02 21:28 UTC, submission 57921943**
  (notebook built at 8c1de8c on `exp/027-partf`; the message string says 137337b, the repo HEAD at submission). Score pending (hidden run about 5 h). Submissions used: 3 of 8.
- Open for the user: (1) Kaggle account verification (6 h / week GPU quota vs the standard 30 h); (2) the clean-base trigger from EXP026 (unchanged);
  (3) final picks when the arms are read.
- Next: parity check, MIRROR-W2 submission and read, then the reports (`reports/MATCHER.md`, `reports/SHORT_REPORT.md`, `docs/FINAL_CANDIDATES.md`, `manifests/result.json`) by Nov 29.
