"""Materialize the frozen EXP009 rows in the upstream GLACIER data format."""

from __future__ import annotations

import json
from pathlib import Path

import h5py
import numpy as np
import pandas as pd
import pyarrow.parquet as pq

ROOT = Path(__file__).resolve().parents[3]
PRIVATE = Path("/mnt/weka/mbedrosian/data/enveda-casmi-2026/CASMI_Experiment_009")
SPLIT = PRIVATE / "adaptation/split_rows.parquet"
TRAIN = ROOT / "data/raw/release-9423f90ec08b941a/train.parquet"
OUTPUT = PRIVATE / "adaptation/upstream"
SUPPORTED_ADDUCTS = frozenset({
    "[M+H]+", "[M-H]-", "[M+Na]+", "[M+NH4]+", "[M+K]+", "[M]+", "[M+Cl]-",
})


def selected_rows() -> pd.DataFrame:
    split = pq.read_table(SPLIT).to_pandas().sort_values("row_index", kind="mergesort")
    parquet = pq.ParquetFile(TRAIN)
    starts = np.cumsum([0] + [parquet.metadata.row_group(i).num_rows
                              for i in range(parquet.num_row_groups)])
    chunks = []
    columns = ["molecular_formula", "precursor_mz", "ms2_mzs",
               "ms2_normalized_intensities"]
    for group in range(parquet.num_row_groups):
        chosen = split[(split.row_index >= starts[group]) & (split.row_index < starts[group + 1])]
        if chosen.empty:
            continue
        table = parquet.read_row_group(group, columns=columns)
        local = np.asarray(chosen.row_index - starts[group], dtype=np.int64)
        raw = table.take(local).to_pandas()
        raw.index = chosen.index
        chunks.append(chosen.join(raw))
    combined = pd.concat(chunks).sort_values("row_index", kind="mergesort")
    assert len(combined) == len(split)
    assert combined.spec.is_unique
    return combined


def spectrum_text(row) -> str:
    masses = np.asarray(row.ms2_mzs, dtype=float)
    intensities = np.asarray(row.ms2_normalized_intensities, dtype=float)
    valid = np.isfinite(masses) & np.isfinite(intensities) & (intensities > 0)
    peaks = "\n".join(f"{mass:.8f} {intensity:.8g}"
                      for mass, intensity in zip(masses[valid], intensities[valid]))
    return (
        f">compound {row.spec}\n"
        f">parentmass {float(row.precursor_mz):.8f}\n"
        f">ionization {row.adduct}\n"
        f">instrumentation {row.instrument_family}\n\n"
        f">collision {float(row.energy):g} eV\n{peaks}\n"
    )


def main() -> None:
    labels_path = OUTPUT / "labels.tsv"
    spectra_path = OUTPUT / "spec_files.hdf5"
    split_path = OUTPUT / "splits/split.tsv"
    manifest_path = ROOT / "experiments/exp009/manifests/adaptation_upstream.json"
    for path in (labels_path, spectra_path, split_path, manifest_path):
        if path.exists():
            raise FileExistsError(f"Frozen preprocessing output already exists: {path}")
    frozen_rows = selected_rows()
    rows = frozen_rows[frozen_rows.adduct.isin(SUPPORTED_ADDUCTS)].copy()
    OUTPUT.mkdir(parents=True, exist_ok=True)
    split_path.parent.mkdir(parents=True, exist_ok=True)
    labels = rows.rename(columns={
        "adduct": "ionization",
        "instrument_family": "instrument",
        "molecular_formula": "formula",
        "precursor_mz": "precursor",
    })[["spec", "smiles", "formula", "ionization", "precursor", "instrument"]].copy()
    labels["collision_energies"] = rows.energy.map(lambda value: f"[{float(value):g}]")
    labels.to_csv(labels_path, sep="\t", index=False)
    upstream_folds = rows.fold.replace({"validation": "val"})
    pd.DataFrame({"spec": rows.spec, "fold_0": upstream_folds}).to_csv(
        split_path, sep="\t", index=False
    )
    text_type = h5py.string_dtype(encoding="utf-8")
    with h5py.File(spectra_path, "w") as output:
        for row in rows.itertuples():
            dataset = output.create_dataset(f"{row.spec}.ms", (1,), dtype=text_type, compression="gzip")
            dataset[0] = spectrum_text(row)
    manifest = {
        "rows": len(rows),
        "identities": int(rows.identity.nunique()),
        "fold_rows": {key: int(value) for key, value in rows.fold.value_counts().items()},
        "energy_units": sorted(rows.energy_units.unique().tolist()),
        "instruments": {key: int(value) for key, value in rows.instrument_family.value_counts().items()},
        "adducts": {key: int(value) for key, value in rows.adduct.value_counts().items()},
        "source_row_index_min_max": [int(rows.row_index.min()), int(rows.row_index.max())],
        "unsupported_rows_excluded": int(len(frozen_rows) - len(rows)),
        "unsupported_adducts": {
            key: int(value) for key, value in
            frozen_rows.loc[~frozen_rows.adduct.isin(SUPPORTED_ADDUCTS), "adduct"].value_counts().items()
        },
    }
    manifest_path.write_text(json.dumps(manifest, indent=2) + "\n")
    print(json.dumps(manifest, indent=2))


if __name__ == "__main__":
    main()
