"""EXP018: Kaggle-like local input roots for a SHADOW run. Dataset mounts are symlinks to EXP017's finalised roots;
`competition/` is a real directory holding SHADOW's test.parquet and sample_submission.csv (labels are never linked in)
and the real train.parquet."""

from __future__ import annotations

import argparse
import json
from pathlib import Path

D17 = Path("/mnt/weka/mbedrosian/data/enveda-casmi-2026/CASMI_Experiment_017")
D18 = Path("/mnt/weka/mbedrosian/data/enveda-casmi-2026/CASMI_Experiment_018")
TRAIN = Path("/mnt/weka/mbedrosian/data/enveda-casmi-2026/CASMI_Experiment_001/raw/release-9423f90ec08b941a/train.parquet")
SOURCE_ROOT = {"P": "f3_final", "F1": "f1_final", "F3": "f3_final", "G": "f3_final"}


def build(arm: str, shadow: Path, target: Path, extra: dict[str, Path] | None = None) -> dict:
    source = D17 / "inputs" / SOURCE_ROOT[arm]
    target.mkdir(parents=True, exist_ok=True)
    links = {}
    for entry in sorted(source.iterdir()):
        if entry.name == "competition":
            continue
        if arm == "P" and entry.name.startswith("exp017-"):
            continue  # the control notebook has no fixture guard and no Mirror
        links[entry.name] = entry.resolve()
    for name, path in (extra or {}).items():
        links[name] = path.resolve()
    for name, dest in links.items():
        link = target / name
        if link.is_symlink() or link.exists():
            if link.resolve() == dest:
                continue
            link.unlink()
        link.symlink_to(dest, target_is_directory=True)
    comp = target / "competition"
    comp.mkdir(exist_ok=True)
    for name, dest in (("test.parquet", shadow / "test.parquet"), ("sample_submission.csv", shadow / "sample_submission.csv"),
                       ("train.parquet", TRAIN)):
        link = comp / name
        if link.is_symlink() or link.exists():
            link.unlink()
        link.symlink_to(dest.resolve())
    assert not (comp / "labels.parquet").exists()
    return {"root": str(target), "mounts": sorted(links), "competition": {p.name: str(p.resolve()) for p in comp.iterdir()}}


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--arm", choices=sorted(SOURCE_ROOT), required=True)
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("--shadow", type=Path, default=D18 / "shadow_v1")
    ap.add_argument("--extra", action="append", default=[], help="name=path additional dataset mount")
    a = ap.parse_args()
    extra = dict(e.split("=", 1) for e in a.extra)
    print(json.dumps(build(a.arm, a.shadow, a.out, {k: Path(v) for k, v in extra.items()}), indent=2))


if __name__ == "__main__":
    main()
