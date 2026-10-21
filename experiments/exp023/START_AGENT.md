# Execute EXP023 — class-3 generation scored by hidden probes

Read in order:

1. root `AGENTS.md`
2. this directory's `PLAN.md`
3. on branch `exp/022-deep-probes-20261020` (worktree `../wt-exp022`):
   `experiments/exp022/reports/SHORT_REPORT.md`, `DEEP_PROFILE.md` and
   `PART_B_BENCH.md`, the observation stage and probe kernels
4. on `exp/021-hidden-profile-20261015`: `HIDDEN_PROFILE.md`,
   `exp021_probe.py` and tests, `scripts/kaggle_ops.py`
5. on `exp/020-mirror-first-20261013`: the formula score (Part A), the
   Mirror v2 runner and the stage budget / fail-open code
6. on `exp/015-foundation-harness-20261007`: `casmi_harness/edits.py`,
   `universe.py`, and the C3-time / C3-absent definitions
7. `docs/FINAL_CANDIDATES.md`, `docs/LITERATURE_SURVEY_20261006.md`
   (FOAM, SAFE-GPT, FRIGID licences)

## Workspace

```
cd /mnt/weka/mbedrosian/code/enveda-casmi-2026/CASMI_Experiment_001
git worktree add ../wt-exp023 -b exp/023-class3-generation-20261021 exp/022-deep-probes-20261020
```

Copy `experiments/exp023/` from the main checkout into it as your first
commit.

- Large files: `/mnt/weka/mbedrosian/data/enveda-casmi-2026/CASMI_Experiment_023/`.
- Kaggle slugs: equal to the title slug.
- Reuse EXP019–022 environments, runners, the observation stage, probe
  machinery and fast path.

## Order

1. **Part A:** formula hypotheses, seeds (including the reverse-edit
   index), edit set v1.0 (v1.1 later), novelty filter, scorer, T4 runtime
   plan and fail-open. Unit-test the novelty filter, so that no candidate
   key is in the universe, R's top 25 or the engine-2 catalogue. Test edit
   formula deltas and fail-open.
2. **Part B:** build the dev set with truth exclusion and leakage tests.
   Fix the scorer weights on it. Report V1–V5 per dev set. Commit before
   any hidden probe.
3. **Part C round 1:** package V1–V5 probes. Rehearse locally on the
   visible fixture and a BENCH slice to check runtime, RAM and that R's
   lists are untouched. Prove the fast path, push in pairs, and submit five
   on one day. Apply rule 1. Round 2 the next day.
4. **Part D:** fit the detector, submit the displacement probe, then the
   I-TAIL / I-GATE integration candidates with the best generator. Apply
   rules 2 and 3.
5. Write `reports/SHORT_REPORT.md`, `reports/CLASS3_PROFILE.md` (what
   kinds of hidden molecules the generators reach: edit types, seed
   sources) and `manifests/result.json`. Update `docs/FINAL_CANDIDATES.md`,
   the top of `docs/STATUS.md` and `docs/COMMUNITY_INSIGHTS.md` (dated
   entry). Commit. This spans several days: keep
   `experiments/exp023/STATUS.md` current.

## Rules

- Probes submit only novel generated candidates or the placeholder, and
  never touch R's lists. Integration candidates change R only as PLAN.md
  Part D says.
- Dev-set labels never enter a deployable model's inputs. Weights and the
  detector are fit on dev/BENCH only. Hidden probes choose between
  variants; nothing is tuned on single-molecule differences (rule 3).
- Licences: FOAM (MIT), SAFE-GPT (Apache) and FRIGID code (Apache) are
  allowed. FRIGID checkpoints are CC-BY-NC: don't use them. No NIST data
  or weights.
- Never use the visible test IDs or structures as predictions.
- Quota before every push. If a push is refused, record it and wait. One
  implementation repair per failure mode.
- Shared cluster: at most 4 H100s at once, ~30 GPU-hours, ≤ 100 GB disk.
- Report plainly, including a stop under rule 1.
