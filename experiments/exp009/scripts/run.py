"""Small resumable stage interface for EXP009 manifests and validation."""

from __future__ import annotations

import argparse
import hashlib
import json
import math
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
EXP = ROOT / "experiments/exp009"
PRIVATE = Path("/mnt/weka/mbedrosian/data/enveda-casmi-2026/CASMI_Experiment_009")


def digest(path: Path) -> str:
    block = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            block.update(chunk)
    return block.hexdigest()


def write_json(path: Path, value: object) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_suffix(path.suffix + ".tmp")
    temporary.write_text(json.dumps(value, indent=2) + "\n")
    temporary.replace(path)


def acquire() -> None:
    source = PRIVATE / "sources/ms-pred.tar.gz"
    checkpoint_zip = PRIVATE / "models/GLACIER_checkpoint.zip"
    files = [source, checkpoint_zip]
    missing = [str(path) for path in files if not path.is_file()]
    if missing:
        raise SystemExit(f"acquisition incomplete: {missing}")
    extracted = sorted((PRIVATE / "models/msg_glacier").rglob("*"))
    extracted = [path for path in extracted if path.is_file()]
    if not extracted:
        raise SystemExit("checkpoint archive has not been extracted")
    receipt = {
        "stage": "acquire",
        "completed_utc": datetime.now(timezone.utc).isoformat(),
        "source_commit": "708148c2a8eb0c32120644436fefd2fe90cd2214",
        "source_archive": {"path": str(source), "sha256": digest(source), "bytes": source.stat().st_size},
        "checkpoint_archive": {
            "path": str(checkpoint_zip), "sha256": digest(checkpoint_zip), "bytes": checkpoint_zip.stat().st_size,
            "provenance": "official README MassSpecGym GLACIER Dropbox folder",
        },
        "checkpoint_files": [
            {"path": str(path), "sha256": digest(path), "bytes": path.stat().st_size} for path in extracted
        ],
    }
    write_json(EXP / "manifests/acquire.json", receipt)
    print(json.dumps(receipt, indent=2))


def _hash_fraction(identity: str) -> float:
    value = hashlib.sha256(f"41:{identity}".encode()).digest()
    return int.from_bytes(value, "big") / 2**256


def _instrument_family(value: object) -> str | None:
    text = str(value or "").lower()
    if "timstof" in text or "tof" in text:
        return "QTOF"
    if "orbitrap" in text or "exactive" in text:
        return "Orbitrap"
    if "qft" in text or "itft" in text or "hybrid ft" in text:
        return "IT-FT"
    return None


