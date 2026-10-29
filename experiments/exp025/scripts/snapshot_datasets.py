"""EXP025 A0: private pinned Kaggle snapshots of the public datasets the .477 notebook reads (same slugs under our account so the source's slug-based lookups work unchanged).

    snapshot_datasets.py build            hardlink trees + dataset-metadata.json under CASMI_Experiment_025/snapshots/<slug>/ (no extra disk)
    snapshot_datasets.py create SLUG ...  create the private dataset through the Kaggle API (ledgered)
The tree under each snapshot equals the downloaded tree file for file; sizes and hashes are pinned in manifests/assets_manifest.json.
"""
from __future__ import annotations

import json
import os
import sys
from pathlib import Path

D25 = Path("/mnt/weka/mbedrosian/data/enveda-casmi-2026/CASMI_Experiment_025")
OWNER = "menoobedrosian"
SRC = {
    "casmi26-attributed-v4g-reproduction-assets": ("dmitriigluzdov__casmi26-attributed-v4g-reproduction-assets", "CC-BY-NC-SA-4.0", "CASMI26 Public Models and Candidate Sets", "dmitriigluzdov"),
    "casmi26-pubchem-popularity-prior": ("dmitriigluzdov__casmi26-pubchem-popularity-prior", "other", "CASMI26 PubChem Popularity Prior", "dmitriigluzdov"),
    "casmi26-natural-product-panel-benchmark": ("dmitriigluzdov__casmi26-natural-product-panel-benchmark", "other", "CASMI26 Natural-Product Panel Benchmark", "dmitriigluzdov"),
    "casmi26-natural-product-knowledge-table": ("dmitriigluzdov__casmi26-natural-product-knowledge-table", "other", "CASMI26 Natural Product Knowledge Table", "dmitriigluzdov"),
    "casmi26-fold-safe-fpnet": ("dmitriigluzdov__casmi26-fold-safe-fpnet", "other", "CASMI26 Fold-Safe FPNet: Training and Checkpoints", "dmitriigluzdov"),
    "casmi-spectrum-model-v1": ("sanpier__casmi-spectrum-model-v1", "apache-2.0", "casmi_spectrum_model_v1", "sanpier"),
}


def build() -> None:
    for slug, (folder, licence, title, owner) in SRC.items():
        root = D25 / "assets" / folder
        dest = D25 / "snapshots" / slug
        n = 0
        for p in sorted(root.rglob("*")):
            if not p.is_file() or p.name.startswith(".done") or p.name == "dataset-metadata.json":
                continue
            target = dest / p.relative_to(root)
            target.parent.mkdir(parents=True, exist_ok=True)
            if not target.exists():
                os.link(p, target)
            n += 1
        (dest / "dataset-metadata.json").write_text(json.dumps({
            "title": f"{title} (EXP025 pinned snapshot)"[:50], "id": f"{OWNER}/{slug}", "licenses": [{"name": licence}],
            "description": f"Private pinned copy of {owner}/{slug} as downloaded 2026-10-29 for reproducing a public notebook; file sizes and sha256 are verified by the notebook at run time. "
                           f"Original author: {owner}; original licence: {licence}. Not for redistribution."}, indent=2) + "\n")
        print(slug, n, "files")


def create(slugs: list[str]) -> None:
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    import kaggle_dataset as KD  # noqa: E402
    from kaggle.api.kaggle_api_extended import KaggleApi
    api = KaggleApi()
    api.authenticate()
    for slug in slugs:
        folder = D25 / "snapshots" / slug
        meta = json.loads((folder / "dataset-metadata.json").read_text())
        resp = api.dataset_create_new(str(folder), public=False, quiet=True, convert_to_csv=False, dir_mode="zip")
        KD.log("dataset_create", slug=meta["id"], response=str(resp)[:400])


def version(slugs: list[str], notes: str) -> None:
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    import kaggle_dataset as KD  # noqa: E402
    from kaggle.api.kaggle_api_extended import KaggleApi
    api = KaggleApi()
    api.authenticate()
    for slug in slugs:
        folder = D25 / "snapshots" / slug
        resp = api.dataset_create_version(str(folder), notes, quiet=True, convert_to_csv=False, delete_old_versions=False, dir_mode="zip")
        KD.log("dataset_version", slug=f"{OWNER}/{slug}", notes=notes, response=str(resp)[:400])


if __name__ == "__main__":
    {"build": lambda: build(), "create": lambda: create(sys.argv[2:]), "version": lambda: version(sys.argv[3:], sys.argv[2])}[sys.argv[1]]()
