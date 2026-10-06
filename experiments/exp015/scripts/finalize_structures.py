#!/usr/bin/env python3
"""structures_raw -> structures.parquet (np_like, folds, twins, panels, query source). Records the NP-likeness threshold decision."""
import os, sys, json
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "..", ".."))
import numpy as np, pandas as pd
from casmi_harness import paths, design
from casmi_harness.packed import Packed
from casmi_harness.spectra_flags import spectrum_flags

st = pd.read_parquet(paths.HARNESS + "/structures_raw.parquet")
P = Packed(); m = P.meta
fl = spectrum_flags(m, P.off[1:] - P.off[:-1])
m = m.assign(usable=fl["usable"], query_ok=fl["query_ok"])
g = m[m.query_ok].groupby("official_key")
st = st.merge(pd.DataFrame({"n_query_spectra": g.size(), "query_sources": g.source.agg(lambda s: sorted(set(s)))}).reset_index().rename(columns={"official_key": "key"}), on="key", how="left")
st["n_query_spectra"] = st.n_query_spectra.fillna(0).astype(int)
st["n_usable_spectra"] = st.key.map(m[m.usable].groupby("official_key").size()).fillna(0).astype(int)
thr, stats = design.np_threshold(st)
member = (st.in_coconut_2026 | st.in_lotus_2022 | st.in_npatlas).fillna(False)
st["np_db_member"] = member
st["np_like"] = member | (st.np_likeness >= thr)
tw = design.key_twins(m)
st["twin"] = st.key.map(tw)
# folds over ALL structures with spectra (scaffold groups are twin-merged by assigning the twin-component's min fold afterwards)
st["fold_scaffold"] = design.assign_folds(st.scaffold, None, 5, acyclic_fallback=st.key)
st["fold_key"] = st.key.map(lambda k: design.h32(k) % 5)
for c in ("fold_scaffold", "fold_key"):   # twins must live in one fold
    f = st.groupby(st.twin.fillna(st.key))[c].transform("min"); st[c] = f
nonenv = lambda s: any(not x.startswith("train/enveda") for x in s)
srcs = st.sources.str.split("|")
st["has_nonenveda"] = srcs.map(nonenv)
st["panel"] = np.where(st.is_np_examples | (st.has_timstof & st.np_like), "HOST", np.where(st.np_like & st.has_nonenveda, "EXT", ""))
def qsrc(row):
    qs = row.query_sources
    if qs is None or len(qs) == 0 or (isinstance(qs, float)): return ""
    return sorted(qs, key=lambda s: design.h32(row.key + s))[0]
st["query_source"] = st.apply(qsrc, axis=1)
st["n_query_sources"] = st.query_sources.map(lambda q: 0 if q is None or isinstance(q, float) else len(q))
st["query_sources"] = st.query_sources.map(lambda q: "|".join(q) if isinstance(q, (list, np.ndarray)) else "")
st.to_parquet(paths.HARNESS + "/structures.parquet")
json.dump({"np_threshold": thr, **stats, "n_structures": len(st), "n_np_like": int(st.np_like.sum()),
           "n_query_eligible": int((st.np_like & st.mass.between(*design.QUERY_MASS) & (st.n_query_spectra > 0)).sum()),
           "panel_counts": st.panel.value_counts().to_dict(), "fold_sizes": st.fold_scaffold.value_counts().sort_index().to_dict()},
          open(paths.HARNESS + "/design_stats.json", "w"), indent=1, default=int)
print(open(paths.HARNESS + "/design_stats.json").read())
