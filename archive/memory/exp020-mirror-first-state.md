---
name: exp020-mirror-first-state
description: "EXP020 (Mirror-first retrieval) FINISHED 2026-10-14: R stays base, all 3 hidden runs below guard; worktree, data dir, key facts; read first when resuming EXP020"
metadata:
  node_type: memory
  type: project
  originSessionId: 33054cc4-38f2-4558-bd0f-2ef73bd362e5
  modified: 2026-10-13T12:39:24.622Z
---

EXP020 runs in worktree `/mnt/weka/mbedrosian/code/enveda-casmi-2026/wt-exp020` (branch `exp/020-mirror-first-20261013`, from exp/019). Plan/agent files:
`experiments/exp020/{PLAN,START_AGENT}.md`; live status in `experiments/exp020/STATUS.md`. Data under
`/mnt/weka/mbedrosian/data/enveda-casmi-2026/CASMI_Experiment_020/`. Base = R (`exp019-r` v1, public .439). EXP019 BENCH, replay tools and run dumps are in `.../CASMI_Experiment_019/`.

Facts found (2026-10-13):
- **Kaggle hidden-run limit = 9 h for a GPU notebook** (competition page, "Code Requirements"); 5 submissions/day; internet off. R's hidden run ~4.0 h, R+U2 ~6.4 h. Hidden test: ~1,500 spectra / ~400 molecules, all timsTOF.
- Mirror runner (`CASMI_Experiment_017/mirror_pkg/exp017-mirror-v1/gl_runner.py`) does ~80-90 candidate-spectra/s on H100 because 87% of its time is single-process RDKit/TreeProcessor featurisation (t_feat 3,764 s of 4,336 s); GPU alone ~600/s. Parallel featurisation is the key engineering win for Part D.
- Universe: `CASMI_Experiment_015/universe_v1/universe.parquet` (94.5M rows, cols key/smiles/formula/mass/n_frag/charge/n_cids/pmid/sid/in_*; mass-sorted). PubChem store for the pipeline: `CASMI_Experiment_014/inputs/full/casmi26-pubchem-tier` (105.9M rows, mass/offset/smiles, no formula).
- BENCH labels.parquet has `formula` and `mass` (evaluation only).
- Login node is shared (96 cores, 376 GB); run heavy work through slurm (`research` partition, `--gres=gpu:h100:1`).

**How to apply:** follow the EXP019 rules (half T for choices, half C read once per candidate via the ledger in `experiments/exp020/manifests/c_ledger.jsonl`; BENCH labels never enter a pipeline).

- **LEAK (found 2026-10-13):** the universe's `has_spectra` flag is True for every BENCH truth (the harness ingested BENCH spectra). Never use it (feature or filter); use `universe_idx/flags2.npy` (pool / train / eligible) built by `scripts/a0b_pool_flags.py`. See `experiments/exp020/manifests/leak_check_has_spectra.json`.
- Part A frozen on T: deployable formula score `full_noR` (conditional logit; no R-list votes, no has_spectra), keep formulas to cumulative posterior >= .99 (kmax 3): recall .98. Preselection of candidates: z(fz)+a0 z(pop)(+ c log P(formula)); truth-in-top-N (PUBCHEM, T) ~ .62 @1k, .77 @3k, .96 @10k.
- Mirror runner v2 = `experiments/exp020/mirror_v2/gl_runner.py` (parallel adduct-independent featurisation; package copy at `CASMI_Experiment_020/mirror_pkg/exp020-mirror-v2`); scoring scripts `scripts/b4_score.py` (shards, resumable), `b5_combine.py`.

