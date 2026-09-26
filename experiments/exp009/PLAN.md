# EXP009 protocol — learned spectra, then competition adaptation

## Decision

Keep the .341 EXP008 pipeline and add GLACIER, a pretrained molecular-graph to
fragment-spectrum model. Test whether its predicted fragmentation separates
candidate structures that the current fingerprint/retrieval system confuses.
Then adapt the same model to competition training spectra using contrastive
candidate ranking. This is a bounded first competitive development cycle, not
a claim that one model will close the entire leaderboard gap.

The latest competition API reports a December 14, 2026, 23:59 UTC deadline.
We have time to develop a differentiated model, but each cycle must deliver
deployment evidence quickly. Target first new submitted notebook within 24 hours
of execution start, and close this cycle within 48 hours of active execution.
Record scheduler/quota delays separately; a time target is not a promise of
external service completion.

## Why this, given what we learned

- .341 is a measured public-pipeline result; .293 is our legacy adapter. Build
  on the stronger deployed system rather than continuing A/.278 comparisons.
- The old NP diagnostic admits 249/250 answers. This supports a ranking-first
  investment on that cohort, not a claim about hidden candidate coverage.
- Previous hard negatives and hand-built agreement/routing features did not
  produce a competitive custom component. Here the new evidence is a learned
  prediction of molecular fragmentation. Hard negatives alone are not the novelty.
- Community ICEBERG feature gains were small, and fingerprint fine-tuning has
  reportedly improved offline while hurting publicly. Therefore neither
  simulation nor adaptation is assumed to work. Measure their incremental
  effect on our .341 system and obtain real scores promptly.
- GLACIER's authors provide MassSpecGym weights. The host explicitly permits
  permissively released models trained on MassSpecGym. NIST-derived checkpoints
  are excluded. See SOURCES.md and shared CI-020/021.

## Frozen comparison

| Arm | Exact change | Question |
| --- | --- | --- |
| B | EXP008 champion, unchanged | .341 deployed reference |
| G | B plus frozen MassSpecGym GLACIER spectrum matching | Does this new evidence improve ranking? |
| T | Same G integration, with competition-adapted GLACIER weights | Does adaptation improve on G? |

G−B tests the entire new scoring channel. T−G tests adaptation under the same
inference/scoring contract. These are **nested comparisons, not independent
factors**. Do not claim that their effects are independent or additive.
No additional catalog, encoder, ranker refit, mass window, tautomer rule,
direct-support route, generator or public blend-weight sweep is in this cycle.

Do not resubmit B merely to spend a slot: submission 56576504 is the scored
reference. Re-execute its frozen code locally as necessary to produce diagnostic
rankings and verify disabled-channel parity. Never substitute the latest version
of the author's mutable notebook for the EXP008 manifest's exact bytes.

## Stages and stop conditions

1. **Acquire and profile (first 4 active hours).** Verify champion hashes;
   pin GLACIER source, actual checkpoint bytes, training provenance and license;
   establish an isolated environment. Two-hour dependency repair cap. Download
   the actual MSG checkpoint, not a similarly named NIST model. Check native
   adduct/instrument support, fragment masses, and a 32-query runtime pilot.
   Model download/inference has not been verified during planning.
2. **Implement G and submit (target <=24 hours).** Run small consequential
   integrity tests, NP diagnostics and deployment smoke. Freeze G before reading
   any new public score. Package an internet-disabled dynamic notebook, privately
   attach model/dependencies, execute, validate output, submit the exact version,
   and monitor until a numeric score or terminal failure. Do not wait for T.
3. **Adapt T while G is being graded.** Freeze training split/hyperparameters
   before G's score. Reuse the same model and scorer. Fit once within the training
   cap; choose checkpoint using internal training-validation loss only. Run the
   same diagnostics and submit the valid, nonidentical T arm. A negative G score
   is not a license to tune T's blend weight after seeing the score.
4. **Close.** Compare B/G/T, preserve the best submitted artifact and every
   negative result, reconcile resources, and recommend the next investment.

A functioning, nontrivial G is submitted even if broad and NP proxies disagree;
universal local superiority is not a gate. Stop a broken/no-op arm, source
eligibility failure, or notebook that cannot fit the verified competition limits.
For T, stop a nonfinite/divergent fit or an unchanged checkpoint; do not rename
G and submit it twice. Report an unfitted or blocked T honestly.

If GLACIER acquisition or compatibility is blocked after the repair cap, record
the exact failure and close that dependency as blocked. Do not spend days on a
model zoo, silently replace it with NIST weights, or claim a runnable model from
a URL. ICEBERG-MSG is a documented next fallback, not an automatic extra arm.

