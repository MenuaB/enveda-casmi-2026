"""EXP026: run stage/nc_stage.py locally on a test table + stage dump (BENCH slices, the visible fixture, SHADOW), the same code path as the notebook cell.

    python run_nc_stage.py --test T.parquet --dump DUMP.pkl --out DIR --mids nc|negonly_poollib|file:PATH [--scorer MIR|FPM] [--tier CAT|CATPLUS] [--budget S] [--device cuda|cpu] [--limit N]
`nc` selects molecules by PLAN A1 (no [M+H]+ / [M-H]- spectrum, 10 ppm numeric check); `negonly_poollib` = BENCH molecules of stratum POOL / LIB whose spectra are all negative mode (the A6 sanity filter).
"""
from __future__ import annotations

import argparse
import json
import subprocess
import sys
from pathlib import Path

import numpy as np
import pandas as pd

REPO = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(REPO / "experiments/exp026/stage"))
import nc_rows as R  # noqa: E402

D = Path("/mnt/weka/mbedrosian/data/enveda-casmi-2026")
V3 = D / "CASMI_Experiment_012/assets/casmi26-v3-models"
BENCH = D / "CASMI_Experiment_019/bench_v1"
UV = "/home/mbedrosian/code/enveda-casmi-2026/CASMI_Experiment_001/.uv-analogue/bin/python"
BASE_CFG = dict(
    universe=str(D / "CASMI_Experiment_020/kaggle/exp020-universe-v1"), tier=str(D / "CASMI_Experiment_026/assets/tier.npy"),
    fp_bits=str(D / "CASMI_Experiment_012/assets/casmi26-v2-pool/fp_bits.npy"), v3code=str(V3 / "code"), v3models=str(V3),
    probe_core=str(D / "CASMI_Experiment_024/runs/bx_bench/probe_core2.py"), runner_pkg=str(D / "CASMI_Experiment_020/mirror_pkg/exp020-mirror-v2"),
    site=str(D / "CASMI_Experiment_019/runs/bench_g1i/ice_site"), wheels=str(D / "CASMI_Experiment_014/inputs/full/casmi26-iceberg/wheels"),
    formula_model=str(REPO / "experiments/exp020/manifests/formula_score_T.json"), nmax=300, a0=1.0, prior_w=0.5, cat_bonus=1.0, fp_w=4.0, agg="mean", workers=8, order="lib_max", max_spectra=4, group=8)


def select(te: pd.DataFrame, how: str):
    sys.path.insert(0, str(V3 / "code"))
    from casmi import chem
    te = te.copy()
    te["nm"] = chem.neutral_mass(te.precursor_mz.values.astype(float), te.adduct.values)
    ad = te.groupby("molecule_id").adduct.agg(lambda s: set(map(str, s))).to_dict()
    nm = te.groupby("molecule_id").nm.agg(list).to_dict()
    if how == "nc":
        return R.nc_molecules({str(k): v for k, v in ad.items()}, {str(k): v for k, v in nm.items()})[0]
    if how == "negonly_poollib":
        st = pd.read_parquet(BENCH / "strata.parquet")
        pol = te.groupby("molecule_id").ionization_mode.agg(lambda s: set(s)).to_dict()
        ok = st[st.stratum.isin(["POOL", "LIB"])].molecule_id.astype(str)
        return sorted(m for m in ok if pol.get(m) == {"negative"})
    if how.startswith("file:"):
        return json.loads(Path(how[5:]).read_text())
    raise SystemExit(f"unknown --mids {how}")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--test", required=True); ap.add_argument("--dump", required=True); ap.add_argument("--out", required=True, type=Path)
    ap.add_argument("--mids", default="nc"); ap.add_argument("--scorer", default="MIR"); ap.add_argument("--tier", default="CAT")
    ap.add_argument("--budget", type=float, default=2700.0); ap.add_argument("--device", default="cuda"); ap.add_argument("--limit", type=int, default=0)
    a = ap.parse_args()
    te = pd.read_parquet(a.test, columns=["molecule_id", "precursor_mz", "adduct", "ionization_mode"])
    mids = select(te, a.mids)
    if a.limit:
        mids = mids[: a.limit]
    a.out.mkdir(parents=True, exist_ok=True)
    cfg = dict(BASE_CFG, mids=mids, test=a.test, dump=a.dump, out=str(a.out), scorer=a.scorer, tier_mode=("CATPLUS" if a.tier.upper().replace("+", "PLUS") in ("CATPLUS", "CAT+") else "CAT"),
               budget_s=a.budget, device=a.device)
    (a.out / "cfg.json").write_text(json.dumps(cfg, indent=1))
    print("molecules", len(mids), "scorer", a.scorer, "tier", cfg["tier_mode"], flush=True)
    r = subprocess.run([UV, str(REPO / "experiments/exp026/stage/nc_stage.py"), str(a.out / "cfg.json")], env={"PYTHONHASHSEED": "0", "PATH": "/usr/bin:/bin"} | {k: v for k, v in __import__("os").environ.items() if k in ("HOME", "OMP_NUM_THREADS", "CUDA_VISIBLE_DEVICES")})
    sys.exit(r.returncode)


if __name__ == "__main__":
    main()
