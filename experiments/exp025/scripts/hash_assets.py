"""EXP025 A0: size + sha256 manifest of every downloaded file of the seven public datasets (untrusted data, read-only).

    hash_assets.py OUT.json ROOT [ROOT ...]     (each ROOT holds one directory per dataset; symlinked dataset directories are followed)
The manifest is what the notebook's integrity layer verifies at run time (fail closed); the private Kaggle snapshots are built from the same files.
"""
import hashlib
import json
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path


def digest(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for block in iter(lambda: f.read(1 << 23), b""):
            h.update(block)
    return h.hexdigest()


def main() -> None:
    out = Path(sys.argv[1])
    manifest = {}
    for ds in sorted(p for r in map(Path, sys.argv[2:]) for p in r.iterdir() if p.is_dir()):
        files = sorted(p for p in ds.resolve().rglob("*") if p.is_file() and not p.name.startswith(".done") and p.name != "dataset-metadata.json")
        with ThreadPoolExecutor(8) as pool:
            hashes = list(pool.map(digest, files))
        manifest[ds.name] = [{"path": str(p.relative_to(ds.resolve())), "bytes": p.stat().st_size, "sha256": h} for p, h in zip(files, hashes)]
        print(ds.name, len(files), sum(r["bytes"] for r in manifest[ds.name]) / 1e9, "GB", flush=True)
    out.write_text(json.dumps(manifest, indent=1, sort_keys=True) + "\n")


if __name__ == "__main__":
    main()
