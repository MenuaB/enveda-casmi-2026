"""EXP031 OVG: a wider reference table for the library overlay, from GNPS's no-propagated export.

The overlay's two libraries are extlib (93% one GNPS synthesis library) and MassBank-harmonized (EXP029 audit). This table adds the rest of GNPS's reference
libraries. Rules applied here:
  - no NIST: every GNPS library whose name contains "nist" is left out (user rule);
  - a row needs a structure RDKit reads (SMILES, else InChI), MS level 2, a known ion mode and at least 3 peaks;
  - the precursor must be explained by the structure under a common adduct within 0.02 Da; the stored precursor is the THEORETICAL m/z of that adduct, so the
    overlay's 10 ppm window compares the query with the structure's own mass, not with a rounded PEPMASS;
  - peaks at or below precursor + 0.5, the 100 most intense, sorted by m/z (the overlay's own query filter and cosine are unchanged);
  - at most CAP spectra per (InChIKey14, ion mode, adduct), the ones with the most peaks.
The MGF is untrusted downloaded data: it is read as text only.

    python build_gnps_wide.py --out CASMI_Experiment_031/libs/gnps_wide
Writes exp031_gnps_wide.parquet and SOURCE.json (source sha256, filters, counts per library, structure overlap with the overlay's current libraries).
"""
from __future__ import annotations

import argparse
import hashlib
import json
from collections import Counter
from pathlib import Path

import numpy as np
import pandas as pd
from rdkit import Chem, RDLogger
from rdkit.Chem import Descriptors

RDLogger.DisableLog("rdApp.*")
D = Path("/mnt/weka/mbedrosian/data/enveda-casmi-2026")
MGF = D / "CASMI_Experiment_029/libs/upstream/ALL_GNPS_NO_PROPOGATED.mgf"
EXT_META = D / "CASMI_Experiment_030/inputs/n1b_mini/exp029-extlib/ext_meta.parquet"
MASSBANK = D / "CASMI_Experiment_030/inputs/n1b_mini/exp029-massbank/spectra.parquet"
P, E, H2O = 1.007276, 0.000549, 18.010565
POS = {"[M+H]+": lambda m: m + P, "[M+Na]+": lambda m: m + 22.989218, "[M+K]+": lambda m: m + 38.963158, "[M+NH4]+": lambda m: m + 18.033823,
       "[M+H-H2O]+": lambda m: m + P - H2O, "[M+H-2H2O]+": lambda m: m + P - 2 * H2O, "[M]+": lambda m: m - E, "[2M+H]+": lambda m: 2 * m + P,
       "[2M+Na]+": lambda m: 2 * m + 22.989218, "[M+2H]2+": lambda m: (m + 2 * P) / 2, "[M+ACN+H]+": lambda m: m + 41.026549 + P}
NEG = {"[M-H]-": lambda m: m - P, "[M+Cl]-": lambda m: m + 34.969402, "[M+HCOO]-": lambda m: m + 44.998201, "[M+CH3COO]-": lambda m: m + 59.013851,
       "[M-H-H2O]-": lambda m: m - P - H2O, "[2M-H]-": lambda m: 2 * m - P, "[M-2H]2-": lambda m: (m - 2 * P) / 2, "[M]-": lambda m: m + E}
TOL, TOPK, CAP = 0.02, 100, 6
STRUCT: dict = {}


def mode_of(text) -> int:
    t = str(text).lower()
    return 1 if t.startswith("p") or "+" in t else (-1 if t.startswith("n") or "-" in t else 0)


