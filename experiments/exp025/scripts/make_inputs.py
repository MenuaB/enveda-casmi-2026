"""EXP025: Kaggle-like local input root for the A0 notebook. Dataset mounts are symlinks to the pinned local copies (same mount names as on Kaggle);
`competitions/enveda-CASMI26-molecule-id-mass-spectra/` is a real directory holding the test file under test, sample_submission.csv and the real train.parquet (never labels).

    make_inputs.py --out ROOT --competition DIR [--fixture-dir DIR] [--extra name=path ...]
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

D25 = Path("/mnt/weka/mbedrosian/data/enveda-casmi-2026/CASMI_Experiment_025")
TRAIN = Path("/mnt/weka/mbedrosian/data/enveda-casmi-2026/CASMI_Experiment_001/raw/release-9423f90ec08b941a/train.parquet")
SLUG = "enveda-CASMI26-molecule-id-mass-spectra"
MOUNTS = {
    "casmi26-attributed-v4g-reproduction-assets": D25 / "assets/dmitriigluzdov__casmi26-attributed-v4g-reproduction-assets",
    "casmi26-pubchem-popularity-prior": D25 / "assets/dmitriigluzdov__casmi26-pubchem-popularity-prior",
    "casmi26-natural-product-panel-benchmark": D25 / "assets/dmitriigluzdov__casmi26-natural-product-panel-benchmark",
    "casmi26-natural-product-knowledge-table": D25 / "assets/dmitriigluzdov__casmi26-natural-product-knowledge-table",
    "casmi26-fold-safe-fpnet": D25 / "assets/dmitriigluzdov__casmi26-fold-safe-fpnet",
    "casmi-spectrum-model-v1": D25 / "assets/sanpier__casmi-spectrum-model-v1/casmi_spectrum_model_v1",   # Kaggle flattened the single top-level folder on upload
    "rdkit-2026-3-3-wheel": D25 / "wheels/rdkit-2026-3-3-wheel",
    "exp013-rdkit-2025-3-6-cp313": D25 / "wheels/exp013-rdkit-2025-3-6-cp313",
}


def mirror_tree(src: Path, dst: Path) -> None:
    """Real directories with file symlinks: pathlib's rglob (Python 3.12) does not descend into symlinked directories, and the source notebook's bundle finder uses it."""
    dst.mkdir(parents=True, exist_ok=True)
    for entry in sorted(src.iterdir()):
        target = dst / entry.name
        if entry.is_dir():
            mirror_tree(entry, target)
        elif not (target.is_symlink() or target.exists()):
            target.symlink_to(entry.resolve())


def build(target: Path, competition: Path, fixture_dir: Path | None, fixture_name: str, extra: dict[str, Path]) -> dict:
    target.mkdir(parents=True, exist_ok=True)
    links = dict(MOUNTS)
    if fixture_dir is not None:
        links[fixture_name] = fixture_dir
    links.update(extra)
    for name, dest in links.items():
        if not dest.exists():
            raise FileNotFoundError(dest)
        mirror_tree(dest, target / name)
    comp = target / "competitions" / SLUG
    comp.mkdir(parents=True, exist_ok=True)
    for name, dest in (("test.parquet", competition / "test.parquet"), ("sample_submission.csv", competition / "sample_submission.csv"), ("train.parquet", TRAIN)):
        link = comp / name
        if link.is_symlink() or link.exists():
            link.unlink()
        link.symlink_to(dest.resolve())
    assert not (comp / "labels.parquet").exists()
    return {"root": str(target), "mounts": sorted(links), "competition": {p.name: str(p.resolve()) for p in comp.iterdir()}}


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("--competition", type=Path, required=True)
    ap.add_argument("--fixture-dir", type=Path, default=None)
    ap.add_argument("--fixture-name", default="exp025-fixture-a0")
    ap.add_argument("--extra", action="append", default=[], help="name=path additional dataset mount")
    a = ap.parse_args()
    extra = {kv.split("=", 1)[0]: Path(kv.split("=", 1)[1]) for kv in a.extra}
    print(json.dumps(build(a.out, a.competition, a.fixture_dir, a.fixture_name, extra), indent=1))


if __name__ == "__main__":
    main()
