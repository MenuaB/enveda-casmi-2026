# EXP008 — actual submissions and a stronger baseline

**The current public pipeline scored .341, improving our previous best .296
by .045 MRR. Use it as the working deployment baseline.** All three frozen
entries completed hidden scoring on September 26; EXP007 remains paused.

| Entry | Public MRR | Versus fresh A | Submission |
| --- | ---: | ---: | ---: |
| Shared A, reproduced | .278 | — | 56576174 |
| EXP006 legacy adapter with frozen A | .293 | +.015 | 56576882 |
| Public two-ranker reproduction | **.341** | **+.063** | 56576504 |

The adapter's NP-local signal transferred to a public improvement over A,
despite its broad-source local regression. It did not beat the old .296 best.
This supports submitting that clearly named new candidate; it does not recover
or explain the unavailable historical fitted model. Reproducing a current
public pipeline delivered the larger practical improvement. These are rounded
public scores, not significance estimates or guarantees about private scoring.

The new baseline reproduces the executable source of
[Denpugovkin's public notebook](https://www.kaggle.com/code/denpugovkin/casmi-2026-protected-bio-db-tail).
Despite its title, the downloaded version uses a dynamic two-ranker blend with
weak-direct-evidence routing. Runtime verified one single-view and one merged-view
fingerprint encoder, four 51-feature rankers and eight 31-feature rankers.
Only worker limits, attribution and an output receipt were added. The combined
result does not identify which component caused the gain.

Its immutable scored artifact is
[our private notebook, version 1](https://www.kaggle.com/code/menoobedrosian/exp008-public-dynamic-reproduction)
(slug `menoobedrosian/exp008-public-dynamic-reproduction`, version **1**).
See [champion manifest](../manifests/champion.json) for source hashes, local
artifact paths and submission ID. Preserve this version before future changes.

Deployment checks passed: A exactly matched its saved 400-row reference;
adapter output exactly matched its independent local full run; adapter also
ran on seven new molecule IDs and eleven spectra. All 127 project tests and ten
subtests passed. The visible placeholder was used for integrity, never accuracy.
Three successful notebook versions and three scored submissions were used,
with no outcome-driven tuning or opened EXP004 confirmation cohort.

Execution used **0.317 local H100-hours** and **1.62 hours of Kaggle GPU quota**;
Grading compute is not separately exposed by that quota API. The initial
three-second local harness failure was fixed, and the adapter automatically
waited for Kaggle's two-session limit. No jobs or pending submissions remain.

Keep subsequent work based on this runnable .341 artifact. A next submission
should improve it with concrete new evidence; do not restart EXP007 or another
historical-model reconstruction by default. Community findings, including
unverified calibration and external-data leads, remain separately recorded in
[the shared register](../../../docs/COMMUNITY_INSIGHTS.md).

Reproduction: run `experiments/exp008/scripts/build.py` from the repository root
using `.venv/bin/python`; it uses hash-recorded source snapshots in private EXP008
storage. Pair notebooks and source are contained here, with monitoring and
submission receipts in `manifests/`. Frozen notebook-source commit: `1887aaa`;
metadata and runner-only fixes are recorded in Git and the status log. Repository
changes are committed locally; no Git remote or remote backup is configured.