## G: deployment and score definition

Preserve B's full admitted candidate pool, canonicalization, mass estimate,
fingerprint checkpoints, reference search and both rankers. Materialize its
ordered unique structures before output truncation. Keep original query spectra
available before B's `compute_frag` removes `specs`.

Rescore only the first K=64 unique B candidates. Append the remaining candidates
in their original order; output the first 25 with B's existing formatting. This
caps expensive inference, not the chemical candidate pool. Report the answer's
shortlist survival post hoc; never inject a known answer into evaluation lists.
No blanket protection of B's first candidate: correcting top-rank isomer errors
is the point of the experiment.

For each supported adduct/instrument state, predict each structure at a fixed
native model energy grid [10, 20, 40]. This is explicit energy marginalization;
it does **not** assert those numbers equal the query's eV/NCE. Use actual adducts;
map timsTOF to the model's QTOF family only after checking the checkpoint supports
that category. Never allow upstream's silent unknown-instrument→Orbitrap default.
Unsupported charge, instrument, structure or model dimensions are missing
evidence, not zero similarity and not invented chemistry.

Match predicted charged fragment m/z against observed m/z using deterministic
one-to-one greedy maximum-product peak matching, 0.01-Da tolerance, square-root
intensities and cosine normalization. Exclude the observed precursor ±0.01 Da
from both spectra. For each observed view use the maximum cosine over the three
predicted energies; average views within each adduct/instrument state and then
average states. This uses all supported observed views without letting a state
with many repeated acquisitions dominate. G and T use precisely the same rule.

Order the K candidates by learned score, ties by B rank. Use reciprocal-rank
fusion with k=10 and fixed learned weight w=.25:

`score(c) = .75 / (10 + rank_B(c)) + .25 / (10 + rank_learned(c))`

Ranks are one-based within the shortlist. There is no weight sweep in EXP009.
If fewer than two candidates have usable evidence, or all learned scores tie,
return B exactly. For partially supported lists, reorder supported candidates
only within the positions they occupied in B; unsupported candidates keep their
original positions. Compute fusion ranks on that supported subsequence. This
avoids rewarding or penalizing model-incompatible molecules. Preserve the
original full tail and use deterministic B-order tie breaks.

Cache by source/checkpoint hash, canonical candidate, actual adduct, instrument,
energy and preprocessing version. Predictions must be generated for arbitrary
runtime candidates; no visible-test-only mass or candidate cache. K may fall to
32 only if the pre-outcome runtime pilot projects inadequate notebook headroom;
freeze that choice for both G and T. Do not silently drop expensive molecules
based on elapsed inference time.

## T: bounded, task-directed training

Initialize from the exact G checkpoint. Use only the competition's released
training spectra and approved open assets; no test labels or pseudo-labels.
Exclude all NP250/broad256 diagnostic identities and the sealed EXP004
confirmation identities from new fitting, calibration and hard-negative labels.
Use existing exclusion manifests without opening sealed answers. Do not claim
unknown MSG pretraining overlap or legacy B fitting exposure has been removed.

Freeze a structure-grouped split before fitting: deterministic hash(seed=41,
canonical identity), 90% train / 10% validation, then cap at 2,048 training
identities and 256 validation identities. If fewer are eligible, use all and
report counts. Select at most two spectra per identity by a deterministic
metadata-only rule: most peaks, then a different available adduct/energy state,
then stable spectrum ID. Cover supported instruments/polarities; document their
distribution. This is a pilot adaptation, not full-data production training.

Use the upstream GLACIER contrastive training path and original auxiliary losses.
Load architecture/hyperparameters from G's checkpoint rather than recreating it
from mutable upstream defaults; verify a pre-fit forward-pass match. Warm-start
weights but reset optimizer. LR=1e-5, seed=41, effective batch=16,
max10 epochs, six allocated H100-hours, best internal validation total loss,
early stop after three validation checks without improvement. Lower microbatch
and accumulate if necessary. Save every completed checkpoint and resume after
transient interruption. Never initialize from random weights by mistake.

For each training target choose five distinct wrong candidates from the unchanged
mass-filtered B pool: prioritize same-formula candidates in B rank order, fill
remaining places by other B-ranked mass-compatible candidates. Use labels only
on this training split to identify positives/negatives. Remove all equivalent
identities, including different SMILES for the target. Use fewer valid negatives
when necessary, with a mask. No full PubChem download and no known-correct
candidate injection into diagnostic/deployment pools. B-derived negative mining
must exclude the target identity's spectra from reference search.

