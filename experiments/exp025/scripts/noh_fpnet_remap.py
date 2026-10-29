"""EXP025 Part B: engine 1's FPNet on molecules without [M+H]+: native spectra vs the spectra relabelled as [M+H]+ / [M-H]-.

Why does the fingerprint model fail on these spectra: is it adduct-blind (it ignores the adduct) or is the input wrong (a relabelled spectrum would help)?
Arms, per molecule (labels used for diagnosis only):
  native     the spectra as measured (the pipeline's own input)
  relabel    adduct label replaced by [M+H]+ / [M-H]-, precursor m/z unchanged
  shift      adduct label replaced and the precursor m/z shifted by the adduct mass difference (neutral mass kept; EXP020's remap)
Measures (A+B FPNet logits z, as in the PubChem channel):
  * per-spectrum-set AUROC of z against the truth's own fingerprint bits (does the logit vector carry the truth's fingerprint at all?)
  * the truth's rank inside the EXP020 formula-restricted candidate set (k <= 3 formulas, all candidates) by
    FP = native-style f.z, FP+prior = z(f.z) + 0.5 z(prior), prior alone; recall at 25 / 200 / 500 / 1000 (500 = the NOH list's N_max).
Also reported for HAS_H molecules whose spectra are mixed (relabelling touches only their non-[M+H]+ spectra) and unchanged for pure-[M+H]+ molecules.

    noh_fpnet_remap.py OUT_DIR [--limit N] [--procs P]
"""

from __future__ import annotations

import argparse
import glob
import json
import sys
import time
from multiprocessing import Pool
from pathlib import Path

import numpy as np
import pandas as pd

REPO = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(REPO / "experiments/exp024/scripts"))
import part_c as PC  # noqa: E402

EB = PC.EB
D24 = Path("/mnt/weka/mbedrosian/data/enveda-casmi-2026/CASMI_Experiment_024")
D20 = Path("/mnt/weka/mbedrosian/data/enveda-casmi-2026/CASMI_Experiment_020")
V3 = Path("/mnt/weka/mbedrosian/data/enveda-casmi-2026/CASMI_Experiment_012/assets/casmi26-v3-models")
POOL = Path("/mnt/weka/mbedrosian/data/enveda-casmi-2026/CASMI_Experiment_012/assets/casmi26-v2-pool")
REMAP = {"[M+NH4]+": "[M+H]+", "[M-H2O+H]+": "[M+H]+", "[M-2H2O+H]+": "[M+H]+", "[M+Na]+": "[M+H]+", "[M+K]+": "[M+H]+", "[M]+": "[M+H]+",
         "[M-H2O-H]-": "[M-H]-", "[M+CH2O2-H]-": "[M-H]-", "[M+Cl]-": "[M-H]-"}
ARMS = ("native", "relabel", "shift")
_G = {}


def init():
    import torch
    torch.set_num_threads(1)
    sys.path.insert(0, str(V3 / "code"))
    sys.path.insert(0, str(D24 / "runs/bx_bench"))
    from casmi import chem, fpnet
    import probe_core2 as pc
    _G["chem"], _G["pc"] = chem, pc
    _G["bank"] = fpnet.ModelBank(sorted(glob.glob(str(V3 / "fpnet_*.pt"))), device="cpu")
    _G["bits"] = np.load(POOL / "fp_bits.npy")


def spectra_for(sub: pd.DataFrame, arm: str) -> list[dict]:
    chem = _G["chem"]
    out = []
    for row in sub.itertuples():
        ce = row.collision_energy_ev
        arr = np.atleast_1d(np.asarray(ce, dtype=float)) if ce is not None else np.zeros(0)
        ad, prec = row.adduct, float(row.precursor_mz)
        if arm != "native" and ad in REMAP:
            nm = float(chem.neutral_mass([prec], [ad])[0])
            new = REMAP[ad]
            ad, prec = new, (float(chem.precursor_mz_from_mass(nm, new)) if arm == "shift" else prec)
        out.append(dict(mz=np.asarray(row.ms2_mzs, np.float64), it=np.asarray(row.ms2_normalized_intensities, np.float64), mode=1 if row.ionization_mode == "positive" else -1,
                        adduct=ad, prec=prec, ce=float(arr.mean()) if len(arr) else np.nan, ce_n=int(len(arr)) if len(arr) else 1))
    return out[:16]


def auroc(z: np.ndarray, pos: np.ndarray) -> float:
    pos = pos.astype(bool)
    n1, n0 = int(pos.sum()), int((~pos).sum())
    if n1 == 0 or n0 == 0:
        return float("nan")
    order = np.argsort(z, kind="mergesort")
    ranks = np.empty(len(z))
    ranks[order] = np.arange(1, len(z) + 1)
    return float((ranks[pos].sum() - n1 * (n1 + 1) / 2) / (n1 * n0))


