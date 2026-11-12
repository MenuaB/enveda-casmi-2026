"""EXP029 Part B: audit of the two external spectral libraries and the v80 scorer output (PLAN §2), read as data (nothing from them is executed or unpickled).

    audit_libraries.py [--out manifests/library_audit.json]

Per library: every file (bytes, sha256), every parquet's columns, dtypes and row count, every .npy's shape and dtype; for every string column, distinct values with counts (all of them
when there are <= 200, else the top 50 and the number of distinct values) for the columns whose name names a source / library / origin / institution / licence / authors / copyright /
comment / instrument / ms type / adduct / ion mode, and a case-insensitive "nist" search over EVERY string column (matching values with counts). MassBank-harmonized: the per-record
`license` distribution and the `is_casmi_subset` count. The overlay's own row filter is re-implemented (not imported) to give the rows each library contributes to the reference set
(Source A: ext_meta rows with >= 3 peaks with m/z > 0 and intensity > 0; Source B: not is_casmi_subset, smiles present, >= 3 such peaks), which become D9's expected counts.
v80: data_audit.json, training_result.json, config_used.json, refit/training histories; sha256 of its final_model.pt and of the public kit's; our train.parquet sha256 against the one the
kit recorded; `external_paths` empty.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import re
from pathlib import Path

import numpy as np
import pandas as pd
import pyarrow.parquet as pq

REPO = Path(__file__).resolve().parents[3]
LIBS = Path("/mnt/weka/mbedrosian/data/enveda-casmi-2026/CASMI_Experiment_029/libs")
EXT = LIBS / "takumuhata__casmi26-extlib"
MB = LIBS / "samartalwar__casmi-2026-spectral-library-massbankharmonized"
V80 = LIBS / "popwenman__casmi26-scorer-train-v80"
TRAIN = Path("/mnt/weka/mbedrosian/data/enveda-casmi-2026/CASMI_Experiment_001/raw/release-9423f90ec08b941a/train.parquet")
PROV_RE = re.compile(r"(?i)source|librar|origin|institut|licen|author|copyright|comment|instrument|ms_type|adduct|ion_mode|ionization")


def sha(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for b in iter(lambda: f.read(1 << 23), b""):
            h.update(b)
    return h.hexdigest()


def files(root: Path) -> dict:
    return {p.relative_to(root).as_posix(): {"bytes": p.stat().st_size, "sha256": sha(p)} for p in sorted(root.rglob("*")) if p.is_file()}


def is_str(s: pd.Series) -> bool:
    """string columns under pandas 2 (object) and 3 (StringDtype, name 'str'); object columns of arrays are not strings"""
    return bool(pd.api.types.is_string_dtype(s))


def value_counts(s: pd.Series) -> dict:
    vc = s.astype("string").fillna("<NA>").value_counts()
    return {"n_distinct": int(len(vc)), "values": {str(k): int(v) for k, v in (vc.items() if len(vc) <= 200 else vc.head(50).items())}, "truncated": bool(len(vc) > 200)}


def nist_scan(df: pd.DataFrame) -> dict:
    out = {}
    for c in df.columns:
        if is_str(df[c]):
            s = df[c].astype("string")
            m = s.str.contains("nist", case=False, na=False)
            if m.any():
                vc = s[m].value_counts()
                out[c] = {"rows": int(m.sum()), "distinct": int(len(vc)), "values": {str(k)[:300]: int(v) for k, v in vc.head(60).items()}}
    return out


def table(path: Path, skip: tuple = ()) -> tuple[dict, pd.DataFrame]:
    pf = pq.ParquetFile(path)
    cols = [f.name for f in pf.schema_arrow if f.name not in skip]
    df = pd.read_parquet(path, columns=cols)
    info = {"rows": int(pf.metadata.num_rows), "columns": {f.name: str(f.type) for f in pf.schema_arrow}}
    info["provenance_columns"] = {c: value_counts(df[c]) for c in df.columns if PROV_RE.search(c) and is_str(df[c])}
    info["string_columns_scanned"] = [c for c in df.columns if is_str(df[c])]
    info["nist_matches"] = nist_scan(df)
    return info, df


def n_good(mz: np.ndarray, it: np.ndarray) -> int:
    return int(((mz > 0) & (it > 0)).sum())


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", type=Path, default=REPO / "experiments/exp029/manifests/library_audit.json")
    a = ap.parse_args()
    res: dict = {}

    # ---- Source A: takumuhata/casmi26-extlib -------------------------------------------------------------------------------
    ext: dict = {"dir": str(EXT), "files": files(EXT), "tables": {}}
    for name in ("ext_meta.parquet", "ext_mass.parquet", "ext_fp_keys.parquet", "coconut_index.parquet"):
        info, df = table(EXT / name)
        ext["tables"][name] = info
        if name == "ext_meta.parquet":
            meta = df
    mz = np.load(EXT / "ext_mz.npy", mmap_mode="r")
    it = np.load(EXT / "ext_in.npy", mmap_mode="r")
    ext["arrays"] = {"ext_mz.npy": {"shape": list(mz.shape), "dtype": str(mz.dtype)}, "ext_in.npy": {"shape": list(it.shape), "dtype": str(it.dtype)}}
    good = np.array([n_good(np.asarray(mz[i]), np.asarray(it[i])) for i in range(len(meta))])
    ext["peaks_per_row"] = {"min": int(good.min()), "median": float(np.median(good)), "max": int(good.max()), "rows_ge3": int((good >= 3).sum()), "rows_lt3": int((good < 3).sum()),
                            "rows_at_cap_128": int((good == mz.shape[1]).sum())}
    ext["overlay_reads"] = ["ext_meta.parquet", "ext_mz.npy", "ext_in.npy", "ext_mass.parquet (only if it has an 'exact_mass' column; it has none, so it is read and ignored)"]
    ext["overlay_reference_rows"] = int((good >= 3).sum())
    ext["meta_index_is_range"] = bool(isinstance(meta.index, pd.RangeIndex) and meta.index.start == 0)
    ext["mass_has_exact_mass_column"] = "exact_mass" in ext["tables"]["ext_mass.parquet"]["columns"]
    ext["distinct_inchikey14"] = int(meta.inchikey14.nunique())
    ext["provenance_columns_present"] = sorted(c for c in meta.columns if re.search(r"(?i)source|librar|origin|licen|author|copyright", c))
    res["takumuhata/casmi26-extlib"] = ext

    # ---- Source B: samartalwar MassBank harmonized ------------------------------------------------------------------------
    mb: dict = {"dir": str(MB), "files": files(MB), "tables": {}}
    info, df = table(MB / "spectra.parquet", skip=())
    mb["tables"]["spectra.parquet"] = {k: v for k, v in info.items()}
    for name in ("structures_with_fingerprints.parquet",):
        mb["tables"][name] = table(MB / name)[0]
    prev = pd.read_csv(MB / "spectra_preview.csv", nrows=5)
    mb["preview_columns"] = list(prev.columns)
    lic = df["license"].astype("string").fillna("<NA>")
    mb["license_distribution"] = {str(k): int(v) for k, v in lic.value_counts().items()}
    mb["is_casmi_subset"] = int(df["is_casmi_subset"].astype(bool).sum())
    peaks = df["mzs"].map(len) if "mzs" in df else None
    keep = (~df["is_casmi_subset"].astype(bool)) & df["smiles"].notna()
    good_b = np.array([n_good(np.asarray(m, dtype=float), np.asarray(i, dtype=float)) for m, i in zip(df["mzs"], df["intensities"])])
    mb["rows_not_casmi_with_smiles"] = int(keep.sum())
    mb["overlay_reference_rows"] = int((keep.to_numpy() & (good_b >= 3)).sum())
    mb["rows_lt3_peaks"] = int((good_b < 3).sum())
    mb["exact_mass_missing"] = int(df["exact_mass"].isna().sum())
    mb["distinct_inchikey"] = int(df["inchikey"].nunique())
    mb["spectrum_id_prefixes"] = {str(k): int(v) for k, v in df["spectrum_id"].astype(str).str.extract(r"^([A-Za-z]+)")[0].value_counts().head(80).items()}
    res["samartalwar/casmi-2026-spectral-library-massbankharmonized"] = mb

    # ---- v80 scorer output --------------------------------------------------------------------------------------------------
    v: dict = {"dir": str(V80), "files": files(V80)}
    sub = V80 / "casmi_spectrum_model_ours_v80"
    for n in ("data_audit.json", "training_result.json", "config_used.json"):
        v[n] = json.loads((sub / n).read_text())
    v["kit_staged_files"] = sorted(p.name for p in (V80 / "kit_staged").iterdir())
    for n in ("environment.json", "sha256.json"):
        if (V80 / "kit_staged" / n).is_file():
            v["kit_staged_" + n] = json.loads((V80 / "kit_staged" / n).read_text())
    v["final_model_sha256"] = sha(sub / "final_model.pt")
    v["kit_staged_final_model_sha256"] = sha(V80 / "kit_staged" / "final_model.pt")
    v["kit_staged_final_model_equals_public_sanpier_pin"] = v["kit_staged_final_model_sha256"] == "44436b2daec64373e66f9120dd2389c24fc83dd9430ebeeac18e3cb49dcb9642"
    v["our_train_sha256"] = sha(TRAIN)
    v["train_sha256_matches"] = v["our_train_sha256"] == v["data_audit.json"]["sources"][0]["sha256"]
    v["external_paths_empty"] = v["config_used.json"].get("external_paths") == []
    v["only_source_is_train"] = [s["path"] for s in v["data_audit.json"]["sources"]]
    log = (V80 / "casmi26-scorer-train-v80.log").read_text(errors="replace")
    v["log_mentions"] = {k: len(re.findall(k, log, flags=re.I)) for k in ("nist", "test.parquet", "external", "massbank", "gnps", "mona")}
    v["log_test_parquet_lines"] = [l[:240] for l in log.splitlines() if re.search("test.parquet", l, re.I)][:10]
    res["popwenman/casmi26-scorer-train-v80"] = v

    a.out.write_text(json.dumps(res, indent=1, sort_keys=True, default=str) + "\n")
    print(json.dumps({"extlib": {k: ext[k] for k in ("overlay_reference_rows", "peaks_per_row", "provenance_columns_present", "distinct_inchikey14", "mass_has_exact_mass_column", "meta_index_is_range")},
                      "extlib_nist": {t: i["nist_matches"] for t, i in ext["tables"].items()},
                      "massbank": {k: mb[k] for k in ("is_casmi_subset", "rows_not_casmi_with_smiles", "overlay_reference_rows", "rows_lt3_peaks", "exact_mass_missing")},
                      "massbank_nist": mb["tables"]["spectra.parquet"]["nist_matches"], "massbank_license": mb["license_distribution"],
                      "v80": {k: v[k] for k in ("final_model_sha256", "train_sha256_matches", "external_paths_empty", "only_source_is_train", "log_mentions", "kit_staged_final_model_equals_public_sanpier_pin")}},
                     indent=1, default=str)[:8000])


if __name__ == "__main__":
    main()