def structure(smiles: str, inchi: str):
    """(canonical SMILES, InChIKey14, monoisotopic mass) or None; cached by the raw strings."""
    k = (smiles, inchi)
    if k not in STRUCT:
        mol = None
        s = smiles.strip()
        if s and s.upper() not in ("N/A", "NA", "NONE"):
            mol = Chem.MolFromSmiles(s)
        if mol is None:
            i = inchi.strip().strip('"')
            if i.startswith("InChI="):
                mol = Chem.MolFromInchi(i)
        out = None
        if mol is not None and mol.GetNumAtoms() > 0:
            try:
                key = Chem.MolToInchiKey(mol)
                if key:
                    out = (Chem.MolToSmiles(mol), key[:14], float(Descriptors.ExactMolWt(mol)))
            except Exception:
                out = None
        STRUCT[k] = out
    return STRUCT[k]


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", type=Path, required=True)
    a = ap.parse_args()
    a.out.mkdir(parents=True, exist_ok=True)
    h = hashlib.sha256()
    with open(MGF, "rb") as f:
        for b in iter(lambda: f.read(1 << 24), b""):
            h.update(b)
    drop: Counter = Counter()
    seen: Counter = Counter()
    rows = []
    cur, peaks = {}, []
    with open(MGF, "r", errors="replace") as f:
        for line in f:
            line = line.strip()
            if line == "BEGIN IONS":
                cur, peaks = {}, []
            elif line == "END IONS":
                lib = cur.get("ORGANISM", "")
                seen[lib] += 1
                if "nist" in lib.lower():
                    drop["nist-named library"] += 1
                    continue
                if cur.get("MSLEVEL", "2").strip() not in ("2", ""):
                    drop["ms level"] += 1
                    continue
                try:
                    pm = float(cur.get("PEPMASS", "0").split()[0])
                except ValueError:
                    pm = 0.0
                mode = mode_of(cur.get("IONMODE", ""))
                if pm <= 0 or mode == 0:
                    drop["no precursor or ion mode"] += 1
                    continue
                st = structure(cur.get("SMILES", ""), cur.get("INCHI", ""))
                if st is None:
                    drop["no readable structure"] += 1
                    continue
                smi, key, mass = st
                best = min(((abs(fn(mass) - pm), ad, fn(mass)) for ad, fn in (POS if mode == 1 else NEG).items()))
                if best[0] > TOL:
                    drop["precursor not explained by the structure"] += 1
                    continue
                if len(peaks) < 3:
                    drop["fewer than 3 peaks"] += 1
                    continue
                p = np.array(peaks, dtype=np.float64)
                p = p[(p[:, 0] > 0) & (p[:, 1] > 0) & (p[:, 0] <= best[2] + 0.5)]
                if len(p) < 3:
                    drop["fewer than 3 peaks"] += 1
                    continue
                p = p[np.argsort(-p[:, 1], kind="stable")[:TOPK]]
                p = p[np.argsort(p[:, 0], kind="stable")]
                rows.append((smi, key, round(best[2], 6), mode, best[1], lib, cur.get("SPECTRUMID", ""), p[:, 0].astype(np.float32), (p[:, 1] / p[:, 1].max()).astype(np.float32)))
            elif line and line[0].isdigit():
                q = line.split()
                if len(q) >= 2:
                    try:
                        peaks.append((float(q[0]), float(q[1])))
                    except ValueError:
                        pass
            elif "=" in line:
                k, v = line.split("=", 1)
                cur[k] = v
    df = pd.DataFrame(rows, columns=["smiles", "inchikey14", "precursor_mz", "ion_mode", "adduct", "library", "spectrum_id", "mzs", "intensities"])
    before = len(df)
    df["_n"] = df.mzs.map(len)
    df = df.sort_values(["inchikey14", "ion_mode", "adduct", "_n", "spectrum_id"], ascending=[True, True, True, False, True], kind="stable")
    df = df[df.groupby(["inchikey14", "ion_mode", "adduct"], sort=False).cumcount() < CAP].drop(columns="_n").reset_index(drop=True)
    drop[f"over the cap of {CAP} per (structure, mode, adduct)"] = before - len(df)
    out = a.out / "exp031_gnps_wide.parquet"
    df.to_parquet(out, index=False, compression="zstd")
    # structure overlap with the overlay's current libraries (information only)
    ext = set(pd.read_parquet(EXT_META, columns=["inchikey14"]).inchikey14.astype(str))
    mb = pd.read_parquet(MASSBANK, columns=["smiles", "is_casmi_subset"])
    mbk = set()
    for s in mb[(~mb.is_casmi_subset.astype(bool)) & mb.smiles.notna()].smiles.unique():
        st = structure(str(s), "")
        if st:
            mbk.add(st[1])
    keys = set(df.inchikey14)
    rec = {"experiment": "EXP031", "name": "gnps_wide", "source_file": str(MGF), "source_sha256": h.hexdigest(), "source": "GNPS ALL_GNPS_NO_PROPOGATED.mgf (external.gnps2.org, downloaded 2026-11-12, EXP029)",
           "licence_note": "GNPS reference libraries are CC0 by default; the export also carries GNPS's copies of MassBank, MoNA, HMDB, ReSpect and other libraries under their own licences "
                           "(some non-commercial): flagged, as for MassBank-harmonized in EXP029. Libraries with 'nist' in the name are excluded.",
           "filters": {"precursor_tolerance_da": TOL, "top_peaks": TOPK, "cap_per_structure_mode_adduct": CAP, "adducts_pos": sorted(POS), "adducts_neg": sorted(NEG)},
           "records_in_export": int(sum(seen.values())), "rows_kept": int(len(df)), "dropped": dict(drop), "structures": len(keys),
           "structures_not_in_extlib_or_massbank": len(keys - ext - mbk), "structures_in_extlib": len(keys & ext), "structures_in_massbank": len(keys & mbk),
           "rows_by_mode": {str(k): int(v) for k, v in df.ion_mode.value_counts().items()}, "rows_by_adduct": {str(k): int(v) for k, v in df.adduct.value_counts().items()},
           "rows_by_library": {str(k): int(v) for k, v in df.library.value_counts().items()}, "records_by_library_in_export": dict(seen.most_common()),
           "file": str(out), "file_bytes": out.stat().st_size, "file_sha256": hashlib.sha256(out.read_bytes()).hexdigest()}
    (a.out / "SOURCE.json").write_text(json.dumps(rec, indent=1) + "\n")
    print(json.dumps({k: rec[k] for k in ("records_in_export", "rows_kept", "dropped", "structures", "structures_not_in_extlib_or_massbank", "structures_in_extlib",
                                          "structures_in_massbank", "rows_by_mode", "file_bytes", "file_sha256")}, indent=1))
    print(json.dumps(dict(df.library.value_counts().head(40)), indent=1, default=int))


if __name__ == "__main__":
    main()
