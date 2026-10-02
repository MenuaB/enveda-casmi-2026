# EXP011 — frozen MIST evidence for isomer ranking

Designed 2026-10-02. **Planning only; no inference, training, jobs or submissions
have run.** Read `config.json`, `SOURCES.md`, and `START_AGENT.md` together.

## Decision from the whole project

EXP001 showed that candidate supply and analogue evidence mattered. EXP002–006
showed repeated local/public disagreement and failed small ranker/router changes.
EXP007 never ran. EXP008's stronger complete pipeline reached .341. EXP009's
frozen GLACIER improved it to **.357**; adaptation reached .353. EXP010's original
scorer reached .285 and its corrected/refitted scorer **.294**, despite fresh
local R1/R2 gains of +.0545/+.0787. Close that scorer recipe and preserve both
negative results. See the project summary through EXP009 and EXP010 correction report.

The next investment is a different pretrained spectral representation. Test it
in the complete deployment pipeline early. Local scores describe behavior; they
do not establish likely public or private improvement. This experiment is one
bounded test of a possible useful component, not a claim that .357 is near winning.
The authenticated public leaderboard read on October 2 showed .471 at the top,
a .114 gap. A +.010 result would justify further work on this component; it would
not close that gap or establish a winning system. Bigger catalog/generation or
broader evidence investments remain separate decisions, informed by this result.

## Hypothesis and scope

The released MassSpecGym MIST fingerprint model may distinguish structural
isomers that our current fingerprint models and forward fragmentation evidence
rank incorrectly. Its formula-based spectral encoder differs from the incumbent
representation. Complementarity is a hypothesis, not a measured fact.

MIST requires a precursor formula. Hidden queries do not supply the answer
formula. Therefore derive hypotheses from **candidate structures**, and compare
MIST scores only among candidates sharing the same neutral formula. Preserve
the incumbent's positions assigned to each formula. This tests isomer ranking
without inventing a cross-formula calibration or a formula prediction model.

One deployable challenger **M**; control **G** is the exact .357 champion.
No model training, checkpoint search, learned reranker, threshold search, new
catalog, GLACIER adaptation, or alternate-model fallback belongs to EXP011.
Negative-only queries remain G. This experiment cannot repair catalog absence,
wrong formula allocation, or candidates beyond the existing shortlist prefix.
Report those limits explicitly before recommending a follow-up.

## Frozen inputs

- G: `experiments/exp009/manifests/champion.json`, submission 56675553, v4.
  Verify its notebook, GLACIER weights, parent B assets and normalization.
- MIST: Zenodo record 11580401, `mist_fp.ckpt`, downloaded during design;
  SHA-256 `59562ea6b41fdef0202a69b4a30dedcbc6a4ae5bb13d91ccd229c0407a832e35`.
- Source: `Janne98/mist`, revision
  `16b44380097c658f36a4e6043a63988f47abf9ce`. Preserve MIT notice and checkpoint
  CC-BY-4.0 attribution. Use the MSG asset, never quickstart CSI/NIST weights.
- Checkpoint inspection found Morgan4096, cosine loss, formula features,
  instrument embedding disabled, MSG labels/split paths, `ckpt_file=null`, and
  null forward augmentation paths. Metadata supports the release provenance;
  it is not an independent audit of every training row. Run native-load and
  input compatibility checks before claiming executable compatibility.

## Exact inference contract

1. Run the pinned parent B/G algorithm. Preserve its complete ordered candidate
   list before final output truncation. G still modifies only its original
   supported top-32 positions; the remaining order is the parent B tail.
   Extending the *observable prefix* to 256 must not change candidate generation,
   mass filtering, deduplication, B scores, G scores or G's original top 25.
   Do not regenerate candidates from query labels. If the parent naturally has
   fewer than 256 candidates, use all available candidates without padding.
