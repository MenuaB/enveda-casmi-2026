# EXP009 — learned fragmentation closes at .357

**Pretrained MassSpecGym GLACIER improved the frozen EXP008 pipeline from .341
to .357 MRR@25. Competition adaptation retained most of that gain but scored
.353, so G—not T—is the new working champion.**

| Arm | Change from B | Public MRR@25 | Versus B | Submission |
| --- | --- | ---: | ---: | ---: |
| B | Frozen EXP008 deployment | .341 | — | 56576504 |
| G | B + pretrained MSG GLACIER | **.357** | **+.016** | 56675553 |
| T | G integration + competition-adapted checkpoint | .353 | +.012 | 56672232 |

G passed the preregistered +.010 investment target. T−G was −.004 on the public
split. That small difference selects G as the measured champion but does not
establish that adaptation is universally harmful or predict the private split.

## What ran

The experiment preserved B's candidate generation, spectral retrieval,
fingerprint models, rankers, canonicalization and tail order. It rescored the
first 32 unique B candidates with GLACIER-predicted spectra at 10, 20 and 40 eV.
Predicted and observed spectra used one-to-one 0.01-Da peak matching, precursor
exclusion, square-root intensities and cosine similarity. Evidence was averaged
within acquisition state and then across states. Fixed reciprocal-rank fusion
used 75% B order and 25% learned-fragment order. No public weight sweep ran.

The official MassSpecGym checkpoint was used for G; no NIST weights were used.
Checkpoint SHA-256 is
`5a47cecca707d3abd5a49c7dbac99d100aa2a586d5d4f848f1e8e35140d7db11`.
The pinned upstream source is commit
`708148c2a8eb0c32120644436fefd2fe90cd2214`; its archive SHA-256 is
`9051b3296186fba56c76b977e2d63ba4bb4d049c3cc7e6cdd98c8e7417645a1e`.

For T, preprocessing retained 4,305 supported spectra from 2,193 identities and
produced 4,289 MAGMA trees. Actual training availability was 3,823 train and 482
validation rows from 1,949 and 244 identities. The split excluded the exposed
broad256 and NP250 cohorts and the sealed EXP004 confirmation identities. The
fit used ten epochs, LR 1e-5, effective batch 16, seed 41 and 15,105,694
trainable parameters. Best validation loss was .436903; the selected checkpoint
SHA-256 is
`851706bc3458c4a320ada2fc3529df1d2fea228bcff100b6ff4f6ba03b6bc2a2`.

## What changed

Both arms generated evidence for 12,042 shortlisted candidates across 400
visible-fixture queries, with 14,690 candidate/state requests, 44,070
energy-specific predictions and 36,043 scored views. No invalid structure
reached inference.

- G changed 387/400 final top-25 rows and six top candidates relative to B.
- T changed 388/400 final rows and six top candidates relative to B.
- G and T differed on 386/400 rows but only four top candidates. Their top-25
  candidate sets differed on 228 rows, and 52.1% of list positions matched.

The gains therefore came mainly from movements inside the ranked list rather
than wholesale replacement of B's first choice. Since GLACIER only reranked B's
first 32 candidates, EXP009 is evidence for better ranking, not recovery of
structures absent from B's catalog or shortlist.

No labeled broad/NP full-denominator B/G/T MRR was produced in this execution.
Those exposed cohorts were used for training exclusions, not reopened as a
selection gate. The visible 400-row fixture established dynamic execution,
support and output differences only; it has no labels and supplies no local
accuracy estimate. Public MRR is the experiment's accuracy evidence.

## Interpretation

G−B shows that learned graph fragmentation adds ranking information beyond the
strong two-ranker retrieval/fingerprint pipeline and its hand-built fragment
features. The result supports structure-dependent evidence for separating close
candidates. It does not isolate collision energy, instrument conditioning,
adduct conditioning, fragment generation or intensity prediction because G adds
them together.

T did not beat G under an otherwise identical inference contract. Plausible
causes include the small supported adaptation set, full-model updating,
distribution narrowing or a spectrum-prediction objective that is not aligned
with MRR. Validation loss is not ranking evidence. Do not scale this adaptation
recipe without a fresh molecule-disjoint diagnostic and a more conservative or
ranking-aware fit.

MassSpecGym pretraining overlap with hidden evaluation identities is unknown.
The host generally permits permissively released MSG-trained models, while a
later checkpoint-specific public question remained unanswered at closure. Both
scores are rounded public-split measurements, not private-score guarantees.

## Repairs and validation

G notebook versions 1 and 2 failed before useful execution on runtime
compatibility and generated-source quoting. G v3 and T v1 completed and emitted
valid distinct files, but Kaggle's code grader rejected both for host RAM. The
cause was six DataLoader workers, each caching an effectively unbounded set of
molecular graph features. G v4 and T v2 used one loader process and a bounded
512-structure cache; their scientific inputs and fusion remained unchanged.

A diagnostic also compared two baseline controls and falsely reported zero
changed rows. The corrected comparison is GLACIER output versus B and is
recorded in the v4/v2 receipts above. Owned validation passed 135 tests plus ten
subtests, including eight EXP009 tests. The repaired G output SHA-256 is
`5a0d3866028ba24b7fad07cc63d69c8b824d74b687a2fff361b068669d649754`;
T is `d9e4c5d14f36d92dfbe0aa66445205427e4b840e1d005553acdc6ef52915d677`.

## Resource and submission accounting

- Local GPU: one H100 at a time, **4.485 allocated GPU-hours** across profiling,
  negative-mining, training and failed repairs. The final T fit used 34m15s.
- CPU-only Slurm preprocessing: one failed 9m31s job and one successful 1m job.
- Kaggle: six notebook executions totaling about **3.487 GPU-hours**; four
  accepted submission attempts. Two RAM-failed attempts and two scored repairs
  exactly used the accepted-attempt cap.
- Private EXP009 storage: approximately **4.7 GiB** at closure.
- Tests: 135 passed plus ten subtests in the recorded owned-suite run; the final
  focused EXP009 repair suite passed eight tests with one skipped.
- No EXP009 jobs, monitors or submissions remain active.

## Decision

Promote G version 4 and submission 56675553 as the working public champion.
Preserve EXP008's .341 manifest and T's .353 checkpoint/result. Do not sweep the
same fusion weight or repeat the same full-model adaptation. A later phase may
test where G helps on fresh molecule-disjoint data, or revisit adaptation with
partial freezing or an objective tied directly to candidate ranking.

Exact champion provenance is in [the EXP009 manifest](../manifests/champion.json).
Large artifacts remain under
`/mnt/weka/mbedrosian/data/enveda-casmi-2026/CASMI_Experiment_009`.
