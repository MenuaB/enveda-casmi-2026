"""EXP031 AGR: the analog channel's spectral library, built once (the pinned public module's own loader) and stored in the module's own prebuilt format.

Why (12-04): in the hidden runs of 12-04 both builds that carry the channel came back with exactly their bases' scores, so the step did not act there. One of the
two suspected causes is memory: the public cell builds the library inside the notebook from the competition's train.parquet (`analog_core.library_from_parquet`:
every row group goes through pandas with its full peak lists), and the replay jobs that ran it peaked at 25 to 38 GB against 12 GB without it; a hidden run has
about 29 GB. The pinned module also reads a prebuilt library (`analog_core.library_from_npz(prefix)`: PREFIX.npz + PREFIX_structs.parquet + PREFIX_adducts.parquet).
This script writes those three files from the same train.parquet with the same loader, measures the loader's memory, and checks that the reloaded library equals
the built one array for array. The files go into a private Kaggle dataset (competition data in a derived form: private, for our own submissions only).

    agr_lib.py --module-dir DIR(the five pinned files) --train FILE --out DIR [--work DIR] [--skip-libs enveda-180|none|A,B]

--skip-libs (12-07): the source libraries left out. The default is the module's own ('enveda-180', the host's large library); 'none' builds the wider library
with it, for the measurement of what its molecules add as parents.

The pinned module is public code: it is imported from a private copy in --work, as the notebook does it. CPU, one process.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import shutil
import sys
import time
from pathlib import Path

for _v in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS", "NUMEXPR_NUM_THREADS"):
    os.environ.setdefault(_v, "1")
import numpy as np
import pandas as pd

PREFIX = "analog_lib"
ARRAYS = ("prec", "struct", "adduct", "off", "mz", "it")


def rss_gb():
    """(resident now, high-water mark) of this process in GB, from /proc."""
    out = {}
    for line in open("/proc/self/status"):
        if line.startswith(("VmRSS:", "VmHWM:")):
            out[line.split(":")[0]] = int(line.split()[1]) / 1048576.0
    return round(out.get("VmRSS", 0.0), 2), round(out.get("VmHWM", 0.0), 2)


def same(a, b) -> bool:
    return a.dtype == b.dtype and a.shape == b.shape and bool(np.array_equal(a, b, equal_nan=a.dtype.kind == "f"))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--module-dir", required=True)
    ap.add_argument("--train", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--work", default=None)
    ap.add_argument("--skip-libs", default="enveda-180")
    a = ap.parse_args()
    skip = tuple(x for x in a.skip_libs.split(",") if x and x != "none")
    out = Path(a.out); out.mkdir(parents=True, exist_ok=True)
    work = Path(a.work or (out.parent / "_lib_work")); work.mkdir(parents=True, exist_ok=True)
    src = work / "analog_src"
    shutil.copytree(a.module_dir, src, dirs_exist_ok=True)          # numba caches need a writable folder
    sys.path.insert(0, str(src))
    import analog_core as ac
    rec = {"rss_gb_before": rss_gb()}
    t0 = time.time()
    lib = ac.library_from_parquet(str(Path(a.train).resolve()), skip_libs=skip)
    rec.update({"build_seconds": round(time.time() - t0, 1), "rss_gb_after_parquet_loader": rss_gb(), "spectra": int(len(lib.prec)), "structures": int(len(lib.structs)),
                "peaks": int(len(lib.mz)), "dtypes": {k: str(getattr(lib, k).dtype) for k in ARRAYS}})
    np.savez(out / f"{PREFIX}.npz", **{k: getattr(lib, k) for k in ARRAYS})
    lib.structs[["ik14", "smiles"]].to_parquet(out / f"{PREFIX}_structs.parquet", index=False)
    pd.DataFrame({"name": list(lib.add_codes), "code": [int(v) for v in lib.add_codes.values()]}).to_parquet(out / f"{PREFIX}_adducts.parquet", index=False)
    # reload with the module's own reader and compare
    t0 = time.time()
    lib2 = ac.library_from_npz(str(out / PREFIX))
    ok = all(same(getattr(lib, k), getattr(lib2, k)) for k in ARRAYS)
    ok = ok and list(lib.structs.columns) == list(lib2.structs.columns) and lib.structs.ik14.tolist() == lib2.structs.ik14.tolist() and lib.structs.smiles.tolist() == lib2.structs.smiles.tolist()
    ok = ok and same(lib.structs.mass.to_numpy(), lib2.structs.mass.to_numpy()) and {str(k): int(v) for k, v in lib.add_codes.items()} == {str(k): int(v) for k, v in lib2.add_codes.items()}
    ok = ok and sorted(lib.by_adduct) == sorted(lib2.by_adduct) and all(same(lib.by_adduct[k][0], lib2.by_adduct[k][0]) and same(lib.by_adduct[k][1], lib2.by_adduct[k][1]) for k in lib.by_adduct)
    rec.update({"reload_seconds": round(time.time() - t0, 1), "reload_equals_build": bool(ok)})
    files = {}
    for n in (f"{PREFIX}.npz", f"{PREFIX}_structs.parquet", f"{PREFIX}_adducts.parquet"):
        raw = (out / n).read_bytes()
        files[n] = [len(raw), hashlib.sha256(raw).hexdigest()]
    rec["files"] = files
    rec["source"] = "the competition's train.parquet through analog_core.library_from_parquet (skip_libs = %r) of the pinned analog files" % (skip,)
    rec["module_sha256"] = hashlib.sha256((Path(a.module_dir) / "analog_core.py").read_bytes()).hexdigest()
    rec["train_sha256_head"] = hashlib.sha256(open(Path(a.train).resolve(), "rb").read(1 << 24)).hexdigest()
    (out / "MANIFEST.json").write_text(json.dumps(rec, indent=1, sort_keys=True) + "\n")
    print(json.dumps(rec, sort_keys=True), flush=True)
    if not ok:
        raise SystemExit("the reloaded library differs from the built one")


if __name__ == "__main__":
    main()
