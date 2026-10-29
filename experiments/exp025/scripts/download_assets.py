"""EXP025 A0: file-by-file download of the .477 notebooks' public datasets (untrusted data) into their own directories, listing sizes verified.

The whole-dataset download endpoint returns 404 for these datasets, the per-file endpoint works. The popularity-prior dataset is fetched without the
12 fingerprints-*.bin shards (69 GB; the pipeline's code paths never name them) to respect the 60 GB budget. Run with the .uv-analogue python.
"""
from __future__ import annotations

import json
import re
import sys
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path

from kaggle.api.kaggle_api_extended import KaggleApi

D = Path("/mnt/weka/mbedrosian/data/enveda-casmi-2026/CASMI_Experiment_025")
META = D / "audit/ds7"
DATASETS = [
    "sanpier/casmi-spectrum-model-v1", "dmitriigluzdov/casmi26-natural-product-knowledge-table", "dmitriigluzdov/casmi26-natural-product-panel-benchmark",
    "sanpier/catalogue-experiment-saner", "dmitriigluzdov/casmi26-fold-safe-fpnet", "dmitriigluzdov/casmi26-attributed-v4g-reproduction-assets",
    "dmitriigluzdov/casmi26-pubchem-popularity-prior",
]
SKIP = re.compile(r"^fingerprints-\d+\.bin$")


def listing(dataset: str) -> list[tuple[str, int]]:
    text = (META / dataset.replace("/", "__") / "files.txt").read_text()
    rows = []
    for line in text.splitlines():
        m = re.match(r"^(\S.*?)\s{2,}(\d+)\s+(\d{4}-\d\d-\d\d \d\d:\d\d:\d\d)", line)
        if m:
            rows.append((m.group(1).strip(), int(m.group(2))))
    return rows


def fetch(api: KaggleApi, dataset: str, name: str, size: int) -> str:
    target = D / "assets" / dataset.replace("/", "__") / name
    if target.is_file() and target.stat().st_size == size:
        return "have"
    target.parent.mkdir(parents=True, exist_ok=True)
    for attempt in range(4):
        try:
            api.dataset_download_file(dataset, name, path=str(target.parent), force=True, quiet=True)
            if target.is_file() and target.stat().st_size == size:
                return "ok"
            raise RuntimeError(f"size {target.stat().st_size if target.is_file() else None} != {size}")
        except Exception as error:  # noqa: BLE001
            last = repr(error)[:200]
            time.sleep(10 * (attempt + 1))
    return f"FAILED {last}"


def second_page_jobs() -> list:
    """The first listing page of the v4g bundle held 200 of its 237 files; the rest (audit/v4g_second_page.json) is fetched here. Excluded as unread by the pipeline's code paths:
    hengck23-dreams-enveda-casmi26/ (6.9 GB, named only in the EDA role table and the credits) and the three top-level pubchem_tier__*.npy copies (7.2 GB; the pipeline reads casmi26-pubchem-tier/ of the popularity dataset)."""
    need = json.loads((D / "audit/v4g_second_page.json").read_text())
    return [("dmitriigluzdov/casmi26-attributed-v4g-reproduction-assets", n, b) for n, b in need]


def main() -> int:
    api = KaggleApi()
    api.authenticate()
    jobs = []
    if "--second-page" in sys.argv:
        jobs = second_page_jobs()
        DATASETS.clear()
    for dataset in DATASETS:
        for name, size in listing(dataset):
            if dataset.endswith("popularity-prior") and SKIP.match(name):
                continue
            jobs.append((dataset, name, size))
    jobs.sort(key=lambda j: -j[2])
    total = sum(j[2] for j in jobs)
    print(f"{len(jobs)} files, {total/1e9:.2f} GB", flush=True)
    failed, done = [], 0
    with ThreadPoolExecutor(int(__import__("os").environ.get("DL_THREADS", "6"))) as pool:
        futures = {pool.submit(fetch, api, *job): job for job in jobs}
        for future in as_completed(futures):
            job = futures[future]
            result = future.result()
            done += 1
            if result.startswith("FAILED"):
                failed.append((job[0], job[1], result))
                print("FAILED", job[0], job[1], result, flush=True)
            if done % 20 == 0:
                print(f"{done}/{len(jobs)} {time.strftime('%H:%M:%S')}", flush=True)
    (D / "logs/download_failed.json").write_text(json.dumps(failed, indent=1))
    print("finished; failed:", len(failed), flush=True)
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
