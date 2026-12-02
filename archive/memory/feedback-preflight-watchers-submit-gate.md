---
name: feedback-preflight-watchers-submit-gate
description: "User wants slow results explained and early failures caught; preflight before queueing, a watcher on every job, a gated Kaggle submit"
metadata:
  node_type: memory
  type: feedback
  originSessionId: 735dfc0c-39b7-45b0-984a-fc369cea5651
  modified: 2026-11-10T16:32:41.782Z
---

On 2026-11-10 the user asked why EXP028 results take so long and told me to be more careful about submissions and to catch early failures.

**Why:** GPU queue waits on `research` ran 6-34 h per job, and two cheap-to-find failures (a pinned "size-only" hash, a missing rdkit import) were only found after a 12.5 h queue wait and a 37-minute stage; three jobs timed out on guessed limits. Details in EXP028 DECISIONS 35 and 36.

**How to apply:**
- Run the same entry point on a CPU node (or the login node, when authorised) before queueing anything on the H100.
- Start `experiments/exp028/scripts/watch_job.sh JOBID LOG` with run_in_background right after every sbatch (a nohup'd watcher does not notify).
- Set time limits from the measured per-unit rate x 2.
- Never call `kaggle_ops.py submit` by hand: run `presubmit_gen.py push` before the kernel push and `presubmit_gen.py submit` before the submission; `submit` refuses without the receipt.
- Check that every dataset a kernel mounts exists on Kaggle (the P-GEN fixture dataset had never been uploaded).

See [[exp028-plan-state]] and [[cluster-and-env-notes]].
