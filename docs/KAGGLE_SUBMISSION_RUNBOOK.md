# Kaggle Code Competition submission runbook

## Current compute policy — 2026-10-04

User instruction supersedes the historical full-GPU-commit workflow below:
all development, dependency/mount checks, profiling, full inference rehearsals
and repairs run on our own GPUs/CPUs. No routine Kaggle GPU rehearsal.
Kaggle remains necessary for the hidden code-competition run; local visible
predictions cannot replace it. Minimize required version-creation execution.
Verify current supported save/submit behavior and accelerator assignment before
using a quota-saving route. The installed `kernels_push` calls SaveKernel and
has no exposed no-run argument; do not pretend it is a no-execution upload.
Quick Save is not a verified GPU-preserving solution. A CPU-saved version is
not evidence that the scoring version will have CUDA.

Notebook quota and hidden scoring are distinct. Exhausted notebook quota does
not establish that a new GPU-backed version can or cannot be submitted. Record
the actual release-stage error if blocked; never idle local research until a
quota reset. Do not use scientific submissions as infrastructure probes.

The historical commands below document previously successful runs, not a
requirement to repeat full visible inference on Kaggle for every experiment.

Recorded state at the dfda278 handoff: menoobedrosian/exp001-public-analogue-reproduction has completed v2/v4/v5 submissions. Current local files are v5 (no analogue); full v2 is preserved at ec84871. This state was not re-fetched during the evidence review.

Exact commands after interactive Kaggle login:

.venv/bin/kaggle kernels push -p kaggle_submission --accelerator GPU -t 32400
.venv/bin/kaggle kernels status menoobedrosian/exp001-public-analogue-reproduction
.venv/bin/kaggle kernels logs menoobedrosian/exp001-public-analogue-reproduction

This is a Kaggle Code Competition: the committed notebook reads hidden test data and writes submission.csv. Completion does not submit it; explicitly submit the exact completed kernel version and verify the competition submission ID. Direct file-only uploads are invalid.

Repairs: removed inherited foreign notebook id_no 134523031; replaced the mutable 31-feature author ranker input with private immutable dataset menoobedrosian/casmi-exp001-ranker-features-v1 version 1. Its verified rank_train.npz has 142762 rows x 25 columns and SHA-256 f90adc996857698b54219fba0979ac6a32b63b63926bbbd64088efe37f57f04d. No feature padding was used.

Submitted solution: author-derived public analogue-retrieval baseline reproduction, not a new local model. It converts precursor/adduct to neutral mass, retrieves public-train plus COCONUT candidates in a 10 ppm window (30 ppm fallback), scores direct and mass-shifted analog spectral similarity, applies supplied spectrum-to-fingerprint and optional RDKit fragmentation evidence, then fits HistGradientBoostingClassifier on supplied public 25-feature simulations to rank up to 25 SMILES per molecule.

We did not train a new reranker, generator, or fingerprint model. Any leaderboard score is a public-baseline compatibility result, not evidence of our own model development.

Actual submission: ID 56300153, created 2026-09-17T08:45:12Z from notebook version 2; status was PENDING when recorded.

## Required minimal workflow

1. Commit the exact notebook and metadata.
2. Run exactly one notebook version with: .venv/bin/kaggle kernels push -p kaggle_submission --accelerator GPU -t 32400.
3. Confirm that version reaches COMPLETE and that its output contains submission.csv.
4. Submit that exact output with: .venv/bin/kaggle competitions submit COMPETITION -f submission.csv -k NOTEBOOK_SLUG -v VERSION -m MESSAGE.
5. Confirm the submission ID and score using: .venv/bin/kaggle competitions submissions COMPETITION.

Do not use a direct file-only submission for this Code Competition. Do not call a notebook run a submission. Do not launch probe notebooks, new versions, or repeated submissions unless a concrete failure requires a repair or the experiment plan explicitly calls for a new comparison.

## Iteration-speed rule

Measured version-2 timing: 3,328 seconds total. Static pool setup ended at about 323 seconds; ranking the 400 hidden molecules consumed about 3,020 seconds. The supplied fingerprint model logged CPU execution, and mass-shifted analogue search is the dominant cost.

Before further leaderboard variants, cache immutable candidate fingerprints, masses, keys, and the representative reference-spectrum index as Kaggle input datasets. This can remove repeated setup but is expected to save only minutes. The high-value optimization target is the analogue-search loop: profile it, parallelize/vectorize only with output-equivalence checks, and compare the resulting submission.csv byte-for-byte or rank-for-rank on a fixed local fixture before using it on Kaggle. Do not change ranking logic merely to reduce runtime.

Do not consume leaderboard submissions for infrastructure checks. Build and verify the accelerated notebook locally or in a non-submitting Kaggle run first; use a competition submission only for a pre-registered scientific comparison.


## Superseding correction

A completed notebook does not automatically submit. Use the kernel/version competition-submit command documented in `docs/EXP001_HANDOFF_20260917.md`, then confirm an ID in the submission list.
