# EXP013 — exhaustive full-fingerprint PubChem retrieval

Designed 2026-10-04; no experiment launched. Entry point: `START_AGENT.md`.

## Objective

Test whether EXP012's partial-fingerprint top-5,000 cutoff loses candidates that
would rank well under the full existing fingerprint score. Score the full
existing 10-ppm PubChem mass window, then run the champion's downstream pipeline.
No new model, training, catalog, natural-product prior, fusion weights or router.

Champion **P = EXP012 .393**, submission 56813229, notebook v4. Preserve G .357
and all historical results. EXP001 showed candidate supply matters; EXP008/012
showed stronger full pipelines transfer. EXP009 added useful frozen fragmentation.
EXP010 .294 and EXP011 .297 reject those replacement scorer recipes; keep them
closed. EXP007 never ran. EXP004 confirmation remains sealed.

The 400-query fixture has 365 mass windows larger than 5,000 and a median of
12,801.5 rows. These unlabeled counts show an active truncation point, not hidden
composition, truth loss or expected score gain. Exhaustive search can also add
false competitors. A paired scored experiment decides whether it is useful.

The saved interface receipt has **400/400 strong-library queries** and no
PubChem insertions. It cannot measure this change's accuracy benefit and may
legitimately produce identical P/E outputs. Keep that distinct from a broken
or disconnected challenger implementation.

## Frozen parent and two outputs

Use `experiments/exp012/manifests/champion.json`, `deployment_build.json`,
`asset_runtime.json`, and `semantic_contract.json`. Verify exact files and preserve
the 216-asset inventory. The parent notebook SHA is
`1133d843ec5a598c69d07f4cdead7b79bb432ffd03e53acd200b72547ee0d145`.

One scientific challenger **E**, with contemporaneous unchanged **P-control**.
One private dynamic notebook writes `submission_parent_control.csv` and
`submission.csv` (E). Every input query is processed normally; no lookup using
saved fixture IDs or outputs. P-control is the original algorithm in the same
runtime, not a retrained/reblended baseline. A runtime/output difference from the
archived .393 artifact is reported, not silently attributed to E.

## Exact retrieval change

1. Preserve the parent's spectrum preprocessing, A+B fingerprint ensemble,
   per-view/merged aggregation, target-mass calculation, 10-ppm mass window,
   selected fingerprint bits, public popularity arrays and structure normalization.
2. Compute the original partial ECFP4 scores and the exact original shortlist
   **S0**: top 5,000 by partial score union top 200 by popularity, with the
   parent's valid-structure handling and ordering. This branch defines P-control.
   Preserve original NumPy selection behavior in S0; do not quietly retie it.
3. Compute the native **full** fingerprint dot product `fz` for every parseable
   row in the mass window that the native fingerprint function supports. Score
   S0 rows once and reuse them in both outputs. Stream/chunk outside-S0 work;
   do not build an unbounded dense all-query fingerprint matrix. This is exact
   enumeration over the frozen mass window, not approximate nearest neighbors.
4. Calculate `mu0 = mean(fz[S0_valid])` and `sigma0 = std(fz[S0_valid])` exactly
   as P does. For both original and additional candidates use
   `score = (fz - mu0) / (sigma0 + 1e-9) + 0.25 * popularity`.
   **Anchor normalization to S0**, so adding candidates does not rescale existing
   spectral scores relative to popularity. This is a specified experimental
   choice to isolate expansion; do not normalize E over the enlarged window.
   If S0 has no full-fingerprint-valid row, preserve P for that query and report
   it as unsupported calibration rather than inventing a different scorer.
5. P-control ranks S0 only. E ranks all successfully full-scored rows. For an
   exact E score tie use the global PubChem row index ascending. Remove structures
   already in the parent's pool and deduplicate with the same official-compatible
   normalized identity as P; retain the best 25 external candidates. Annotation
   `pc_ik14` values are not a substitute for the parent's tautomer score key.
6. Preserve the raw gate semantics: for E, `fz_top` is the highest raw full
   fingerprint score among valid **non-pool** candidates in the expanded set;
   P-control gets its original S0 value. `best_pool_fz`, library gate .9,
   relative threshold 600 and insertion slots remain unchanged. The relative
   gate can legitimately switch because newly retrieved evidence changes
   `fz_top`; log those switches separately. Do not feed normalized/prior-added
   scores into that raw-score comparison.
7. Reuse P's main engine, generated candidates, second engine, pool popularity
   and all other quantities. Replay the unchanged downstream ICEBERG, H+-only
   GLACIER, merge and final fusion with E's replacement PubChem list. Use the
   native query-level unsupported behavior and native final output contract.
   For `lib_max >= .9`, force E's final list to equal P-control exactly; the
   PubChem evidence is not eligible to change those protected queries.
   Once that genuine parent gate is known, skip their extra exhaustive work.
   This input-dependent optimization is legitimate; branching on visible IDs
   or fixture fingerprints is not.

