"""EXP028 B4: score generated candidate lists (harness venv; this is where the labels are read).

    score.py --set g_abs --cands DIR [--name NAME]   -> DIR/score_<NAME>.json, prints the table
Metrics over MOLECULES with the full denominator (unreached = miss): exact (official key) top-1 / 10 / 25, mean Tanimoto of the top-1 to the truth,
by adduct group (any-core / water-loss-only / negative-only as in the proxy strata), and over IDENTITIES (G-ABS has 97 molecules of 59 identities: an identity is
a hit if any of its molecules is) with a 1,000-resample identity bootstrap (seed 28).
"""
import argparse
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

D28 = Path("/mnt/weka/mbedrosian/data/enveda-casmi-2026/CASMI_Experiment_028")


def tanimoto(a, b):
    from rdkit import Chem, DataStructs
    from rdkit.Chem import rdFingerprintGenerator
    g = rdFingerprintGenerator.GetMorganGenerator(radius=2, fpSize=4096)
    ma, mb = Chem.MolFromSmiles(a), Chem.MolFromSmiles(b)
    if ma is None or mb is None:
        return 0.0
    return DataStructs.TanimotoSimilarity(g.GetFingerprint(ma), g.GetFingerprint(mb))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--set", required=True)
    ap.add_argument("--cands", required=True)
    ap.add_argument("--name", default="main")
    a = ap.parse_args()
    lab = pd.read_parquet(D28 / f"evalsets/{a.set}/labels.parquet")
    strata = pd.read_parquet(D28 / f"evalsets/{a.set}/strata.parquet")
    te = pd.read_parquet(D28 / f"evalsets/{a.set}/test.parquet", columns=["molecule_id", "adduct"])
    recs = {}
    for p in sorted(Path(a.cands).glob("cands_*.jsonl")):
        for l in p.read_text().splitlines():
            if l.strip():
                r = json.loads(l)
                recs[r["mid"]] = r
    rows = []
    adducts = te.groupby("molecule_id").adduct.agg(lambda s: sorted(set(s)))
    for r in lab.itertuples():
        rec = recs.get(r.molecule_id)
        keys = [c[1] for c in rec["cands"]] if rec else []
        rank = keys.index(r.truth_key) + 1 if r.truth_key in keys else 0
        top1 = rec["cands"][0][0] if rec and rec["cands"] else None
        ad = adducts.get(r.molecule_id, [])
        grp = "positive_core" if any(x in ("[M+H]+", "[M+Na]+", "[M+NH4]+", "[M+K]+") for x in ad) else ("water_loss_only" if any("H2O" in x for x in ad if "+" in x) else "no_positive_ion")
        rows.append({"molecule_id": r.molecule_id, "truth_key": r.truth_key, "rank": rank, "reached": bool(rec and rec["status"] == "ok" and rec["cands"]),
                     "status": rec["status"] if rec else "missing", "n_cands": len(keys), "tani1": tanimoto(top1, r.truth_smiles) if top1 else 0.0,
                     "adducts": "|".join(ad), "group": grp})
    df = pd.DataFrame(rows)
    df.to_csv(Path(a.cands) / f"per_molecule_{a.name}.csv", index=False)

    def rates(d):
        return {"n": int(len(d)), "top1": int((d["rank"] == 1).sum()), "top10": int(((d["rank"] >= 1) & (d["rank"] <= 10)).sum()), "top25": int(((d["rank"] >= 1) & (d["rank"] <= 25)).sum()),
                "reached": int(d.reached.sum()), "mean_tanimoto_top1": float(d.tani1.mean())}

    out = {"set": a.set, "molecules": rates(df), "by_group": {g: rates(d) for g, d in df.groupby("group")}}
    ident = df.groupby("truth_key").agg(rank=("rank", lambda r: min([x for x in r if x > 0], default=0)), reached=("reached", "max")).reset_index()
    out["identities"] = {"n": int(len(ident)), "top1": int((ident["rank"] == 1).sum()), "top10": int(((ident["rank"] >= 1) & (ident["rank"] <= 10)).sum()),
                         "top25": int(((ident["rank"] >= 1) & (ident["rank"] <= 25)).sum()), "reached": int(ident.reached.sum())}
    rng = np.random.default_rng(28)
    boots = []
    rk = ident["rank"].to_numpy()
    for _ in range(1000):
        s = rng.integers(0, len(rk), len(rk))
        boots.append(((rk[s] >= 1) & (rk[s] <= 25)).mean())
    out["identities"]["top25_rate_ci95"] = [float(np.percentile(boots, 2.5)), float(np.percentile(boots, 97.5))]
    out["status_counts"] = df.status.str.slice(0, 40).value_counts().to_dict()
    Path(a.cands, f"score_{a.name}.json").write_text(json.dumps(out, indent=1))
    print(json.dumps(out, indent=1))


if __name__ == "__main__":
    main()
