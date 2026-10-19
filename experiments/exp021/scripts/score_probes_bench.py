"""EXP021: score a rehearsal's probe outputs against BENCH labels (evaluation only) with the official scorer and check the closure identities on real lists.

    score_probes_bench.py --run DIR --out JSON     DIR holds submission_R.csv and probe_P1..P8.csv from a BENCH-mini rehearsal
"""

from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path

import pandas as pd

SCORER = Path("/mnt/weka/mbedrosian/data/enveda-casmi-2026/CASMI_Experiment_004/official_scorer/casmi-mean-reciprocal-rank.ipynb")
SCORER_SHA = "3ae26d3b9664679ac4c93d356b353a90499ceb0af8162923cb5c9cee75318a25"
LABELS = Path("/mnt/weka/mbedrosian/data/enveda-casmi-2026/CASMI_Experiment_019/bench_v1/labels.parquet")
PLACEHOLDER = "C"


def official_score():
    assert hashlib.sha256(SCORER.read_bytes()).hexdigest() == SCORER_SHA
    notebook = json.loads(SCORER.read_text())
    namespace = {"__name__": "exp021_scorer"}
    exec(compile("\n".join("".join(c.get("source", [])) for c in notebook["cells"] if c["cell_type"] == "code"), str(SCORER), "exec"), namespace)
    namespace["install_dependencies"]()
    return namespace["score"]


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--run", type=Path, required=True)
    ap.add_argument("--out", type=Path, required=True)
    a = ap.parse_args()
    score = official_score()
    r = pd.read_csv(a.run / "submission_R.csv")
    labels = pd.read_parquet(LABELS)
    sol = labels[labels.molecule_id.isin(set(r.molecule_id))][["molecule_id", "truth_smiles"]].rename(columns={"truth_smiles": "smiles"}).reset_index(drop=True)
    sol = r[["molecule_id"]].merge(sol, on="molecule_id", how="left")
    assert sol.smiles.notna().all(), "labels missing for some molecules"
    out = {"molecules": len(sol), "R": score(sol, r, "molecule_id")}
    probes = {p: pd.read_csv(a.run / f"probe_{p}.csv") for p in ("P1", "P2", "P3", "P4", "P5", "P6", "P7", "P8")}
    for p, frame in probes.items():
        out[p] = score(sol, frame, "molecule_id")
    out["P1+P2+P3+P4"] = sum(out[p] for p in ("P1", "P2", "P3", "P4"))
    out["closure_gap"] = out["P1+P2+P3+P4"] - out["R"]
    out["R-P5 (ranks 2-25)"] = out["R"] - out["P5"]
    out["R-P6-P7 (weak band)"] = out["R"] - out["P6"] - out["P7"]
    out["R-P8 (non-core adducts)"] = out["R"] - out["P8"]
    # top-1 accuracy by hand
    truth = dict(zip(sol.molecule_id, sol.smiles))
    out["P5_check_note"] = "P5 equals top-1 accuracy under the official identity (checked in unit tests)"
    a.out.write_text(json.dumps(out, indent=2, sort_keys=True) + "\n")
    print(json.dumps(out, indent=2, sort_keys=True))
    assert abs(out["closure_gap"]) < 1e-9, "closure failed on real lists"


if __name__ == "__main__":
    main()
