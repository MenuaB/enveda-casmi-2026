"""EXP020 D: parity and throughput of the Mirror runner v2 against v1 on the same items (per-spectrum items, BENCH candidate sets).

    python mirror_bench.py --mols 6 --k 600 --variants v1,v2w8bs32,v2w8bs128,v2w8bs128fp16 --out DIR
Variants: v1 = exp017-mirror-v1 runner; v2w<W>bs<B>[fp16|bf16] = exp020-mirror-v2 with W featurisation workers, batch B.
Writes DIR/bench.json (seconds, jobs/s, meta timings, parity vs v1: max |diff|, mean |diff|, Spearman).
"""
from __future__ import annotations

import argparse
import json
import re
import subprocess
import sys
import time
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import common as C  # noqa: E402

V1 = C.MIRROR_PKG
V2 = C.D20 / "mirror_pkg/exp020-mirror-v2"
WHEELS = C.D14 / "casmi26-iceberg/wheels"
SITE = C.D19 / "runs/bench_g1i/ice_site"
MIRROR_ADDUCTS = {"[M+Cl]-", "[M+H]+", "[M+K]+", "[M+NH4]+", "[M+Na]+", "[M-H2O+H]+", "[M-H]-", "[M]+"}


def items_for(mols: list, k: int) -> list:
    te = pd.read_parquet(C.BENCH / "test.parquet")
    te = te[te.molecule_id.isin(mols) & te.adduct.isin(MIRROR_ADDUCTS)]
    items = []
    for r in te.itertuples(index=False):
        cands = pd.read_parquet(C.D20 / f"cand/mol/{r.molecule_id}.parquet", columns=["smiles"]).smiles.tolist()[:k]
        sp = dict(mz=[float(x) for x in r.ms2_mzs], it=[float(x) for x in r.ms2_normalized_intensities], prec=float(r.precursor_mz), adduct=r.adduct, mode=r.ionization_mode,
                  instrument=r.instrument_type, ce_ev=[float(x) for x in r.collision_energy_ev] if r.collision_energy_ev is not None else None,
                  ce_orig=r.collision_energy_orig, ce_units=r.collision_energy_orig_units)
        items.append(dict(mid=f"{r.molecule_id}|{r.spectrum_id}", spectra=[sp], cands=cands))
    return items


def run(variant: str, items: list, out: Path) -> dict:
    m = re.fullmatch(r"v2w(\d+)bs(\d+)(fp16|bf16)?", variant)
    pkg = V1 if variant == "v1" else V2
    inp, res = out / f"{variant}_in.json", out / f"{variant}_out.json"
    inp.write_text(json.dumps(items))
    cmd = [str(C.GPU_PY), str(pkg / "gl_runner.py"), str(pkg), str(inp), str(res), "--device", "cuda", "--site", str(SITE), "--wheels", str(WHEELS), "--adducts", "trained", "--quiet"]
    if m:
        cmd += ["--workers", m.group(1), "--bs", m.group(2), "--amp", m.group(3) or "none"]
    t0 = time.time()
    r = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
    wall = time.time() - t0
    meta = json.loads(Path(str(res) + ".meta.json").read_text())
    n_jobs = int(meta.get("n_pred", 0))
    rec = dict(variant=variant, wall_s=round(wall, 1), status=meta.get("status"), n_pred=n_jobs, n_scored=meta.get("n_scored"), jobs_per_s_wall=round(n_jobs / wall, 1),
               **{k: meta.get(k) for k in ("t_pred", "t_feat", "t_gpu", "t_post", "t_wait_features", "t_load", "pred_per_s", "bs_final", "n_pred_fail", "n_feat_fail", "workers", "amp")})
    if meta.get("status") != "ok":
        rec["tail"] = r.stdout[-1500:]
    return rec


def parity(a: dict, b: dict) -> dict:
    x, y = [], []
    for mid, row in a.items():
        for s, v in row.items():
            w = b.get(mid, {}).get(s)
            if v is not None and w is not None:
                x.append(v); y.append(w)
    x, y = np.array(x), np.array(y)
    d = np.abs(x - y)
    from scipy.stats import spearmanr
    return dict(n=int(len(x)), max_abs=float(d.max()) if len(d) else None, mean_abs=float(d.mean()) if len(d) else None, p99_abs=float(np.quantile(d, 0.99)) if len(d) else None,
                spearman=float(spearmanr(x, y)[0]) if len(x) > 2 else None, n_null_a=sum(v is None for r in a.values() for v in r.values()), n_null_b=sum(v is None for r in b.values() for v in r.values()))


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--mols", type=int, default=6)
    ap.add_argument("--k", type=int, default=600)
    ap.add_argument("--variants", default="v1,v2w8bs32,v2w8bs128")
    ap.add_argument("--out", type=Path, required=True)
    a = ap.parse_args()
    a.out.mkdir(parents=True, exist_ok=True)
    st = pd.read_parquet(C.BENCH / "strata.parquet")
    pool = [m for m in st[(st.half == "T") & (st.stratum == "PUBCHEM") & (~st.mirror_seen)].molecule_id if (C.D20 / f"cand/mol/{m}.parquet").exists()]
    mols = sorted(pool)[: a.mols]
    items = items_for(mols, a.k)
    print("items", len(items), "jobs (cand x spectrum)", sum(len(i["cands"]) for i in items), flush=True)
    rows, outs = [], {}
    for v in a.variants.split(","):
        rec = run(v, items, a.out)
        outs[v] = json.loads((a.out / f"{v}_out.json").read_text())
        if v != a.variants.split(",")[0]:
            rec["parity_vs_first"] = parity(outs[a.variants.split(",")[0]], outs[v])
        rows.append(rec)
        print(json.dumps(rec), flush=True)
    (a.out / "bench.json").write_text(json.dumps(rows, indent=1))


if __name__ == "__main__":
    main()
