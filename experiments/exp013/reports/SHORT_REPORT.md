# EXP013 — exhaustive PubChem retrieval ties the control at .393

**EXP013 is complete. P-control and exhaustive challenger E both scored `.393`.
E did not beat either its contemporaneous control or archived EXP012 P `.393`,
so EXP012 remains champion.** No further tuning cycle or EXP014 was started.

## Result

| Arm | Public score | Submission | Decision |
| --- | ---: | ---: | --- |
| EXP012 P | **.393** | 56813229 | retain champion |
| EXP013 P-control | .393 | 56856390 | contemporaneous control |
| EXP013 E | .393 | 56839183 | no promotion |

The measured E-minus-control difference is zero at leaderboard precision. The
`.410` investment target was not reached. Equal scores do not prove hidden
ranked outputs were byte-identical, but they provide no measured benefit from
exhaustive retrieval under this frozen pipeline.

## Scientific contract and retrieval evidence

Scientific notebook SHA-256
`ae501819c0b72d1352dbb2c532ea79720b13324ae161be6e888388491507795a`
preserved EXP012's 10-ppm mass window, original S0, S0 full-score mean/std,
popularity weights, `.9` library protection, gate thresholds, fusion, models and
forward budgets. E alone expanded weak-library PubChem candidates to every
native-full-fingerprint-supported structure in the same window. There was no
retraining, mass widening, new catalog, prior, MIST or blend search.

The independent 16-query smoke plus 16 largest-window stress profile enumerated
673,839 rows and full-scored 673,833, including 511,585 outside S0. Six native
fingerprint failures were explicit and calibration never failed. Twelve of 32
external top-25 lists changed and 40 identities entered. The worker took
122.777 seconds wall and 812 child CPU-seconds. These are retrieval and cost
measurements, not accuracy claims.

The clearly labelled test-only `.899`/`.900` counterfactual exercised the weak
route: all 16 weak rows changed only in E, all 16 protected rows remained exact,
seven external lists changed, 20 identities entered, and additional
ICEBERG/GLACIER stages returned 350/300 non-null scores. It was never deployed
and supplies no accuracy result.

## Full rehearsals and component health

Exact scientific rehearsal job 311433 completed in 4,394.039 seconds on one
H100. All 400 visible fixture queries were genuinely protected, so P/E correctly
matched at SHA-256 `296f2f02...47a658`. ICEBERG and H+-only GLACIER were healthy,
with isolated RDKit 2025.03.6 beside main RDKit 2026.03.3.

Kaggle challenger version 4 completed on a T4 with all 216 frozen assets
verified. ICEBERG scored 371/371 supported molecules with 24,402 non-null scores;
GLACIER scored 366/366 with 24,042 non-null scores. No component silently
disappeared. The visible-fixture P/E outputs matched at SHA-256
`1bb9552b...538db4e`.

## Submission-route caveat

Kaggle rejected `submission_parent_control.csv` because this competition only
accepts the literal filename `submission.csv`. Therefore the two scientific
outputs could not both be scored from one kernel version. E used challenger
version 4. P-control used a packaging-only twin, notebook SHA-256
`f15716d2a79df5ad4d54706507bb264f68a7c4721591893c556a00ca3632c293`,
which pins the same scientific notebook, preserves both frozen outputs and
aliases P-control to `submission.csv`.

Control version 1 then failed closed when the public popularity dataset changed
after E's version was created. Version 2 used a private immutable snapshot of
the exact frozen bytes; its exact local rehearsal job 311882 and Kaggle receipt
both passed. This is a platform-required packaging deviation from the planned
same-version submission contract, not a scientific change. It is retained as a
caveat rather than presented as exact one-version pairing.

## Resources and validation

- Local: **8.3247 H100 allocation-hours**, **32.0292 actual CPU-hours**, at most
  one GPU and eight workers; apparent private tree 15.8943 GiB.
- Kaggle version creation: six versions, **40,532.738 seconds / 11.2591 T4
  hours**; four implementation/dependency failures and two complete versions.
  Routine Kaggle rehearsal remained zero.
- Approximate hidden-scoring wall: **8.697 hours combined**, below the 16-hour
  ceiling. Two scientific submissions were used and no score-based retry ran.
- New download: one 36,117,945-byte RDKit wheel (0.0336 GiB); no new catalog or
  model. The pinned popularity snapshot reused frozen local bytes via hardlinks.
- Final tests: **18 focused passed**; owned suite **197 passed, one skipped and
  ten subtests passed**.

Exact accounting and terminal receipts are in `manifests/`.

## Decision

Retain EXP012 P `.393` as champion and EXP009 G `.357` as the simpler historical
fallback. Close the tested limitation: exhaustive same-window full-fingerprint
retrieval is feasible and changes weak-route candidate lists, but it produced no
measured public improvement over the frozen parent. Do not promote E, claim the
target was reached, or start another tuning cycle from this result.
