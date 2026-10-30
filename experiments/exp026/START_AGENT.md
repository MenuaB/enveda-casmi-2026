# Execute EXP026 — NC-RET and SIB, probe-gated on A0

**Work autonomously from start to finish. Never stop to wait for user input.** While Kaggle runs or queues,
keep working locally. If something truly needs the user (a final-pick question, a forum post, a licence
decision), write it in `experiments/exp026/STATUS.md` and continue with everything else.

**Decisions at handoff (2026-10-30; `PLAN.md` "Decisions recorded at handoff"):** the clean base is out of scope
(the user has a trigger-based recommendation to confirm; not your call); the forum question on cross-molecule use
of hidden spectra is **not posted** and you never post; SIB arms are measurements only until the user says
otherwise in `STATUS.md`. A SHADOW pre-test (Part A0) runs before anything else and can demote NC-RET (rule A0.4).

Read in order:

1. root `AGENTS.md` (working rules) and `docs/HANDOFF_THROUGH_EXP025.md` (the whole record; §8 pitfalls)
2. `docs/EXP026_IDEAS.md` (why these two ideas; §1.5 for the host's eligibility statements; §4 licences)
3. this directory's `PLAN.md` — the decision rules are fixed; do not change them after a score is read
4. `experiments/exp025/`: `scripts/build_a0.py` (A0 builder, text-anchored, AST-checked cells), `build_noh_probe.py`
   (the probe cell pattern), `stage/noh_stage.py` (the EXP020 stage as a subprocess: formula hypotheses, universe
   view, FPNet logits, Mirror runner, fail-open), `manifests/` (asset hashes, receipts, parity), `reports/NOH_TAXONOMY.md`
5. `experiments/exp021/scripts/build_probes.py` (mask mechanism, placeholder `C`, receipts), `experiments/exp022/`
   (probes that remove the base's 25), `experiments/exp023/stage/genlib.py` (edits, formula arithmetic, novelty filter)
6. `experiments/exp020/scripts/` (`a0b_pool_flags.py`, `a0_build_index.py`, `b2_candidates.py`, `b3_preselect.py`,
   `b5_combine.py`: the universe flags, candidate tiers, preselection and the frozen combination)
7. `experiments/exp024/scripts/mirror_offline.py`, `arms.py` (Mirror runner settings; groups of 8, 2 workers)
8. `docs/FINAL_CANDIDATES.md`, `docs/COMMUNITY_INSIGHTS.md` (CI-038 to CI-042)

## Workspace

You are on branch `exp/026-unique-approach-plan` in `/mnt/weka/mbedrosian/code/enveda-casmi-2026/wt-exp026`
(created from `exp/025-sync-and-noh-retrieval-20261029`). Keep working there; commit as you go.

- Large files: `/mnt/weka/mbedrosian/data/enveda-casmi-2026/CASMI_Experiment_026/` (diagnostics from the
  planning session are in `diag/`; keep the whole tree ≤ 60 GB).
- Kaggle: account `menoobedrosian`; CLI `CASMI_Experiment_001/.venv/bin/kaggle`; `kaggle_ops.py` (quota | push |
  wait | submit | submissions) in `experiments/exp025/scripts/`. Kernel slugs equal title slugs
  (`exp026-p-nc-a0`, `exp026-p-nc-mir`, `exp026-p-nc-fpm`, `exp026-p-coll`, `exp026-p-net-a0`, `exp026-p-sib`,
  `exp026-a0-nc`, `exp026-a0-nc-catplus`, `exp026-a0-nc-sib`, `exp026-a0-distinct`).
- Python: harness / CPU `CASMI_Experiment_015/venv/bin/python` (RDKit 2026.03.3); notebook / forward models
  `/home/mbedrosian/code/enveda-casmi-2026/CASMI_Experiment_001/.uv-analogue/bin/python`.
- Slurm scripts must live under the repo or the data tree (`/tmp` is node-local).

## Order

0. **Part A0 (half a day, ≤ 1 H100-hour).** The SHADOW pre-test of the MIR scorer at catalogue set sizes
   (`PLAN.md` A0.1–A0.3): 300 water-loss-only SHADOW molecules unseen by the Mirror, label-free formula hypotheses,
   truth + 99 same-formula PubChem decoys, MIR score as A3. Write `reports/SHADOW_PRETEST.md`,
   `manifests/pretest.json`, and apply **A0.4** in `manifests/decision.json` before building Part A. If it demotes
   NC-RET, do Parts C and D first and S1 = P-NET-A0, P-COLL, P-NC-A0.
1. **Part A (days 1–3).** Build the NC stage from `noh_stage.py`: the no-core filter (A1), the CAT / CAT+ tiers
   (A2), the MIR and FPM scorers (A3), the row writer and probe cells (A4, A5). Unit tests: filter on the ten
   adducts; tier membership on 20 known structures; row construction (dedup, 25 distinct, HAS_H / NEG_ONLY
   byte-unchanged); probe masks; fail-open. Rehearse (A6): 48-slice parity with the stage off = A0 byte-identical;
   visible fixture + fast-path proof 4/4; 467-molecule slice under 29 GB for time and memory; the NEG_ONLY
   POOL / LIB sanity check. Commit `manifests/assets_manifest.json` with every asset's sha256 and licence.
2. **S1.** Push and submit P-NC-A0, P-NC-MIR, P-NC-FPM, P-COLL (read the quota first; ≤ 2 GPU sessions at once).
   Check each `submission.csv` size and receipt before reading a score.
3. **Part C in parallel (days 3–6):** the network builder, anchor rule, SIB candidates and insert policy; fix τ_c
   and the anchor thresholds on BENCH / visible rehearsals and record them in `manifests/sib_thresholds.json`
   **before** S3.
4. **Apply Part B's rules** to the S1 scores exactly (`scripts/decide.py` → `manifests/decision.json`). S2: the NC
   arm and / or the CAT+ variant, plus P-NET-A0. **Part D** on BENCH meanwhile.
5. **S3 / S4:** P-SIB, then the SIB arm if C-go; DISTINCT if D1 / D3.
6. Write `reports/SHORT_REPORT.md`, `manifests/result.json`; update `docs/FINAL_CANDIDATES.md`, `docs/STATUS.md`,
   `docs/COMMUNITY_INSIGHTS.md` (CI-043). Keep `STATUS.md` current throughout. Commit before every scored run and
   record the commit SHA in the receipt.

## Rules

- A0 is untouched upstream; EXP026 adds cells after A0's last cell (stage subprocess + post-processing) and probe
  constants. Fix off = A0 byte-identical (parity check on the 48-slice).
- Only no-core rows (NC) and, for SIB, weak-evidence rows at slots 16–25 may change. HAS_H and NEG_ONLY rows are
  byte-unchanged in every NC arm (assert it in the receipt).
- BENCH labels are for diagnosis, sanity checks and the DISTINCT reorder test only; never an input; never a
  selection instrument for NC or SIB (there is no hidden-like local instrument for them).
- Decision rules, thresholds, weights and probe definitions are fixed before any score; one implementation repair
  per failure mode; no score-based retries; labelled variants never become the base.
- Never use the visible test IDs or structures as predictions; SIB uses hidden spectra only.
- No NIST. Record every asset's licence; the v3 FPNet logits are measurement-only (FPM); note the host's Oct 27
  statements in FINAL_CANDIDATES.
- Read the quota before every push; ≤ 5 submissions a day; ≤ 2 Kaggle GPU sessions at once; placeholder
  `submission.csv` written before any new stage; file-size and receipt checks on every hidden output.
- Shared cluster: GPU jobs on `research` only with `--gres=gpu:h100:N` (N ≤ 2 for this experiment, never more
  than 4), never `research8`, never RTX A6000, never cancel others' jobs; CPU on `research_cpu`; ≤ 60 GB disk.
- Report plainly. "P-NC-MIR .000: the no-core group is class 3 or unreachable; NC-RET is dead" is a complete,
  valuable result — write it and move to Parts C and D.

## What done looks like

- `reports/SHADOW_PRETEST.md` with the A0.4 reading and the branch taken.
- Six probe scores and the arms the rules call for, each with a receipt, a file-size check and a commit SHA.
- `manifests/decision.json` applying B1–B6, C-kill / C-go, D1–D3 verbatim.
- `reports/SHORT_REPORT.md` with the probe table, the implied molecule counts (with the EXP021 caveat that probes
  measure credit, not counts), the adopted base, and the recommendation for EXP027 (Idea 4 if B6; Idea 9 if C-go
  and P-NET-A0 ≥ .05; Ideas 5–7 if both gates fail).
- `docs/FINAL_CANDIDATES.md` with robust / aggressive picks and the compliance note for the user's decision.
