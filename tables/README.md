# Aggregate-table provenance

Audit aggregate tables in this directory were emitted by corrected full audit `audit-20260916T164313Z-4bffd754` unless a table says otherwise.

`identity_alignment.csv` and `identity_alignment_examples.csv` are retained immutable pre-validation emissions. They did not resolve the release auxiliary `inchikey14` field and must not be used to estimate identity agreement.
The authoritative all-row identity-alignment result is `manifests/audit_validation_manifest.json`, immutable validation `manifests/audit_validations/audit-validation-e3ea00987d0c19b9-47fb467601a4d5bb.json`, and the status/decision/source logs: 2,468,267 matches and 71,341 mismatches among 2,539,608 validly normalized labelled rows.

All raw and row-level artifacts referenced by these aggregates remain in the private Weka project data root and are intentionally not committed.