- **Interim result (2026-10-13 ~14:00 UTC, partial half T, n=106 clean PUBCHEM):** Mirror-first list standalone MRR .35 vs channel .273 (plateau over a in [-.5,1], b in [2,6], N 1k-10k: N=1k is as good as 10k). Integrated by replay: I1 (replace channel) +.01..+.02 n.s.; **I2 (third RRF engine, w3 .3-1.0) PUBCHEM +.046..+.084, CI > 0**, but LIB loses on 1 list (n=9) -> I3 gating needed. A formula-restricted fz-only list replacing the channel (I0) is neutral. Pitfall: obs ICE/Mirror score dicts are keyed by SMILES string; universe SMILES differ from the PubChem-store strings -> `integrate.alias_scores` copies scores by official key.
- Running: half-T clean Mirror scoring N=10k jobs 330508-11 (tag mirror_T10k); Kaggle T4 bench kernel `menoobedrosian/exp020-t4-bench` v1; datasets `exp020-mirror-v2`, `exp020-bench-items`, `exp020-universe-v1` (private, uploaded).

- **2026-10-13 15:20 UTC:** Parts A-C frozen on half T (frozen_T.json, frozen_C_integration.json). Candidates to read on half C once each: MF (Mirror-first N=500, I3 lib_max<.7 + I2 w3 1.5) and FP (no-forward list, w3 1.0). Key finding: ablation shows the formula-restricted fingerprint list gives most of the integrated gain (+.045 of +.052 PUBCHEM on T); Mirror adds ~+.007. Half-C scoring tag `mirror_C500`; acceptance script `experiments/exp020/replay/c8_accept.py MF|FP` (one read per candidate, ledger). Packager `scripts/package_mf.py`; mini rehearsal job 330660; Kaggle datasets exp020-universe-v1 / exp020-mirror-v2 (v2 runner there is OLDER than the local prefetch version: re-upload before any push) / exp020-bench-items.

- **2026-10-13 16:45 UTC SUBMITTED:** FP1 = Kaggle kernel `menoobedrosian/exp020-fp1` v1, submission **57150200** (16:39 UTC; ACCEPTED candidate: half-C PUBCHEM +.0389 [+.0213,+.0586], LIB 0); MF1 = `exp020-mf1` v1 submission (16:44 UTC; variant, fails rule 3: LIB -.0176). Both fast-path commits verified (receipts in manifests/kaggle_receipt_*_v1.json). Public-score guard: >= .419 (R .439). Hidden runs ~5-6 h each. GF1 (GLACIER retrieval variant, kernel exp020-gf1) rehearsal + fast-path proof queued (jobs 330874/330878). Remaining: read public scores (`kaggle_ops.py submissions`), decide base (FP1 if it passes the guard, else keep R), write reports/SHORT_REPORT.md, manifests/result.json, docs/FINAL_CANDIDATES.md, top of docs/STATUS.md, EXPERIMENTS.md entry, commit. Daily submission cap is 5 (3 used if GF1 goes).

- **FINAL (2026-10-14): R stays the base.** Hidden public scores: FP1 .417 (57150200), GF1 .416 (57151100), MF1 .415 (57150345) vs R .439; guard .419 -> all fail. Hidden-run times FP1 ~4.8 h, GF1 ~5.5 h, MF1 ~6.1 h (R ~4.0 h), so the stage ran. BENCH half-C gain (FP PUBCHEM +.0389) did not transfer; the three drops are within .002 of each other, so the shared third-engine/patch is the suspect, not the forward model. Open: the control (same notebook, `MF_W3 = 0`) was NOT run; it would separate harm on the hidden mix from a patch/environment effect (quota: 2 of 5 submissions left on 2026-10-13). Report/docs/result.json are written by `experiments/exp020/replay/finalize.py`; do not re-run it blindly (it rewrites placeholders already filled). Lesson: a BENCH gain concentrated in core-adduct, non-library molecules did not show on the hidden public split (as EXP018 G2); check the hidden lib_max/adduct mix before reusing a BENCH-gated stage. Pitfall to remember: `has_spectra` leak, SMILES-string-keyed score dicts, bs 32 for bit-identical v2 runner on H100.
