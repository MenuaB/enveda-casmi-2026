"""EXP023: a dump with no engine lists for a dev set (oracle-formula diagnostics: seeds come only from the reverse-edit index; nothing of R / the engines is used)."""
import pickle
import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import dev_common as C  # noqa: E402

for dset in sys.argv[1:]:
    d = C.DEV / dset
    mids = list(pd.read_parquet(d / "labels.parquet").molecule_id)
    pickle.dump(dict(BASE={m: ([], [], 0.0, []) for m in mids}, PC={m: {"pc": []} for m in mids}, ENG={m: {"smiles": [], "keys": []} for m in mids}, FORM={}, R={m: [] for m in mids}, AN={}, FWD={}),
                open(d / "dump_empty.pkl", "wb"))
    print(dset, len(mids))
