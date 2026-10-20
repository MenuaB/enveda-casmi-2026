"""EXP022 Part B: what R's deep orders hold on BENCH v1 (labels read only here), and the probe-score -> molecule-count conversion.

Per BENCH molecule (from the OBS run's exp022_deep_lists.json, which holds R's final keys and the CAT / GEN / PC deep orders, each excluding R's final 25):
truth rank in R's list, truth position in each deep order, and the credit each deep probe would earn (D1: 1/p for CAT p <= 25; D2: 1/(p - 25) for
CAT 26-50; D3: GEN p <= 25; D4: PC p <= 25; D5: D1 for lib_max < .7). Tables per stratum, PubChem core / non-core, half, and for the weak band.

Conversion: a hidden probe score s on N public molecules corresponds to about s * N / c credited molecules, where c is the mean credit of a credited molecule
(the mean of 1/position over molecules whose truth lands in that probe's 25 slots). c is read from BENCH, overall and for the hidden-like subsets.

    bench_deep.py --run DIR --out-prefix experiments/exp022/manifests/bench_deep
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

REPO = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(REPO / "experiments/exp019/replay"))
import evaluate_bench as EB  # noqa: E402

CORE = {"[M+H]+", "[M-H]-"}
PROBES = ("D1", "D2", "D3", "D4", "D5")
N_PUBLIC = 130
SEED = 22


def position(keys: list, truth: str) -> float:
    for i, key in enumerate(keys, 1):
        if key == truth:
            return float(i)
    return np.nan


def per_molecule(deep: dict, labels: pd.DataFrame) -> pd.DataFrame:
    out = []
    for row in labels.itertuples(index=False):
        d = deep.get(row.molecule_id)
        if d is None:
            raise RuntimeError(f"molecule missing from deep lists: {row.molecule_id}")
        t = row.truth_key
        r = position(d["R"], t)
        cat = position([k for _, k in d["CAT"]], t)
        gen = position([k for _, k in d["GEN"]], t)
        pc = position([k for _, k in d["PC"]], t)
        lib = float(d["lib_max"])
        adducts = set(str(row.adducts).split("|"))
        out.append({"molecule_id": row.molecule_id, "stratum": row.stratum, "half": row.half, "lib_max": lib, "weak": lib < 0.7, "core": bool(CORE & adducts),
                    "r_rank": r, "cat_pos": cat, "gen_pos": gen, "pc_pos": pc, "cat_len": len(d["CAT"]), "gen_len": len(d["GEN"]), "pc_len": len(d["PC"])})
    f = pd.DataFrame(out)
    f["rr_R"] = np.where(f.r_rank.notna(), 1.0 / f.r_rank, 0.0)
    f["in_R"] = f.r_rank.notna()
    f["D1"] = np.where(f.cat_pos <= 25, 1.0 / f.cat_pos, 0.0)
    f["D2"] = np.where((f.cat_pos > 25) & (f.cat_pos <= 50), 1.0 / (f.cat_pos - 25), 0.0)
    f["D3"] = np.where(f.gen_pos <= 25, 1.0 / f.gen_pos, 0.0)
    f["D4"] = np.where(f.pc_pos <= 25, 1.0 / f.pc_pos, 0.0)
    f["D5"] = np.where(f.weak, f.D1, 0.0)
    f = f.fillna({"D1": 0.0, "D2": 0.0, "D3": 0.0, "D4": 0.0, "D5": 0.0})
    if (f.in_R & ((f[list(PROBES)] > 0).any(axis=1))).any():
        raise RuntimeError("a deep probe credits a molecule whose truth is in R's final 25")
    return f


def ci(values: np.ndarray, n: int = 2000) -> list:
    v = np.asarray(values, float)
    if not len(v):
        return [None, None]
    rng = np.random.default_rng(SEED)
    means = v[rng.integers(0, len(v), size=(n, len(v)))].mean(1)
    return [round(float(np.quantile(means, 0.025)), 4), round(float(np.quantile(means, 0.975)), 4)]


def table(f: pd.DataFrame) -> dict:
    miss = f[~f.in_R]
    row = {"n": int(len(f)), "R_mrr": round(float(f.rr_R.mean()), 4), "R_in_list": int(f.in_R.sum()), "missed_by_R": int(len(miss)),
           "missed_positions": {
               "CAT_1_25": int((miss.cat_pos <= 25).sum()), "CAT_26_50": int(((miss.cat_pos > 25) & (miss.cat_pos <= 50)).sum()),
               "CAT_51_100": int(((miss.cat_pos > 50) & (miss.cat_pos <= 100)).sum()), "GEN_1_25": int((miss.gen_pos <= 25).sum()),
               "GEN_26_100": int(((miss.gen_pos > 25)).sum()), "PC_1_25": int((miss.pc_pos <= 25).sum()), "PC_26_100": int((miss.pc_pos > 25).sum()),
               "in_no_deep_list": int((miss.cat_pos.isna() & miss.gen_pos.isna() & miss.pc_pos.isna()).sum())},
           "probe_score": {p: round(float(f[p].mean()), 4) for p in PROBES}, "probe_score_ci": {p: ci(f[p].to_numpy()) for p in PROBES},
           "probe_credited": {p: int((f[p] > 0).sum()) for p in PROBES},
           "mean_credit_per_credited": {p: (round(float(f.loc[f[p] > 0, p].mean()), 4) if (f[p] > 0).any() else None) for p in PROBES}}
    return row


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--run", type=Path, required=True)
    ap.add_argument("--out-prefix", type=Path, required=True)
    a = ap.parse_args()
    labels = EB.load_labels()
    deep = json.load(open(a.run / "exp022_deep_lists.json"))
    EB.log_c_read("R+OBS deep profile", "EXP022 Part B: truth positions in R's deep orders on all of BENCH v1 (a measurement of R, not a candidate selection; reruns are continuations)")
    f = per_molecule(deep, labels)
    f.to_csv(str(a.out_prefix) + "_per_molecule.csv", index=False)
    cells = {"ALL": f, "WEAK (lib_max<.7)": f[f.weak], "NOT WEAK": f[~f.weak]}
    for s in ("LIB", "POOL", "PUBCHEM", "ABSENT"):
        cells[s] = f[f.stratum == s]
        cells[f"{s} weak"] = f[(f.stratum == s) & f.weak]
    cells["PUBCHEM core"] = f[(f.stratum == "PUBCHEM") & f.core]
    cells["PUBCHEM non-core"] = f[(f.stratum == "PUBCHEM") & ~f.core]
    cells["LIB+POOL"] = f[f.stratum.isin(["LIB", "POOL"])]
    cells["LIB+POOL weak"] = f[f.stratum.isin(["LIB", "POOL"]) & f.weak]
    cells["core adduct, weak"] = f[f.core & f.weak]
    for h in ("T", "C"):
        cells[f"half {h}"] = f[f.half == h]
    tables = {name: table(g) for name, g in cells.items() if len(g)}
    # conversion: credited molecules ~ score * N / c ; c from several BENCH subsets (the hidden mix is unknown, so a range)
    conv = {}
    for p in PROBES:
        cs = {name: tables[name]["mean_credit_per_credited"][p] for name in ("ALL", "WEAK (lib_max<.7)", "LIB+POOL", "PUBCHEM core", "core adduct, weak") if name in tables}
        vals = [v for v in cs.values() if v]
        conv[p] = {"mean_credit_by_subset": cs, "c_low": min(vals) if vals else None, "c_high": max(vals) if vals else None,
                   "molecules_per_0.001": ([round(0.001 * N_PUBLIC / max(vals), 3), round(0.001 * N_PUBLIC / min(vals), 3)] if vals else None),
                   "one_molecule_at_mean_credit_scores": ([round(min(vals) / N_PUBLIC, 4), round(max(vals) / N_PUBLIC, 4)] if vals else None)}
    # model-based mean credits for probes with no BENCH events (BENCH LIB / POOL truths are all inside R's 25, so CAT / GEN never fire on BENCH)
    near = f[f.stratum.isin(["LIB", "POOL"]) & (f.r_rank >= 2)]
    pc_hits = f.loc[f.D4 > 0, "D4"]
    models = {"uniform_slots_1_25": round(float(np.mean(1.0 / np.arange(1, 26))), 4),
              "bench_pc_deep_shape": round(float(pc_hits.mean()), 4) if len(pc_hits) else None,
              "r_rank_2_25_shape_lib_pool": round(float((1.0 / near.r_rank).mean()), 4) if len(near) else None,
              "model_free_bounds": [0.04, 1.0]}
    vals = [v for k, v in models.items() if k != "model_free_bounds" and v]
    for p in PROBES:
        if conv[p]["c_low"] is None:
            conv[p].update({"bench_events": 0, "model_based_c": models, "c_low": min(vals), "c_high": max(vals),
                            "molecules_per_0.001": [round(0.001 * N_PUBLIC / max(vals), 3), round(0.001 * N_PUBLIC / min(vals), 3)],
                            "one_molecule_at_mean_credit_scores": [round(min(vals) / N_PUBLIC, 4), round(max(vals) / N_PUBLIC, 4)]})
        else:
            conv[p]["bench_events"] = int((f[p] > 0).sum())
    # pre-registered expectation of each hidden probe score from BENCH, weighted by EXP021's implied hidden composition (mid; ABSENT-like zero)
    w = {"LIB": 0.165, "POOL": 0.314, "PUBCHEM": 0.114}
    expect = {p: round(sum(w[s] * float(f.loc[f.stratum == s, p].mean()) for s in w), 4) for p in PROBES}
    lengths = {name: {"median": float(f[f"{name.lower()}_len"].median()), "share_ge_25": round(float((f[f"{name.lower()}_len"] >= 25).mean()), 3),
                      "share_ge_50": round(float((f[f"{name.lower()}_len"] >= 50).mean()), 3)} for name in ("CAT", "GEN", "PC")}
    out = {"run": str(a.run), "n": int(len(f)), "n_public_assumed": N_PUBLIC, "tables": tables, "conversion": conv, "deep_lengths": lengths,
           "hidden_expectation_from_bench": {"weights": w, "expected_scores": expect,
                                             "reading": "BENCH has no catalogue / generated answers below R's cut, so it predicts D1 = D2 = D3 = D5 = 0; any hidden CAT/GEN credit is a class BENCH does not contain"},
           "note": "probe_score = BENCH mean over molecules of the credit a deep probe row would earn; credit only for truths missed by R's final 25."}
    Path(str(a.out_prefix) + ".json").write_text(json.dumps(out, indent=2) + "\n")
    print(json.dumps({k: out[k] for k in ("n", "deep_lengths", "hidden_expectation_from_bench")}, indent=2))
    print(json.dumps({p: {k: v for k, v in c.items() if k != "model_based_c"} for p, c in conv.items()}))
    for name in ("ALL", "WEAK (lib_max<.7)", "LIB", "POOL", "PUBCHEM", "PUBCHEM core", "PUBCHEM non-core", "ABSENT", "half T", "half C"):
        t = tables.get(name)
        if t:
            print(name, t["n"], "R", t["R_mrr"], "missed", t["missed_by_R"], t["missed_positions"], t["probe_score"])


if __name__ == "__main__":
    main()