def freeze_split() -> None:
    import numpy as np
    import pandas as pd
    import pyarrow as pa
    import pyarrow.parquet as pq

    train_path = ROOT / "data/raw/release-9423f90ec08b941a/train.parquet"
    metadata_path = Path(
        "/mnt/weka/mbedrosian/data/enveda-casmi-2026/CASMI_Experiment_001/processed/"
        "audit-9423f90ec08b941a-e3ea00987d0c19b9/row_metadata.parquet"
    )
    broad_path = Path("/mnt/weka/mbedrosian/data/enveda-casmi-2026/CASMI_Experiment_004/splits/assignments.parquet")
    np_path = Path("/mnt/weka/mbedrosian/data/enveda-casmi-2026/CASMI_Experiment_004/wrapup/np_assignments.parquet")
    exclusions: set[str] = set()
    broad = pq.read_table(broad_path, columns=["identity", "cohort"]).to_pandas()
    exclusions.update(broad.loc[broad.cohort == "development", "identity"].astype(str))
    exclusions.update(broad.loc[broad.cohort == "confirmation", "identity"].astype(str))
    np_rows = pq.read_table(np_path, columns=["identity", "cohort"]).to_pandas()
    exclusions.update(np_rows.loc[np_rows.cohort == "development", "identity"].astype(str))

    meta = pq.read_table(
        metadata_path, columns=["row_index", "identity", "adduct", "instrument", "peak_count"]
    ).to_pandas()
    raw = pq.read_table(
        train_path,
        columns=[
            "normalized_smiles", "collision_energy_ev", "collision_energy_orig_units",
            "ionization_mode", "instrument_type", "adduct",
        ],
    ).to_pandas()
    if len(meta) != len(raw) or not (meta.row_index.to_numpy() == range(len(meta))).all():
        raise RuntimeError("audited metadata no longer aligns with the pinned training release")
    meta["smiles"] = raw.normalized_smiles
    meta["energy_units"] = raw.collision_energy_orig_units
    meta["energy_values"] = raw.collision_energy_ev
    meta["instrument_family"] = raw.instrument_type.map(_instrument_family)
    meta["energy"] = meta.energy_values.map(
        lambda value: float(value[0])
        if isinstance(value, (list, tuple, np.ndarray)) and len(value) == 1 and math.isfinite(float(value[0]))
        else np.nan
    )
    eligible = meta[
        ~meta.identity.astype(str).isin(exclusions)
        & meta.instrument_family.notna()
        & (meta.energy_units == "eV")
        & meta.energy.notna()
        & meta.smiles.notna()
    ].copy()
    eligible["hash"] = eligible.identity.astype(str).map(_hash_fraction)
    eligible["fold"] = np.where(eligible.hash < 0.1, "validation", "train")
    caps = {"train": 2048, "validation": 256}
    chosen_identities: dict[str, list[str]] = {}
    for fold, cap in caps.items():
        identities = eligible.loc[eligible.fold == fold, ["identity", "hash"]].drop_duplicates()
        identities = identities.sort_values(["hash", "identity"], kind="mergesort").head(cap)
        chosen_identities[fold] = identities.identity.astype(str).tolist()
    chosen_set = {identity for identities in chosen_identities.values() for identity in identities}
    eligible = eligible[eligible.identity.astype(str).isin(chosen_set)]
    selected = []
    for identity, group in eligible.groupby("identity", sort=True):
        group = group.sort_values(["peak_count", "row_index"], ascending=[False, True], kind="mergesort")
        first = group.iloc[0]
        selected.append(first)
        different = group[
            (group.adduct != first.adduct) | (group.energy != first.energy)
        ]
        if len(different):
            selected.append(different.iloc[0])
    if not selected:
        raise RuntimeError("no eligible spectra survived the frozen split rules")
    frame = pd.DataFrame(selected).sort_values(["fold", "hash", "identity", "row_index"], kind="mergesort")
    frame["spec"] = frame.row_index.map(lambda value: f"casmi_{int(value):07d}")
    keep = [
        "spec", "row_index", "identity", "fold", "smiles", "adduct", "instrument_family",
        "energy", "energy_units", "peak_count", "hash",
    ]
    out_path = PRIVATE / "adaptation/split_rows.parquet"
    out_path.parent.mkdir(parents=True, exist_ok=True)
    pq.write_table(pa.Table.from_pandas(frame[keep], preserve_index=False), out_path, compression="zstd")
    counts = frame.groupby("fold").agg(identities=("identity", "nunique"), spectra=("spec", "size")).to_dict("index")
    receipt = {
        "stage": "freeze_split",
        "completed_utc": datetime.now(timezone.utc).isoformat(),
        "seed": 41,
        "validation_rule": "sha256('41:'+identity) fraction < 0.1",
        "eligibility": "known explicit instrument family; exactly one numeric released eV value; supported structure",
        "selection": "most peaks; then most-peaks different adduct or energy state; stable row index",
        "counts": counts,
        "excluded_identities": len(exclusions),
        "exclusion_sources": {
            "broad_assignments": {"path": str(broad_path), "sha256": digest(broad_path)},
            "np_assignments": {"path": str(np_path), "sha256": digest(np_path)},
        },
        "train_release": {"path": str(train_path), "sha256": digest(train_path)},
        "rows": {"path": str(out_path), "sha256": digest(out_path), "bytes": out_path.stat().st_size},
        "instrument_counts": frame.instrument_family.value_counts().sort_index().to_dict(),
        "adduct_counts": frame.adduct.value_counts().sort_index().to_dict(),
    }
    write_json(EXP / "manifests/adaptation_split.json", receipt)
    print(json.dumps(receipt, indent=2))


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--stage", required=True, choices=["acquire", "freeze-split"])
    args = parser.parse_args()
    if args.stage == "acquire":
        acquire()
    elif args.stage == "freeze-split":
        freeze_split()


if __name__ == "__main__":
    main()
