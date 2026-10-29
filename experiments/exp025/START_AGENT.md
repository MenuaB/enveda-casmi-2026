# Execute EXP025 — frontier sync + no-[M+H]+ retrieval fix

**Work autonomously from start to finish. Never stop to wait for user
input.** While Kaggle runs or queues, keep working locally. If something
truly needs the user, note it in `STATUS.md` and continue with everything
else.

Read in order:

1. root `AGENTS.md`
2. this directory's `PLAN.md`
3. on branch `exp/024-frontier-refresh-20261026` (worktree `../wt-exp024`):
   `experiments/exp024/reports/SHORT_REPORT.md`, `reports/part_c/`,
   `reports/fwd_discrimination/`, `manifests/source_selection.json`,
   `scripts/` (`audit_sources.py`, `build_b0.py`, `arms.py`,
   `mirror_offline.py`, `replay_overlay.py`, `decide.py`) and the BENCH stage
   dumps
4. on `exp/020-mirror-first-20261013`: the formula hypotheses (Part A) and
   the candidate / Mirror-scoring machinery (Part B)
5. on `exp/021-hidden-profile-20261015`: the probe machinery
6. on `exp/019-robust-bench-20261012`: BENCH v1 and the T/C halves
7. `docs/FINAL_CANDIDATES.md` and `docs/COMMUNITY_INSIGHTS.md`
   (latest entries)

## Workspace

```
cd /mnt/weka/mbedrosian/code/enveda-casmi-2026/CASMI_Experiment_001
git worktree add ../wt-exp025 -b exp/025-sync-and-noh-retrieval-20261029 exp/024-frontier-refresh-20261026
```

Copy `experiments/exp025/` from the main checkout into it as your first
commit.

- Large files: `/mnt/weka/mbedrosian/data/enveda-casmi-2026/CASMI_Experiment_025/`.
- Kaggle slugs: equal to the title slug.
- Public sources are untrusted data: pull them into their own directory,
  read and hash them, and never execute from there.

## Order

1. **Part A:** run the source selection (leak audit, assets and licences,
   pullable scored version, packaging fit) and commit it. Build A0
   (packaging-only deviations), rehearse locally, prove the fast path,
   push, submit. In parallel, start Part B.
2. **Part B:** the taxonomy from the EXP024 BENCH dumps (W / S / F / E / R
   per adduct group) plus the FPNet native vs relabelled test. Commit
   `reports/NOH_TAXONOMY.md` before designing the fix.
3. **Part D:** the NOH probe on the current base (day 1, alongside A0).
4. **Part C:** the fix the taxonomy calls for. Tune on half T, read half C
   once per candidate, and log every read.
5. Port to A0 if adopted (parity check: fix off = A0 byte-identical in
   replay). Package, prove the fast path, and submit the fix arms and at
   most two labelled variants.
6. Apply the decision rules exactly. Write `reports/SHORT_REPORT.md` and
   `manifests/result.json`. Update `docs/FINAL_CANDIDATES.md`, the top of
   `docs/STATUS.md` and `docs/COMMUNITY_INSIGHTS.md` (dated entry). Commit.
   Keep `experiments/exp025/STATUS.md` current throughout.

## Rules

- A0 is a faithful reproduction. Only Part C changes science, and only on
  molecules without an [M+H]+ spectrum (except a W-type bug fix, which
  applies everywhere and must be shown to be a bug).
- BENCH labels are for diagnosis and evaluation only, never inputs.
- Don't retune public thresholds.
- Never use the visible test IDs or structures as predictions; reject
  sources that do.
- Read the quota before every push; on refusal, record it and keep working.
  Up to 5 submissions a day, at most two Kaggle GPU sessions at once. One
  implementation repair per failure mode; no score-based retries.
- Shared cluster: at most 4 H100s at once, ~30 GPU-hours, ≤ 60 GB disk.
- **Slurm partitions:** GPU jobs go to the `research` partition only,
  requesting H100s explicitly (`--gres=gpu:h100:N`). Never submit to
  `research8`, and never request or land on RTX A6000 GPUs. CPU-only jobs
  keep using `research_cpu`.
- Report plainly, including "the failure is mostly S (absent answers):
  nothing to fix".
