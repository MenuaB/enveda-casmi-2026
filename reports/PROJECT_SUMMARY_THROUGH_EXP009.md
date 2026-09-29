# CASMI project summary through EXP009

Closed 2026-09-29. This is the current project-level record. The detailed
experiment reports remain the source for row-level results and implementation
history.

## Current state

- **Working champion:** EXP009 G, public MRR@25 **.357**, submission
  **56675553**, private notebook `menoobedrosian/exp009-g-glacier` version 4.
  The exact deployment files and hashes are in
  [`experiments/exp009/manifests/champion.json`](../experiments/exp009/manifests/champion.json).
- **Comparison artifacts:** EXP008 dynamic baseline B, **.341**, submission
  **56576504**; EXP009 adapted model T, **.353**, submission **56672232**.
- EXP007 was planned but never executed. It is superseded as the next priority;
  its useful fixed-candidate multiview design remains in the backlog.
- EXP004 confirmation is sealed. Failed EXP002--EXP006 selections remain
  closed. Historical notebook reconstruction is not an active workstream.
- No EXP001--EXP009 jobs, monitors or submissions are pending.
- The next development handoff is
  [`experiments/exp010/START_AGENT.md`](../experiments/exp010/START_AGENT.md).
  It does not authorize a run by itself.

## Experiments

| Experiment | Question | What actually ran | Outcome | Deployment consequence |
| --- | --- | --- | --- | --- |
| EXP001 | Was the main limitation candidate coverage, ranking, or use of additional spectra? | Full public-author system and two public ablations; P0/P1 coverage and shortlist accounting; a small learned bridge; fixed-candidate multiview development and confirmation. | Public full **.296** (56300153), no COCONUT **.153** (56303431), no mass-shifted analogue evidence **.280** (56304995). P1 raised confirmation membership from 116/256 to 173/256. The four-feature bridge was slightly worse than raw fingerprint similarity. Confirmatory multiview V1−V0 was −.0098 with an interval crossing zero. | Established coverage as a major bottleneck in that system and showed useful analogue evidence. Closed the small bridge and simple fusion. Preserve notebook v2 as a historical reference; do not reconstruct its missing ranker. |
| EXP002 | Could a larger, hard-negative ranker convert P1 coverage into better ranking? | A 25-feature histogram-gradient ranker trained on identity-disjoint data; development and confirmation checks; trained and byte-identical compiled public outputs. | Local R2 T−A was +.03846 with a positive interval, but public score was **.265** for both submissions 56326260 and 56332375, below .296. Only 232/512 confirmation answers survived candidate construction. Hard negatives did not materially beat uniform negatives. | Closed this ranker family. Kept its feature builder, split discipline and compiled-tree runtime pattern. |
| EXP003 | Would one dynamic shared inference path and the EXP002 candidate-side correction transfer publicly? | Rebuilt dynamic hidden-input inference, corrected 31 semantic mismatches, added indexed retrieval and compared shared A with H2. | Local R2 H2−A was +.03309, but public A scored **.278** (56516531) and H2 **.271** (56516507). The exact index made the narrow retrieval control 43.61× faster. | Retained shared A and the reliable dynamic pipeline. Closed H2. Kept indexed retrieval and submission validation. |
| EXP004 | Do negative-preference mining and agreement features improve the frozen shared ranker? | Controlled 2×2 development experiment on 256 fresh identities with fixed candidates and three-view evidence. | Best eligible challenger did not clear the +.005 gate; factor effects were near zero or negative. Diagnostics separated 142 source exclusions, six true mass misses and 14 encoder/view failures. | No confirmation and no submission. Confirmation remains sealed. Closed both factors and their combination. |
| EXP005 | Can label-free evidence route each query between A and H2? | Two preregistered routers evaluated on existing broad and narrow caches; no fit or fresh inference. | The broad router gained nothing and lost .00140 on narrow R2. The top-evidence router gained .01143 broad but lost .04672 narrow R2. | No fresh cohort, GPU run or submission. Closed simple threshold routing. Oracle values remain diagnostics, not deployable evidence. |
| EXP006 | Why did historical .296 beat shared A .278, and was a checkpoint ensemble responsible? | Audited notebook/source history and measured a reconstructable legacy adapter across saved draws. | The checkpoint-ensemble explanation was false. The adapter hurt broad R2 by .01683 but helped the narrow multiview slice by .06463; state/view evidence supplied most of that narrow gain. Exact .296 replay was impossible because ranker bytes and its output CSV were never archived and training was not seeded. | Kept shared A as the baseline, preserved the narrow multiview finding, and closed historical reconstruction. No eligible notebook or submission. |
| EXP007 | Do extra state groups and extra evidence views help when candidates are held fixed? | **Nothing executed.** Only a four-arm plan, configuration and handoff were written. No runner, fit, job, GPU use, prediction or submission exists. | No scientific result. One planned cap-16 input would have required a uniform rebaseline. | Superseded as the next priority. Preserve the fixed-candidate factorial design and separate metadata/evidence-view idea in the backlog; do not report it as evidence. |
| EXP008 | Which immediately deployable public pipeline improves the current score? | Reproduced shared A, the legacy adapter and a dynamic public two-ranker notebook with only bounded worker and provenance changes. | A **.278** (56576174), adapter **.293** (56576882), dynamic pipeline **.341** (56576504). | Promoted .341 as the frozen deployment baseline. Its combined four 51-feature and eight 31-feature rankers cannot be credited separately from this experiment. |
| EXP009 | Does frozen GLACIER spectrum matching improve the .341 pipeline, and does competition adaptation help further? | Held the EXP008 parent, shortlist, GLACIER integration and fixed 75/25 reciprocal-rank fusion constant. Compared B, pretrained G and adapted T. T used 3,823/482 training/validation rows, 10 epochs and 15.1M trainable parameters. | B **.341**; G **.357** (56675553); T **.353** (56672232). G beat B by .016 and T by .004. G and T changed most lists but only six top choices each. | Promoted pretrained G version 4. Preserved B and T as comparisons. Closed this full-model adaptation recipe; it did not beat the frozen checkpoint. |

