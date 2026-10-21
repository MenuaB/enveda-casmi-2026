"""EXP023 Part B: split the dev dump runs (R + engines + analogues, truth hidden from engine 1 only) into per-set dumps and delete each molecule's truth and key twins from every list.

Engine 2, the PubChem channel and R's fusion saw the truth (only engine 1 had simulated absence), so after the run the truth/twin identities are removed from BASE / ENG / PC / R / analogues / forward-fit
tables (official keys, computed here): the seeds and blocked sets then match the hidden situation, where the answer is in none of R's lists. Residual leakage: neighbours of the truth keep the rank
the truth's presence gave them in engines 2 and R's fusion; this is documented in the report.

    finalize_dev_dump.py --run obsA --sets absent59,c3time [--run obsB --sets c3abs]
Writes DEV/<set>/dump.pkl (replacing the BENCH-ABSENT-only dump of build_dev_absent59 when a fresh run exists) and DEV/<set>/dump_report.json.
"""
from __future__ import annotations

import argparse
import json
import pickle
import sys
from multiprocessing import Pool
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import dev_common as C  # noqa: E402

sys.path.insert(0, str(C.STAGE_DIR))
import genlib as G  # noqa: E402


def load_run_dump(run: str) -> dict:
    """The run's cell-25 dump when it exists; otherwise the same content assembled from the run's files (the stage dump written by the local runner after R, the analogue file written first by cell 25,
    submission_R.csv, and the ICEBERG / GLACIER tables restricted to R's rows)."""
    root = C.D23 / "runs" / run
    if (root / "gen/dump.pkl").exists():
        return pickle.load(open(root / "gen/dump.pkl", "rb"))
    st = pickle.load(open(root / "exp017_stage_dump.pkl", "rb"))
    r = pd.read_csv(root / "submission_R.csv")
    rows = {str(m): [x for x in str(v).split(";") if x] for m, v in zip(r.molecule_id, r.smiles)}
    an = json.loads((root / "exp023_analogues.json").read_text()) if (root / "exp023_analogues.json").exists() else {}
    fwd = {}
    for m, lst in rows.items():
        ice = (st["ICE_SCORES"].get(m) or {}) if isinstance(st["ICE_SCORES"], dict) else {}
        gl = (st["GL_SCORES"].get(m) or {}) if isinstance(st["GL_SCORES"], dict) else {}
        fwd[m] = {x: (ice.get(x), gl.get(x)) for x in lst}
    return dict(BASE={m: (list(v[0][:60]), list(v[1][:60]), v[2]) for m, v in st["BASE"].items()}, PC=st["PC"], ENG=st["ENG"], FORM={}, R=rows, AN=an, FWD=fwd)


def key_of(smiles):
    return smiles, G.official_key(smiles, 10)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--run", required=True)
    ap.add_argument("--sets", required=True)
    ap.add_argument("--workers", type=int, default=8)
    a = ap.parse_args()
    dump = load_run_dump(a.run)
    for dset in a.sets.split(","):
        d = C.DEV / dset
        mids = [m for m in pd.read_parquet(d / "labels.parquet").molecule_id if m in dump["R"]]
        hide = json.loads((d / "hide.json").read_text()) if (d / "hide.json").exists() else {}
        lab = pd.read_parquet(d / "labels.parquet").set_index("molecule_id")
        for m in mids:
            hide.setdefault(m, [lab.loc[m, "truth_key"]])
        smiles = set()
        for m in mids:
            smiles.update(dump["R"][m])
            smiles.update(s.split("|")[0] for s in dump["BASE"][m][0])
            smiles.update(dump["ENG"][m]["smiles"])
            smiles.update((dump["PC"][m].get("pc") or []))
            smiles.update(s for _a, s in dump["AN"].get(m, []))
        with Pool(a.workers) as pool:
            kmap = dict(pool.imap_unordered(key_of, sorted(smiles), chunksize=64))
        out = dict(BASE={}, PC={}, ENG={}, FORM={}, R={}, AN={}, FWD={})
        removed = {"R": 0, "BASE": 0, "ENG": 0, "PC": 0, "AN": 0, "molecules_with_truth_in_R": 0}
        for m in mids:
            hk = set(hide[m])
            keep = lambda s: kmap.get(s.split("|")[0]) not in hk    # noqa: E731
            r = [s for s in dump["R"][m] if keep(s)]
            removed["R"] += len(dump["R"][m]) - len(r)
            removed["molecules_with_truth_in_R"] += int(len(r) < len(dump["R"][m]))
            out["R"][m] = r
            b = dump["BASE"][m]
            idx = [i for i, s in enumerate(b[0]) if keep(s)]
            removed["BASE"] += len(b[0]) - len(idx)
            out["BASE"][m] = tuple([b[k][i] for i in idx] if isinstance(b[k], list) else b[k] for k in range(len(b))) if len(b) >= 3 else b
            e = dump["ENG"][m]
            ei = [i for i, s in enumerate(e["smiles"]) if keep(s)]
            removed["ENG"] += len(e["smiles"]) - len(ei)
            out["ENG"][m] = {k: ([v[i] for i in ei] if isinstance(v, list) and len(v) == len(e["smiles"]) else v) for k, v in e.items()}
            p = dump["PC"][m]
            n_pc = len(p.get("pc") or [])
            pi = [i for i, s in enumerate(p.get("pc") or []) if keep(s)]
            removed["PC"] += n_pc - len(pi)
            out["PC"][m] = {k: ([v[i] for i in pi] if isinstance(v, list) and len(v) == n_pc else v) for k, v in p.items()}
            an = [(sim, s) for sim, s in dump["AN"].get(m, []) if keep(s)]
            removed["AN"] += len(dump["AN"].get(m, [])) - len(an)
            out["AN"][m] = an
            out["FWD"][m] = {s: v for s, v in (dump.get("FWD", {}).get(m) or {}).items() if s in set(r)}
        pickle.dump(out, open(d / "dump.pkl", "wb"))
        (d / "dump_report.json").write_text(json.dumps({"run": a.run, "molecules": len(mids), "removed": removed}, indent=1))
        print(dset, json.dumps(removed))


if __name__ == "__main__":
    main()
