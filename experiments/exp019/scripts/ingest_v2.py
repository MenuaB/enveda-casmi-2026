#!/usr/bin/env python3
"""EXP019 A0: ingest the licence-clean MoNA (MSnLib, CASMI 2012, CASMI 2016) and GNPS-LIBRARY records into a NEW versioned spectra store.

    spectra_v2/  = symlinks to every spectra_v1 shard (train, e180z, massbank) + the new shards written here:
                   mona_msnlib.parquet, mona_casmi2012.parquet, mona_casmi2016.parquet, gnps.parquet
Same row schema and the same `finish` arithmetic as EXP015's build_spectra_store.py, with two changes: adduct spellings of the host's ten
adducts are canonicalised before the mass check, and the in-source-fragment flag uses numeric matching (harness v1.3).
Only the `kept` MoNA exports and the top-level GNPS-LIBRARY.json are read; nothing under external_v2/quarantine/ is touched.

Run with the EXP015 venv, repo root on PYTHONPATH:  sbatch experiments/exp019/scripts/cpu_job.slurm experiments/exp019/scripts/ingest_v2.py
"""
from __future__ import annotations

import collections
import importlib.util
import json
import os
import re
import sys
import zipfile
from pathlib import Path

import numpy as np

REPO = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(REPO))
from casmi_harness import paths  # noqa: E402
from casmi_harness.adducts import host_name, is_regular, normalise, parse  # noqa: E402

D19 = Path("/mnt/weka/mbedrosian/data/enveda-casmi-2026/CASMI_Experiment_019")
OUT = D19 / "spectra_v2"
EXT = Path(paths.EXT)

spec = importlib.util.spec_from_file_location("bss", REPO / "experiments/exp015/scripts/build_spectra_store.py")
B = importlib.util.module_from_spec(spec)
sys.modules["bss"] = B  # multiprocessing pickles B.one_smiles by module name
spec.loader.exec_module(B)  # sets B.OUT = spectra_v1 and mkdirs it (exists); we redirect below
B.OUT = str(OUT)

MONA_FILES = [("MoNA-export-MSnLib-json.zip", "mona_msnlib", "CC-BY-4.0"),
              ("MoNA-export-CASMI_2012-json.zip", "mona_casmi2012", "CC-BY"),
              ("MoNA-export-CASMI_2016-json.zip", "mona_casmi2016", "CC-BY")]
GNPS_KEEP_CLASS = {"1", "2"}  # Library_Class: 1 = gold, 2 = silver. 3+ are putative / insufficient annotation: unreliable labels for a benchmark

_ADDUCT_MAP = {"[M+FA]-": "[M+CH2O2-H]-", "[M+FA-H]-": "[M+CH2O2-H]-", "[M+HCOO]-": "[M+CH2O2-H]-", "[M+H-H2O]+": "[M-H2O+H]+",
               "[M+H-2H2O]+": "[M-2H2O+H]+", "[M-H-H2O]-": "[M-H2O-H]-", "[M-H2O-H]-": "[M-H2O-H]-"}


def canon_adduct(a, pol):
    """Spelling -> the harness name. Bare GNPS forms ('M+H', 'M-H2O+H') get brackets and the charge from the ion mode."""
    if not isinstance(a, str):
        return None
    a = a.strip()
    if not a or a.lower() in ("unk", "n/a", "none", "null"):
        return None
    if not a.startswith("["):
        a = "[" + a + "]" + ("+" if pol > 0 else "-")
    a = re.sub(r"\]\*?$", "]", a)
    a = re.sub(r"^\[(.*)\](\d?)([+-])\*?$", r"[\1]\2\3", a)
    a = _ADDUCT_MAP.get(a, a)
    a = normalise(a)
    if a == "[M+CH2O2]-":  # normalise() expands FA to CH2O2 but the formate anion adduct is M + CH2O2 - H
        a = "[M+CH2O2-H]-"
    return a


def fix_isf(row):
    """v1.3: in-source-fragment flag by numeric match against the host's ten adducts."""
    ad = row["adduct"]
    row["flag_isf"] = bool(ad and (parse(ad) is None or not (is_regular(ad) or host_name(ad) is not None)))
    return row


def mona_records(zpath, source, licence, stats):
    z = zipfile.ZipFile(zpath)
    data = json.load(z.open(z.namelist()[0]))
    for r in data:
        stats["read"] += 1
        md = {m["name"].lower(): m.get("value") for m in r.get("metaData", [])}
        cm = {m["name"].lower(): m.get("value") for m in r["compound"][0].get("metaData", [])} if r.get("compound") else {}
        smiles = cm.get("smiles")
        lvl = md.get("ms level") or md.get("spectrum type")
        if lvl is not None and str(lvl).upper() not in ("MS2", "MS/MS", "2"):
            stats["drop_not_ms2"] += 1
            continue
        if not smiles:
            stats["drop_no_smiles"] += 1
            continue
        mode = (md.get("ionization mode") or md.get("ion mode") or "").lower()
        if mode.startswith("p"):
            pol = 1
        elif mode.startswith("n"):
            pol = -1
        else:
            stats["drop_no_polarity"] += 1
            continue
        try:
            prec = float(md.get("precursor m/z") or md.get("precursor mz"))
        except (TypeError, ValueError):
            stats["drop_no_precursor"] += 1
            continue
        peaks = [p.split(":") for p in (r.get("spectrum") or "").split()]
        if not peaks:
            stats["drop_no_peaks"] += 1
            continue
        mz = [float(p[0]) for p in peaks]
        it = [float(p[1]) for p in peaks]
        ce = [float(x) for x in re.findall(r"\d+(?:\.\d+)?", str(md.get("collision energy") or ""))]
        yield dict(spec_id=f"mona:{source}:{r.get('id')}", source=source, licence=licence, smiles_in=smiles,
                   adduct=canon_adduct(md.get("precursor type"), pol), polarity=pol,
                   instrument=" ".join(str(x) for x in (md.get("instrument type"), md.get("instrument")) if x),
                   precursor_mz=prec, mz=mz, inten=it,
                   # MSnLib (Orbitrap HCD) energies are normalised collision energies; train.parquet stores NCE rows with
                   # eV = NCE * precursor_mz / 500 (ratio 1.000 on its pluskal_ms2 / riken rows), so the same conversion is used here.
                   # The CASMI records state eV or HCD in the string.
                   ce_ev=([round(c * prec / 500.0, 1) for c in ce[:4]] if source == "mona_msnlib" else ce[:4]),
                   ce_units=("NCE" if source == "mona_msnlib" else ("eV" if "eV" in str(md.get("collision energy")) else "unknown")))
    del data


