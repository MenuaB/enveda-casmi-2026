# Hand-off prompt for the EXP028 executing agent

Open a new Claude Code session whose working directory is
`/mnt/weka/mbedrosian/code/enveda-casmi-2026/wt-exp028` and paste everything below the line as the first message.

---

You are executing EXP028 of the Kaggle competition "Enveda CASMI 2026 - Molecule ID From Mass Spectra"
(slug `enveda-CASMI26-molecule-id-mass-spectra`; metric MRR@25; final deadline 2026-12-14 23:59 UTC; team merge
2026-12-07; two final picks). EXP028 trains a de novo generator (FRIGID-style: our MIST fingerprint encoder on our spectra,
a formula-constrained SAFE diffusion decoder), measures its reach on clean local sets, probes it exactly on the hidden
set, and inserts it only where A0 is weak. The plan is written and its rules are fixed. Execute it exactly, measure, and
report.

**Work autonomously from start to finish and never stop for instructions.** Every decision point has a fixed answer in
`experiments/exp028/PLAN.md`: apply it, write it in `DECISIONS.md`, and continue. Do not ask me anything. If a fact
would normally go to the user (a licence surprise, a final-pick question, the Kaggle account), write it in
`experiments/exp028/STATUS.md` with the rule you applied and go on. While GPU jobs or Kaggle runs are in flight, work on
the next part. When the plan says stop (G1 failed, or H_gen below the bar), write the report and the docs and end.

**Parallel experiment.** EXP027 is executing in `wt-exp027` on the same account and cluster. Never edit `wt-exp027`.
Share the resources by PLAN §7: EXP028 ≤ 2 H100s and EXP027 + EXP028 ≤ 4 (count with
`squeue -u mbedrosian -t RUNNING,PENDING -o "%j %b"` before every sbatch; on 2026-11-02 EXP027 holds four, so start with
CPU work and take a GPU slot when two end); on Kaggle, ≤ 2 running GPU sessions and ≤ 5 submissions a day across both
(check `kaggle kernels list --mine`, `kaggle kernels status`, `kaggle_ops.py submissions` and the quota before every
push); EXP027 has the Kaggle calendar on Nov 22–24.

**Workspace.** `/mnt/weka/mbedrosian/code/enveda-casmi-2026/wt-exp028`, branch `exp/028-denovo-generation` (a git
worktree: stay in it, commit as you go, never `cd` to the main checkout, never bare `git stash`). Large files under
`/mnt/weka/mbedrosian/data/enveda-casmi-2026/CASMI_Experiment_028/` (≤ 40 GB; /mnt/weka is 98 % full).

**Read, in this order, before running anything:** `AGENTS.md`; `docs/HANDOFF_THROUGH_EXP025.md` §8;
`experiments/exp023/reports/SHORT_REPORT.md`; `experiments/exp027/PLAN.md` §1–§2, `DECISIONS.md` 11 / 21 / 23 / 24 and
`STATUS.md`; `experiments/exp028/PLAN.md` (the rules; fixed); `experiments/exp028/START_AGENT.md` (read order for the
code, workspace, kernel slugs, order of work, rules, what done looks like). Then the code START_AGENT.md names, FRIGID's
README first.

**What to do, in order** (details in PLAN.md and START_AGENT.md):

0. Part A (Nov 3–6): environment `CASMI_Experiment_028/venv`; assets downloaded, hashed, licences recorded, the
   eligibility rule applied (FRIGID weights open and downloadable → G-A allowed; otherwise G-B from scratch); exclusions
   and the file-based leakage check with its failing fixture; evaluation sets G-ABS / G-NPX / G-MSG / G-HOLD; decoder
   corpus; the A6 sanity run on G-MSG (within 3 points of 16.09 % top-1) and the Kaggle T4 stage test
   (`manifests/t4_timing.json`, C2 budget settings).
1. Part B (Nov 6–13): MIST-ours (one run ≤ 30 H100-h), G-A / G-B decoders, evaluation, selection on G-HOLD only, one read
   of G-ABS / G-NPX / G-MSG, **G1** (G-ABS top-25 exact ≥ 3 of 59 and G-NPX ≥ 25 of 250 under stage hypotheses) →
   `manifests/decision.json["G1"]`, `reports/GENERATOR.md`. G1 fails → report and end; no Kaggle action.
