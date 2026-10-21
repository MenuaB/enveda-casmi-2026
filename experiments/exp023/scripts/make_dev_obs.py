"""EXP023: competition directories, simulated-absence files and local input roots for the dev dump runs (R + engine-1 analogue capture, truth hidden from engine 1).

    job A = BENCH ABSENT (59) + C3-time (228)      job B = C3-absent (344)
Each job's competition dir holds test.parquet + sample_submission.csv only (labels never linked); sim.json maps molecule_id -> official keys to hide (truth + key twins).
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import dev_common as C  # noqa: E402
import make_inputs as MI  # noqa: E402

JOBS = {"obsA": ["absent59", "c3time"], "obsB": ["c3abs"]}


def main():
    assets = C.D23 / "package/dump/assets/exp023-probe-assets"
    report = {}
    for job, sets in JOBS.items():
        d = C.DEV / job
        d.mkdir(parents=True, exist_ok=True)
        te = pd.concat([pd.read_parquet(C.DEV / s / "test.parquet") for s in sets], ignore_index=True)
        te.to_parquet(d / "test.parquet", index=False)
        order = list(dict.fromkeys(te.molecule_id))
        pd.DataFrame({"molecule_id": order, "smiles": ["CCO;" * 24 + "CCO"] * len(order)}).to_csv(d / "sample_submission.csv", index=False)
        sim = {}
        for s in sets:
            hf = C.DEV / s / "hide.json"
            if hf.exists():
                sim.update(json.loads(hf.read_text()))
        (d / "sim.json").write_text(json.dumps(sim))
        root = C.D23 / "runs" / f"inputs_{job}"
        report[job] = {"sets": sets, "molecules": len(order), "spectra": int(len(te)), "sim_molecules": len(sim), "input_root": MI.build(str(d), assets, root)["root"]}
    print(json.dumps(report, indent=1))


if __name__ == "__main__":
    main()
