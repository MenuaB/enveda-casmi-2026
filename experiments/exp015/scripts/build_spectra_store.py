#!/usr/bin/env python3
"""Spectra store v1. usage: build_spectra_store.py {keys|train|e180|massbank} [--workers N]
Stage 'keys' builds the official-key map of all unique SMILES from every source; the others write parquet shards.
Output schema (one row per spectrum): see casmi_harness/README.md."""
import argparse, glob, hashlib, json, os, re, sys, time
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "..", ".."))
import numpy as np, pyarrow as pa, pyarrow.parquet as pq, pyarrow.compute as pc
from multiprocessing import Pool
from casmi_harness import paths
from casmi_harness.adducts import *
from casmi_harness.identity import _key_from_stripped
from rdkit import Chem, RDLogger
from rdkit.Chem import rdMolDescriptors, Descriptors
RDLogger.DisableLog("rdApp.*")
OUT = paths.SPECTRA; os.makedirs(OUT, exist_ok=True)
SCHEMA = pa.schema([
    ("spec_id", pa.string()), ("source", pa.string()), ("licence", pa.string()), ("official_key", pa.string()),
    ("smiles", pa.string()), ("formula", pa.string()), ("neutral_mass", pa.float64()), ("polarity", pa.int8()),
    ("adduct", pa.string()), ("instrument_class", pa.string()), ("instrument_raw", pa.string()),
    ("precursor_mz", pa.float64()), ("ce_ev", pa.list_(pa.float32())), ("ce_units", pa.string()),
    ("adduct_err_ppm", pa.float32()), ("adduct_alt", pa.string()), ("flag_adduct_bad", pa.bool_()),
    ("flag_isf", pa.bool_()), ("flag_dup_conflict", pa.bool_()), ("peak_hash", pa.string()),
    ("mz", pa.list_(pa.float64())), ("inten", pa.list_(pa.float32())), ("shipped_key14", pa.string())])

def one_smiles(smi):
    if not isinstance(smi, str): return (smi, None, None, None, None)
    mol = Chem.MolFromSmiles(smi)
    if mol is None: return (smi, None, None, None, None)
    s = Chem.MolToSmiles(mol, isomericSmiles=False)
    return (smi, _key_from_stripped(s, 30), s, rdMolDescriptors.CalcMolFormula(mol), Descriptors.ExactMolWt(mol))

def key_map(smiles, workers):
    cache = os.path.join(OUT, "keymap.parquet")
    have = {}
    if os.path.exists(cache):
        t = pq.read_table(cache).to_pydict()
        have = {s: (k, st, f, m) for s, k, st, f, m in zip(t["smiles_in"], t["key"], t["stripped"], t["formula"], t["mass"])}
    todo = sorted(set(s for s in smiles if isinstance(s, str)) - set(have))
    if todo:
        with Pool(workers) as p:
            for r in p.imap(one_smiles, todo, chunksize=200):
                have[r[0]] = r[1:]
        ks = list(have)
        pq.write_table(pa.table({"smiles_in": ks, "key": [have[k][0] for k in ks], "stripped": [have[k][1] for k in ks],
                                 "formula": [have[k][2] for k in ks], "mass": [have[k][3] for k in ks]}), cache + ".tmp")
        os.replace(cache + ".tmp", cache)
    return have

def inst_class(s):
    s = (s or "").lower()
    if "tims" in s: return "timsTOF"
    if any(x in s for x in ("orbitrap", "qft", "itft", "hybrid ft", "q-exactive", "exactive", "ft-")): return "Orbitrap"
    if any(x in s for x in ("tof", "maxis")): return "QTOF"
    if any(x in s for x in ("qqq", "qq", "triple")): return "QqQ"
    if any(x in s for x in ("trap", "it")): return "IonTrap"
    return "other"

def phash(mz, prec):
    a = np.round(np.asarray(mz, dtype=np.float64)[:60], 3)
    return hashlib.sha1(a.tobytes() + str(round(prec, 3)).encode()).hexdigest()[:20]

