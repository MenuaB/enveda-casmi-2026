# EXP007 protocol — separate additional encoder and spectral evidence

Version 1.0, 2026-09-26. Motivation: [EXP006 review](reports/EXP006_REVIEW.md).
No EXP007 arm has been scored at design time. Settings: [config](configs/exp007.yaml).

## 1. Question and frozen controls

Can extra, individually valid spectra improve NP ranking without changing the
candidate list or harming broad-source performance? Factor E changes encoder
view coverage; factor R changes direct/analogue/fragment view coverage. They are
separately switchable computational factors, not assumed statistically independent:
report both main effects and the interaction. No model fitting, new checkpoint,
catalog expansion, mass-window change, learned routing or threshold search.

Freeze EXP003 shared A and s2 model hashes, 25-feature schema, reference assets,
normalization and deterministic candidate tie order. Shared A is E00. The four
arms share each query's candidate IDs/order, source filtering, 10/30-ppm fallback,
baseline neutral mass and unsupported-query behavior **exactly**. A mismatch is
an integrity failure, not an accuracy improvement. Do not use answer identities,
formulas, labels, R1/R2 labels or source-specific answer flags at inference.

## 2. Inputs, groups and exact factor definitions

Sort provided rows by inherited stable view order and cap at 16 raw rows before
any arm-specific work. Use the shared `usable_views` function to define the
baseline anchor, anchor group and neutral mass M0. Do not alter the anchor-group
rows or median even when an extra view has a better mass estimate. If shared
inference is unsupported or has an empty candidate list, all arms retain that
outcome; this experiment does not test rescuing unsupported queries.

For supplemental views outside the baseline anchor group, require individual
validity under the shared adduct/polarity/spectrum checks and a positive finite
metadata-derived neutral mass within **10 ppm of M0**, using denominator M0.
This is a fixed consistency screen, not an answer-based mass check. Preserve
aligned metadata. Partition accepted views by exact adduct, normalized polarity
and the same stripped instrument string as the shared provider. The original
anchor group is retained intact. Log why extra rows/groups are rejected.

| Arm | Encoder input (E) | Retrieval/fragment input (R) |
| --- | --- | --- |
| E00 | Baseline anchor group | Baseline anchor group |
| E10 | All accepted groups, processed separately | Baseline anchor group |
| E01 | Baseline anchor group | All accepted views, separately |
| E11 | All accepted groups, processed separately | All accepted views, separately |

**E on:** for each physical-state group, apply the existing shared encoder
preprocessing. Compute its current shared group logit vector:
`z_g = (mean(per-view logits) + within-group merged-spectrum logits) / 2`.
Use that group's own adduct, polarity, instrument, median precursor and median
collision energy (shared parsing/default 25 only if unavailable). Never merge
raw peaks across groups or assign one group's ion metadata to another. Average
the surviving group vectors with **equal weight per group**, no learned weights.
Discard encoder-empty supplemental groups, retaining baseline support behavior.
If no supplemental group survives, return the baseline logit vector unchanged.
Use anchor-first then lexicographically ordered group keys for deterministic sums.

**R on:** pass each accepted spectrum separately to the existing reference
retrieval, with **M0 unchanged** and the exact same reference exclusions and
representative-selection rule. Direct evidence remains the per-candidate maximum
over query spectra. Analogue evidence remains the per-reference-identity maximum
over query spectra, followed by the original global top-80, stable ties and
power-three feature construction. Do not take 80 neighbours separately per group
and concatenate them. This expands query evidence only; reference compatibility
rules are unchanged. Fragment evidence is the maximum over individual spectra,
using each spectrum's own discrete +1/−1 polarity, never average polarity.
Recompute complete candidate-relative features. No extra valid view means an
exact return to baseline evidence. E affects columns 15–20 only; R affects
0–13 and 21–24 only (zero-based); log-candidate-count column 14 is fixed.

**D_CE25, non-selectable diagnostic:** on the exposed cohorts only, run E00 with
the merged anchor-group collision-energy input fixed to 25 eV. Keep per-view
energy, all views, polarity, mass, candidates and other channels unchanged.
This isolates a confound in EXP006; it is not an invitation to sweep energies.
Run all-view only; do not choose it for confirmation or deployment in EXP007.

## 3. Cohorts, count policies and provenance

First evaluate all four arms on the existing 256 broad and 250 NP exposed
identities under their original EXP004 reference exclusion contracts. NP has no
overlap with known project-training identity assignments but was previously
inspected; exposure in the public rank-training archive and encoder remains
unknown. Apply the explicit cap16 uniformly and recompute
E00 where needed: one historical NP identity had 17 raw views. Reproduce all
unaffected baseline cases, and save the cap-only delta separately. Do not compare
a capped challenger against an uncapped control.

For these retrospective cohorts, retain the historical five three-view draws
where all their rows survive cap16; regenerate only affected draws by the same
historical hash rule restricted to the capped pool, preserving the anchor.
Record the changed draw manifest before scoring. For fresh cohorts, use seed
20260926 and a new namespace, preserve the all-view anchor and sample up to two
other raw rows without replacement, restoring original order before processing.
All arms use the same selected rows for each draw. M0/candidates can differ
between count policies; they must be identical **between arms within a draw**.

