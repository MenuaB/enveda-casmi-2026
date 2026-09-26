# EXP006 review — 2026-09-26

Evidence reviewed at `c06589e`. Main sources are the
[full report](../../exp006/reports/REPORT.md),
[metrics](../../exp006/tables/local_metrics.csv),
[paired comparisons](../../exp006/tables/local_paired_comparisons.csv) and
[arm definitions](../../exp006/manifests/arm_matrix.json).

## Decisions supported by the evidence

**Close the ensemble explanation.** The exact historical checkpoint attachment
contained s2 only, also used by shared A. The glob in the notebook did not imply
multiple networks actually ran.

**Stop trying to reproduce .296 from incomplete archives.** The old ranker was
fit in-notebook without a fixed random seed and with automatic early stopping;
neither its fitted bytes nor independent v2 predictions were recovered. The
version-qualified output request returned v5, not v2. Shared A has a different,
deterministic fitting recipe. EXP006 correctly withheld both replay submissions.
The historical public .018 gap remains unattributed; no further archive hunt is
part of EXP007 unless new concrete evidence appears.

**Multiview processing is now the strongest measured lead.** Every controlled
arm below used the frozen shared A ranker, not the unrecovered historical ranker.

| All-view R2 | Broad MRR, n=256 | NP MRR, n=250 | NP delta versus shared A |
| --- | ---: | ---: | ---: |
| Shared A | .29513 | .66728 | — |
| Legacy encoder handling | .30002 | .69463 | +.02735 [.00685, .04815] |
| Legacy view/state handling | .27826 | .71638 | +.04909 [.02279, .07621] |
| Combined legacy adapter | .27830 | .73191 | +.06463 [.03428, .09576] |

Intervals are descriptive paired 95% intervals on exposed cohorts. NP R1 also
improved, unlike the damaging H2/routing changes in EXP004/005. The combined NP
R2 benefit remained +.05425 with five three-view draws. Fallback ordering had
zero MRR effect here; it is not a priority for another experiment.

## What those labels do not isolate

The encoder comparison changes **which views enter**, permits a cross-state
merged spectrum, substitutes a constant 25 eV for merged collision energy and
changes merged polarity metadata. Shared and legacy code both already use
`0.5 * (mean(per-view logits) + merged-spectrum logits)`. Therefore +.02735 is
not evidence that this averaging formula is new or that any one changed input
caused the gain.

The view comparison changes mass estimation, candidate membership, reference
evidence and fragment polarity handling together. Candidates changed on 32/256
broad and 48/250 NP queries; broad answer survival fell from 93 to 89. Its
negative broad MRR cannot be assigned solely to ranking, and its NP gain cannot
be assigned solely to extra spectra. The combined effect is not the sum of the
one-component effects. A controlled next experiment must pin candidates and
separate the evidence channels.

## Two reporting details found during this review

1. In `casmi_exp006/core.py::aggregate`, three-view MRR correctly averages all
   five draws, but Hit@1/25 and candidate survival use only `group[0]`'s rank.
   Conditional MRR uses that first-draw membership subset. Those auxiliary
   columns are not five-draw averages. Recalculated values are saved separately
   in [draw metric review](../tables/exp006_draw_metric_review.csv); original
   MRR agrees within 1e-12 and the main comparisons/decision are unchanged.
   For example NP R1 legacy Hit@1 is .8288 across draws, versus .848 in the
   original first-draw column. The corrected conditional measure is explicitly
   an admitted identity-draw ratio, not a first-draw-selected identity mean.
2. The NP query manifest contains 1,184 rows for 250 identities, with one identity
   having 17 raw views. Broad has 1,479 rows for 256 identities, all <=16. EXP006
   read the full NP manifest without capping that one identity. EXP007 will use
   an explicit first-16 cap for every arm and rebaseline that NP case. Historical
   results remain unchanged and are not silently relabelled as capped results.

These checks used only saved exposed-cohort predictions and query metadata.
No fresh/confirmation queries were opened. Hashes and calculation definitions
are in [review provenance](../manifests/review_inputs.json).

## Next steps

1. Keep shared A as operational baseline. Preserve EXP006 as a useful negative
   reproduction result with a positive NP-local lead; it used 2.371 H100-hours
   and made no submissions.
2. Run EXP007's 2x2 evidence-channel test: additional physical-state groups in
   the encoder, additional spectra in retrieval/fragment evidence, and both.
   Keep candidates, neutral mass, ranker, fallback and merged-state metadata
   rules fixed. A constant-25-eV diagnostic separately tests one encoder confound.
3. Use exposed NP for development, then new broad development/confirmation to
   test safety. Explicitly distinguish an NP-local gain from independent NP
   validation, which we still lack. Make one locked A/challenger comparison only
   after the newly defined gates pass. Preserve EXP004's sealed confirmation.
4. If this fails, the diagnostics decide the next question: merged metadata,
   genuinely different representations or candidate generation. Do not schedule
   those studies or repeat failed mining/routing variants automatically.
