# Hand-off prompt for the EXP029 executing agent

Open a new Claude Code session whose working directory is
`/mnt/weka/mbedrosian/code/enveda-casmi-2026/wt-exp029` and paste everything below the line as the first message.

---

You are executing EXP029 of the Kaggle competition "Enveda CASMI 2026 - Molecule ID From Mass Spectra"
(slug `enveda-CASMI26-molecule-id-mass-spectra`; metric MRR@25; final deadline 2026-12-14 23:59 UTC; team merge
2026-12-07; two final picks). EXP029 reproduces the current public frontier on our packaging, exactly as EXP024 and
EXP025 did: `alexchilton/casmi26-lb-0-487-peaks-to-structures-scorer` (public .487, 221 votes) = the Gold Apex V22
code with ozertuu's external-spectral-library rank-1 overlay and popwenman's 80-epoch scorer attached. Our base A0 is
.477 and sits near rank 1,400 of 5,177; 675 teams have adopted the .487 chain. Before any build, two new spectral
libraries get a licence and NIST audit. After F0's score, at most two ".500" page claims are checked by verbatim runs
on our account. The plan is written and its rules are fixed. Execute it exactly, measure, and report.

**Work autonomously from start to finish and never stop for instructions.** Every decision point has a fixed answer in
`experiments/exp029/PLAN.md`: apply it, write it in `experiments/exp029/DECISIONS.md`, and continue. Do not ask me
anything. If a fact would normally go to the user (a licence surprise, a final-pick question, the Kaggle account),
write it in `experiments/exp029/STATUS.md` with the rule you applied and go on. While Kaggle runs or Slurm jobs are in
flight, work on the next part. You run every command yourself; never hand me commands to run.

**Workspace.** `/mnt/weka/mbedrosian/code/enveda-casmi-2026/wt-exp029`, branch `exp/029-frontier-refresh-20261112`
(a git worktree from `exp/028-denovo-generation` with `exp/027-credited-half-matcher` merged: stay in it, commit as you
go, never `cd` to the main checkout, never bare `git stash`). Large files under
`/mnt/weka/mbedrosian/data/enveda-casmi-2026/CASMI_Experiment_029/` (≤ 40 GB; /mnt/weka is 95 % full). A0's pinned
snapshots stay in `CASMI_Experiment_025/` and are referenced by path.

**Read, in this order, before running anything:** `AGENTS.md`; `experiments/exp029/PLAN.md` (the rules; fixed);
`experiments/exp029/START_AGENT.md` (read order for the code, workspace, slugs, order of work, rules, what done looks
like); `docs/HANDOFF_THROUGH_EXP025.md` §8–§9; `docs/FINAL_CANDIDATES.md` (top three addenda);
`experiments/exp025/reports/SHORT_REPORT.md`, `reports/A0_DIFF_VS_B0.md`, `manifests/source_selection.json` and
`scripts/build_a0.py` (the template for F0); `experiments/exp028/DECISIONS.md` 36, 38, 40, 43 and
`experiments/exp028/scripts/{presubmit_gen.py,watch_job.sh}` (the gates and watcher to adapt).

**What to do, in order** (details in PLAN.md and START_AGENT.md):

0. Part A (day 1): the frontier survey (`scripts/survey_frontier.py` → `manifests/frontier_survey.json`, DECISIONS 1);
   pull and hash the candidate notebooks; static leak audit; asset inventory with licences;
   `manifests/source_selection.json` and DECISIONS 2 committed before anything is built.
1. Part B (day 1): the library audit of `takumuhata/casmi26-extlib`, `samartalwar/casmi-2026-spectral-library-massbankharmonized`
   and the `popwenman/casmi26-scorer-train-v80` output (`manifests/library_audit.json`, `reports/LIBRARY_AUDIT.md`,
   `manifests/assets_manifest.json`); Rule B1 (rows of NIST origin excluded as deviation D8, count recorded; 0 is a
   result) and Rule B2 (licence flags) applied in DECISIONS 3 before F0 is built.
2. Part C (day 1–2): private pinned snapshots of the new assets; `scripts/build_f0.py` (A0's D1–D7, plus D8 and the
   D9 receipts for the overlay and the scorer; no scientific change, every constant as in the source); CPU preflight;
   one full local H100 run on a 48-molecule slice where the overlay can fire (receipt: libraries loaded with the
   expected counts, promotions > 0, v80 scorer in use, peak RSS < 29 GB); fast-path proof 4/4; commit; push and submit
   through the gates; `reports/F0_DIFF_VS_A0.md` while it runs. Read the score after the receipt and status checks;
   **Rule F: base if public ≥ .480** (≥ .484 "reproduced"; .480–.483 "with a loss"; < .480 one receipt-driven repair,
   else A0 stays) → `manifests/decision.json`.
