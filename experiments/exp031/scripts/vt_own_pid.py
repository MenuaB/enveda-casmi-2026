"""EXP031: the parent of every row of OUR virtual tier (vt_own/v1), as the public .512 cell's "parent-spectrum evidence" reads it (file vt_pid.npy:
one pool `pid` per tier row, -1 = none). The public file (ishankarnick/casmi26-vtpid) is in the PUBLIC library's row order and cannot be mounted on ours.

Ours comes from our own build: vt_first.npy holds, per row, the first product that gave the row (parent row << 20 | transform << 12 | match; build_vt_own.py),
so the parent is that product's pool row, written as the pool's `pid`. A row with several parents (about 1 %) gets the first one in (parent row, transform, match)
order. Nothing public enters the file except the pool's own row ids.

    vt_own_pid.py --out <dir>      writes <dir>/vt_pid.npy (int32) and <dir>/MANIFEST.json
"""
from __future__ import annotations

import argparse
import hashlib
import json
import time
from pathlib import Path

import numpy as np
import pandas as pd

D31 = Path("/mnt/weka/mbedrosian/data/enveda-casmi-2026/CASMI_Experiment_031")
TIER, AUX = D31 / "vt_own/v1", D31 / "vt_own/v1_aux"
P_SHIFT = 20


def sha(p: Path) -> str:
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for b in iter(lambda: f.read(1 << 24), b""):
            h.update(b)
    return h.hexdigest()


def parents(first: np.ndarray, pool_pid: np.ndarray) -> np.ndarray:
    """first = the uint64 product code per tier row, pool_pid = the pool's pid per pool row -> int32 pid of each row's first parent"""
    row = (np.asarray(first, np.uint64) >> np.uint64(P_SHIFT)).astype(np.int64)
    assert row.min() >= 0 and row.max() < len(pool_pid), (int(row.min()), int(row.max()), len(pool_pid))
    out = np.asarray(pool_pid, np.int64)[row]
    assert out.min() >= 0 and out.max() < 2 ** 31
    return out.astype(np.int32)


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", type=Path, required=True)
    a = ap.parse_args()
    t0 = time.time()
    man = json.loads((TIER / "MANIFEST.json").read_text())
    pool = Path(man["inputs"]["pool"]["path"])
    assert sha(pool) == man["inputs"]["pool"]["sha256"], "the pool file is not the one the tier was built from"
    pm = pd.read_parquet(pool, columns=["pid", "train_sid"])
    assert len(pm) == man["inputs"]["pool"]["rows"] and pm.pid.is_unique
    first = np.load(AUX / "vt_first.npy", mmap_mode="r")
    assert len(first) == man["rows"]
    pid = parents(first, pm.pid.values)
    npar = np.load(AUX / "vt_nparents.npy", mmap_mode="r")
    has_spec = np.zeros(int(pm.pid.max()) + 1, bool)
    has_spec[pm.pid.values[(pm.train_sid.notna() & (pm.train_sid >= 0)).values]] = True
    a.out.mkdir(parents=True, exist_ok=False)
    np.save(a.out / "vt_pid.npy", pid)
    f = a.out / "vt_pid.npy"
    manifest = {
        "name": "EXP031 own virtual tier: parent pool pid per row (for the parent-spectrum evidence of the public .512 cell)",
        "built_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        "rows": int(len(pid)), "row_order": "v1", "dtype": "int32",
        "definition": "pool pid of the first product's parent (vt_first >> 20 = pool row; order: parent row, transform, match); no row is without a parent",
        "tier_files_sha256": {"vt_mass.npy": man["files"]["vt_mass.npy"]["sha256"], "vt_smiles.npy": man["files"]["vt_smiles.npy"]["sha256"]},
        "pool_sha256": man["inputs"]["pool"]["sha256"],
        "rows_with_one_parent": int((np.asarray(npar) == 1).sum()),
        "rows_whose_parent_is_a_train_structure": int(has_spec[pid].sum()),
        "distinct_parents": int(len(np.unique(pid))),
        "licence": "A derivative of the pool, as the tier is: the non-commercial restriction of the competition train structures carries over. No NIST data, no test-set data.",
        "test_set_used": False, "nist_data_used": False,
        "files": {"vt_pid.npy": {"bytes": f.stat().st_size, "sha256": sha(f)}},
        "seconds": round(time.time() - t0, 1),
    }
    (a.out / "MANIFEST.json").write_text(json.dumps(manifest, indent=1) + "\n")
    print(json.dumps({k: manifest[k] for k in ("rows", "rows_with_one_parent", "rows_whose_parent_is_a_train_structure", "distinct_parents", "files", "seconds")}))


if __name__ == "__main__":
    main()
