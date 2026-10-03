# Execute EXP012 — stronger full-pipeline reproduction

Work in `/mnt/weka/mbedrosian/code/enveda-casmi-2026/CASMI_Experiment_001`.
Execute EXP012 end to end, following `experiments/exp012/PLAN.md`, `config.json`,
`SOURCES.md` and the source/asset manifests. Read root `AGENTS.md`, the project
summary through EXP009, EXP010 correction report and EXP011 result review first.

The objective is a substantially stronger competition baseline. G .357 remains
champion. EXP010 .294 and EXP011 .297 are closed; EXP007 never ran, and EXP004
confirmation stays sealed. The successful historical precedent is EXP008's
complete-pipeline reproduction, followed by EXP009's useful fragmentation model.

Reproduce the **pinned public Wang v29 pipeline**, which reports .415 but replaces
the original scored private popularity arrays with public arrays. Do not claim
exact reproduction of the historical .415 system. The private October 3 source
snapshot and its SHA are in `manifests/source_selection.json`. All 14 dataset
listings were accessible during design (14.31 GiB listed files). Their binary
content and native execution still need verification.

Use the pinned .409 public fallback only for a v29-specific implementation
blocker after at most four engineering hours, and before any accuracy-based
selection. Both share their assets. Do not run the fallback because v29 scores
poorly. Commit the selected source and semantic contract before scored work.

Preserve the full source recipe: main model/ranker/generator, PubChem search,
public popularity, second engine, ICEBERG, H+-only GLACIER and original fusion.
No new training, weights, routers, MIST, catalog construction or custom G blend.
Keep changes limited to deployment correctness and resource controls; save an
auditable patch. Preserve attribution and verify actual asset lineage/notices
against existing host guidance, without inventing a new approval requirement.

Critical deployment requirements:
- Remove the visible-test fingerprint/12-query switch from the deployed path.
  Keep validation mode off and process arbitrary full test inputs uniformly.
- Fail on missing/broken required stages. Simulator exit code zero can still
  mean all-null predictions; read completion metadata and counts.
- Keep main RDKit 2026.03.3 and forward-model RDKit 2025.03.6 in isolated
  processes. Preserve original score/preprocessing/selection semantics.
- Verify pool/popularity alignment, exact models and dataset hashes; record
  mounted dataset versions. No silent use of ambiguous glob hits or stale caches.
- Run focused correctness tests, 16-query smoke plus 16 metadata stress cases,
  then a full private offline Kaggle rehearsal. Check every component and full
  output coverage before submitting that exact notebook version.

The standing private submission workflow applies when this prompt is invoked.
Implement, test, run, submit and monitor to a numeric score without routine
reapproval. Do not post publicly or message others. Do not stop after a plan,
smoke result, successful upload or queued submission. Persist restartable logs.

Caps: 12 local GPU-hours, two GPUs maximum, eight CPU workers/job, 128 CPU
core-hours, 30 GiB new downloads, 60 GiB working disk, and 24 Kaggle GPU
allocation-hours (or remaining quota if lower). Target two working days.
One scientific submission, with at most one implementation-repair submission.
No mandatory new CV project; use the plan's catastrophic-regression rule only
if a valid paired diagnostic already exists. Mixed local proxies are not a gate.

Promote only if our valid score exceeds .357; .400+ is the substantial-upgrade
target, not a guarantee. Preserve G and all negative results. Finish the short
report, manifests, resources, project pointers and local commit. Final response:
our score, retained champion, reproduction caveats, report path and commit.
No sub-agent spawning or next experiment is authorized by this handoff.
