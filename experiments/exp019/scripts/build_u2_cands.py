"""EXP019 U2: the deep PubChem tail to score. Label-free.

For every molecule with lib_max < LIB_GATE0 (0.9: the pipeline's own gate; U2's tighter gates are rules defined on half T afterwards), the PubChem channel's
ranks 26..200 (K = 200 run, EXP019 run_pc_deep.slurm) that the observation stage has not scored already (not in its superset: base top-60, PubChem top-25,
engine 2 top-40). Writes {molecule_id: [smiles]} for `obs_forward.py --cands`, and a receipt with the counts.

    python build_u2_cands.py --run RUN_G1I --pc200 PC_LISTS_K200.json --out u2_tail_cands.json
"""
from __future__ import annotations

import argparse
import json
import pickle
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import obs_forward as OF  # noqa: E402

LIB_GATE0 = 0.9


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--run", type=Path, required=True)
    ap.add_argument("--pc200", type=Path, required=True)
    ap.add_argument("--out", type=Path, required=True)
    a = ap.parse_args()
    dump = pickle.load(open(a.run / "exp018_pre_dump.pkl", "rb"))
    sup = OF.superset(dump)
    deep = json.loads(a.pc200.read_text())
    std = json.loads((a.run / "pc_lists.json").read_text())
    out, n_gate, n_tail, n_prefix_ok, n_cmp = {}, 0, 0, 0, 0
    for m, tup in dump["BASE_PRE"].items():
        lib_max = tup[2]
        d = deep.get(str(m))
        if d is None:
            continue
        s = std.get(str(m))
        if s is not None:  # parity of the first 25 with the pipeline's own list (the CPU-logits copy may differ in a few molecules)
            n_cmp += 1
            n_prefix_ok += int(d["pc"][:25] == s["pc"][:25])
        if lib_max >= LIB_GATE0:
            continue
        n_gate += 1
        seen = set(sup.get(str(m), []))
        tail = [x for x in d["pc"][:200] if x not in seen]
        if tail:
            out[str(m)] = tail
            n_tail += len(tail)
    a.out.parent.mkdir(parents=True, exist_ok=True)
    a.out.write_text(json.dumps(out))
    rec = {"molecules": len(dump["BASE_PRE"]), "molecules_lib_max_lt_0.9": n_gate, "molecules_with_tail": len(out), "tail_candidates": n_tail,
           "mean_tail_per_molecule": round(n_tail / max(1, len(out)), 1), "first25_identical_to_pipeline_list": f"{n_prefix_ok}/{n_cmp}"}
    a.out.with_suffix(".receipt.json").write_text(json.dumps(rec, indent=2) + "\n")
    print(json.dumps(rec, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