Do not widen the mass window, change top-25 output size, change model weights,
adjust popularity strength, add NP flags, expand generation, or train a reranker.
Do not approximate full fingerprints to meet runtime. If exact full scoring
cannot fit the resource cap after bounded optimization, close with a measured
resource limitation rather than silently substituting a bigger partial shortlist.

## Efficient execution without contaminating the control

Refactor the PubChem worker narrowly to return both P and E candidate lists from
shared logits/full scores. Preserve the public modules and keep launchers thin.
The source's original ranking calculation remains available for parity tests.

Run P's forward-model requests first in their original grouping/order. Reuse
their scores unchanged for E. Score only genuinely new E requests afterward;
key caches by checkpoint, source/featurizer version, RDKit, candidate structure,
adduct, instrument, collision-energy condition and preprocessing settings.
When caching a final query-similarity score, include observed-spectrum content
and aggregation metadata too. A candidate identity alone is not a valid key.
If this incremental adapter cannot preserve native semantics, run two separate
forward passes within budget; do not mix incompatible scores to save time.

Freeze/snapshot P's lists and output before E replay. Verify their hashes remain
unchanged afterward. Added candidates must not alter P's normalization, mutable
lists, gate quantities or prediction batching. No archived hidden outputs exist
for reuse; shared caching must operate dynamically on the current input only.

Keep main RDKit 2026.03.3 and simulator RDKit 2025.03.6 separate. Record Torch,
CUDA, BLAS/thread settings and hardware. Do not restore EXP012's stale CPU-only
Docker pin. P and E must share one runtime; rerun a fixed smoke input to quantify
residual ordering differences before attributing changes to expanded search.

## Evidence and deployment sequence

1. **Freeze.** Read the full-history/result review and applicable instructions;
   create a unique execution branch; pin parent/assets/config and commit before
   predictive outcomes. Development and validation use our local GPUs/CPUs;
   Kaggle quota is not a prerequisite for these stages. No bulk download
   is needed: use the verified EXP012 assets and existing official release.
2. **Correctness and cost profile.** Use 16 stable hashed fixture queries and
   16 distinct metadata stress queries with the largest PubChem windows, then
   largest view counts. No label-based selection. Measure partial/full scores,
   full-fingerprint CPU cost, peak RAM, additional forward requests and end-to-end
   projected T4 runtime. Stop using an allocated GPU during a separable long
   CPU-only retrieval/precomputation stage. Local scheduler jobs must use only
   their allocated CPUs/GPUs; at most eight CPU workers and two concurrent GPUs.
   Profile the exhaustive worker independently of the library gate, otherwise
   this all-strong-library fixture exercises none of the new work. Use a separate
   **counterfactual routing test** on copied stage outputs with weak library
   metadata to exercise E's merge/fusion and additional forward requests. Label
   this test-only intervention; never score it as accuracy or deploy the override.
   Test below/above the .9 boundary. If real fixture retrieval lists are unchanged,
   the synthetic below-5,000/full-score winner must still prove the new path.
3. **Local full rehearsal.** Run the full interface input with both outputs.
   Reuse parent artifacts only when exact input/runtime/source hashes make them
   compatible, and disclose cache use in timing. A cached fixture run is not
   proof of dynamic hidden inference. Verify P parity and the E enumeration
   contract. Record whether final outputs change, not just intermediate lists.
4. **Minimal submission packaging after local validation.** No routine full
   Kaggle GPU rehearsal, debugging, fitting or profiling. Validate the exact
   notebook entry point offline on our GPUs, including mount layout, dependency
   installation, CUDA availability, isolated forward environments and all health
   gates. Upload only the finished private inference package. Verify the current
   supported save/submit route and accelerator assignment before using it; prefer
   a supported route that avoids duplicate visible-input GPU inference. Do not
   assume Quick Save preserves GPU selection or that a CPU-saved version gets a
   GPU during hidden scoring. Any packaging-only execution must be labelled as
   such and cannot stand in for local full-inference receipts. Hidden scoring
   must always execute complete dynamic inference and all health gates.
5. **Paired score.** From that same validated notebook version, submit E's
   `submission.csv` and P's `submission_parent_control.csv` as two distinctly
   labelled code submissions. Each hidden rerun remains fully dynamic. Keep the
   same version/config for both; do not change E after seeing either score.
   Monitor both to numeric scores or terminal failures. This control accounts
   for the observed runtime sensitivity without an additional notebook variant.