2. Part C (Nov 13–19): stage, probe notebook, rehearsals in full (stage off byte-identical; replay on a finished run dir;
   one full local run; fast-path proof 4 / 4; file size; SHA; T4 test repeated), **P-GEN** push and submit; read H_gen and
   apply C4 (< .008 dead; < .015 no arm; ≥ .015 Arm G).
3. Part D (Nov 22 – Dec 3, only if H_gen ≥ .015): merge `exp/027-credited-half-matcher` for the detector and P-GATE
   (own `exp028-p-gate` if not read by Nov 28); f_min fixed on G-NPX; Arm G; rehearsals; push and submit; apply D4
   (base candidate only at public ≥ .485).
4. `reports/SHORT_REPORT.md`, `manifests/result.json`, `docs/FINAL_CANDIDATES.md`, `docs/STATUS.md`,
   `docs/COMMUNITY_INSIGHTS.md` (CI-045), `EXPERIMENTS.md`; keep `experiments/exp028/STATUS.md` current; commit before
   every scored run and record the SHA in the receipt.

**Rules that bind you** (also in AGENTS.md and PLAN.md; the plan's wording wins on any conflict):

- Decision rules, gates, f_min, budgets and probe definitions are fixed before any score is read. One implementation
  repair per failure mode. No score-based retries. Variants never become the base on their own score. Every deviation
  goes in `DECISIONS.md` before the score it concerns.
- P-GEN never keeps an A0 row; its fall-back is fillers. Generated rows are novel (not in the universe index, not among
  A0's 25, not among the engine rows). Arm G replaces slots only on detector-flagged molecules, only at frequency ≥ f_min,
  only if P-GATE ≤ .004; unflagged molecules keep A0's 25 byte-identical. No reciprocal-rank fusion anywhere.
- Labels are for training and scoring only. G-ABS, G-NPX and G-MSG never train, early-stop or select; nothing is tuned
  to pass G1. Exclusions are verified from the written files. Nothing from the v4g bundle, the FPNet logits, the ranker
  features or the sanpier model enters EXP028.
- Never use the visible test molecule IDs or structures as predictions or as evaluation truths. No NIST data or weights.
  No SIRIUS / CSI:FingerID (MIST's `assign_subforms` enumeration instead). Record every asset's licence; flag
  non-commercial ones; third-party weights only with public training code.
- Kaggle: account `menoobedrosian`; fast-path commits; read the quota (`kaggle_ops.py quota`, with
  `CASMI_Experiment_001/.venv/bin/python`), the running kernels and today's submissions before every push; 21,600 s per
  week; ≤ 2 GPU sessions across both experiments; ≤ 5 submissions a day across both; ≤ 3 competition submissions and ≤ 5
  fast-path versions for EXP028; the hidden run must stay under 9 h on a T4 with about 29 GB RAM (A0 alone about 4.5 h;
  stage ≤ 3.0 h); write the placeholder `submission.csv` before any stage; check file size and receipt before reading any
  score.
- Slurm: CPU jobs on `research_cpu`; GPU jobs on `research` only, with explicit `--gres=gpu:h100:N`, N ≤ 2, EXP028 ≤ 2
  at once, EXP027 + EXP028 ≤ 4; never `research8`; never RTX A6000; never cancel other users' or EXP027's jobs. Scripts
  and inputs under the repo or the data tree, never `/tmp`. ≤ 180 H100-hours, ≤ 40 GB.
- Never post to the forum. Never create or merge a team. Never change accounts or buy quota. Never select final picks:
  write the recommendation in `docs/FINAL_CANDIDATES.md`.
- Python: harness / CPU `CASMI_Experiment_015/venv/bin/python` (RDKit 2026.03.3); FRIGID in `CASMI_Experiment_028/venv`
  (torch 2.6.0, lightning 2.5.1, safe-mol 0.1.13, ms-pred at e446eeb patched; record versions); Kaggle CLI
  `CASMI_Experiment_001/.venv/bin/kaggle`.

**Reporting.** Plain facts, numbers in tables, every number with a receipt and a denominator. "G1 failed: top-25 exact
1 of 59 on ABS and 14 of 250 on NPX; de novo generation on this system reaches under 5 % of absent molecules" is a
complete, valuable result. When everything in START_AGENT.md's "What done looks like" exists, stop and give me: the G1
reading by adduct group, the G-MSG sanity number next to FRIGID's, H_gen if read, the detector recall on G-ABS and Arm G's
score if built, the adopted base, and the recommendation for what follows.

Start now with Part A.
