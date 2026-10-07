#!/usr/bin/env python3
"""Licence ledger from external_v2/*/SOURCE.json + manual determinations. Writes manifests/licence_ledger.json."""
import glob, json, os, sys
E = "/mnt/weka/mbedrosian/data/enveda-casmi-2026/external_v2"
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "manifests")
# item -> (status, licence, evidence/notes)
DET = {
 "pubchem_*": ("use", "PubChem: US-government public domain (NCBI data policy)", "https://pubchem.ncbi.nlm.nih.gov/docs/downloads ; host allowed PubChem for retrieval (CI-031)"),
 "pubchemlite_20260828": ("use", "CC-BY-4.0", "Zenodo 22143400 metadata"),
 "enveda180": ("use", "CC-BY-4.0", "Zenodo 21346580 metadata; host-approved (CI-031)"),
 "coconut_latest": ("use", "CC-BY-4.0", "COCONUT download page; host allowed COCONUT (CI-031)"),
 "coconut_2021": ("use", "CC-BY-4.0", "Zenodo 5336447 / 7704937 metadata"),
 "lotus_frozen": ("use", "CC-BY-4.0 (Zenodo 7534062; LOTUS data are CC0 at source)", "Zenodo 7534062 metadata"),
 "npatlas": ("use", "CC-BY-4.0", "NPAtlas download page / publications (CC BY 4.0)"),
 "massbank_2026.03": ("use-filtered", "per record; kept CC0, CC-BY-4.0, CC-BY-SA-4.0 only", "licence field of each record in MassBank.json; dropped counts in spectra_v1/massbank_dropped_by_licence.json"),
 "mona": ("downloaded-not-yet-ingested", "CC-BY-4.0 (MSnLib via Zenodo 21105617; CASMI 2012/2016 per-record CC BY)", "subagent report; manifests/acquire_mona_gnps.json. Not in spectra store v1."),
 "gnps": ("downloaded-not-yet-ingested", "CC0 (GNPS-LIBRARY, per GNPS docs; no per-record field)", "subagent report; manifests/acquire_mona_gnps.json. Not in spectra store v1."),
 "massspecgym": ("use", "MIT (HF dataset card); host allowed MassSpecGym (CI-031)", "HF roman-bushuiev/MassSpecGym card; underlying spectra from open libraries - no NIST (host-confirmed)"),
}
import fnmatch
items = []
for sj in sorted(glob.glob(E + "/**/SOURCE.json", recursive=True)):
    d = json.load(open(sj)); name = os.path.relpath(os.path.dirname(sj), E)
    det = next((v for k, v in DET.items() if fnmatch.fnmatch(name, k)), None)
    items.append(dict(item=name, status=det[0] if det else ("quarantine" if name.startswith("quarantine") else "unreviewed"), licence=det[1] if det else d.get("licence"),
                      evidence=det[2] if det else d.get("note", ""), bytes=sum(f["bytes"] for f in d["files"]), n_files=len(d["files"]), access_date=d.get("access_date"),
                      files=[{k: f[k] for k in ("file", "bytes", "sha256")} for f in d["files"]]))
code = []
for p in sorted(glob.glob(E + "/code/*/")):
    n = os.path.basename(p.rstrip("/")); lic = next((l for l in os.listdir(p) if l.lower().startswith("licen")), None)
    if lic and os.path.isdir(p + lic): lic = lic + "/license_code.txt"
    head = open(p + lic).read(300).split()[:12] if lic else []; head = " ".join(head)
    code.append(dict(repo=n, licence_file=lic, licence_head=head[:90]))
extra = {}
mg = os.path.join(OUT, "acquire_mona_gnps.json")
if os.path.exists(mg): extra = json.load(open(mg))
summ = {s: sum(1 for i in items if i["status"] == s) for s in {i["status"] for i in items}}
json.dump(dict(items=items, code_repos=code, mona_gnps=extra, summary_by_status=summ, total_bytes=sum(i["bytes"] for i in items),
               excluded_rules=["NIST-derived", "HMDB-derived", "NC/ND", "vendor libraries", "no-licence records"],
               notes=["CFM-ID, METLIN, mzCloud, ICEBERG NIST weights, ICEBERG PubChem atlas, FRIGID CC-BY-NC checkpoints, DreaMS NIST20 heads: NOT downloaded"]),
          open(OUT + "/licence_ledger.json", "w"), indent=1)
print(summ, "bytes", sum(i["bytes"] for i in items))
