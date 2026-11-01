"""EXP026: label-free overlap of the NC rows with A0's rows on a finished local run (descriptive; nothing is tuned on it; no labels are read).

    python nc_overlap.py A0_BEFORE_NC.csv NC_REPLAY.csv OUT.json
Per molecule with a changed row: A0 rank-1 == NC rank-1; mean top-5 / top-25 overlap (standard InChIKey14 of the SMILES); where A0's rank-1 sits in the NC row.
"""
import json
import sys

import numpy as np
import pandas as pd
from functools import lru_cache
from rdkit import Chem, RDLogger

RDLogger.DisableLog("rdApp.*")


@lru_cache(None)
def key(s):
    m = Chem.MolFromSmiles(s)
    return Chem.MolToInchiKey(m)[:14] if m is not None else s


a = pd.read_csv(sys.argv[1]).set_index("molecule_id").smiles
b = pd.read_csv(sys.argv[2]).set_index("molecule_id").smiles
ids = [i for i in a.index if i in b.index and a[i] != b[i]]
t1 = t5 = t25 = 0.0
rk = []
for i in ids:
    A = [key(s) for s in a[i].split(";")]
    B = [key(s) for s in b[i].split(";")]
    t1 += A[0] == B[0]
    t5 += len(set(A[:5]) & set(B[:5])) / 5
    t25 += len(set(A) & set(B)) / 25
    rk.append(B.index(A[0]) + 1 if A[0] in B else 99)
rk = np.array(rk)
out = dict(molecules=int(len(a)), changed_rows=len(ids), a0_rank1_equals_nc_rank1=round(t1 / len(ids), 3), mean_top5_overlap=round(t5 / len(ids), 3), mean_top25_overlap=round(t25 / len(ids), 3),
           a0_rank1_in_nc_row=dict(rank1=round(float(np.mean(rk == 1)), 3), rank2_5=round(float(np.mean((rk >= 2) & (rk <= 5))), 3), rank6_20=round(float(np.mean((rk >= 6) & (rk <= 20))), 3),
                                   rank21_25=round(float(np.mean((rk >= 21) & (rk <= 25))), 3), absent=round(float(np.mean(rk == 99)), 3)))
open(sys.argv[3], "w").write(json.dumps(out, indent=1))
print(json.dumps(out))
