"""EXP031 N2: private pinned snapshots of the two datasets the public .505 chain adds to N1b's inputs (CI-049).

    snapshot_n2.py pull                     download both public datasets into CASMI_Experiment_031/libs/<owner>__<slug>/ (untrusted data; nothing is executed)
    snapshot_n2.py audit                    SHA256SUMS of each download, the overlay library's rows per source library and its NIST scan (EXP029 Rule B1), the FR files
    snapshot_n2.py build                    CASMI_Experiment_031/snapshots/<slug>/ (hard links + MANIFEST.json + dataset-metadata.json)
    snapshot_n2.py verify                   Kaggle's stored names and sizes = MANIFEST.json (after kaggle_dataset.py create <folder>)

exp031-extlib-gnps-full  = taeyangg4/casmi26-extlib-gnps-full  (CC BY-NC-SA 4.0, non-commercial: flagged). The overlay's Source A in place of takumuhata/casmi26-extlib.
exp031-fr3to25           = taeyangg4/casmi26-fr3to25-clean     (CC BY-NC-SA 4.0, non-commercial: flagged). The FR 3-25 cell's weights and its two code files; the cell
                           itself pins fragfeat.py, model.py and fr_model.pt by sha256.
The tree of each snapshot equals the download file for file. MANIFEST.json (bytes + sha256 of every file) is what the notebook's integrity layer checks.
"""
from __future__ import annotations

import hashlib
import json
import os
import shutil
import sys
from pathlib import Path

D31 = Path("/mnt/weka/mbedrosian/data/enveda-casmi-2026/CASMI_Experiment_031")
LIBS = D31 / "libs"
OWNER = "menoobedrosian"
SRC = {
    "exp031-extlib-gnps-full": ("taeyangg4/casmi26-extlib-gnps-full", "CC-BY-NC-SA-4.0", "EXP031 extlib gnps full snapshot",
                                "Private pinned copy of taeyangg4/casmi26-extlib-gnps-full (downloaded 2026-11-23; CC BY-NC-SA 4.0 as stated by its owner; upstream GNPS / "
                                "MassBank records carry their own licences). Used only to reproduce a public notebook. Not for redistribution."),
    "exp031-fr3to25": ("taeyangg4/casmi26-fr3to25-clean", "CC-BY-NC-SA-4.0", "EXP031 fr3to25 snapshot",
                       "Private pinned copy of taeyangg4/casmi26-fr3to25-clean (downloaded 2026-11-23; CC BY-NC-SA 4.0 as stated by its owner). Used only to reproduce a public "
                       "notebook. Not for redistribution."),
}