2. Within the first 256 unique normalized identities, calculate the neutral
   formula from the same canonical tautomer representative used by the parent.
   Invalid, charged, multi-component or unsupported-element structures stay
   fixed; never silently neutralize them differently from G. Group eligible
   candidates by exact elemental composition. Consider groups of at least two.
   Select at most 16 groups by their earliest G position, then formula string.
3. Use only real singly protonated `[M+H]+` query views (normalize equivalent
   spellings). Never convert negative or sodium spectra into protonated ones.
   Filter G's existing selected views to these views, preserve G's priority and
   stable tie ordering, and take at most four. Do not introduce a new merger or
   rank views using labels. If none remain, return G exactly.
4. For each selected formula and view, assign fragment subformulae from the
   **hypothesized candidate formula** and observed peaks. Use pinned native MSG
   preprocessing: 20 ppm, relative intensity floor .001, top 50 peaks. Verify
   the invoked API actually enforces these values; the source flag named
   `max_formulae` is a peak limit, not the number of precursor hypotheses.
   Key artifacts by spectrum hash + formula + adduct + preprocessing/model hash,
   so one spectrum under different formulas cannot overwrite its own features.
   No target SMILES, target formula, MAGMa labels or target fingerprint enters
   spectrum encoding. Disable training augmentation and target-output helpers.
5. Predict one continuous Morgan4096 vector per valid formula/view. Construct
   candidate fingerprints through the pinned native implementation (radius 2,
   4096 bits, matching chirality/tautomer handling); do not reuse G's unrelated
   fingerprint dimensions. Score by cosine, then average scores equally across
   valid views for that formula. Use a common view set for every candidate in
   the formula group. Do not binarize predicted probabilities.
6. Rank candidates within each group by MIST score descending, ties by G order.
   Let `g` and `m` be their 1-based **within-group** ranks. Use exactly
   `0.40 / (10 + g) + 0.60 / (10 + m)`. Sort descending, ties by G order, and
   insert candidates into that group's **sorted original G positions**.
   Weight .60 is a fixed design choice, not an estimated optimum. It allows
   two-isomer reversals; equal-weight reciprocal fusion would tie a simple swap.
7. A group with no valid spectral prediction, nonfinite scores, identical MIST
   scores, or fewer than two supported candidates stays unchanged. A failed
   candidate fingerprint makes the entire group fall back to G. Log reasons.
   All other formulas, unsupported positions and positions after 256 stay fixed.
   Output the first 25 identities using G's existing output contract.

## Execution sequence and early score

**Preflight, at most four active engineering hours.** Verify assets and current
competition requirements; inspect the actual model load/featurizer. Timebox
dependency repair to two hours. Reuse an isolated environment where compatible.
Profile 32 hashed development identities plus 16 stress identities selected
using input metadata only. Record both CPU subformula cost and GPU cost.
No GPU should idle through CPU-only assignment. If necessary, stream/cache on
disk and lower batching/workers without changing scientific limits. A resource
failure is not permission to start another model or retrain MIST.

**Diagnostics and packaging, target within two working days.** Reuse a fixed
256-identity prefix of EXP010 correction-v1 development assignments, ordered by
SHA-256 of `exp011|20261002|diagnostic|identity`. These identities are now exposed
diagnostics. Evaluate R1 and R2 using corrected, independently verified masks.
Reuse compatible cached parent predictions; otherwise recompute only this
bounded cohort. No new training or freshly named confirmation split is needed.
Keep EXP004 confirmation sealed. Do not reopen its labels.

R1 excludes query-source and duplicate reference spectra; R2 additionally
excludes the diagnostic identities from every relevant reference asset.
Compute masks per regime/cohort, never from the first row of a mixed shard.
Candidate structures use the frozen deployment catalog policy, separately from
spectral exclusions. Report query-source-only catalog membership and pretraining
exposure as limitations. A new split cannot remove frozen-model exposure.