## Public-score progression and comparison quality

| Stage | Public MRR@25 | Meaning |
| --- | ---: | --- |
| EXP001 full | .296 | First strong historical reference. |
| EXP002 trained ranker | .265 | Negative public transfer; compiled duplicate confirmed the score. |
| EXP003 shared A / H2 | .278 / .271 | Controlled shared-pipeline comparison; H2 lost. |
| EXP008 A / legacy adapter / dynamic | .278 / .293 / **.341** | A and adapter were controlled. The .341 notebook was a complete-system comparison, not a component ablation. |
| EXP009 B / G / T | .341 / **.357** / .353 | Controlled nested comparison: identical parent/integration for G and T, with checkpoint choice changed. |

EXP001's no-COCONUT and no-analogue submissions were controlled end-to-end
ablations of the historical notebook, but the COCONUT result combines candidate
admission with all downstream effects of those candidates. EXP004 and EXP005
used controlled local comparisons and correctly stopped before public scoring.
EXP006 was an audit with a reconstructable adapter, not an exact replay. EXP007
has no outcome. EXP008's .341 gain cannot be decomposed among its internal
rankers. EXP009 isolates the addition of the fixed GLACIER channel and then the
choice of pretrained versus adapted checkpoint; it does not isolate individual
GLACIER score components.

## Reusable assets

- The exact EXP009 G deployment notebook, output, MSG checkpoint, pinned source
  archive and hashes are recorded in the champion manifest. The EXP008 parent
  notebook is pinned in its own
  [`champion.json`](../experiments/exp008/manifests/champion.json).
- EXP009's scoring and runtime modules provide batched predicted-spectrum
  generation, energy handling, peak matching and bounded caching. The pretrained
  and adapted checkpoints are both retained on Weka.
- EXP008 remains the reproducible B baseline and deployment shell. Its four
  51-feature and eight 31-feature rankers, dynamic blending, validation and
  receipt capture are reusable as a fixed parent.
- EXP003 provides the dynamic hidden-input path, exact indexed retrieval and
  fast candidate lookup. EXP001/EXP002 retain identity-safe splits, candidate
  accounting, formula/mass utilities, feature construction and compiled-tree
  inference.
- Official data, COCONUT-derived candidate assets, frozen cohorts and large
  model files remain under the project-specific Weka directories. They are
  referenced by manifests rather than copied into Git.
- The shared [community insights register](../docs/COMMUNITY_INSIGHTS.md) records
  public ideas, local checks and negative evidence without promoting discussion
  into measured results.

## Closed approaches

- Do not rebuild the missing EXP001 ranker or try to reproduce .296 exactly.
  The decisive bytes were not archived, early stopping was unseeded, and later
  versions overwrite the retrievable notebook output.
- Do not revive the EXP002 generic ranker, EXP003 H2, EXP004 negative-preference
  or agreement factors, EXP005 threshold routers, or EXP006 legacy adapter as a
  broad default. Each failed its stated local or public test.
- Do not open EXP004 confirmation after the selection failed development.
- Do not execute EXP007 as written merely because it was once labelled “next.”
  Its multiview hypothesis is carried into a better-targeted scorer project.
- Do not run another fusion-weight sweep or repeat full GLACIER adaptation.
  EXP009 already supplied a public checkpoint comparison, and T lost to G.

## Evidence that is still missing

EXP009 did **not** compute labelled full-list B/G/T MRR on broad or narrow
cohorts. Its row-difference, top-choice and candidate-overlap statistics are
unlabelled output diagnostics. They do not show which molecules G fixed, which
it harmed, or whether gains concentrate by state, view, adduct, energy or
baseline rank. This is missing evidence, not unfinished EXP009 execution. It
must be measured against a fresh, identity-disjoint labelled cohort in the next
development cycle; no value is inferred here.

The material open questions are:

1. Which observable GLACIER match and cross-view signals distinguish G's wins
   from its losses relative to B?
2. Can a small candidate scorer exploit those residual signals without changing
   the candidate set, encoder or frozen GLACIER model?
3. How much error remains candidate-absent before mass filtering, after mass
   filtering and after the top-32 shortlist? This is a separate coverage track:
   a scorer cannot recover a genuinely absent structure.
4. Does the EXP006 narrow multiview advantage survive on a new cohort when
   state metadata and evidence views are kept separate?
5. Does a locally selected change transfer to the public/private competition
   distribution? An early, frozen submission is needed; public scores must not
   become a weight-tuning loop.

## Reproducibility closeout

On 2026-09-29 the EXP009 G notebook, G output, pretrained checkpoint and EXP008
parent notebook were re-hashed from their recorded Weka paths and matched the
champion manifest. Submission receipts record 56675553 COMPLETE at .357,
56672232 COMPLETE at .353 and 56576504 COMPLETE at .341. The packaged T
checkpoint was also re-hashed; a stale value in `t_notebook.json` was corrected
to the training and deployed file hash. The machine-readable closeout is
[`manifests/project_state_through_exp009.json`](../manifests/project_state_through_exp009.json).

No owned Slurm job or experiment monitor was active at closeout. Unrelated
editor infrastructure was left untouched. The unrecoverable EXP001 ranker/CSV
are documented rather than rebuilt.
