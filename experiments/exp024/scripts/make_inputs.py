"""EXP024: Kaggle-like local input roots. Dataset mounts are symlinks to pinned local copies; `competition/` holds a test.parquet + sample_submission.csv
(never labels) and the real train.parquet.

    make_inputs.py --arm b0 --out ROOT --competition DIR [--extra name=path ...]
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

D12 = Path("/mnt/weka/mbedrosian/data/enveda-casmi-2026/CASMI_Experiment_012/assets")
D13 = Path("/mnt/weka/mbedrosian/data/enveda-casmi-2026/CASMI_Experiment_013")
D24 = Path("/mnt/weka/mbedrosian/data/enveda-casmi-2026/CASMI_Experiment_024")
TRAIN = Path("/mnt/weka/mbedrosian/data/enveda-casmi-2026/CASMI_Experiment_001/raw/release-9423f90ec08b941a/train.parquet")
SHARED = ["casmi26-fp-models-v2", "casmi26-ranker-features", "casmi26-simulated-ranker-rows", "casmi26-fpnet-full1", "casmi26-glacier", "casmi26-iceberg",
          "casmi26-pubchem-tier", "casmi26-v2-pool", "casmi26-v3-models", "casmi26-v4b-models", "coconut-casmi26-candidates", "rdkit-2026-3-3-wheel"]


def mounts(arm: str, fixture_dir: Path | None) -> dict[str, Path]:
    links = {name: D12 / name for name in SHARED}
    links["exp013-pinned-popularity-prior-v1"] = D12 / "casmi26-pubchem-popularity-prior"
    links["exp013-rdkit-2025-3-6-cp313"] = D13 / "deployment/rdkit-cp313"
    links["exp024-chebi-lmsd-v1"] = D24 / "assets/exp024-chebi-lmsd-v1"
    links["exp024-pubchemlite-cc0-v1"] = D24 / "assets/exp024-pubchemlite-cc0-v1"
    if fixture_dir is not None:
        links[f"exp024-fixture-{arm}"] = fixture_dir
    return links


def build(arm: str, target: Path, competition: Path, fixture_dir: Path | None, extra: dict[str, Path]) -> dict:
    target.mkdir(parents=True, exist_ok=True)
    links = {**mounts(arm, fixture_dir), **extra}
    for name, dest in links.items():
        if not dest.exists():
            raise FileNotFoundError(dest)
        link = target / name
        if link.is_symlink() or link.exists():
            if link.resolve() == dest.resolve():
                continue
            link.unlink()
        link.symlink_to(dest.resolve(), target_is_directory=True)
    comp = target / "competition"
    comp.mkdir(exist_ok=True)
    for name, dest in (("test.parquet", competition / "test.parquet"), ("sample_submission.csv", competition / "sample_submission.csv"), ("train.parquet", TRAIN)):
        link = comp / name
        if link.is_symlink() or link.exists():
            link.unlink()
        link.symlink_to(dest.resolve())
    assert not (comp / "labels.parquet").exists()
    return {"root": str(target), "mounts": sorted(links), "competition": {p.name: str(p.resolve()) for p in comp.iterdir()}}


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--arm", required=True)
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("--competition", type=Path, required=True)
    ap.add_argument("--fixture-dir", type=Path, default=None)
    ap.add_argument("--extra", action="append", default=[], help="name=path additional dataset mount")
    a = ap.parse_args()
    extra = {k: Path(v) for k, v in (e.split("=", 1) for e in a.extra)}
    print(json.dumps(build(a.arm, a.out, a.competition, a.fixture_dir, extra), indent=2))


if __name__ == "__main__":
    main()
