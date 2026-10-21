"""EXP023: Kaggle-like local input roots for the observation and deep-probe notebooks. Dataset mounts are symlinks to EXP019's final R root (minus R's fixture dataset), plus the EXP023 probe-asset
dataset; `competition/` holds the visible fixture's files or BENCH mini's test.parquet and sample_submission.csv (labels are never linked in).

    make_inputs.py --competition visible|mini|bench|DIR --assets DIR --out DIR
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path

D19 = Path("/mnt/weka/mbedrosian/data/enveda-casmi-2026/CASMI_Experiment_019")
FINAL_R = D19 / "inputs/final_R"
TRAIN = Path("/mnt/weka/mbedrosian/data/enveda-casmi-2026/CASMI_Experiment_001/raw/release-9423f90ec08b941a/train.parquet")


D20 = Path("/mnt/weka/mbedrosian/data/enveda-casmi-2026/CASMI_Experiment_020")
D23 = Path("/mnt/weka/mbedrosian/data/enveda-casmi-2026/CASMI_Experiment_023")
EXTRA_MOUNTS = {"exp020-universe-v1": D20 / "kaggle/exp020-universe-v1", "exp020-mirror-v2": D20 / "mirror_pkg/exp020-mirror-v2", "exp023-gen-assets": D23 / "kaggle/exp023-gen-assets"}


def build(competition: str, assets: Path, target: Path) -> dict:
    target.mkdir(parents=True, exist_ok=True)
    links = {e.name: e.resolve() for e in sorted(FINAL_R.iterdir()) if e.name not in ("competition", "exp019-fixture-r")}
    links["exp023-probe-assets"] = assets.resolve()
    for name, dest in EXTRA_MOUNTS.items():
        if dest.exists():
            links[name] = dest.resolve()
    for name, dest in links.items():
        link = target / name
        if link.is_symlink() or link.exists():
            link.unlink()
        link.symlink_to(dest, target_is_directory=True)
    comp = target / "competition"
    comp.mkdir(exist_ok=True)
    if competition == "visible":
        src = {p.name: p.resolve() for p in (FINAL_R / "competition").iterdir()}
    else:
        base = {"mini": D19 / "bench_mini", "bench": D19 / "bench_v1"}.get(competition, Path(competition))
        src = {"test.parquet": base / "test.parquet", "sample_submission.csv": base / "sample_submission.csv", "train.parquet": TRAIN}
    for name, dest in src.items():
        link = comp / name
        if link.is_symlink() or link.exists():
            link.unlink()
        link.symlink_to(Path(dest).resolve())
    assert not (comp / "labels.parquet").exists()
    return {"root": str(target), "mounts": sorted(links), "competition": {p.name: str(p.resolve()) for p in comp.iterdir()}}


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--competition", required=True)
    ap.add_argument("--assets", type=Path, required=True)
    ap.add_argument("--out", type=Path, required=True)
    a = ap.parse_args()
    print(json.dumps(build(a.competition, a.assets, a.out), indent=2))


if __name__ == "__main__":
    main()
