"""EXP029 Part A4: inventory of every input the primary source attaches (datasets + kernel sources), with licences, compared with A0's pinned snapshots.

    inventory_assets.py --metadata SOURCE/kernel-metadata.json [--out manifests/asset_inventory.json]

Per dataset: the Kaggle metadata (title, licence, description length, owner) through `dataset_metadata`, every file (paged listing: name, bytes, creation date) through
`dataset_list_files`, and for the six datasets A0 snapshotted on 2026-10-29 a file-by-file comparison with A0's `dataset_inventory.json` (added / removed / size-changed names;
newest creation date). Per kernel source: its latest output file list (`kernels_output` is not called here; only `kernels_list_files` if available, else the pull of Part B).
Nothing is downloaded except the small metadata JSON files.
"""
from __future__ import annotations

import argparse
import json
from datetime import datetime, timezone
from pathlib import Path

from kaggle.api.kaggle_api_extended import KaggleApi

REPO = Path(__file__).resolve().parents[3]
D29 = Path("/mnt/weka/mbedrosian/data/enveda-casmi-2026/CASMI_Experiment_029")
A0_INV = REPO / "experiments/exp025/manifests/dataset_inventory.json"


def list_files(api: KaggleApi, ref: str) -> list[dict]:
    out, token = [], None
    while True:
        r = api.dataset_list_files(ref, page_token=token, page_size=200)
        files = getattr(r, "files", None) or []
        for f in files:
            out.append({"name": f.name, "bytes": int(getattr(f, "total_bytes", None) or getattr(f, "totalBytes", 0) or 0),
                        "created": str(getattr(f, "creation_date", None) or getattr(f, "creationDate", ""))})
        token = getattr(r, "next_page_token", None) or getattr(r, "nextPageToken", None)
        if not token or not files:
            break
    return out


def meta(api: KaggleApi, ref: str) -> dict:
    dest = D29 / "survey" / "dataset_meta" / ref.replace("/", "__")
    dest.mkdir(parents=True, exist_ok=True)
    api.dataset_metadata(ref, path=str(dest))
    m = json.loads((dest / "dataset-metadata.json").read_text())
    info = m.get("info", m)
    return {"title": info.get("title"), "subtitle": info.get("subtitle"), "licenses": [l.get("name") for l in info.get("licenses", [])],
            "description_chars": len(info.get("description") or ""), "description_head": (info.get("description") or "")[:600], "datasetId": info.get("datasetId"),
            "keywords": info.get("keywords")}


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--metadata", type=Path, required=True)
    ap.add_argument("--out", type=Path, default=REPO / "experiments/exp029/manifests/asset_inventory.json")
    a = ap.parse_args()
    km = json.loads(a.metadata.read_text())
    a0 = json.loads(A0_INV.read_text())
    api = KaggleApi()
    api.authenticate()
    res = {"utc": datetime.now(timezone.utc).isoformat(timespec="seconds"), "source": km["id"], "datasets": {}, "kernel_sources": km.get("kernel_sources", [])}
    for ref in km.get("dataset_sources", []):
        row: dict = {}
        try:
            row["meta"] = meta(api, ref)
        except Exception as e:
            row["meta_error"] = repr(e)[:300]
        try:
            files = list_files(api, ref)
            row.update(n_files=len(files), total_bytes=sum(f["bytes"] for f in files), newest_file=max((f["created"] for f in files), default=""), files=files)
            if ref in a0:
                old = {f["name"]: f["bytes"] for f in a0[ref]["files"]}
                new = {f["name"]: f["bytes"] for f in files}
                row["vs_a0_inventory_2026_10_29"] = {"a0_files": len(old), "added": sorted(set(new) - set(old))[:50], "removed": sorted(set(old) - set(new))[:50],
                                                     "size_changed": sorted(n for n in set(new) & set(old) if new[n] != old[n])[:50],
                                                     "n_added": len(set(new) - set(old)), "n_removed": len(set(old) - set(new))}
        except Exception as e:
            row["files_error"] = repr(e)[:300]
        res["datasets"][ref] = row
        cmp = row.get("vs_a0_inventory_2026_10_29")
        print(f"{ref:65s} lic={row.get('meta', {}).get('licenses')} files={row.get('n_files')} GB={round((row.get('total_bytes') or 0)/1e9, 2)} newest={row.get('newest_file', '')[:19]}"
              + (f" | vs A0: +{cmp['n_added']} -{cmp['n_removed']} size-changed {len(cmp['size_changed'])}" if cmp else " | new"))
    a.out.write_text(json.dumps(res, indent=1, sort_keys=True) + "\n")


if __name__ == "__main__":
    main()
