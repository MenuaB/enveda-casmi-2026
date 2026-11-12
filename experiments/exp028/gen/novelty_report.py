"""EXP028 B4: the novelty filter on G-ABS candidate lists (harness venv; labels are read for scoring only).

    novelty_report.py --cands DIR [--set g_abs] [--run RUN_DIR_OF_A0_ON_THE_SET] -> DIR/novelty.json
A generated row is novel (PLAN C1) when its official key is (a) not in the universe index (EXP020 universe, `CASMI_Experiment_023/assets/keys_sorted.npy`),
(b) not among A0's 25 rows of the molecule, (c) not among engine 1 / engine 2 / PubChem-channel rows of A0's stage dump. G-ABS truths are absent from PubChem and COCONUT
by construction, so the filter keeps them; the report gives the candidate losses per reason and the top-25 identity count before and after the filter.
NOTE (DECISIONS 49, 2026-11-12): the sentence above is false for the INDEX: every G-ABS truth is a universe member through its public spectrum
(has_spectra), so this filter removes all of them and its 0 of 59 is circular. A novelty filter must exclude by catalogue flag, not by index membership.
"""
import argparse, json, pickle, sys
from pathlib import Path
import numpy as np
import pandas as pd

REPO = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(REPO)); sys.path.insert(0, str(REPO / "experiments/exp023/stage"))
import genlib as GL  # noqa: E402
from casmi_harness import identity  # noqa: E402

D = Path("/mnt/weka/mbedrosian/data/enveda-casmi-2026")
ap = argparse.ArgumentParser()
ap.add_argument("--cands", required=True)
ap.add_argument("--set", default="g_abs")
ap.add_argument("--run", default=str(D / "CASMI_Experiment_027/runs/q4_cat2abs"))
a = ap.parse_args()
run = Path(a.run)
U = GL.KeySet(np.load(D / "CASMI_Experiment_023/assets/keys_sorted.npy", mmap_mode="r"))
sub = pd.read_csv(run / "submission.csv")
dump = pickle.load(open(run / "exp025_stage_dump.pkl", "rb"))
lab = pd.read_parquet(D / f"CASMI_Experiment_028/evalsets/{a.set}/labels.parquet").set_index("molecule_id")
_cache = {}
def key(s):
    if s not in _cache:
        _cache[s] = identity.official_key(s, timeout_s=20)
    return _cache[s]
def a0_rows(mid):
    r = sub.loc[sub.molecule_id == mid, "smiles"]
    return [x for x in str(r.iloc[0]).split(";") if x] if len(r) else []
recs = {}
for p in sorted(Path(a.cands).glob("cands_*.jsonl")):
    for l in p.read_text().splitlines():
        if l.strip():
            r = json.loads(l); recs[r["mid"]] = r
stats = {"molecules_with_candidates": 0, "candidates": 0, "removed_in_universe": 0, "removed_in_a0_25": 0, "removed_in_engine_rows": 0}
hit_before, hit_after, ident_before, ident_after = 0, 0, {}, {}
for mid, r in recs.items():
    cands = r["cands"]
    if not cands:
        continue
    stats["molecules_with_candidates"] += 1
    blocked_a0 = {key(s) for s in a0_rows(mid)} - {None}
    eng = set()
    for s in (dump["BASE"].get(mid) or [[]])[0][:60]:
        eng.add(key(s.split("|")[0]))
    for s in ((dump["ENG"].get(mid) or {}).get("smiles") or [])[:40]:
        eng.add(key(s))
    for s in (dump["PC"].get(mid) or {}).get("pc", []):
        eng.add(key(s))
    eng.discard(None)
    keys = [c[1] for c in cands]
    in_u = U.contains(keys)
    keep = []
    for c, iu in zip(cands, in_u):
        stats["candidates"] += 1
        if iu: stats["removed_in_universe"] += 1; continue
        if c[1] in blocked_a0: stats["removed_in_a0_25"] += 1; continue
        if c[1] in eng: stats["removed_in_engine_rows"] += 1; continue
        keep.append(c)
    t = lab.loc[mid, "truth_key"]
    b = t in [c[1] for c in cands[:25]]; f = t in [c[1] for c in keep[:25]]
    ident_before[t] = ident_before.get(t, False) or b; ident_after[t] = ident_after.get(t, False) or f
out = dict(stats, identities=len(lab.truth_key.unique()), top25_identities_before=int(sum(ident_before.values())), top25_identities_after=int(sum(ident_after.values())), set=a.set)
Path(a.cands, "novelty.json").write_text(json.dumps(out, indent=1)); print(json.dumps(out, indent=1))
