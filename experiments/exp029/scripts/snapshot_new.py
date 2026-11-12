"""EXP029 Part C: private pinned snapshots of the three new inputs of F0 (PLAN §3), built from the audited downloads.

    snapshot_new.py build [--extlib-exclude ROWS.json]     folders under CASMI_Experiment_029/snapshots/<slug>/ (hard links; D8-filtered extlib files are rewritten)
    snapshot_new.py create SLUG [SLUG ...]                 create the PRIVATE Kaggle datasets (ledgered in CASMI_Experiment_029/ledger.jsonl)
    snapshot_new.py version NOTES SLUG [SLUG ...]          new version of existing private datasets (ledgered)
    snapshot_new.py verify SLUG [SLUG ...]                 Kaggle's stored names and sizes = MANIFEST.json

Slugs: exp029-extlib (takumuhata/casmi26-extlib), exp029-massbank (samartalwar/casmi-2026-spectral-library-massbankharmonized), exp029-scorer-v80 (the output of
popwenman/casmi26-scorer-train-v80, last run 2026-11-05). The tree of each snapshot equals the download file for file (the source's path-based lookups depend on the names:
"massbank" in the spectra.parquet path, `casmi_spectrum_model_ours_v80/` + `kit_staged/` in the scorer output), except that D8 (Rule B1) removes NIST-origin rows from the extlib
row-aligned files (ext_meta.parquet, ext_mz.npy, ext_in.npy) when the audit names any. MANIFEST.json (bytes + sha256 of every file) is what the notebook's integrity layer checks.
"""
from __future__ import annotations

import hashlib
import json
import os
import sys
from datetime import datetime, timezone
from pathlib import Path

D29 = Path("/mnt/weka/mbedrosian/data/enveda-casmi-2026/CASMI_Experiment_029")
LIBS = D29 / "libs"
LEDGER = D29 / "ledger.jsonl"
OWNER = "menoobedrosian"
SRC = {
    "exp029-extlib": (LIBS / "takumuhata__casmi26-extlib", "CC0-1.0", "EXP029 extlib snapshot",
                      "Private pinned copy of takumuhata/casmi26-extlib (downloaded 2026-11-12; dataset licence CC0-1.0 as claimed by its owner; upstream GNPS / MassBank / MoNA records "
                      "carry their own licences). Used only to reproduce a public notebook. Not for redistribution."),
    "exp029-massbank": (LIBS / "samartalwar__casmi-2026-spectral-library-massbankharmonized", "CC-BY-NC-SA-4.0", "EXP029 massbank snapshot",
                        "Private pinned copy of samartalwar/casmi-2026-spectral-library-massbankharmonized (downloaded 2026-11-12; CC-BY-NC-SA-4.0, per-record MassBank licences in the "
                        "license column). Used only to reproduce a public notebook. Not for redistribution."),
    "exp029-scorer-v80": (LIBS / "popwenman__casmi26-scorer-train-v80", "other", "EXP029 scorer v80 snapshot",
                          "Private pinned copy of the output of popwenman/casmi26-scorer-train-v80 (last run 2026-11-05 16:19 UTC; sanpier's Apache-2.0 training kit run on train.parquet "
                          "with 80 epochs). Used only to reproduce a public notebook. Not for redistribution."),
}
ROW_ALIGNED = ("ext_meta.parquet", "ext_mz.npy", "ext_in.npy")


