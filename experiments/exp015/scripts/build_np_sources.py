#!/usr/bin/env python3
"""Extract NP/curated structure sources into (src, src_id, smiles, year) rows and unique-SMILES chunk files for canon_chunk.py."""
import os, sys, zipfile, gzip
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "..", ".."))
import pandas as pd
from casmi_harness import paths
E = paths.EXT; A = paths.ART; os.makedirs(A + "/np_uniq", exist_ok=True)
rows = []
def add(src, ids, smiles, year=None):
    d = pd.DataFrame({"src": src, "src_id": [str(i) for i in ids], "smiles": smiles, "year": year}).dropna(subset=["smiles"])
    rows.append(d); print(src, len(d), flush=True)
z = zipfile.ZipFile(E + "/coconut_latest/coconut_csv-10-2026.zip")
d = pd.read_csv(z.open(z.namelist()[0]), usecols=["identifier", "canonical_smiles", "np_likeness"])
add("coconut_2026", d.identifier, d.canonical_smiles)
d = pd.read_csv(E + "/coconut_2021/COCONUT4MetFrag_april.csv", usecols=["coconut_id", "clean_smiles"]); add("coconut_2021", d.coconut_id, d.clean_smiles)
d = pd.read_csv(E + "/coconut_2021/COCONUT_Jan2022.csv", usecols=["coconut_id", "SMILES"]); add("coconut_2022", d.coconut_id, d.SMILES)
d = pd.read_csv(E + "/npatlas/NPAtlas_download.tsv", sep="\t", usecols=["npaid", "compound_smiles", "original_reference_year"])
add("npatlas", d.npaid, d.compound_smiles, d.original_reference_year)
d = pd.read_csv(E + "/lotus_frozen/validated_referenced_structure_organism_pairs.tsv.gz", sep="\t", usecols=["structureCleaned_smiles2D", "structureCleaned_inchikey2D"]).drop_duplicates("structureCleaned_inchikey2D")
add("lotus_2022", d.structureCleaned_inchikey2D, d.structureCleaned_smiles2D)
d = pd.read_csv(E + "/pubchemlite_20260828/PubChemLite_exposomics_20260828.csv", usecols=["Identifier", "SMILES"]); add("pubchemlite", d.Identifier, d.SMILES)
allr = pd.concat(rows, ignore_index=True)
uniq = pd.Series(allr.smiles.unique(), name="smiles").reset_index(drop=True)
allr["uidx"] = allr.smiles.map(pd.Series(range(len(uniq)), index=uniq))
allr.drop(columns="smiles").to_parquet(A + "/np_src_rows.parquet")
for i in range(0, len(uniq), 100000):
    uniq.iloc[i:i + 100000].to_frame().assign(idx=lambda x: x.index)[["idx", "smiles"]].to_csv(A + f"/np_uniq/chunk_{i//100000:04d}.tsv", sep="\t", header=False, index=False)
print("unique smiles", len(uniq), "chunks", (len(uniq) + 99999) // 100000)