def sha(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for b in iter(lambda: f.read(1 << 23), b""):
            h.update(b)
    return h.hexdigest()


def lib_dir(slug: str) -> Path:
    return LIBS / SRC[slug][0].replace("/", "__")


def pull() -> None:
    from kaggle.api.kaggle_api_extended import KaggleApi
    api = KaggleApi()
    api.authenticate()
    for slug, (ref, *_rest) in SRC.items():
        dest = lib_dir(slug)
        if dest.exists():
            raise SystemExit(f"refusing existing {dest}")
        dest.mkdir(parents=True)
        api.dataset_download_files(ref, path=str(dest), unzip=True, quiet=True)
        files = sorted(p for p in dest.rglob("*") if p.is_file())
        print(ref, len(files), "files", sum(p.stat().st_size for p in files), "bytes", [p.relative_to(dest).as_posix() for p in files])


def audit() -> None:
    import numpy as np
    import pandas as pd
    out = {}
    for slug in SRC:
        d = lib_dir(slug)
        sums = {}
        for line in (d / "SHA256SUMS").read_text().splitlines():
            if line.strip():
                h, name = line.split(None, 1)
                sums[name.strip().lstrip("*")] = h
        have = {p.relative_to(d).as_posix(): sha(p) for p in sorted(d.rglob("*")) if p.is_file() and p.name != "SHA256SUMS"}
        out[slug] = {"source": SRC[slug][0], "files": {k: {"bytes": (d / k).stat().st_size, "sha256": v} for k, v in have.items()},
                     "sha256sums_listed": len(sums), "sha256sums_equal": sorted(k for k in sums if have.get(k) == sums[k]),
                     "sha256sums_different": sorted(k for k in sums if k in have and have[k] != sums[k]), "listed_but_absent": sorted(set(sums) - set(have)),
                     "present_but_unlisted": sorted(set(have) - set(sums))}
    d = lib_dir("exp031-extlib-gnps-full")
    meta = pd.read_parquet(d / "ext_meta.parquet")
    mz, it = np.load(d / "ext_mz.npy", mmap_mode="r"), np.load(d / "ext_in.npy", mmap_mode="r")
    strcols = [c for c in meta.columns if pd.api.types.is_string_dtype(meta[c])]
    nist = {c: int(meta[c].astype(str).str.contains("nist", case=False, na=False).sum()) for c in strcols}
    libcol = next((c for c in ("source_library", "library", "source", "lib", "origin") if c in meta.columns), None)
    by_lib = meta[libcol].astype(str).value_counts() if libcol else None
    nist_libs = {k: int(v) for k, v in by_lib.items() if "nist" in k.lower()} if by_lib is not None else None
    out["exp031-extlib-gnps-full"]["library"] = {
        "rows": int(len(meta)), "columns": {c: str(meta[c].dtype) for c in meta.columns}, "mz_shape": list(mz.shape), "in_shape": list(it.shape), "mz_dtype": str(mz.dtype),
        "row_aligned": bool(len(meta) == mz.shape[0] == it.shape[0]), "library_column": libcol, "libraries": int(by_lib.size) if by_lib is not None else None,
        "top_libraries": {k: int(v) for k, v in by_lib.head(12).items()} if by_lib is not None else None,
        "rows_with_nist_in_a_string_column": nist, "libraries_named_nist": nist_libs,
        "rule_b1": "EXP029 Rule B1: rows of NIST origin are excluded; GNPS-NIST14-MATCHES holds GNPS contributions annotated by NIST matching and is kept (DECISIONS 3, 7 of EXP029)",
        "nan_in_peaks": bool(np.isnan(np.asarray(mz[:5000])).any() or np.isnan(np.asarray(it[:5000])).any())}
    (D31 / "libs/n2_audit.json").write_text(json.dumps(out, indent=1, default=str) + "\n")
    print(json.dumps(out, indent=1, default=str)[:6000])


def build() -> None:
    for slug, (ref, licence, title, desc) in SRC.items():
        src, dest = lib_dir(slug), D31 / "snapshots" / slug
        if dest.exists():
            shutil.rmtree(dest)
        dest.mkdir(parents=True)
        for p in sorted(src.rglob("*")):
            if p.is_file():
                t = dest / p.relative_to(src)
                t.parent.mkdir(parents=True, exist_ok=True)
                os.link(p, t)
        (dest / "dataset-metadata.json").write_text(json.dumps({"title": title, "id": f"{OWNER}/{slug}", "licenses": [{"name": licence}], "description": desc}, indent=2) + "\n")
        files = {q.relative_to(dest).as_posix(): {"bytes": q.stat().st_size, "sha256": sha(q)} for q in sorted(dest.rglob("*"))
                 if q.is_file() and q.name not in ("MANIFEST.json", "dataset-metadata.json")}
        man = {"dataset": f"{OWNER}/{slug}", "source": ref, "downloaded": "2026-11-23", "licence": licence, "d8_rows_removed": 0, "files": files}
        (dest / "MANIFEST.json").write_text(json.dumps(man, indent=1, sort_keys=True) + "\n")
        print(slug, len(files), "files", sum(v["bytes"] for v in files.values()), "bytes")


def verify() -> int:
    from kaggle.api.kaggle_api_extended import KaggleApi
    api = KaggleApi()
    api.authenticate()
    bad = 0
    for slug in SRC:
        folder = D31 / "snapshots" / slug
        want = {k: v["bytes"] for k, v in json.loads((folder / "MANIFEST.json").read_text())["files"].items()}
        want["MANIFEST.json"] = (folder / "MANIFEST.json").stat().st_size
        have = {f.name: f.total_bytes for f in api.dataset_list_files(f"{OWNER}/{slug}", page_size=200).files}
        have.pop("dataset-metadata.json", None)
        diff = {k: (want.get(k), have.get(k)) for k in set(want) | set(have) if want.get(k) != have.get(k)}
        print(json.dumps({"slug": f"{OWNER}/{slug}", "files": len(want), "remote": len(have), "mismatch": dict(list(diff.items())[:6])}))
        bad += bool(diff)
    return bad


if __name__ == "__main__":
    cmd = sys.argv[1]
    sys.exit({"pull": pull, "audit": audit, "build": build, "verify": verify}[cmd]() or 0)
