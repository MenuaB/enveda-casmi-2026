# Execute EXP019 — stratified benchmark, robustness audit, our own components

Read in order:

1. root `AGENTS.md`
2. this directory's `PLAN.md` (its principle section overrides any habit of
   selecting by public score)
3. on branch `exp/018-shadow-and-port-20261011` (worktree `../wt-exp018`):
   `experiments/exp018/reports/SHORT_REPORT.md`, `B1_PUBLIC_DIFF.md`,
   `SHADOW_V1.md`, the replay tool and the G1 package
4. `casmi_harness/README.md` and `adducts.py`

## Workspace

```
cd /mnt/weka/mbedrosian/code/enveda-casmi-2026/CASMI_Experiment_001
git worktree add ../wt-exp019 -b exp/019-robust-bench-20261012 exp/018-shadow-and-port-20261011
```

Copy `experiments/exp019/` from the main checkout into it as your first
commit. Large files go under
`/mnt/weka/mbedrosian/data/enveda-casmi-2026/CASMI_Experiment_019/`. Reuse
EXP017/018 environments, runners and packaging.

## Order

1. **A0–A1:** ingest the clean MoNA/GNPS records, fix the adduct list
   (harness v1.3), build BENCH v1 with the four strata, T/C halves and
   leakage tests. Commit before any pipeline runs on it.
2. **A2–A3:** run the instrumented G1 and P, prove exact replay, and report
   the sanity check per stratum.
3. **B:** robustness audit by replay. Write the component table and define
   R.
4. **C:** U1 by replay. Then U2: define its gate on half T, score on GPU,
   measure T4 runtime.
5. Apply the acceptance rule on half C, **once per candidate**, and log
   every read in `manifests/c_ledger.jsonl`.
6. **D:** package and submit at most two acceptable candidates. Apply the
   public guard. Write `docs/FINAL_CANDIDATES.md`, `reports/SHORT_REPORT.md`
   and `manifests/result.json`. Update the top of `docs/STATUS.md`. Commit.

## Rules

- Report every result per stratum with n and paired 95% CIs. No blended
  headline with guessed class weights.
- Half T for any choice or threshold; half C only for the final
  acceptance read.
- BENCH labels never enter the pipeline. Never use the visible test IDs or
  structures as predictions.
- Read the live quota before every push; on refusal record the exact error
  and stop. No CPU commits, purchases or other accounts.
- Caps:
  - ~25 local H100-hours, at most 4 GPUs at once, ~50 GB disk;
  - at most 2 Kaggle versions and 2 submissions;
  - 1 implementation repair.
- If no candidate is acceptable, say so, submit nothing, and keep G1.
