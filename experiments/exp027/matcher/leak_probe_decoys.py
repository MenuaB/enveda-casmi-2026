"""EXP027: how many proxy-excluded identities sit in the decoy table (cat_table.parquet) that matcher/data.py draws hypothesis-formula decoys from."""
import json, sys
sys.path.insert(0, "/mnt/weka/mbedrosian/code/enveda-casmi-2026/wt-exp027/experiments/exp027/matcher"); sys.path.insert(0, "/mnt/weka/mbedrosian/code/enveda-casmi-2026/wt-exp027")
import pandas as pd
import prep_pools as PP
D27 = PP.D / "CASMI_Experiment_027" / "matcher"
structs = pd.read_parquet(PP.STRUCTS, columns=["key", "smiles", "formula", "twin", "fold_scaffold", "is_np_examples", "n_spectra"])
bad, info = PP.excluded_keys(structs)
ex = json.loads(PP.EXCL.read_text())
cat = pd.read_parquet(D27 / "cat" / "cat_table.parquet", columns=["key", "mass", "formula"])
hit = cat[cat.key.isin(bad)]
print("cat table rows", len(cat), "excluded identities in it", hit.key.nunique(), {"npx": hit.key.isin(set(ex["NPX"])).sum(), "cat2": hit.key.isin(set(ex["CAT2"])).sum(), "abs": hit.key.isin(set(ex["ABS"])).sum()})
