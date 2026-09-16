# Provenance contracts

Implement `manifests/experiment_ledger.jsonl` as append-only event records. Each run has a `started` and a terminal `completed`, `failed`, `blocked`, or `cancelled` event. Reconcile jobs left `started` after an interruption. The tracked ledger must contain no secrets or signed URLs.

Required fields for every run/event:

```json
{
  "run_id": "unique-id-chosen-at-start",
  "event": "started",
  "timestamp_utc": "actual-UTC-time",
  "stage": "baseline",
  "code_commit": "actual-execution-commit",
  "dirty_diff_sha256": null,
  "config_sha256": "actual-hash",
  "data_manifest_sha256": "actual-hash",
  "split_manifest_sha256": "actual-hash-or-null-if-not-applicable",
  "normalizer_version": "pinned-version-or-explicit-unresolved",
  "asset_manifest_sha256": "actual-hash-or-null",
  "seed": 20260916,
  "command": "exact-command-with-no-secrets",
  "cohort": "development-or-confirmation-or-smoke",
  "regime": "R1-or-R2-or-R3-or-not-applicable",
  "output_directory": "runs/this-run",
  "elapsed_seconds": null,
  "gpu_hours_allocated": null,
  "peak_rss_gib": null,
  "peak_gpu_memory_gib": null,
  "n_identities_attempted": null,
  "n_identities_scored": null,
  "metrics_path": null,
  "artifact_hashes": {},
  "error_summary": null
}
```

This is a schema example, not an actual run. Use JSON null for unknown/non-applicable numbers, with a reason; do not put invented zeros in resource fields. Terminal records append measured metrics/resource use. Record the environment lock hash too, if separate from the asset manifest.

## Data and split manifests

Data manifest entries include path, source identifier, access UTC, upstream version/date if exposed, bytes, SHA-256, schema hash, rows, full/sample/proxy status, correction status, and restrictions. Do not store expiring authenticated URLs.

Split manifest entries include identity normalization hash, input data hashes, selection algorithm/version, seed, strata, actual counts, cohort/disjointness checks, row-level assignment path/hash, and confirmation-frozen timestamp. Row-level assignments stay under ignored data directories; aggregate counts and their generation recipe are tracked.

## Per-query evaluation record

Store outside Git as Parquet or JSONL: query scored identity; local group/row IDs; cohort; source; view conditions; regime; method; candidate-pool version; full-pool answer membership; mass-filter membership; shortlist membership; ranked normalized identities and raw scores; answer rank; reciprocal rank; supported flag; failure stage; elapsed time. Labels and answer-membership fields belong to evaluation-only storage. The predictor input object must not contain them.

## Aggregate table contracts

- `tables/data_inventory.csv`: source, rows, valid labels, unique identities, mass/adduct/view summaries.
- `tables/overlap.csv`: source pair, intersection identities, denominators.
- `tables/ion_audit.csv`: source, adduct, n, residual statistics, precision and tolerance coverage.
- `tables/baselines.csv`: method/cohort/regime/pool, n, coverage stages, MRR, hit rates, failures, time.
- `tables/paired_comparisons.csv`: fixed cohort/method pair, n, delta, interval, corrected/worsened counts, bootstrap seed.
- `tables/model_support.csv`: model/checkpoint, condition, supported/unsupported/unknown, code/source evidence, locally executed status.

Every table has a producing run ID, code revision and input manifest, either in columns or a sidecar JSON. Add fields if needed; do not drop provenance to simplify a plot.
