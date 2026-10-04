# Execute EXP013 — exhaustive PubChem full-fingerprint retrieval

Work in `/mnt/weka/mbedrosian/code/enveda-casmi-2026/CASMI_Experiment_001`.
Read root `AGENTS.md`, the history through EXP009, EXP010 correction report,
EXP011 review, EXP012's report and `RESULT_REVIEW_20261004.md`, then this
experiment's `PLAN.md`, `config.json`, `SOURCES.md` and baseline manifest.

EXP012 P .393 (56813229, v4) is champion. The full pipeline gained .036 over G.
EXP010/011 replacement scorers are closed. Test one specific limitation now:
the PubChem branch applies its full fingerprint score only after an ECFP4
top-5,000 shortlist plus 200 popularity rows. Score every valid structure in
the SAME 10-ppm mass window using the SAME full fingerprint/logits instead.

Implement the exact P-control/E contract in PLAN.md. Preserve original S0 and
its full-score mean/std for both outputs, preserving existing candidate score
calibration. E expands candidates; raw non-pool fz_top updates naturally, while
gate thresholds/popularity/fusion/model settings remain frozen. No retraining,
new prior, mass widening, new catalog, MIST or blend search. Protect lib_max>=.9
queries by exact P-control output. Verify enumeration completeness.

Compute P and E from shared work, snapshot P before replaying E, reuse native
forward scores only under complete compatible cache keys, and score new requests
without mutating P. Retain EXP012's component-health checks and isolated RDKit
versions. Use a unique execution branch and commit before scored runs.

Run focused tests, 16-query smoke plus 16 large-window stress cases, profile
CPU/full-fingerprint and GPU costs, then a full local rehearsal. No large new CV
or fit. No silent reduction from exhaustive search to a larger partial shortlist.
All 400 visible fixture queries have strong library support. Test the exhaustive
worker independently and exercise weak-library routing in a clearly labelled
test-only counterfactual replay. Never deploy that override or call it accuracy.
Identical protected P/E fixture outputs must not veto the scored experiment.
If exact work cannot fit after bounded semantics-preserving optimization, report
the measured blocker and close rather than changing scientific recipes.

Use our GPUs/CPUs for ALL development, tests, profiling, full inference rehearsals
and repairs. Do not run a routine full Kaggle GPU rehearsal. Validate the exact
packaged notebook and dependency/mount/CUDA setup locally before upload.

Kaggle is needed for hidden competition inference. Its notebook quota was
exhausted at design, but October 10 is NOT a start date or a proven scoring block.
Verify the current supported submission route and GPU assignment; minimize
version-creation execution and avoid duplicated visible-fixture inference.
Do not assume Quick Save or a CPU commit will preserve a GPU hidden runtime.
Do not spend submissions on route probes or silently drop GPU-dependent models.

Submit both outputs from the SAME locally validated private offline version,
unchanged after either score arrives. Full dynamic inference and all health
checks must execute during hidden scoring. The standing private submission
workflow applies on invocation; proceed without routine reapproval. Monitor
both numeric scores or terminal errors. If new-version creation is actually
blocked, persist ready_for_submission with the exact error and resume command;
complete every local stage rather than waiting until October 10.

Caps: 16 local GPU-hours, 256 CPU core-hours, two GPUs maximum, eight workers/job,
8 GiB new downloads, 40 GiB incremental disk, zero routine Kaggle GPU rehearsal
hours, and a 16-hour physical hidden-scoring ceiling. Minimize and separately
record unavoidable submission-version execution; respect endpoint eligibility. Two scientific submissions plus at most one genuine
implementation repair; no score-based retries or extra arms. No agent spawning.

Promote E only above both current P-control and archived .393. Retain the best
valid measured artifact; .410 is an investment target, not a promise. Report
retrieval additions separately from correctness, runtime effects, both scores,
resource totals and all caveats. Finish the report/manifests, project updates
and commit. Do not stop after another plan or start EXP014.