def sha(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for b in iter(lambda: f.read(1 << 23), b""):
            h.update(b)
    return h.hexdigest()


def log(kind: str, **values) -> None:
    row = {"utc": datetime.now(timezone.utc).isoformat(timespec="seconds"), "event": kind, **values}
    with LEDGER.open("a") as f:
        f.write(json.dumps(row, sort_keys=True, default=str) + "\n")
    print(json.dumps(row, default=str), flush=True)


def build(exclude: Path | None) -> None:
    rows_out = sorted(json.loads(exclude.read_text())["rows"]) if exclude else []
    for slug, (src, licence, title, desc) in SRC.items():
        dest = D29 / "snapshots" / slug
        dest.mkdir(parents=True, exist_ok=True)
        excluded = []
        if dest.exists():                                   # rebuild from scratch (hard links / rewritten files only)
            import shutil
            shutil.rmtree(dest)
            dest.mkdir(parents=True)
        for p in sorted(src.rglob("*")):
            if not p.is_file():
                continue
            rel = p.relative_to(src)
            if "__pycache__" in rel.parts:                  # Kaggle drops __pycache__/*.pyc on upload (exp029-scorer-v80 v1); no code path reads them
                excluded.append(rel.as_posix())
                continue
            target = dest / rel
            target.parent.mkdir(parents=True, exist_ok=True)
            if target.exists() or target.is_symlink():
                target.unlink()
            if slug == "exp029-extlib" and rows_out and rel.as_posix() in ROW_ALIGNED:
                import numpy as np
                import pandas as pd
                if p.suffix == ".npy":
                    arr = np.load(p)
                    np.save(target, np.delete(arr, rows_out, axis=0))
                else:
                    df = pd.read_parquet(p)
                    df.drop(index=rows_out).reset_index(drop=True).to_parquet(target, index=False)
            else:
                os.link(p, target)
        (dest / "dataset-metadata.json").write_text(json.dumps({"title": title, "id": f"{OWNER}/{slug}", "licenses": [{"name": licence}], "description": desc}, indent=2) + "\n")
        files = {q.relative_to(dest).as_posix(): {"bytes": q.stat().st_size, "sha256": sha(q)} for q in sorted(dest.rglob("*"))
                 if q.is_file() and q.name not in ("MANIFEST.json", "dataset-metadata.json")}
        man = {"dataset": f"{OWNER}/{slug}", "source_dir": str(src), "licence": licence, "d8_rows_removed": len(rows_out) if slug == "exp029-extlib" else 0, "files": files,
               "excluded_from_source": excluded}
        (dest / "MANIFEST.json").write_text(json.dumps(man, indent=1, sort_keys=True) + "\n")
        print(slug, len(files), "files", sum(v["bytes"] for v in files.values()), "bytes", "d8 rows removed", man["d8_rows_removed"])


def create(slugs: list[str]) -> None:
    from kaggle.api.kaggle_api_extended import KaggleApi
    api = KaggleApi()
    api.authenticate()
    for slug in slugs:
        folder = D29 / "snapshots" / slug
        resp = api.dataset_create_new(str(folder), public=False, quiet=True, convert_to_csv=False, dir_mode="zip")
        log("dataset_create", slug=f"{OWNER}/{slug}", response=str(resp)[:400])


def version(slugs: list[str], notes: str) -> None:
    from kaggle.api.kaggle_api_extended import KaggleApi
    api = KaggleApi()
    api.authenticate()
    for slug in slugs:
        folder = D29 / "snapshots" / slug
        resp = api.dataset_create_version(str(folder), notes, quiet=True, convert_to_csv=False, delete_old_versions=False, dir_mode="zip")
        log("dataset_version", slug=f"{OWNER}/{slug}", notes=notes, response=str(resp)[:400])


def verify(slugs: list[str]) -> int:
    from kaggle.api.kaggle_api_extended import KaggleApi
    api = KaggleApi()
    api.authenticate()
    bad_all = 0
    for slug in slugs:
        folder = D29 / "snapshots" / slug
        want = {k: v["bytes"] for k, v in json.loads((folder / "MANIFEST.json").read_text())["files"].items()}
        want["MANIFEST.json"] = (folder / "MANIFEST.json").stat().st_size
        have, token = {}, None
        while True:
            r = api.dataset_list_files(f"{OWNER}/{slug}", page_token=token, page_size=200) if token else api.dataset_list_files(f"{OWNER}/{slug}", page_size=200)
            have.update({f.name: f.total_bytes for f in r.files})
            token = getattr(r, "next_page_token", None) or None
            if not token:
                break
        have.pop("dataset-metadata.json", None)
        diff = {k: (want.get(k), have.get(k)) for k in set(want) | set(have) if want.get(k) != have.get(k)}
        log("dataset_verify", slug=f"{OWNER}/{slug}", files=len(want), remote=len(have), mismatch=dict(list(diff.items())[:6]), n_mismatch=len(diff))
        bad_all += bool(diff)
    return bad_all


if __name__ == "__main__":
    cmd = sys.argv[1]
    if cmd == "build":
        ex = Path(sys.argv[sys.argv.index("--extlib-exclude") + 1]) if "--extlib-exclude" in sys.argv else None
        build(ex)
    elif cmd == "create":
        create(sys.argv[2:])
    elif cmd == "version":
        version(sys.argv[3:], sys.argv[2])
    elif cmd == "verify":
        sys.exit(verify(sys.argv[2:]))
