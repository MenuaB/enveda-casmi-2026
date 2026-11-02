"""EXP028 A6a: write the native MIST / FRIGID inputs (`labels.tsv`, `split.tsv`, `spec_files/*.ms`, `subformulae/default_subformulae/*.json`) for G-MSG, so the
released `scripts/benchmark_spec2mol.py` runs unmodified (FRIGID venv).

    a6a_msg_native.py [--n 803]        -> CASMI_Experiment_028/a6a/data/msg/
Subformulae come from the released MIST path: parse_spectra -> utils.process_spec_file -> utils.get_output_dict(ppm 20), as `assign_subformulae.py` does.
"""
import argparse
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

from mist import utils as mu

D28 = Path("/mnt/weka/mbedrosian/data/enveda-casmi-2026/CASMI_Experiment_028")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--n", type=int, default=803)
    ap.add_argument("--set", default="g_msg")
    ap.add_argument("--out", default=str(D28 / "a6a/data/msg"))
    a = ap.parse_args()
    out = Path(a.out)
    (out / "spec_files").mkdir(parents=True, exist_ok=True)
    (out / "subformulae/default_subformulae").mkdir(parents=True, exist_ok=True)
    t = pd.read_parquet(D28 / f"evalsets/{a.set}/test.parquet").iloc[:a.n]
    lab = pd.read_parquet(D28 / f"evalsets/{a.set}/labels.parquet").iloc[:a.n]
    rows = []
    n_empty = 0
    for r, l in zip(t.itertuples(), lab.itertuples()):
        name = r.molecule_id
        mz = np.asarray(r.ms2_mzs, float)
        it = np.asarray(r.ms2_normalized_intensities, float)
        ms = [f">compound {name}", f">formula {l.formula}", f">parentmass {r.precursor_mz}", f">ionization {r.adduct}", f">InChi N/A", f">InChIKey {l.truth_key}",
              f"#INSTRUMENT TYPE {r.instrument_type}", "", ">ms2peaks"] + [f"{m} {i}" for m, i in zip(mz, it)]
        (out / "spec_files" / f"{name}.ms").write_text("\n".join(ms) + "\n")
        meta, tuples = mu.parse_spectra(out / "spec_files" / f"{name}.ms")
        spec = mu.process_spec_file(meta, tuples)
        d = mu.get_output_dict(spec_name=name, spec=spec, form=l.formula, mass_diff_type="ppm", mass_diff_thresh=20, ion_type=mu.standardize_adduct(r.adduct))
        if d["output_tbl"] is None:
            n_empty += 1
        (out / "subformulae/default_subformulae" / f"{name}.json").write_text(json.dumps(d, indent=4, default=lambda o: o.item() if hasattr(o, "item") else str(o)))
        rows.append({"dataset": "msg", "spec": name, "name": name, "ionization": mu.standardize_adduct(r.adduct), "formula": l.formula, "smiles": l.truth_smiles,
                     "inchikey": l.truth_key, "instrument": r.instrument_type})
    pd.DataFrame(rows).to_csv(out / "labels.tsv", sep="\t", index=False)
    pd.DataFrame({"name": [r["spec"] for r in rows], "split": "test"}).to_csv(out / "split.tsv", sep="\t", index=False)
    print(f"wrote {len(rows)} spectra to {out}; empty subformula tables: {n_empty}")


if __name__ == "__main__":
    main()
