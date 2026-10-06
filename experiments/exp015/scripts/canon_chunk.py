#!/usr/bin/env python3
"""Official-key canonicalisation of a chunk of 'ID<TAB>SMILES' lines -> parquet.
usage: canon_chunk.py IN.tsv OUT.parquet [--workers N] [--mass-min 100 --mass-max 1300] [--idname cid]
Resumable: skips if OUT exists. Writes OUT.tmp then renames."""
import argparse, os, sys, time
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "..", ".."))
from multiprocessing import Pool
import pyarrow as pa, pyarrow.parquet as pq
from rdkit import Chem, RDLogger
from rdkit.Chem import rdMolDescriptors, Descriptors
from casmi_harness.identity import _key_from_stripped
RDLogger.DisableLog("rdApp.*")
MMIN = MMAX = 0
TIMEOUT = 30

def work(line):
    try:
        cid, smi = line.rstrip("\n").split("\t")[:2]
    except ValueError:
        return None
    mol = Chem.MolFromSmiles(smi)
    if mol is None:
        return (int(cid), None, None, None, None, 0, 0, "parse_fail")
    mass = Descriptors.ExactMolWt(mol)
    if mass < MMIN or mass > MMAX:
        return None
    stripped = Chem.MolToSmiles(mol, isomericSmiles=False)
    nfrag = len(Chem.GetMolFrags(mol))
    if nfrag > 1:   # D-012: salts/mixtures are never candidates; skip the expensive tautomer step (key stays null)
        return (int(cid), None, stripped, rdMolDescriptors.CalcMolFormula(mol), mass, nfrag, Chem.GetFormalCharge(mol), "multi_frag_skipped")
    key = _key_from_stripped(stripped, TIMEOUT)
    flag = "" if key else "canon_fail"
    return (int(cid), key, stripped, rdMolDescriptors.CalcMolFormula(mol), mass,
            len(Chem.GetMolFrags(mol)), Chem.GetFormalCharge(mol), flag)

def init(a, b):
    global MMIN, MMAX
    MMIN, MMAX = a, b

if __name__ == "__main__":
    ap = argparse.ArgumentParser(); ap.add_argument("inp"); ap.add_argument("out")
    ap.add_argument("--workers", type=int, default=int(os.environ.get("SLURM_CPUS_PER_TASK", 8)))
    ap.add_argument("--mass-min", type=float, default=100.0); ap.add_argument("--mass-max", type=float, default=1300.0)
    a = ap.parse_args()
    if os.path.exists(a.out): print("exists, skip"); sys.exit(0)
    t = time.time()
    lines = open(a.inp).readlines()
    with Pool(a.workers, initializer=init, initargs=(a.mass_min, a.mass_max)) as p:
        rows = [r for r in p.imap(work, lines, chunksize=500) if r is not None]
    cols = ["cid", "key", "smiles", "formula", "mass", "n_frag", "charge", "flag"]
    tbl = pa.table({c: [r[i] for r in rows] for i, c in enumerate(cols)})
    pq.write_table(tbl, a.out + ".tmp", compression="zstd"); os.replace(a.out + ".tmp", a.out)
    print(f"{a.inp}: {len(lines)} in, {len(rows)} kept, {sum(1 for r in rows if r[7])} flagged, {time.time()-t:.0f}s")