If retrospective gates pass, sample **256 new broad development** and **512 new
broad confirmation** identities by metadata only, using the nine-source quota
algorithm of EXP004 with a new hash namespace. Exclude every prior inspected,
evaluated, manually profiled or project-fit identity, all NP identities and all
EXP004 sealed confirmation identities. Freeze both new assignments before fresh
outcomes. No sampling by candidate survival or predicted benefit. Reading old
sealed keys for exclusion is allowed; never hydrate them as queries.

Fresh R1 excludes query-source and content copies plus old EXP004 sealed
identities. Fresh R2 also excludes both fresh cohorts and all old EXP004 broad
development/NP identities from every reference channel. Preserve candidate-source
eligibility separately. Never reuse a cache with different exclusions or view
content; include input/pool/provider/model/reference/grouping/config hashes.

All-view under cap16 is primary and matches deployment. Five up-to-three-view
draws are required robustness checks in both regimes. Recompute all relevant
channels per distinct input set, reusing only verified exact duplicates. Neither
five draws nor two regimes create additional independent molecules.

## 4. Measurements and gates

Freeze the protocol, resolved assets, cohort/draw manifests and implementation
before new outcomes. E00 must reproduce before claims about challengers. Report
full-cohort MRR@25, mean-draw Hit@1/25 and candidate survival; conditional MRR is
`sum(RR over identity-draws) / sum(admission over identity-draws)`. Include all
unsupported/absent cases with zero RR. Do not reuse EXP006's first-draw auxiliary
aggregation. Bootstrap 5,000 paired identities, seed 20260926, averaging draws
within identity first; use two-sided percentile 95% intervals.

Report E main effect `((E10−E00)+(E11−E01))/2`, R main effect
`((E01−E00)+(E11−E10))/2`, interaction `E11−E10−E01+E00`, and each simple
contrast. All development/NP intervals are descriptive, not fresh efficacy tests.
Report metadata-defined strata: no extra group, instrument-only difference,
adduct difference, polarity difference (flags may overlap), rejected mass
inconsistency, retained counts and source; minimum descriptive stratum size 30.
On no-extra-evidence cases, assert exact E00 behavior for the corresponding factor.

**Retrospective eligibility, each challenger versus E00:** NP all-view R2 gain
>=.015; NP all-view R1 loss <=.005; NP three-view R2 delta >=0 and R1 loss
<=.005; broad losses <=.005 in each regime and count policy. Require exact
candidate invariance and full integrity. If none passes, finish diagnostics and
stop; do not open fresh cohorts or promote D_CE25. Save all factorial results
even if no arm qualifies.

**Fresh development:** evaluate E00 and retrospective survivors only on all 256
new identities. Each regime/count-policy point loss must be <=.005. Require
matched median end-to-end runtime <=2.0 times E00 and both deployments fitting
the platform/runtime budget. Among eligible survivors select the largest
retrospective NP all-view R2 gain; within .002 prefer E10, then E01, then E11.
This explicitly optimizes exposed NP development subject to fresh broad safety;
it is not independent NP confirmation. Freeze one selection and all model/code/
grouping/deployment hashes; no refit or fallback selection after this point.

**Fresh confirmation:** score only E00 and the selected arm, once on 512 new
identities. Both all-view R1 and R2 paired 95% lower bounds must be >−.010,
and each three-view point loss must be <=.010. Both noninferiority requirements
must pass together. Report effect sizes even when the test is inconclusive.
Require runtime and all integrity checks again. This confirms broad safety,
not superiority or fresh NP efficacy. A failed gate ends submission eligibility.

**Deployment:** after all gates, freeze both all-view E00/selected private
bundles before any new public score. Verify dynamic new-ID/variable-count/
changed-content handling and exact local/private-notebook output parity, then
submit the two locked arms and monitor actual numeric scores. No historical L
replay or new ensemble is involved. No edits based on the first public score.
The public comparison is an empirical transfer check; hidden labels cannot
provide mechanism attribution or a fresh NP-specific confidence interval.

## 5. Resources, stopping and outputs

Ceilings: one H100, 8 local GPU-hours, 32 summed scheduled job-wall-hours,
eight aggregate CPU workers, 48 GiB/job, 25 GiB incremental disk, 2 GiB downloads.
No A6000. Profile 64 exposed queries before large runs. Exploit the factorial:
compute two encoder variants and two spectral-evidence variants, then construct
four feature matrices; do not run four unrelated complete pipelines.

The fixed core includes D_CE25 all-view diagnostics and all prescribed cohort/
count checks conditional on earlier gates. If it cannot fit, finish independent
audits and state the measured constraint; no post-outcome cohort reduction or
budget expansion. Optional detailed per-peak analyses can be omitted.

Kaggle caps: two scored arms, at most four accepted attempts total/two per arm,
retry only a verified unscored execution failure; four non-submitting private
notebook runs and six aggregate GPU-hours. No public asset publication, purchases,
new accounts/terms, remote push or submissions outside this comparison.

Deliver full/short reports, paired/factorial/count/stratum/runtime tables,
integrity/group/draw/exposure/selection manifests, receipts and resource totals;
update shared community memory and commit locally. If no arm qualifies, keep
shared A and report which hypothesis failed without launching another study.
