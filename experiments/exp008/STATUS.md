# EXP008 status

**COMPLETE — 2026-09-26 11:05 UTC.** Public reproduction .341 is the new working
baseline; adapter .293; A .278. All three submissions scored successfully.
No running jobs, pending scores or blockers. Local use 0.3167 H100-hours;
Kaggle quota used 1.62/12 sprint hours, with 28.38 account hours remaining.
Three accepted attempts used; two daily slots remain. Next action: read
`experiments/exp008/reports/SHORT_REPORT.md` and `manifests/champion.json`; no
further experiment is launched. Latest commit: `git log -1 --oneline -- experiments/exp008`.
Earlier progress entries below are historical.

2026-09-26: deployment checks and notebook execution. Frozen sources committed
at 1887aaa; local runner fix e8dc0bf. No public accuracy results inspected yet.

- Public reproduction: menoobedrosian/exp008-public-dynamic-reproduction v1,
  running on Kaggle; source frozen before launch. Title-derived URL reconciled.
- A baseline: menoobedrosian/exp008-a-20260926 v1, running on Kaggle.
- Adapter: H100 job 292075 running unseen-ID/variable-count smoke then full
  400-molecule deployment parity. Prior job 292069 failed after 3 seconds because
  local notebook cell paths lacked a Numba cache locator; runner-only fix committed.
- 127 project tests and 10 subtests passed. Unqualified root pytest also collected
  downloaded FRIGID code and missed experiment package paths; targeted project
  run used all owned tests with explicit import paths, excluding external code.
- No scored submissions yet; official API allows five today. Kaggle quota was
  30 GPU-hours, sprint cap 12. Local budget four H100-hours, one GPU at a time.
- Next: inspect local-292075.out; after smoke push adapter; fetch completed Kaggle
  outputs, verify IDs/schema/source receipts and A parity, submit exact versions.
- Monitoring: `.venv/bin/kaggle kernels status menoobedrosian/exp008-a-20260926`
  and corresponding public slug; `squeue -j 292075`.

09:33 UTC: adapter dynamic smoke passed (7 new IDs / 11 spectra). Its Kaggle
push was refused because this account permits two concurrent batch GPU
sessions. No adapter notebook/version was created and no quota/submission slot
was consumed. Retry once either A or public notebook completes; local full
parity continues in job 292075. Do not set adapter_pushed marker until success.

Monitoring is running in the persisted process `experiments/exp008/scripts/monitor.py`;
its compact events and submission IDs are saved in `manifests/events.jsonl` and
`manifests/live.json`. `scripts/enqueue_adapter.py` waits for a GPU slot and only
writes the push marker after an API-confirmed version-1 creation. Neither
script changes model settings from scores. Latest full local progress: 100/400.

09:46 UTC: job 292075 COMPLETED in 18m57s, max RSS 23.84 GiB.
Adapter full fixture: 400 molecules / 1,213 spectra, valid output; changed-input
smoke: 7 new IDs / 11 spectra. No visible accuracy measured. Local GPU use
including failed harness start: 0.3167 hours. A and public Kaggle logs show
steady progress. Adapter still waits for a batch GPU slot. Live log streams
are saved under the private EXP008 logs directory.

09:54 UTC: A v1 completed; output SHA exactly equals the verified EXP003/local
reference. Submission 56576174 accepted, status PENDING, no score yet. Adapter
v1 was successfully pushed after A released its GPU slot; initially QUEUED.
Public reproduction is still running, past 300/400 channel evaluations.

10:01 UTC: adapter v1 is RUNNING after Kaggle queue delay. Public reproduction
has completed channels for all 400 molecules and is computing fragments for
47,427 candidates. A submission 56576174 remains pending; no numeric score yet.
All work is within budget; no local jobs remain. Monitor command unchanged.

10:10 UTC: public v1 completed in about 42 minutes; validation passed for all
400 fixture rows. Submission 56576504 accepted and pending. Runtime confirms
one single-view and one merged-view encoder, four 51-feature rankers and eight
31-feature rankers. The visible fixture activated no weak-direct routes; this
is expected for a train-derived placeholder and is not hidden accuracy evidence.
Adapter is running past 100/400. A score is still pending. Two accepted scored
attempts used; the third fixed arm will submit after exact local/Kaggle parity.

10:22 UTC: A submission 56576174 COMPLETE, public score **0.278**, exactly
reproducing the historical shared-A result. Public reproduction score pending;
adapter notebook continues past 300/400. No settings changed after this score.

10:28 UTC: adapter v1 completed; its 400-row CSV hash exactly matches the local
full run (9ffbd55a…de90f73). Submission 56576882 accepted. All three frozen
arms have now been submitted, with no additional fitting/tuning from outcomes.
A scored .278; adapter and public scores remain pending. No notebooks or local
jobs remain running; Kaggle hidden scoring is the only remaining execution.

11:01 UTC: public reproduction submission 56576504 COMPLETE at **0.341**.
This exceeds the previous project best .296 by .045 and matched A .278 by .063.
It is the new best scored artifact. Adapter remains pending; do not close the
sprint until its numeric result or terminal error arrives. Public-source knobs
remain unchanged, and no follow-up model run has been launched.

11:05 UTC: adapter submission 56576882 COMPLETE at **.293** (+.015 vs A).
Monitor exited successfully after all three numeric scores. Re-read official
submission records to verify results; preserved final records in manifests.
