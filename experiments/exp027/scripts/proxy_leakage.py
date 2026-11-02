"""EXP027 Part Q, Q0 + Q6: leakage tests of the proxy fixtures and the mounted-asset listing -> manifests/proxy_leakage.json.

Tests (all CPU, labels only used for the identity counts):
  T1  the competition directory of each proxy input root holds exactly test.parquet, sample_submission.csv, train.parquet (no labels file); a checker run on a
      deliberately polluted copy must FAIL (deliberate-overlap test)
  T2  peak-list overlap, signature (n_peaks, sum m/z, sum intensity) then exact compare: NPX queries vs the FILTERED train = 0; vs the UNFILTERED train = n_npx_spectra
      (deliberate-overlap test: the check must fire on the file that still holds them); CAT2 + ABS queries vs the real train = 0
  T3  filtered train = rows 0..N-1 of the real train (per-row signature equality), no `enveda-np-examples` row left, row count N = 2,538,424
  T4  identity: CAT2 and ABS truth keys absent from every train key convention (official / shipped / pool_train); NPX keys present in train through other libraries
  T5  exclusion key lists for Part M written under the data tree (proxy keys, never in the repo)
Q0 listing: every mounted asset of the A0 input root by extension and size (file names only; contents of spectra-bearing tables are not opened here).
"""
from __future__ import annotations

import hashlib
import json
import shutil
import sys
import tempfile
from collections import defaultdict
from pathlib import Path

import numpy as np
import pandas as pd
import pyarrow.compute as pc
import pyarrow.parquet as pq

REPO = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(REPO))
sys.path.insert(0, str(REPO / "experiments/exp018/scripts"))
import build_shadow as B18  # noqa: E402

D = Path("/mnt/weka/mbedrosian/data/enveda-casmi-2026")
D27 = D / "CASMI_Experiment_027"
TRAIN = D / "CASMI_Experiment_001/raw/release-9423f90ec08b941a/train.parquet"
FILTERED = D27 / "proxy/npx/competition_train/train.parquet"
SLUG = "enveda-CASMI26-molecule-id-mass-spectra"
ALLOWED = ["sample_submission.csv", "test.parquet", "train.parquet"]
OUT = REPO / "experiments/exp027/manifests/proxy_leakage.json"


def signatures(col):
    """Per-row (n_peaks, sum of values) of a list column; empty lists give 0."""
    col = col.combine_chunks()
    off = col.offsets.to_numpy()
    v = pc.list_flatten(col).to_numpy(zero_copy_only=False).astype(np.float64)
    n = np.diff(off)
    s = np.zeros(len(n))
    nz = n > 0
    if len(v):
        s[nz] = np.add.reduceat(v, off[:-1][nz])
    return n, s


def train_signatures(path: Path):
    tb = pq.read_table(path, columns=["ms2_mzs", "ms2_normalized_intensities", "ingest_lib"])
    n, s1 = signatures(tb["ms2_mzs"])
    _, s2 = signatures(tb["ms2_normalized_intensities"])
    return tb, n, s1, s2


def sig_key(n, a, b):
    return (int(n), round(float(a), 6), round(float(b), 6))


def peak_overlap(queries: pd.DataFrame, tb, n, s1, s2, exclude_rows=None) -> dict:
    """Exact (m/z list and intensity list equal) matches of the query spectra among train rows; signature prefilter."""
    qn = queries.ms2_mzs.map(len).to_numpy()
    q1 = queries.ms2_mzs.map(lambda x: float(np.sum(x))).to_numpy()
    q2 = queries.ms2_normalized_intensities.map(lambda x: float(np.sum(x))).to_numpy()
    wanted = defaultdict(list)
    for i in range(len(queries)):
        wanted[sig_key(qn[i], q1[i], q2[i])].append(i)
    cand = [r for r in range(len(n)) if sig_key(n[r], s1[r], s2[r]) in wanted]
    exact = 0
    mz, it = tb["ms2_mzs"], tb["ms2_normalized_intensities"]
    for r in cand:
        a, b = mz[r].as_py(), it[r].as_py()
        for i in wanted[sig_key(n[r], s1[r], s2[r])]:
            if list(queries.ms2_mzs.iloc[i]) == a and list(queries.ms2_normalized_intensities.iloc[i]) == b:
                exact += 1
    return {"signature_candidates": len(cand), "exact_matches": exact}


def comp_dir_check(root: Path) -> dict:
    comp = root / "competitions" / SLUG
    names = sorted(p.name for p in comp.iterdir())
    bad = [n for n in names if n not in ALLOWED]
    return {"names": names, "ok": names == ALLOWED and not bad}


def listing(root: Path) -> dict:
    out = {}
    for m in sorted(p for p in root.iterdir() if p.is_dir() and p.name != "competitions"):
        ext, big, total = defaultdict(int), [], 0
        for f in m.rglob("*"):
            if f.is_file() or (f.is_symlink() and f.resolve().is_file()):
                sz = f.resolve().stat().st_size
                total += sz
                ext[f.suffix.lstrip(".") or "-"] += 1
                if sz > 200e6:
                    big.append((f.relative_to(m).as_posix(), sz))
        out[m.name] = {"files_by_ext": dict(sorted(ext.items(), key=lambda kv: -kv[1])), "bytes": total, "files_over_200MB": sorted(big, key=lambda x: -x[1])[:8]}
    return out