def finish(rec, km):
    """rec: dict with smiles_in, adduct, precursor_mz, mz, inten ... -> filled row dict."""
    k = km.get(rec["smiles_in"], (None,) * 4)
    key, stripped, formula, mass = k
    ad = normalise(rec["adduct"]); pol = rec["polarity"]; err = None; alt = ""; bad = False
    p = parse(ad) if ad else None
    if p and mass:
        n, d, z = p
        err = ppm(rec["precursor_mz"], (n * mass + d) / abs(z))
        if abs(err) > 10:
            bad = True
            a = best_adduct(rec["precursor_mz"], mass, pol)
            alt = a[0] if a else ""
    elif mass: bad = True
    isf = bool(ad and (p is None or not (is_regular(ad) or ad in TEST_LIKE)))
    mz = np.asarray(rec["mz"], dtype=np.float64); it = np.asarray(rec["inten"], dtype=np.float32)
    if len(mz) and np.any(np.diff(mz) < 0):
        o = np.argsort(mz); mz, it = mz[o], it[o]
    if len(it) and it.max() > 0: it = it / it.max()
    return dict(spec_id=rec["spec_id"], source=rec["source"], licence=rec["licence"], official_key=key, smiles=stripped,
                formula=formula, neutral_mass=mass, polarity=pol, adduct=ad, instrument_class=inst_class(rec["instrument"]),
                instrument_raw=rec["instrument"], precursor_mz=rec["precursor_mz"], ce_ev=rec["ce_ev"], ce_units=rec["ce_units"],
                adduct_err_ppm=err, adduct_alt=alt, flag_adduct_bad=bad, flag_isf=isf, flag_dup_conflict=False,
                peak_hash=phash(mz, rec["precursor_mz"]), mz=mz.tolist(), inten=it.tolist(), shipped_key14=rec.get("shipped"))

def write(rows, name):
    pq.write_table(pa.Table.from_pylist(rows, schema=SCHEMA), os.path.join(OUT, name + ".tmp"), compression="zstd")
    os.replace(os.path.join(OUT, name + ".tmp"), os.path.join(OUT, name))

def stage_train(workers):
    f = pq.ParquetFile(paths.TRAIN_PARQUET)
    smi = pq.read_table(paths.TRAIN_PARQUET, columns=["normalized_smiles"]).column(0).to_pylist()
    km = key_map(smi, workers); del smi
    idx = 0
    for g in range(f.num_row_groups):
        out = os.path.join(OUT, f"train_{g:03d}.parquet")
        t = f.read_row_group(g).to_pydict(); n = len(t["adduct"])
        if os.path.exists(out): idx += n; continue
        rows = []
        for i in range(n):
            mode = t["ionization_mode"][i]
            ce = t["collision_energy_ev"][i]
            rows.append(finish(dict(spec_id=f"train:{idx+i}", source="train/" + str(t["ingest_lib"][i]), licence="host-provided train.parquet",
                smiles_in=t["normalized_smiles"][i], adduct=t["adduct"][i], polarity=1 if mode == "positive" else -1,
                instrument=t["instrument_type"][i], precursor_mz=t["precursor_mz"][i], mz=t["ms2_mzs"][i] or [], inten=t["ms2_normalized_intensities"][i] or [],
                ce_ev=[abs(x) for x in (ce or [])], ce_units=t["collision_energy_orig_units"][i], shipped=t["inchikey14"][i]), km))
        write(rows, f"train_{g:03d}.parquet"); idx += n
        print("train rg", g, n, flush=True)

LIC_OK = {"https://creativecommons.org/licenses/by/4.0/": "CC-BY-4.0", "https://creativecommons.org/licenses/by/4.0": "CC-BY-4.0",
          "https://creativecommons.org/licenses/by-sa/4.0": "CC-BY-SA-4.0", "https://creativecommons.org/licenses/by-sa/4.0/": "CC-BY-SA-4.0",
          "https://creativecommons.org/publicdomain/zero/1.0/": "CC0-1.0", "https://creativecommons.org/publicdomain/zero/1.0": "CC0-1.0"}