Report full-denominator molecule MRR@25, H@1, coverage, source-macro deltas,
paired identity-bootstrap intervals, and improved/worsened/tied identities.
Break out supported positive queries, negative-only fallback, instrument,
candidate G rank 1 / 2–25 / 26–32 / 33–256 / beyond-prefix / catalog-absent.
Distinguish zero MRR from rank 2–25 losses. Compute a diagnostic within-formula
oracle by placing the answer at its earliest **movable group slot**, preserving
G credit elsewhere; assert oracle >= G. Do not use it to change predictions.

For attribution, replay the same saved MIST scores with movement limited to G's
first 32 positions, retaining the exact formula/view selections from the main
arm. Mark it a local-only diagnostic, not a separately selected challenger.
This distinguishes deeper candidate rescue from changes inside the original
prefix. It does not require another fit, inference run or competition submission.

**Submit the first valid non-no-op M without local superiority requirements.**
Mixed or modest local results are not a reason for another tuning cycle.
Block only on actual provenance/rule incompatibility, input/ordering/leakage
defects, no changed final predictions on either diagnostics or interface fixture,
or inability to meet deployment resources. If blocked, record the exact evidence
and close; do not substitute a different scientific recipe.

Use the standing private-notebook competition workflow: private assets,
internet-disabled dynamic inference, no lookup by visible test ID, no hidden
labels, arbitrary query order/count, valid unique output identities. The visible
400-query fixture tests the interface; it provides no hidden-domain evidence.
Record notebook version/hash, mounted model hashes and resource receipt. Submit
the validated notebook version and monitor to numeric score or terminal failure.
Do not stop at notebook success or a queued submission. At most one additional
submission is allowed for a documented implementation/packaging repair, with
the scientific contract unchanged; no score-driven blend adjustment.

## Required consequential checks

- Disabled MIST reproduces G's complete candidate order and exact top-25 output.
  An observability change cannot alter B/G inference.
- Candidate formulas, including intentionally incorrect hypotheses, never read
  query answer fields; deletion/permutation of those fields leaves predictions
  unchanged. Same formula yields one shared spectral embedding per view.
- Native candidate fingerprints and checkpoint dimensionality agree.
- Noncontiguous groups use sorted destination positions and explicit G ties;
  a two-isomer reversal can change rank 1, and a same-formula candidate at G rank
  40 can reach a first-25 group slot. Cross-formula slots remain invariant.
- No-valid-view, negative-only, singleton, unsupported-element, NaN and equal-
  score cases preserve G. Cache keys separate different formula hypotheses.
- R1 allows an independent same-identity reference while R2 rejects it; both
  reject source/duplicate leakage. Include a deliberate failing-overlap fixture.
- Local and packaged adapters produce the same order for mixed, shuffled and
  stress inputs. Test scoring on the whole query list, with missing answers zero.

Run relevant owned tests. Do not collect third-party research repositories as
our test suite. No new generic testing framework or pipeline rewrite is needed.

## Resources and terminal decision

Execution cap: 12 additional H100-equivalent GPU-hours, at most two GPUs and
eight CPU workers per job, 128 CPU core-hours, 20 GiB additional downloads,
40 GiB working disk. Account other GPU types separately and conservatively.
Use the scheduler and reserve 25% of the GPU cap for packaging/repair. Kaggle
must fit its current official limits with 25% measured/projected headroom;
record its resource consumption separately. These are ceilings, not targets.

If valid M exceeds G's public .357, retain it as the public-best working artifact;
if the gain is at least .010, prioritize a subsequent expansion study. Smaller
gains still preserve the improved artifact. Otherwise keep G and close this
MIST integration recipe. No outcome proves private-set improvement. Preserve
both artifacts for final competition selection under the then-current rules.

Terminal report: exact score/receipt or blocker, G/M full-list comparisons,
scope coverage and oracle headroom, rank-rescue counts, exposure caveats,
runtime, resources, hashes, commit, and a concrete next investment decision.
Update status/index/community evidence and commit. Leave no owned jobs running
unrecorded. A successful experiment produces decision evidence, not another plan.