def main() -> None:
    npx_root, cat_root = D27 / "inputs/proxy_npx", D27 / "inputs/proxy_cat2abs"
    res: dict = {"date": "2026-11-02"}
    # T1
    t1 = {"npx": comp_dir_check(npx_root), "cat2abs": comp_dir_check(cat_root)}
    tmp = Path(tempfile.mkdtemp(dir=D27 / "proxy"))
    try:
        fake = tmp / "root" / "competitions" / SLUG
        fake.mkdir(parents=True)
        for n in ALLOWED:
            (fake / n).write_text("x")
        (fake / "labels.parquet").write_text("x")
        t1["deliberate_pollution_detected"] = (comp_dir_check(tmp / "root")["ok"] is False)
    finally:
        shutil.rmtree(tmp)
    res["T1_competition_dirs"] = t1
    # T2 / T3
    npx_q = pd.read_parquet(D27 / "proxy/npx/test.parquet")
    cat_q = pd.read_parquet(D27 / "proxy/cat2abs/test.parquet")
    tb_full, n_f, a_f, b_f = train_signatures(TRAIN)
    tb_flt, n_t, a_t, b_t = train_signatures(FILTERED)
    lib_flt = tb_flt["ingest_lib"].to_numpy(zero_copy_only=False)
    res["T2_peak_overlap"] = {
        "npx_queries": int(len(npx_q)), "cat2abs_queries": int(len(cat_q)),
        "npx_vs_filtered_train": peak_overlap(npx_q, tb_flt, n_t, a_t, b_t),
        "npx_vs_unfiltered_train_deliberate_overlap": peak_overlap(npx_q, tb_full, n_f, a_f, b_f),
        "cat2abs_vs_real_train": peak_overlap(cat_q, tb_full, n_f, a_f, b_f)}
    N = len(n_t)
    res["T3_filtered_train"] = {"rows": int(N), "expected": 2538424, "prefix_signatures_equal": bool(np.array_equal(n_f[:N], n_t) and np.allclose(a_f[:N], a_t, rtol=0, atol=1e-9) and np.allclose(b_f[:N], b_t, rtol=0, atol=1e-9)),
                                "npx_library_rows_left": int((lib_flt == "enveda-np-examples").sum()), "sha256_file": hashlib.sha256(FILTERED.read_bytes()).hexdigest()}
    # T4
    train = B18.load_train_key_sets()
    npx_l = pd.read_parquet(D27 / "proxy/npx/labels.parquet")
    cat_l = pd.read_parquet(D27 / "proxy/cat2abs/labels.parquet")
    cat_s = pd.read_parquet(D27 / "proxy/cat2abs/strata.parquet")
    keys = {"CAT2": set(cat_s[cat_s.set == "CAT2"].truth_key), "ABS": set(cat_s[cat_s.set == "ABS"].truth_key), "NPX": set(npx_l.truth_key)}
    allt = train["official"] | train["shipped"] | train["pool_train"]
    res["T4_identity"] = {k: {"identities": len(v), "in_train_official": len(v & train["official"]), "in_train_shipped": len(v & train["shipped"]), "in_pool_train": len(v & train["pool_train"]),
                              "in_any_train_convention": len(v & allt)} for k, v in keys.items()}
    res["T4_identity"]["train_key_counts"] = {k: len(v) for k, v in train.items() if k != "peak_hash"}
    # T5
    ex = D27 / "proxy/exclusion_keys.json"
    ex.write_text(json.dumps({k: sorted(v) for k, v in keys.items()}))
    res["T5_exclusion_keys"] = {"path": str(ex), "counts": {k: len(v) for k, v in keys.items()}, "sha256": hashlib.sha256(ex.read_bytes()).hexdigest(), "note": "proxy answer identities; data tree only"}
    res["Q0_mount_listing"] = listing(cat_root)
    res["Q0_a0_builds_library_from_mounted_train"] = "frozen cells c35 / c36 of the A0 audit decode (build_spec_cache(os.path.join(COMP, 'train.parquet'), 'work')); see STATUS.md 2026-11-02"
    res["Q0_components_expected_leaky_for_train_identities"] = [
        "casmi-spectrum-model-v1 (sanpier checkpoint trained on every train identity)", "fpnet-full1", "fold-safe FPNet", "natural-product knowledge / panel tables built from train identities",
        "(expected from the plan; not re-derived in code by this script)"]
    ok = (all(v["ok"] for k, v in t1.items() if isinstance(v, dict) and "ok" in v) and t1["deliberate_pollution_detected"]
          and res["T2_peak_overlap"]["npx_vs_filtered_train"]["exact_matches"] == 0
          and res["T2_peak_overlap"]["npx_vs_unfiltered_train_deliberate_overlap"]["exact_matches"] == len(npx_q)
          and res["T2_peak_overlap"]["cat2abs_vs_real_train"]["exact_matches"] == 0
          and res["T3_filtered_train"]["prefix_signatures_equal"] and res["T3_filtered_train"]["npx_library_rows_left"] == 0
          and res["T4_identity"]["CAT2"]["in_any_train_convention"] == 0 and res["T4_identity"]["ABS"]["in_any_train_convention"] == 0
          and res["T4_identity"]["NPX"]["in_train_official"] == len(keys["NPX"]))
    res["all_ok"] = bool(ok)
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(res, indent=1, default=str))
    print(json.dumps({k: v for k, v in res.items() if k != "Q0_mount_listing"}, indent=1, default=str))


if __name__ == "__main__":
    main()