def stage_massbank(workers):
    d = paths.EXT + "/massbank_2026.03/"
    lic = {r["identifier"]: r.get("license") for r in json.load(open(d + "MassBank.json")) if r.get("@type") == "Dataset"}
    recs, cur, peaks = [], {}, False
    drop = {}
    for line in open(d + "MassBank_NISTformat.msp", errors="replace"):
        line = line.rstrip("\n")
        if not line.strip():
            if cur: recs.append(cur)
            cur, peaks = {}, False; continue
        if peaks:
            p = line.split()
            if len(p) >= 2: cur["peaks"].append((float(p[0]), float(p[1])))
        elif line.startswith("Num Peaks:"): peaks = True; cur["peaks"] = []
        elif ": " in line: k, v = line.split(": ", 1); cur[k] = v
    if cur: recs.append(cur)
    keep = []
    for r in recs:
        l = lic.get(r.get("DB#")); name = LIC_OK.get(l)
        if r.get("Spectrum_type") != "MS2" or not r.get("SMILES") or not name:
            drop[str(l) if r.get("Spectrum_type") == "MS2" else "non-MS2"] = drop.get(str(l) if r.get("Spectrum_type") == "MS2" else "non-MS2", 0) + 1; continue
        keep.append((r, name))
    json.dump(drop, open(OUT + "/massbank_dropped_by_licence.json", "w"), indent=1)
    km = key_map([r["SMILES"] for r, _ in keep], workers)
    rows = []
    for r, name in keep:
        ce = re.findall(r"[\d.]+", r.get("Collision_energy", ""))
        units = "NCE" if "NCE" in r.get("Collision_energy", "") else ("eV" if "eV" in r.get("Collision_energy", "") else "unknown")
        mz = [p[0] for p in r["peaks"]]; it = [p[1] for p in r["peaks"]]
        try: prec = float(r.get("PrecursorMZ", "nan"))
        except ValueError: continue
        rows.append(finish(dict(spec_id="massbank:" + r["DB#"], source="massbank_2026.03", licence=name, smiles_in=r["SMILES"], adduct=r.get("Precursor_type"),
            polarity=1 if r.get("Ion_mode", "").upper().startswith("P") else -1, instrument=r.get("Instrument_type", "") + " " + r.get("Instrument", ""),
            precursor_mz=prec, mz=mz, inten=it, ce_ev=[float(x) for x in ce[:1]] if units == "eV" else [], ce_units=units), km))
    write(rows, "massbank.parquet"); print("massbank kept", len(rows), "dropped", drop)

def stage_e180(workers):
    """Zenodo Enveda-180 (CC-BY-4.0): keep only structures whose official key is absent from train (new structures incl. ISF-only)."""
    import gzip, shutil
    tmp = paths.ART + "/tmp/e180_full.parquet"
    if not os.path.exists(tmp):
        with gzip.open(paths.EXT + "/enveda180/enveda-180.parquet.gz", "rb") as fi, open(tmp, "wb") as fo: shutil.copyfileobj(fi, fo, 1 << 24)
    km = key_map([], workers)
    train_keys = set()
    for fn in sorted(glob.glob(OUT + "/train_*.parquet")): train_keys |= set(pq.read_table(fn, columns=["official_key"]).column(0).to_pylist())
    assert len(glob.glob(OUT + "/train_*.parquet")) == 21, "run the train stage to completion first"
    f = pq.ParquetFile(tmp); stats = {"rows": 0, "kept": 0}
    allsmi = pq.read_table(tmp, columns=["smiles"]).column(0).to_pylist()
    km = key_map(allsmi, workers); del allsmi
    idx = 0
    for g, batch in enumerate(f.iter_batches(batch_size=25000, columns=["title", "pepmass", "adduct", "collision_energies", "instrument", "ionmode", "smiles", "mzs", "intensities", "inchikey"])):
        t = batch.to_pydict()
        rows = []
        for i in range(len(t["title"])):
            stats["rows"] += 1
            key = (km.get(t["smiles"][i]) or (None,))[0]
            if key is None or key in train_keys: continue
            mz = [float(x) for x in t["mzs"][i]]; it = [float(x) for x in t["intensities"][i]]
            try: prec = float(t["pepmass"][i]); ce = [float(x) for x in re.findall(r"[\d.]+", t["collision_energies"][i] or "")]
            except ValueError: continue
            rows.append(finish(dict(spec_id="e180z:" + t["title"][i], source="enveda180_zenodo", licence="CC-BY-4.0", smiles_in=t["smiles"][i],
                adduct=t["adduct"][i], polarity=1 if "Pos" in (t["ionmode"][i] or "") else -1, instrument=t["instrument"][i], precursor_mz=prec,
                mz=mz, inten=it, ce_ev=ce[:3], ce_units="eV"), km))
            stats["kept"] += 1
        if rows: write(rows, f"e180z_{g:03d}.parquet")
        print("e180 rg", g, stats, flush=True)
    json.dump(stats, open(OUT + "/e180z_stats.json", "w"))

if __name__ == "__main__":
    ap = argparse.ArgumentParser(); ap.add_argument("stage"); ap.add_argument("--workers", type=int, default=int(os.environ.get("SLURM_CPUS_PER_TASK", 8)))
    a = ap.parse_args(); t = time.time()
    {"train": stage_train, "massbank": stage_massbank, "e180": stage_e180}[a.stage](a.workers); print("done", a.stage, f"{time.time()-t:.0f}s")