Adapt the upstream candidate/decoy loader to this bounded pool; do not inherit
its default PubChem map or NIST paths. Pin any required MAGMA preprocessing and
training patch. Trace energy units in training conversion; retain only supported,
documented conversions, never strip eV/NCE suffixes and assume equivalence. Report
excluded rows. MAGMA/data preparation has an eight-hour CPU wall-time cap. If
scale must fall, deterministically halve training identities to 1,024 then 512,
recording the change before fitting. If that still cannot run, close T as blocked
while completing G's submission. Do not rearchitect a new training system here.

## Evaluation that informs competition decisions

Use the existing NP250 and broad256 cohorts as explicitly exposed diagnostics.
Regenerate B predictions with this actual .341 code and the cohorts' existing
reference-exclusion rules; old A/H2 caches are not the comparison baseline.
Keep all held-out identities excluded from spectral reference assets. Preserve
their catalog policy, including the broad source-exclusion caveat. Leave EXP004
confirmation sealed. A new random split of an exposed cohort is not fresh proof.

Report molecule-level MRR@25 over **all queries**, missing=0; Top1/Top5/Top25;
paired per-molecule gains/losses; supported query/candidate counts; changed-top1
count; candidate/shortlist survival; and elapsed/memory/GPU cost. Show same-formula
errors, weak/strong direct evidence and polarity as descriptive strata, not
separate tuning targets. Report G−B and T−G, with paired identity-bootstrap
intervals on diagnostics. Candidate-present and top1-wrong subsets are additional
diagnostics, never replacement denominators or inference-time filters.

A tiny isolated-pair AUC or improved spectrum cosine is insufficient evidence of
better retrieval. The headline is the scored competition result and full-list
incremental MRR, with pretraining exposure and public/private uncertainty stated.

## Budgets, automation and integrity

- <=12 allocated local H100-hours total: <=6 training, remainder inference and
  repairs; one GPU at a time, research partition, never A6000, <=8 CPUs/48 GiB.
- <=24 summed CPU-only job wall-hours; <=20 GiB downloads and <=50 GiB new disk.
- <=2 scored scientific arms, <=4 accepted submission attempts including repair
  retries; <=6 Kaggle notebook executions, <=12 Kaggle GPU-hours and actual
  remaining quota, whichever is lower. Recheck account limits first. EXP008's
  reported two remaining daily slots are a dated observation, not a reservation.
- At most two concurrent Kaggle GPU batch sessions if still allowed; queue a
  blocked upload. Wait automatically for quota reset when within the execution
  window. Respect service limits rather than asking for routine permission.
- Private notebooks/datasets only; internet disabled at inference. Confirm
  current runtime/RAM/input rules from official metadata. Profile the largest
  candidate/view groups as well as the median, reserve 25% runtime headroom,
  and run a full visible-input timing check without claiming visible accuracy.
- Required tests: G disabled reproduces B ordering/output; unseen IDs and
  variable counts; unsupported states and partial support preserve positions;
  charged masses/one-to-one matcher; deterministic ties; identity exclusion with
  a deliberate overlap; valid 25-rank output. Run owned project tests as documented
  in EXP008 plus consequential new tests, not downloaded upstream test suites.
- Implement a persistent Python stage runner and monitor inside this directory.
  Reuse EXP008's private push/submission workflow, parameterizing paths/arms.
  Poll services in that process every 60 seconds with bounded retries and log
  only state changes. Do not spend an agent turn on each unchanged poll. Persist
  exact notebook versions, submission IDs, scores, job IDs, budgets and next action.
- Freeze source/config/split/checkpoint receipts before scored runs. No score-
  directed mutation of an already frozen arm. Retry infrastructure faults at
  most twice; never count a failed notebook as a scientific result.

## End decisions

Preserve B if neither challenger beats .341. Promote a higher-scoring submitted
artifact as the public working champion, retaining B and local regressions; a
single public increase does not establish private-test superiority. A gain of
.010 or more is the investment target, not a promised result or a submission gate.

If T wins, the next high-upside cycle is scaling that trained component and
testing complementarity with the champion. If G wins but T loses, retain frozen
evidence and diagnose adaptation before more fitting. If both fail, close this
specific scoring/adaptation recipe; reconsider MIST-style inverse evidence or
targeted candidate recovery based on observed failures. Do not spend another
cycle sweeping the same fusion weight. Winning will require repeated measured
advances beyond the public baseline, not merely more experimental paperwork.
