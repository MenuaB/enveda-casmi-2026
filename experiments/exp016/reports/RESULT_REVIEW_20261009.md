# EXP016 result review — 2026-10-09

**The fusion gate PASS (.628 HOST / .705 EXT) is invalid. A
`has_spectra` leak drives it.** The Mirror ISO results stand. The Judge
failure stands.

## The leak

`has_spectra` is a global universe column: true if a structure has spectra
anywhere in the store, **including the held-out query structure itself**.
In the C2 regime every truth is a structure with spectra (that's how it
became a query), while almost all window candidates have none. In the real
test, a class-2 answer by definition has *no* library spectra.

It enters EXP016 three ways:

1. **Prior v1 uses it as a feature** (`arm_c/prior.py`, `SOURCE_COLS`,
   model column 14). The LambdaRank training queries are training
   structures, which all have spectra, so the model learns "has spectra →
   answer". That inflates prior v1's own C2 numbers (.174/.332).
2. **The fusion shortlist is prior-v1's top 100.** Its 94.7% truth recall
   comes from that feature. Mirror then reranks a shortlist that mostly
   holds the few spectra-bearing candidates plus the truth. That explains
   the jump from standalone Mirror (.109 HOST, on a B1 shortlist) to fusion
   (.628). The fusion model also takes `prior_score` and `prior_rank01` as
   inputs.
3. **The pool universe** (`casmi_harness/harness.py::_pool_universe_mask`)
   is `has_spectra OR NP-database member`. The truth is therefore always in
   the pool, while non-NP decoys without spectra are removed. Every
   pool-universe number in EXP016 is optimistic. A smaller leak of the same
   kind: `universe.py` keeps multi-fragment entries as candidates only if
   they have spectra.

B1 (`prior_score`) does not use `has_spectra`, so the EXP015 full-universe
baselines are unaffected apart from the multi-fragment rule.

A softer, unconfirmed bias: PubChem SID counts include deposits from
spectral libraries (MassBank, GNPS, …). Structures that have public spectra
may get extra SIDs, which would make every prior look better on harness C2
than on real class 2. Worth measuring: compare SID counts for structures
with and without spectra after matching on PMID and patent counts.

## What still stands

- **ISO v1.1 (unbiased decoys):** no prior features are involved.
  - Frozen MassSpecGym GLACIER: HOST top-1 .576/.696, EXT .320/.372.
  - Fine-tuned Mirror: .612/.724 HOST, .400/.424 EXT, and it now scores
    negative mode (HOST .34/.38).
  - The gain over frozen is +.03 to +.08, so the Mirror gate failed. Both
    are still by far our strongest isomer signal.
- **Judge:** fails on the full universe even before any leak question
  (.039/.105 vs B3 .075/.251).

## Correction (small)

1. Make `has_spectra` view-relative: true only if the structure has spectra
   in that view's library or training mask. Use it for the pool universe
   and the multi-fragment candidate rule. Bump the harness to v1.2.
2. Drop `has_spectra` from prior-v1 features. Refit prior v1 and the
   fusion, then re-score Mirror on the new shortlist.
3. Report shortlist recall@100 for the corrected prior next to MRR. That's
   the real bottleneck on full ~3k–12k-candidate windows.
4. Re-run the three gates.

Estimated cost: ~10 H100-hours (Mirror scoring on new shortlists) plus CPU
for the prior and fusion refits. No new training.
