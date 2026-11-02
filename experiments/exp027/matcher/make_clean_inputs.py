"""EXP027 Part M (DECISIONS 24): matcher inputs with the proxy identities removed from the NEGATIVES too.

    make_clean_inputs.py [--pools DIR] [--cat DIR] [--out-pools DIR] [--out-cat DIR]

prep_pools.py applied the exclusion set (NPX + harness twin component, CAT2, ABS) to the truths only; the hard-negative lists and the decoy table still held 214 and 360 of those identities. This drops them
from every pool list (order kept; list lengths shrink by at most the number of hits) and from the decoy table (mass order kept), links cand_smiles.parquet unchanged, and recomputes the counts on the written
files. The script fails if any excluded identity remains.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import sys
from pathlib import Path

import pandas as pd
import pyarrow as pa
import pyarrow.parquet as pq

sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.insert(0, str(Path(__file__).resolve().parents[3]))
import prep_pools as PP  # noqa: E402

D27 = PP.D / "CASMI_Experiment_027" / "matcher"


def sha256(p: Path) -> str:
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for b in iter(lambda: f.read(1 << 24), b""):
            h.update(b)
    return h.hexdigest()


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--pools", type=Path, default=D27 / "pools")
    ap.add_argument("--cat", type=Path, default=D27 / "cat")
    ap.add_argument("--out-pools", type=Path, default=D27 / "pools_clean")
    ap.add_argument("--out-cat", type=Path, default=D27 / "cat_clean")
    a = ap.parse_args()
    structs = pd.read_parquet(PP.STRUCTS, columns=["key", "smiles", "formula", "twin", "fold_scaffold", "is_np_examples", "n_spectra"])
    bad, info = PP.excluded_keys(structs)

    cs = pd.read_parquet(a.pools / "cand_smiles.parquet", columns=["row", "key"])
    bad_rows = set(cs.row[cs.key.isin(bad)].tolist())
    t = pq.read_table(a.pools / "pools.parquet")
    n_hard = n_rand = pools_hit = 0
    cols = {}
    for name in ("hard", "rand"):
        new, removed = [], 0
        for lst in t.column(name).to_pylist():
            keep = [r for r in lst if r not in bad_rows]
            removed += len(lst) - len(keep)
            new.append(keep)
        cols[name] = (pa.array(new, type=t.schema.field(name).type), removed, sum(1 for o, n in zip(t.column(name).to_pylist(), new) if len(o) != len(n)))
    n_hard, n_rand = cols["hard"][1], cols["rand"][1]
    t2 = t.set_column(t.schema.get_field_index("hard"), "hard", cols["hard"][0]).set_column(t.schema.get_field_index("rand"), "rand", cols["rand"][0])
    a.out_pools.mkdir(parents=True, exist_ok=True)
    pq.write_table(t2, a.out_pools / "pools.parquet")
    link = a.out_pools / "cand_smiles.parquet"
    if link.exists() or link.is_symlink():
        link.unlink()
    os.symlink(a.pools / "cand_smiles.parquet", link)

    cat = pd.read_parquet(a.cat / "cat_table.parquet")
    keep = ~cat.key.isin(bad)
    a.out_cat.mkdir(parents=True, exist_ok=True)
    cat[keep].to_parquet(a.out_cat / "cat_table.parquet", index=False)

    # verify on the written files
    p2 = pd.read_parquet(a.out_pools / "pools.parquet")
    rows_left = set(r for lst in p2.hard for r in lst) | set(r for lst in p2.rand for r in lst)
    c2 = pd.read_parquet(a.out_cat / "cat_table.parquet", columns=["key", "mass"])
    left = {"pool_negative_rows_in_excluded": len(rows_left & bad_rows), "pool_truths_in_excluded": int(p2.key.isin(bad).sum()), "decoy_table_in_excluded": int(c2.key.isin(bad).sum()),
            "decoy_table_mass_sorted": bool(c2.mass.is_monotonic_increasing)}
    man = {"excluded": info, "pools_in": str(a.pools), "pools_in_sha256": sha256(a.pools / "pools.parquet"), "pools_out": str(a.out_pools), "pools_out_sha256": sha256(a.out_pools / "pools.parquet"),
           "removed_hard_slots": n_hard, "removed_rand_slots": n_rand, "pools_changed_hard": cols["hard"][2], "pools_changed_rand": cols["rand"][2], "pools": len(p2),
           "cat_in_rows": len(cat), "cat_out_rows": int(keep.sum()), "cat_removed": int((~keep).sum()), "cat_out_sha256": sha256(a.out_cat / "cat_table.parquet"), "after": left}
    (a.out_pools / "pools_clean_manifest.json").write_text(json.dumps(man, indent=1))
    print(json.dumps(man, indent=1))
    if left["pool_negative_rows_in_excluded"] or left["pool_truths_in_excluded"] or left["decoy_table_in_excluded"] or not left["decoy_table_mass_sorted"]:
        sys.exit("clean inputs still contain excluded identities (or lost mass order)")


if __name__ == "__main__":
    main()
