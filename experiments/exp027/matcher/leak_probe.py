import sys, json
sys.path.insert(0, "/mnt/weka/mbedrosian/code/enveda-casmi-2026/wt-exp027/experiments/exp027/matcher"); sys.path.insert(0, "/mnt/weka/mbedrosian/code/enveda-casmi-2026/wt-exp027")
import pandas as pd, numpy as np
import prep_pools as PP
D27 = PP.D / "CASMI_Experiment_027" / "matcher"
structs = pd.read_parquet(PP.STRUCTS, columns=["key","smiles","formula","twin","fold_scaffold","is_np_examples","n_spectra"])
bad, info = PP.excluded_keys(structs)
ex = json.loads(PP.EXCL.read_text())
npx, cat2, ab = set(ex["NPX"]), set(ex["CAT2"]), set(ex["ABS"])
pools = pd.read_parquet(D27/"pools"/"pools.parquet")
cs = pd.read_parquet(D27/"pools"/"cand_smiles.parquet")
hit = cs[cs.key.isin(bad)]
print("candidate rows with excluded key:", len(hit), "distinct keys", hit.key.nunique())
print("by set: npx", hit.key.isin(npx).sum(), "cat2", hit.key.isin(cat2).sum(), "abs", hit.key.isin(ab).sum(), "other(twin/flag)", (~hit.key.isin(npx|cat2|ab)).sum())
rows = set(hit.row)
hard = pools.hard.apply(lambda a: len(rows & set(a)))
rand = pools.rand.apply(lambda a: len(rows & set(a)))
print("pools with >=1 excluded negative: hard", int((hard>0).sum()), "rand", int((rand>0).sum()), "of", len(pools))
print("total excluded-negative slots: hard", int(hard.sum()), "rand", int(rand.sum()))
print("distinct excluded keys per set in pools:", hit.key.isin(npx).sum(), )
print(hit.head(5).to_string())
print("key in structures:", hit.key.isin(set(structs.key)).mean())
# which are CAT2 ids: are their formula pools?
print("share of hits by set (distinct):", {"npx": hit[hit.key.isin(npx)].key.nunique(), "cat2": hit[hit.key.isin(cat2)].key.nunique(), "abs": hit[hit.key.isin(ab)].key.nunique(), "other": hit[~hit.key.isin(npx|cat2|ab)].key.nunique()})
