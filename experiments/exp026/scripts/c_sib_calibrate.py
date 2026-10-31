"""EXP026 Part C: fix tau_c on BENCH (edge precision) and the visible fixture (connected share); anchor precision of the lib_max rule on B0's BENCH lists.

Rules: DECISIONS.md items 12-15. One read of each instrument. Spectra of the visible fixture are used as spectra only (no IDs or structures as predictions).

    python c_sib_calibrate.py   -> manifests/sib_thresholds.json, reports/SIB_CALIBRATION.md
"""
from __future__ import annotations

import json
import pickle
import sys
import time
from pathlib import Path

import numpy as np
import pandas as pd

REPO = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(REPO / "experiments/exp026/stage"))
import netlib as N  # noqa: E402

D = Path("/mnt/weka/mbedrosian/data/enveda-casmi-2026")
BENCH = D / "CASMI_Experiment_019/bench_v1"
VIS = D / "CASMI_Experiment_001/raw/release-2fa29c4aa06e93b4/test.parquet"
V3 = D / "CASMI_Experiment_012/assets/casmi26-v3-models/code"
GRID = (0.5, 0.6, 0.7, 0.8, 0.9)
PREC_MIN, CONNECTED_MAX, ANCHOR_LIB = 0.6, 0.10, 0.9
OUT = D / "CASMI_Experiment_026/sib"


def main():
    t0 = time.time()
    OUT.mkdir(parents=True, exist_ok=True)
    sys.path.insert(0, str(V3))
    from casmi import chem
    from rdkit import Chem, DataStructs, RDLogger
    from rdkit.Chem import rdFingerprintGenerator
    RDLogger.DisableLog("rdApp.*")
    table = N.table_masses(REPO / "experiments/exp026/stage/transformations.json")
    gen = rdFingerprintGenerator.GetMorganGenerator(radius=2, fpSize=2048)
    res = dict(grid=list(GRID), table_entries=int(len(table)), per_tau={})
    # BENCH
    te = pd.read_parquet(BENCH / "test.parquet")
    lab = pd.read_parquet(BENCH / "labels.parquet").set_index("molecule_id")
    sp = N.prep_spectra(te, chem.neutral_mass)
    cos, nmt = N.mod_cos_all(sp)
    print(f"bench cos {time.time() - t0:.0f}s", flush=True)
    fps = {m: gen.GetFingerprint(Chem.MolFromSmiles(lab.loc[m, "truth_smiles"])) for m in sp.mols}
    # visible fixture
    tv = pd.read_parquet(VIS)
    sv = N.prep_spectra(tv, chem.neutral_mass)
    cv, nv = N.mod_cos_all(sv)
    print(f"visible cos {time.time() - t0:.0f}s", flush=True)
    for tau in GRID:
        e = N.build_edges(sp, cos, nmt, tau, table)
        tan = [DataStructs.TanimotoSimilarity(fps[a], fps[b]) for a, b, *_ in e]
        prec = float(np.mean(np.array(tan) >= 0.5)) if e else None
        conn = {m for a, b, *_ in e for m in (a, b)}
        ev = N.build_edges(sv, cv, nv, tau, table)
        cv_m = {m for a, b, *_ in ev for m in (a, b)}
        res["per_tau"][str(tau)] = dict(bench_edges=len(e), bench_edge_precision=prec, bench_connected_molecules=len(conn), bench_molecules=len(sp.mols),
                                        bench_edges_cos=sum(1 for x in e if x[4] == "cos"), bench_edges_table=sum(1 for x in e if x[4] == "table"),
                                        visible_edges=len(ev), visible_connected=len(cv_m), visible_molecules=len(sv.mols), visible_connected_share=len(cv_m) / len(sv.mols))
    ok = [t for t in GRID if (res["per_tau"][str(t)]["bench_edge_precision"] or 0) >= PREC_MIN and res["per_tau"][str(t)]["visible_connected_share"] <= CONNECTED_MAX]
    res["tau_c"] = ok[0] if ok else None
    res["sib_usable_network"] = bool(ok)
    # anchors: lib_max >= .9 on B0's BENCH lists (read once)
    dump = pickle.load(open(D / "CASMI_Experiment_024/runs/bx_bench/exp024_stage_dump.pkl", "rb"))
    lib = {m: float(v[2]) for m, v in dump["BASE"].items()}
    keys = pickle.load(open(D / "CASMI_Experiment_026/distinct/keys.pkl", "rb"))
    s = pd.read_csv(D / "CASMI_Experiment_024/runs/bx_bench_replay/submission_B0.csv")
    anc = [(r.molecule_id, keys.get(str(r.smiles).split(";")[0])) for r in s.itertuples() if lib.get(r.molecule_id, 0.0) >= ANCHOR_LIB]
    hit = sum(1 for m, k in anc if k == lab.loc[m, "truth_key"])
    res["anchors"] = dict(rule=f"lib_max >= {ANCHOR_LIB}", n=len(anc), n_correct_rank1=hit, precision=(hit / len(anc)) if anc else None, bench_molecules=len(s))
    res["secs"] = round(time.time() - t0, 1)
    (REPO / "experiments/exp026/manifests/sib_thresholds.json").write_text(json.dumps(res, indent=1))
    L = ["# SIB calibration (Part C): tau_c, anchors", "",
         f"**tau_c = {res['tau_c']}** (smallest grid value with BENCH edge precision ≥ {PREC_MIN} and ≤ {CONNECTED_MAX:.0%} of the visible fixture's molecules connected); usable network: {res['sib_usable_network']}.", "",
         "| tau_c | BENCH edges (cos / table) | BENCH edge precision | BENCH connected | visible edges | visible connected | share |", "|---:|---:|---:|---:|---:|---:|---:|"]
    for t in GRID:
        v = res["per_tau"][str(t)]
        p = "n/a" if v["bench_edge_precision"] is None else f"{v['bench_edge_precision']:.3f}"
        L.append(f"| {t} | {v['bench_edges']} ({v['bench_edges_cos']} / {v['bench_edges_table']}) | {p} | {v['bench_connected_molecules']} / {v['bench_molecules']} | {v['visible_edges']} | {v['visible_connected']} / {v['visible_molecules']} | {v['visible_connected_share']:.3f} |")
    a = res["anchors"]
    L += ["", f"Anchors (`lib_max` ≥ {ANCHOR_LIB}, B0 BENCH lists, one read): {a['n']} of {a['bench_molecules']} molecules; rank-1 correct for {a['n_correct_rank1']} (precision {a['precision']}). The ≥ .9 target is the plan's; "
          "if the measured precision is lower, that is recorded and the rule is not changed (DECISIONS.md item 15)."]
    (REPO / "experiments/exp026/reports/SIB_CALIBRATION.md").write_text("\n".join(L) + "\n")
    print(json.dumps(dict(tau_c=res["tau_c"], usable=res["sib_usable_network"], anchors=res["anchors"], per_tau=res["per_tau"])))


if __name__ == "__main__":
    main()