The core scientific result is `score(E) - score(P-control)`; compare both with
the archived .393. Preserve all rounded-score and private-split limitations.
No new CV-fitting project is required. Existing exposed diagnostic labels may
only be used for clearly labelled retrospective scoring with correct reference
masks; never alter candidate eligibility to manufacture out-of-pool truth cases.
The 400 fixture is a deployment test and does not estimate hidden accuracy.

## Required measurements and tests

For every query record window rows, parse/FP failures, S0 size, full-scored rows,
coverage fraction, calibration values, new candidates entering external top 25,
their original partial-score ranks, pool removals/dedup counts, new candidates
surviving final top 25, library protection, gate switches and changed top 1.
Use aggregates in Git and keep row-level artifacts private. Separate retrieval
changes from downstream removals. Do not call unlabelled additions correct rescues.

Tests must cover:
- disabled E / P-control recovers native parent ordering and scores on shared
  inputs; S0 calibration is unchanged when extra candidates are appended;
- a synthetic candidate below partial rank 5,000 can enter E under a stronger
  full score; every eligible outside-S0 row is scored, including low partial rank;
- no mass-window drift, invalid structures handled explicitly, full-bit order
  matches model logits, and raw `fz_top` is distinct from normalized score;
- duplicate/tautomer identities and pool exclusion match the parent; stable E
  ties, no-calibration fallback, protected-library exact equality;
- cached predictions separate model/adduct/energy/instrument/spectrum contexts;
  the E pass cannot mutate P; incremental matches native replay on a small case;
- reordered inputs, arbitrary IDs/counts, complete output identity coverage,
  inherited stage-health/normalization checks, and no fixture lookup path;
- deliberately incomplete full-fingerprint or forward work must fail the receipt.

Run focused owned tests and required inherited checks; do not collect downloaded
third-party suites. No changes to historical EXP012 code/assets are necessary.

## Bounds and actual quota

Local cap: **16 additional H100-equivalent allocation-hours**, **256 CPU core-hours**,
two GPUs maximum, eight workers/job, 8 GiB new downloads, 40 GiB incremental disk.
Reserve 25% for repairs. Chunking and fingerprint caching may reduce cost without
changing scores; bound total fingerprint cache to 4 GiB across all workers.
Profile before full runs. Additional fingerprints are CPU work, not a reason to
leave GPUs idle or launch a training program.

All development, smoke/stress tests, profiling, full rehearsals and repairs run
on our GPUs/CPUs. **Zero routine Kaggle GPU rehearsal hours.** Kaggle is reserved
for the required submission lifecycle and hidden inference. Retain a 16-hour
physical hidden-scoring ceiling for the paired scores and permitted repair;
this is accounting, not permission to consume 16 notebook-quota hours. Record
any unavoidable release/version-creation GPU time separately and minimize it.
Require 25% headroom under the current competition per-run runtime cap.
At most two scientific submissions (P-control and E), plus one implementation
repair of a failed/invalid submission with unchanged science. No score-driven
third arm, shortlist/weight sweep, or switch to an unrelated public notebook.

The October 4 notebook quota snapshot was 24,302.169 s used versus 21,600 s
allowed, with reset October 10 00:00 UTC / 04:00 Asia/Yerevan. **This is not a
research stop date and does not by itself prove submission scoring is blocked.**
Notebook version execution and hidden competition reruns are distinct. The
remaining uncertainty is whether the current account can create/select a valid
new GPU-backed submission version with exhausted notebook quota. Verify the
supported route; do not promise an untested bypass or repeatedly push failures.

Target local implementation, profiling, full rehearsal and package readiness
within two working days, independent of quota. If the actual release endpoint
blocks the final stage, save `ready_for_submission` with the exact platform
error, validated artifact and resume command. Only the score is then pending;
do not suspend local work or mark the scientific comparison complete. No paid
quota, alternate accounts or unrequested recurring automation.

## Decision

Promote E only if it beats both contemporaneous P-control and archived .393.
If P-control is highest, retain that valid measured parent artifact with its
runtime caveat; otherwise preserve EXP012's exact .393 champion. A score >= .410
is the investment target, not a gate that discards smaller real gains.

Do not veto submission because protected fixture outputs equal P: this is
expected when all interface queries have strong library evidence. Require a
working expansion/weak-library route in isolated tests, not a prescribed fraction
of changed fixture rows. If exact retrieval is infeasible or E fails to beat the
controls, close this exhaustive retrieval recipe. Do not infer that candidate generation or broader databases
are universally useless. Do not resume MIST/XGBoost tuning.

Finish `reports/SHORT_REPORT.md`, scientific/code/asset/runtime manifests,
enumeration/component receipts, both numeric submission results, resources,
champion selection, and a concrete follow-up recommendation. Update project
pointers and community memory, commit, and account for every owned job. No EXP014
is launched automatically.
