# EXP010 correction v1

Authorized 2026-10-01 after the review in `../reports/RESULT_REVIEW_20261001.md`.
This is a bounded correction, not a new scientific sweep.  It preserves the
original C `.285` submission, model, receipts, and caches under the original
artifact root.

The corrected work writes only under
`/mnt/weka/mbedrosian/data/enveda-casmi-2026/CASMI_Experiment_010/correction_v1`
and records manifests in this directory.  Corrected changes are: G-slot score
assignment, query-specific R1/R2 reference masks, and the frozen parent's
combined/deduplicated/sorted polarity analogue aggregation.

Execution order: replay the original checkpoint on corrected exposed diagnostics;
then, because reference-dependent training features changed, make one fresh,
disjoint split and fit once using the unchanged feature schema and hyperparameters.
Freeze the selected prefix before its new confirmation, package one private,
internet-disabled C deployment, submit once, and monitor to a terminal state.

Added local compute is capped at 16 summed H100-hours.  Existing accounted use
is 10.53 H100-hours; all correction job elapsed GPU time is added to the ledger.
No public B/G resubmission and no scientific parameter or feature sweep are
permitted.  Preserve EXP009 G `.357`; promote only if corrected C scores higher.
