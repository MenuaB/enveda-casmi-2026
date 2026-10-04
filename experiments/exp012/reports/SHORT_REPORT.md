# EXP012 — public v29 complete pipeline scores .393

**The pinned public Wang v29 complete pipeline scored .393 MRR@25, improving
the EXP009 G champion from .357 by .036. Promote EXP012 P as the working public
champion. The result is below the preregistered .400 substantial-upgrade target.**

| Arm | Public MRR@25 | Versus G | Submission |
| --- | ---: | ---: | ---: |
| EXP009 G | .357 | — | 56675553 |
| EXP012 P | **.393** | **+.036** | **56813229** |

## What ran

P is the complete pinned public v29 notebook, source SHA-256
`092249f5be321e64c418332accc0c2ace6e7721d7e9c566ef47072375ef0237f`.
It retains the two-engine candidate/ranking pipeline, public PubChem and pool
popularity priors, ICEBERG, H+-only GLACIER and the original gated reciprocal-
rank fusion. Preserved constants include top-N 60, PubChem pass-1 5,000,
popularity weights .25/.15, gate .9, relative gate 600, fusion alpha .6/k 3,
ICEBERG budget 5,400 seconds and GLACIER budget 4,000 seconds.

The deployed smoke fingerprint and 12-query truncation were removed. Deployment
repairs added exact asset routing and hashes, one full-input path, an eight-worker
cap, canonical `(molecule_id, spectrum_id)` ordering, isolated main/forward
RDKit environments, fatal subprocess/coverage checks, strict output validation
and a machine-readable receipt. None changes the source ranking formula or
scientific settings.

Kaggle notebook version 4 is the scored version. Its exact SHA-256 is
`1133d843ec5a598c69d07f4cdead7b79bb432ffd03e53acd200b72547ee0d145`;
kernel ID is 136923218 and script version is 355033530. The validated output has
400 unique rows, 3–25 identities per row, SHA-256
`1bb9552be98e6b43c6017922098df19e7d4fd4a71dfe98f94dc6f631a538db4e`.
Receipt SHA-256 is
`81836dee85f1040d01356e26401f3500b5d57e23ac3ea0f7d22398a259c70501`.

## Asset and component validation

All 216 declared files totaling 15,370,477,622 bytes matched the frozen asset
manifest. The public popularity stores were aligned to 105,875,489 PubChem-tier
rows and 710,701 pool rows. All 264 packaged GLACIER tensors matched the pinned
EXP009 MassSpecGym checkpoint. Main inference used RDKit 2026.03.3; isolated
forward inference used RDKit 2025.03.6.

The final Kaggle receipt reports:

- second engine: 400/400 complete, zero empty lists;
- PubChem channel: 400/400 complete;
- main engine/ranker: 400/400 complete, zero errors or unsupported outputs;
- public pool popularity: 400 reranked lists;
- ICEBERG: 400 inputs, 371/371 covered molecules scored, 24,402 non-null
  candidate scores and zero prediction failures;
- H+-only GLACIER: 366/366 covered molecules scored, 24,042 non-null scores and
  zero prediction/feature failures;
- gated merge and final output: 400/400 complete.

The final T4 execution took 8,686.596 seconds. Its output differs from the local
H100 rehearsal even though notebook and asset bytes are fixed: local used Torch
2.11.0+cu128 and emitted SHA
`7ec17cf7edb2ead4c40d6a62cbd08fb3186dd1e2365e939980c7c11d749af0ed`,
while Kaggle used Torch
2.10.0+cu128 and emitted the scored hash above. This is runtime reproducibility
evidence and a caveat, not a second scientific arm; the submitted notebook is
the exact locally validated version.

## Failure detection and repairs

The checks found three silent or deployment-specific hazards before scoring:

- An isolated forward environment initially exited zero with all-null scores;
  the new health gate rejected it.
- Reversing test rows changed 24/32 molecule lists. Canonical input ordering
  repaired this; the official 400-molecule interface was already canonical and
  therefore unchanged.
- Kaggle versions 1 and 2 failed before science because of mount discovery.
  Version 3 reached the forward stages but the source-pinned Docker digest
  supplied CPU-only PyTorch; ICEBERG hit its unchanged budget at 90/371 covered
  molecules and was rejected. Version 4 removed only that stale metadata pin,
  exposed CUDA, and passed every component gate. None of versions 1–3 created a
  competition submission.

## Reproduction caveats

The author-reported .415 used private popularity arrays. The currently
downloadable public source substitutes public arrays, so .393 is a reproduction
of the pinned public copy, not a claim to reconstruct the historical private
.415 artifact. The public score is rounded and does not establish private-split
performance. No labels, fitting, weight sweep, fallback arm or score-driven
retry were used.

## Resources

- Local: nine scheduler allocations totaling **9.102 one-GPU allocation-hours**
  (all but one failed one-second probe on H100) and 41.853 CPU core-hours; peak
  recorded RSS 32,936,576 KiB. The exact final rehearsal was job 310613,
  2:04:45 wall time.
- Kaggle: four notebook versions, three implementation failures and one
  successful T4 execution; **6.751 reported GPU-hours** total. Kaggle allowed
  the already-running final version to finish beyond the nominal six-hour
  weekly counter. Exactly one competition submission was created.
- Acquisition/storage: 14.315 GiB downloaded, about 24 GiB in the private
  EXP012 tree at closeout; both remain inside the declared limits.
- Tests: ten focused EXP012 tests passed before submission. Final owned-suite
  validation passed 179 tests plus ten subtests, with one skip. No jobs,
  monitors or pending submissions remain. Bare system `pytest` cannot collect
  this monorepo without its explicit package paths/importlib mode and also
  includes downloaded third-party FRIGID tests; that collection failure is
  preserved in the test manifest.

Exact accounting is in [resource_accounting.json](../manifests/resource_accounting.json)
and score provenance in [result.json](../manifests/result.json).

## Decision

Promote EXP012 P version 4 / submission 56813229 as the working public champion
at .393. Preserve EXP009 G .357 as the previous champion and independent simpler
fallback. The +.036 gain clears the strict `> .357` promotion gate but not the
.400 substantial-upgrade target. Close EXP012 here: no tuning cycle, fallback
source, corrected submission or next experiment is launched.