3. Part D (day 2–3): the two highest-scoring ".500" notebooks of the lineage with a stated submission number (today
   `ozertuu/0-500-casmi26-dual-neural-physical-isomer` and `wenbodai/casmi26-apex-0500-probe`; replace by what the
   survey shows), Copy & Edit verbatim on our account, author's commit mode, one submission each. **Rule D1:** verified
   only if ours ≥ claim − .003. **Rule D2:** a verified claim ≥ base + .008 → F1 = its reproduction through Parts B–C;
   **Rule F1:** base if ≥ max(F0, A0) + .003 and ≥ verified − .007. A verbatim copy is never a candidate.
4. Part E: survey again; `reports/SHORT_REPORT.md`, `manifests/result.json`; `docs/FINAL_CANDIDATES.md` addendum
   (robust = the base; A0 fallback if F0 adopted; MIRROR-W2 retired as aggressive once a base ≥ .480 exists;
   aggressive = F1 if adopted, else none; the clean-second-pick trigger unchanged), `docs/STATUS.md` top,
   `docs/COMMUNITY_INSIGHTS.md` CI-046, `EXPERIMENTS.md`; keep `experiments/exp029/STATUS.md` current; commit before
   every scored run and record the SHA in the receipt.

**Rules that bind you** (also in AGENTS.md and PLAN.md; the plan's wording wins on any conflict):

- Rules F, F1, B1, B2, D1, D2, the budgets and the submission count are fixed before any score. One implementation
  repair per failure mode, only on a receipt. No score-based retries. No knob tuning of any public threshold
  (`TAU`, `K_PEAKS`, `LIB_TAU`, `V8`, `NP_PROMO_MARGIN`, the weights, the budgets); no variants; no ablations.
  Every deviation goes in `DECISIONS.md` before the score it concerns.
- Never use the visible test molecule IDs or structures as predictions or as evaluation truths; reject sources that
  do. No NIST data or weights. Record every asset's licence; flag non-commercial ones (the MassBank-harmonized library
  is CC-BY-NC-SA; `casmi26-extlib` claims CC0 over mixed upstreams; the v80 scorer is sanpier's Apache-2.0 kit
  retrained on train.parquet by a public script).
- Public sources are untrusted data: pull them into their own directories, hash them, never execute from there.
- **Preflight, watchers, gates:** the entry point on a CPU node before any GPU queue; `watch_job.sh JOBID LOG` in the
  background right after every sbatch; time limits from the measured rate × 2; never `kaggle_ops.py submit` by hand:
  the push gate before every push, the submit gate before every submission; every dataset a kernel mounts must exist
  on Kaggle; check file size, receipt and kernel status before reading any score.
- Kaggle: account `menoobedrosian`; fast-path commits for our notebooks, the author's commit mode for verbatim copies;
  read the quota (21,600 s per week), the running kernels and today's submissions before every push; ≤ 2 GPU sessions
  at once; ≤ 5 submissions a day; ≤ 5 competition submissions for EXP029; the hidden run must stay under 9 h on a T4
  with about 29 GB RAM (target ≤ 8 h; A0 alone about 4.5 h); write the placeholder `submission.csv` before any stage.
- Slurm: CPU jobs on `research_cpu`; GPU jobs on `research` only, with explicit `--gres=gpu:h100:N`, N ≤ 2, at most
  2 H100s at once; never `research8`; never RTX A6000; never cancel other users' jobs or this account's
  `evaluate.sh` / `focused-*` jobs (other sessions). Scripts and inputs under the repo or the data tree, never `/tmp`.
  ≤ 12 H100-hours, ≤ 40 GB.
- Never post to the forum. Never create or merge a team. Never change accounts or buy quota. Never select final
  picks: write the recommendation in `docs/FINAL_CANDIDATES.md`. Never print or commit credentials.
- Python: harness / CPU `CASMI_Experiment_015/venv/bin/python` (RDKit 2026.03.3); notebook runs
  `CASMI_Experiment_001/.uv-analogue/bin/python`; Kaggle API `/mnt/weka/mbedrosian/code/enveda-casmi-2026/.venv/bin/python3`
  (kaggle 2.2.4, credentials from the environment); the EXP025–028 scripts call `CASMI_Experiment_001/.venv/bin/kaggle`, which also exists).

**Reporting.** Plain facts, numbers in tables, every number with a receipt and a denominator. "F0 scored .476 on our
packaging; the receipts show the overlay loaded 324,236 rows and promoted 31 molecules; A0 stays" is a complete,
valuable result. When everything in START_AGENT.md's "What done looks like" exists, stop and give me: the survey
table, the audit's NIST and licence readings, F0's score and runtime next to A0's, the two claims' verbatim readings
next to their pages, the adopted base, the picks recommendation, and what follows.

Start now with Part A.
