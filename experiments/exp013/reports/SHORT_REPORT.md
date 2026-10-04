# EXP013 — exhaustive PubChem retrieval validated locally, unscored

**EXP013 completed its local scientific and deployment work, but neither paired
output received a Kaggle score. Retain EXP012 P `.393` (submission 56813229) as
champion.** The exhaustive worker is correct and changes retrieval under weak
library routing, but the permitted Kaggle implementation repair failed before
forward inference and no competition submission was created.

## Result

| Arm | Public score | Submission | Decision |
| --- | ---: | ---: | --- |
| EXP012 P | **.393** | 56813229 | retain champion |
| EXP013 P-control | unavailable | none | release failed before submission |
| EXP013 E | unavailable | none | release failed before submission |

No numeric P/E comparison exists, so E cannot satisfy the promotion rule. This
is an unscored deployment closure, not evidence that exhaustive retrieval hurts
or helps hidden accuracy. The `.410` investment target was not evaluated.

## What was validated locally

The final notebook SHA-256 is
`0c8deeef442b9f111796538debba94b97e65237a5fcab04596153f2e553835ea`.
It preserves the pinned EXP012 parent, the 10-ppm window, S0 top-5,000 union
top-200 popularity, S0 full-score mean/std, `.25` PubChem popularity, `.15`
pool popularity, `.9` library protection, relative gate 600, fusion weights,
models and forward budgets. It adds no row cap, retraining, prior, mass widening,
catalog, MIST or blend search.

The independent all-weak 16-query smoke plus 16 largest-window stress profile
enumerated 673,839 rows. It full-scored 673,833, including 511,585 outside S0;
six native fingerprint failures were explicit and calibration never failed.
Twelve of 32 external top-25 lists changed and 40 new identities entered. The
CPU worker took 122.777 seconds wall and 812 child CPU-seconds. These are
retrieval/cost observations, not accuracy claims.

The labelled test-only `.899`/`.900` replay proved routing and protection:

- 16 `.899` weak rows changed only in E; all 16 `.900` rows remained exact P;
- seven weak external lists changed and 20 identities entered;
- E changed 16 final rows and one top-1, with zero gate switches;
- additional ICEBERG/GLACIER stages returned 350/300 non-null scores;
- P remained byte-identical to the protected smoke at SHA-256
  `7c688809e45370585adb5bf25f840dcac906920f99371e79e39160636c77bda9`.

The final exact 400-query rehearsal (job 311164) completed in 3,736.623 seconds
on one H100. All 400 rows were genuinely protected, so P/E were correctly
identical at SHA-256
`4bd117d3e78fc015e8eaf018f0bdb7458b5b9c81f2cc09e98751a723ca367d08`.
ICEBERG scored 371/371 supported molecules with 24,419 non-null scores and zero
prediction failures; H+-only GLACIER returned 24,055 non-null scores. Main
inference used RDKit 2026.03.3 and isolated forward inference RDKit 2025.03.6.

## Kaggle terminal failures

The supported SaveKernel route accepted the requested private T4 package even
though the nominal quota was already exceeded. Both executions used kernel
`137033730`; neither created a competition submission.

Version 1 ran the parent work for 7,805.684 charged GPU-seconds, then failed
closed because Kaggle's base image had moved to Python 3.13 while the frozen
forward bundle supplied only an RDKit 2025.03.6 `cp312` wheel. ICEBERG and
GLACIER returned explicit unhealthy metadata rather than silently disappearing.

The one permitted implementation repair supplied the same RDKit 2025.03.6 as
an official `cp313` wheel, locally hash/import-tested it, mounted a private
dependency dataset and produced notebook version 2. Kaggle accepted that dataset
source, but mounted it outside the notebook's hard-coded owner/path glob. After
6,671.397 charged GPU-seconds the notebook failed closed with
`EXP013 CPython 3.13 forward RDKit wheel mismatch: []`. The repair allowance was
then exhausted. A broader mount-discovery edit and third version would be a
second implementation repair, so it was not attempted.

## Resources and tests

- Local: 14 accounted jobs, **3.4708 H100 allocation-hours**, **12.5895 actual
  CPU-hours**, peak RSS 35,181,476 KiB; at most one GPU and eight code workers.
- Kaggle release execution: two failed versions, **14,477.081 seconds / 4.0214
  GPU-hours**. Routine Kaggle rehearsal and hidden-scoring hours were both zero.
- New download: one 36,117,945-byte RDKit ABI wheel (0.0336 GiB). Private EXP013
  tree: 7.138 GiB. All are below their caps.
- Tests: 17 focused tests; final owned suite **196 passed, one skipped, ten
  subtests passed**.

Exact accounting is in `manifests/resource_accounting.json`; terminal platform
evidence is in `kaggle_v1_failure.json`, `kaggle_v2_failure.json` and
`live_pair.json`.

## Decision

Retain EXP012 P `.393` as champion and EXP009 G `.357` as the simpler historical
fallback. Close EXP013 without a scientific score or claim about hidden
accuracy. The useful evidence is narrower: exhaustive enumeration is feasible,
complete under native support, and materially changes weak-route retrieval; the
paired public effect remains unknown. Do not start EXP014 or another tuning
cycle from this result.