def zs(x):
    x = np.where(np.isfinite(x), x, np.nan)
    return np.nan_to_num((x - np.nanmean(x)) / (np.nanstd(x) + 1e-9), nan=-10.0)


def job(args):
    mid, truth_smiles, truth_key, sub = args
    chem, pc, bits = _G["chem"], _G["pc"], _G["bits"]
    cand = pd.read_parquet(D20 / f"cand/mol/{mid}.parquet", columns=["smiles", "key", "pop"])
    hit = np.flatnonzero((cand.key == truth_key).to_numpy())
    res = dict(molecule_id=mid, truth_in_cand=bool(len(hit)), n_cand=len(cand))
    tfp = chem.raw_fingerprint(truth_smiles)
    tbits = (tfp[bits] > 0) if tfp is not None else None
    fps = None
    if len(hit):
        fps = np.zeros((len(cand), len(bits)), np.float32)
        ok = np.zeros(len(cand), bool)
        for i, s in enumerate(cand.smiles):
            fp = chem.raw_fingerprint(s)
            if fp is not None:
                fps[i] = fp[bits]
                ok[i] = True
    pop = cand["pop"].to_numpy(float)
    for arm in ARMS:
        z = pc.molecule_logits(_G["bank"], spectra_for(sub, arm))
        if z is None:
            continue
        z = z.astype(np.float32)
        res[f"auroc_{arm}"] = auroc(z, tbits) if tbits is not None else float("nan")
        if fps is not None:
            fz = fps @ z
            fz[~ok] = -np.inf
            t = hit[0]
            for name, score in (("fp", zs(fz)), ("fpprior", zs(fz) + 0.5 * zs(pop)), ("prior", zs(pop))):
                res[f"rank_{name}_{arm}"] = int((score > score[t]).sum()) + 1
        res[f"z_{arm}"] = z if arm != "native" else z
    res["z_corr_native_relabel"] = float(np.corrcoef(res["z_native"], res["z_relabel"])[0, 1]) if "z_relabel" in res and "z_native" in res else float("nan")
    res["z_corr_native_shift"] = float(np.corrcoef(res["z_native"], res["z_shift"])[0, 1]) if "z_shift" in res and "z_native" in res else float("nan")
    for arm in ARMS:
        res.pop(f"z_{arm}", None)
    return res


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("out", type=Path)
    ap.add_argument("--limit", type=int, default=0)
    ap.add_argument("--procs", type=int, default=16)
    a = ap.parse_args()
    a.out.mkdir(parents=True, exist_ok=True)
    labels = PC.add_groups(EB.load_labels())
    te = pd.read_parquet(EB.BENCH / "test.parquet").sort_values(["molecule_id", "spectrum_id"], kind="mergesort")
    groups = {m: g for m, g in te.groupby("molecule_id", sort=True)}
    if a.limit:
        labels = labels.groupby("group", group_keys=False).head(max(1, a.limit // 4))
    tasks = [(r.molecule_id, r.truth_smiles, r.truth_key, groups[r.molecule_id]) for r in labels.itertuples(index=False)]
    t0 = time.time()
    with Pool(a.procs, initializer=init) as pool:
        rows = []
        for k, r in enumerate(pool.imap_unordered(job, tasks, chunksize=1)):
            rows.append(r)
            if (k + 1) % 50 == 0:
                print(f"{k+1}/{len(tasks)} {time.time()-t0:.0f}s", flush=True)
    df = pd.DataFrame(rows).merge(labels[["molecule_id", "group", "stratum", "half", "mirror_seen", "adducts"]], on="molecule_id")
    df.to_csv(a.out / "fpnet_remap_rows.csv", index=False)
    summary = {}
    for g, sub in df.groupby("group"):
        row = {"n": int(len(sub)), "truth_in_cand": int(sub.truth_in_cand.sum())}
        for arm in ARMS:
            row[f"auroc_{arm}_median"] = float(sub[f"auroc_{arm}"].median())
            row[f"auroc_{arm}_mean"] = float(sub[f"auroc_{arm}"].mean())
            for name in ("fp", "fpprior", "prior"):
                col = f"rank_{name}_{arm}"
                if col in sub:
                    v = sub[col].dropna()
                    row[f"{name}_{arm}"] = dict(n=int(len(v)), median_rank=float(v.median()), **{f"top{N}": float((v <= N).sum() / max(1, int(sub.truth_in_cand.sum()))) for N in (25, 200, 500, 1000)})
        row["z_corr_native_relabel_median"] = float(sub.z_corr_native_relabel.median())
        row["z_corr_native_shift_median"] = float(sub.z_corr_native_shift.median())
        summary[g] = row
    (a.out / "fpnet_remap_summary.json").write_text(json.dumps(summary, indent=1) + "\n")
    print(json.dumps(summary, indent=1))


if __name__ == "__main__":
    main()
