#!/usr/bin/env python3
"""Inventory local Parquet metadata; optional bounded prefix scan of columns.

This is not a representative molecule sampler or a download utility.
Only footer metadata is read unless --scan-rows is greater than zero.
"""
import argparse
import datetime as dt
import hashlib
import json
from pathlib import Path


def file_sha256(path):
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(8 * 1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def inspect(path, scan_rows=0, columns=None, hash_file=False):
    import pyarrow.parquet as pq
    path = Path(path)
    if not path.is_file():
        raise ValueError("Input must be a regular local Parquet file")
    if scan_rows < 0:
        raise ValueError("scan_rows cannot be negative")
    parquet = pq.ParquetFile(path)
    schema = parquet.schema_arrow
    if columns:
        unknown = sorted(set(columns) - set(schema.names))
        if unknown:
            raise ValueError(f"Unknown top-level columns: {unknown}")
    metadata = parquet.metadata
    groups = []
    for i in range(metadata.num_row_groups):
        group = metadata.row_group(i)
        groups.append({
            "row_group": i,
            "rows": group.num_rows,
            "uncompressed_bytes": group.total_byte_size,
            "compressed_column_bytes": sum(group.column(j).total_compressed_size
                                           for j in range(group.num_columns)),
        })
    report = {
        "timestamp_utc": dt.datetime.now(dt.timezone.utc).isoformat(),
        "file_name": path.name,
        "bytes": path.stat().st_size,
        "sha256": file_sha256(path) if hash_file else None,
        "schema": str(schema.remove_metadata()),
        "schema_sha256": hashlib.sha256(schema.remove_metadata().serialize().to_pybytes()).hexdigest(),
        "rows": metadata.num_rows,
        "row_groups": groups,
        "scan": None,
        "note": "A prefix scan is for schema/debugging only; it is not a research sample.",
    }
    if scan_rows:
        names = columns or schema.names
        nulls = {name: 0 for name in names}
        seen = 0
        # Slice Arrow batches; do not expand peak arrays into Python objects.
        for batch in parquet.iter_batches(batch_size=min(8192, scan_rows), columns=names):
            take = min(batch.num_rows, scan_rows - seen)
            batch = batch.slice(0, take)
            for i, name in enumerate(batch.schema.names):
                nulls[name] += batch.column(i).null_count
            seen += take
            if seen >= scan_rows:
                break
        report["scan"] = {"kind": "bounded_prefix_not_representative",
                          "requested_rows": scan_rows, "observed_rows": seen,
                          "columns": names, "top_level_null_counts": nulls}
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("path")
    parser.add_argument("--output", required=True)
    parser.add_argument("--scan-rows", type=int, default=0)
    parser.add_argument("--columns", nargs="+")
    parser.add_argument("--sha256", action="store_true", help="Read all file bytes to hash them")
    args = parser.parse_args()
    try:
        result = inspect(args.path, args.scan_rows, args.columns, args.sha256)
    except ImportError:
        parser.exit(2, "Install pyarrow in the project environment first.\n")
    except (ValueError, OSError) as exc:
        parser.exit(2, f"Inspection failed: {exc}\n")
    output = Path(args.output)
    if output.resolve() == Path(args.path).resolve():
        parser.error("Output must not overwrite the input Parquet file")
    output.parent.mkdir(parents=True, exist_ok=True)
    temp = output.with_name(output.name + ".tmp")
    temp.write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    temp.replace(output)
    print(json.dumps({"saved": args.output, "rows": result["rows"],
                      "row_groups": len(result["row_groups"])}))


if __name__ == "__main__":
    main()
