"""Materialize the frozen metadata-selected 32-query profiling interface."""
from __future__ import annotations

import json
from pathlib import Path

import pyarrow as pa
import pyarrow.parquet as pq
import pandas as pd

ROOT = Path(__file__).resolve().parents[3]
PRIVATE = Path("/mnt/weka/mbedrosian/data/enveda-casmi-2026/CASMI_Experiment_010")


def main() -> None:
    assignments = pq.read_table(PRIVATE / "splits/assignments.parquet").to_pandas()
    query = pq.read_table(PRIVATE / "splits/query_spectra.parquet").to_pandas()
    profile_ids = assignments.loc[assignments.cohort.eq("development"), "identity"].astype(str).sort_values().head(32).tolist()
    rows = query[query.identity.astype(str).isin(profile_ids)].sort_values(["identity", "view_rank", "row_index"], kind="mergesort")
    source = ROOT / "data/raw/release-9423f90ec08b941a/train.parquet"
    parquet = pq.ParquetFile(source); starts = [0]
    for i in range(parquet.num_row_groups): starts.append(starts[-1] + parquet.metadata.row_group(i).num_rows)
    parts = []
    for group in range(parquet.num_row_groups):
        chosen = rows[(rows.row_index >= starts[group]) & (rows.row_index < starts[group + 1])]
        if not len(chosen): continue
        table = parquet.read_row_group(group)
        frame = table.take(pa.array((chosen.row_index - starts[group]).astype("int64").tolist())).to_pandas()
        frame["molecule_id"] = chosen.identity.astype(str).tolist(); parts.append(frame)
    result = pd.concat(parts, ignore_index=True)
    output = PRIVATE / "profile"; output.mkdir(parents=True, exist_ok=True)
    pq.write_table(pa.Table.from_pandas(result, preserve_index=False), output / "test.parquet", compression="zstd")
    train_link = output / "train.parquet"
    if train_link.exists() or train_link.is_symlink():
        if train_link.resolve() != source.resolve():
            raise RuntimeError(f"refusing to replace unexpected profile train path: {train_link}")
    else:
        train_link.symlink_to(source)
    pd.DataFrame({"molecule_id": profile_ids, "smiles": ""}).to_csv(output / "sample_submission.csv", index=False)
    (output / "selection.json").write_text(json.dumps({"identities": profile_ids, "selection": "first 32 lexicographic frozen development identities; metadata-only"}, indent=2) + "\n")


if __name__ == "__main__": main()
