"""EXP028 audit: on G-NPX, how many of the generator's top-25 identity hits does A0 already have in its own 25 rows? (labels read for scoring only)

    npx_overlap.py --cands DIR [--run A0_RUN_DIR] -> DIR/a0_overlap.json
"""
import argparse, json, sys
from pathlib import Path
import pandas as pd

REPO = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(REPO))
from casmi_harness import identity  # noqa: E402

D = Path("/mnt/weka/mbedrosian/data/enveda-casmi-2026")
ap = argparse.ArgumentParser()
ap.add_argument("--cands", required=True)
ap.add_argument("--set", default="g_npx")
ap.add_argument("--run", default=str(D / "CASMI_Experiment_027/runs/q4_npx"))
a = ap.parse_args()
sub = pd.read_csv(Path(a.run) / "submission.csv", dtype=str, keep_default_na=False).set_index("molecule_id")
lab = pd.read_parquet(D / f"CASMI_Experiment_028/evalsets/{a.set}/labels.parquet").set_index("molecule_id")
recs = {}
for p in sorted(Path(a.cands).glob("cands_*.jsonl")):
    for l in p.read_text().splitlines():
        if l.strip():
            r = json.loads(l); recs[r["mid"]] = r
cache = {}
def key(s):
    if s not in cache:
        cache[s] = identity.official_key(s, timeout_s=20)
    return cache[s]
rows = []
for mid in lab.index:
    t = lab.loc[mid, "truth_key"]
    a0 = [key(s) for s in str(sub.loc[mid, "smiles"]).split(";") if s] if mid in sub.index else []
    gen = [c[1] for c in (recs.get(mid, {}).get("cands") or [])[:25]]
    rows.append(dict(mid=mid, truth=t, a0_hit=t in a0, a0_rank=(a0.index(t) + 1 if t in a0 else 0), gen_hit=t in gen))
df = pd.DataFrame(rows)
ident = df.groupby("truth").agg(a0_hit=("a0_hit", "max"), gen_hit=("gen_hit", "max")).reset_index()
out = dict(set=a.set, molecules=len(df), identities=len(ident),
           mol_a0_top25=int(df.a0_hit.sum()), mol_gen_top25=int(df.gen_hit.sum()), mol_both=int((df.a0_hit & df.gen_hit).sum()), mol_gen_only=int((~df.a0_hit & df.gen_hit).sum()), mol_a0_only=int((df.a0_hit & ~df.gen_hit).sum()),
           ident_a0_top25=int(ident.a0_hit.sum()), ident_gen_top25=int(ident.gen_hit.sum()), ident_both=int((ident.a0_hit & ident.gen_hit).sum()), ident_gen_only=int((~ident.a0_hit & ident.gen_hit).sum()))
Path(a.cands, "a0_overlap.json").write_text(json.dumps(out, indent=1)); print(json.dumps(out, indent=1))