def gnps_records(path, stats):
    data = json.load(open(path))
    for r in data:
        stats["read"] += 1
        stats["class_" + str(r.get("Library_Class"))] += 1
        if str(r.get("ms_level")) != "2":
            stats["drop_not_ms2"] += 1
            continue
        if str(r.get("Library_Class")) not in GNPS_KEEP_CLASS:
            stats["drop_library_class"] += 1
            continue
        smiles = (r.get("Smiles") or "").strip()
        if not smiles or smiles.upper() in ("N/A", "NA", "NONE"):
            stats["drop_no_smiles"] += 1
            continue
        mode = (r.get("Ion_Mode") or "").lower()
        pol = 1 if mode.startswith("p") else (-1 if mode.startswith("n") else 0)
        if not pol:
            stats["drop_no_polarity"] += 1
            continue
        try:
            prec = float(r.get("Precursor_MZ"))
            pk = json.loads(r["peaks_json"])
        except (TypeError, ValueError, KeyError):
            stats["drop_no_precursor_or_peaks"] += 1
            continue
        if not pk:
            stats["drop_no_peaks"] += 1
            continue
        yield dict(spec_id=f"gnps:{r.get('SpectrumID') or r.get('spectrum_id')}", source="gnps_library", licence="CC0-1.0", smiles_in=smiles,
                   adduct=canon_adduct(r.get("Adduct"), pol), polarity=pol, instrument=str(r.get("Instrument") or ""),
                   precursor_mz=prec, mz=[float(p[0]) for p in pk], inten=[float(p[1]) for p in pk], ce_ev=[], ce_units="unknown")
    del data


def link_v1():
    OUT.mkdir(parents=True, exist_ok=True)
    n = 0
    for f in sorted(Path(paths.SPECTRA).glob("*.parquet")):
        if f.name == "keymap.parquet":
            continue
        dst = OUT / f.name
        if not dst.exists():
            dst.symlink_to(f)
            n += 1
    return n


def main():
    report = {"stores": {}, "linked_v1_shards": link_v1()}
    sources = []
    for fn, source, licence in MONA_FILES:
        st = collections.Counter()
        recs = list(mona_records(EXT / "mona" / fn, source, licence, st))
        sources.append((source, recs, st))
        print(source, dict(st), len(recs), flush=True)
    st = collections.Counter()
    recs = list(gnps_records(EXT / "gnps/GNPS-LIBRARY.json", st))
    sources.append(("gnps_library", recs, st))
    print("gnps", dict(st), len(recs), flush=True)
    km = B.key_map([r["smiles_in"] for _, recs, _ in sources for r in recs], int(os.environ.get("SLURM_CPUS_PER_TASK", 8)))
    for source, recs, st in sources:
        rows = [fix_isf(B.finish(r, km)) for r in recs]
        shard = {"mona_msnlib": "mona_msnlib", "mona_casmi2012": "mona_casmi2012", "mona_casmi2016": "mona_casmi2016", "gnps_library": "gnps"}[source]
        B.write(rows, shard + ".parquet")
        keyed = sum(r["official_key"] is not None for r in rows)
        report["stores"][source] = {"shard": shard + ".parquet", "licence": recs[0]["licence"] if recs else None, "records_read": st["read"],
                                    "dropped": {k: v for k, v in st.items() if k.startswith("drop_")}, "rows_written": len(rows),
                                    "rows_with_official_key": keyed, "unique_keys": len({r["official_key"] for r in rows if r["official_key"]}),
                                    "adduct_bad_flag": int(sum(r["flag_adduct_bad"] for r in rows)),
                                    "adduct_rescued": int(sum(bool(r["flag_adduct_bad"]) and bool(r["adduct_alt"]) for r in rows)),
                                    "host_ten_after_rescue": int(sum(host_name(r["adduct_alt"] if (r["flag_adduct_bad"] and r["adduct_alt"]) else r["adduct"]) is not None
                                                                     for r in rows if not (r["flag_adduct_bad"] and not r["adduct_alt"]))),
                                    "gnps_library_class_counts": {k: v for k, v in st.items() if k.startswith("class_")}}
        print(source, report["stores"][source], flush=True)
    (OUT / "ingest_v2_report.json").write_text(json.dumps(report, indent=2, sort_keys=True, default=int) + "\n")
    print(json.dumps(report, indent=2, sort_keys=True, default=int))


if __name__ == "__main__":
    main()
