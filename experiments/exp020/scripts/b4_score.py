"""EXP020 B4: score the preselected same-formula candidates of BENCH molecules, per spectrum, with the Mirror (exp020-mirror-v2 runner) or a frozen GLACIER checkpoint.

For each molecule: candidates (b2) ordered by the preselection score  z(fz or fp1) + a0 z(pop)  (frozen a0), the first N_max are scored against each of the molecule's spectra
(one runner item per spectrum, so per-spectrum scores exist for every aggregation). Output $D20/scores/<tag>/<molecule_id>.npz: `pos` (row positions in the candidate parquet,
preselection order), `spectrum_ids`, `S` float32 [n_scored, n_spectra] (NaN = no score). Resumable (existing npz are kept). Labels are never read.

    python b4_score.py --half T --clean-only --nmax 10000 --a0 1.0 --pre fz --tag mirror_T10k --shard 0/4
"""
from __future__ import annotations

import argparse
import json
import subprocess
import sys
import time
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import common as C  # noqa: E402
import formula_lib as FL  # noqa: E402

chem = FL.chem

V2 = C.D20 / "mirror_pkg/exp020-mirror-v2"
WHEELS = C.D14 / "casmi26-iceberg/wheels"
SITE = C.D19 / "runs/bench_g1i/ice_site"
GLACIER_CKPT = C.D14 / "casmi26-glacier/ckpt/glacier.pt"
ADDUCTS = {"mirror": "trained", "glacier": "[M+H]+,[M+Na]+"}


def z(x: np.ndarray) -> np.ndarray:
    x = np.where(np.isfinite(x), x, np.nan)
    out = (x - np.nanmean(x)) / (np.nanstd(x) + 1e-9)
    return np.nan_to_num(out, nan=-10.0)


def order_candidates_two_step(d: pd.DataFrame, x: int, a0: float) -> np.ndarray:
    s1 = z(d["fp1"].to_numpy(float)) + a0 * z(d["pop"].to_numpy(float))
    top = np.argsort(-s1, kind="stable")[:x]
    s2 = z(d["fz"].to_numpy(float)[top]) + a0 * z(d["pop"].to_numpy(float)[top])
    return top[np.argsort(-s2, kind="stable")]


def order_candidates(d: pd.DataFrame, pre: str, a0: float, c: float = 0.0) -> np.ndarray:
    s = z(d[pre].to_numpy(float)) + a0 * z(d["pop"].to_numpy(float)) + c * d["lpf"].to_numpy(float)
    return np.argsort(-s, kind="stable")


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--half", default="T")
    ap.add_argument("--clean-only", action="store_true")
    ap.add_argument("--seen-only", action="store_true")
    ap.add_argument("--strata", default="LIB,POOL,PUBCHEM,ABSENT")
    ap.add_argument("--nmax", type=int, default=10000)
    ap.add_argument("--a0", type=float, default=1.0)
    ap.add_argument("--pre", default="fz", choices=("fz", "fp1"))
    ap.add_argument("--two-step-x", type=int, default=0, help="deployed preselection: ECFP4-only score + prior over all formula candidates -> top x, then the full fingerprint score + prior -> N_max")
    ap.add_argument("--remap", default="", help="adduct remap for the forward model, 'src:dst,...' (e.g. '[M+NH4]+:[M+H]+'): such spectra are scored as if they were dst spectra of the same neutral molecule")
    ap.add_argument("--only-remapped", action="store_true", help="score only the spectra whose adduct is a remap source (molecules without one are skipped)")
    ap.add_argument("--cf", type=float, default=0.0, help="weight of the log posterior of the candidate's formula in the preselection score")
    ap.add_argument("--model", default="mirror", choices=("mirror", "glacier"))
    ap.add_argument("--tag", required=True)
    ap.add_argument("--shard", default="0/1")
    ap.add_argument("--group", type=int, default=8, help="molecules per runner call")
    ap.add_argument("--workers", type=int, default=8)
    ap.add_argument("--bs", type=int, default=32, help="32 reproduces exp017-mirror-v1 bit for bit; larger batches change numerics (see manifests/mirror_v2_parity.json)")
    ap.add_argument("--amp", default="none")
    ap.add_argument("--budget", type=float, default=11 * 3600.0)
    ap.add_argument("--limit", type=int, default=0)
    a = ap.parse_args()
    if a.half == "C" and not (C.MAN / "frozen_T.json").exists():
        sys.exit("half C is scored only after manifests/frozen_T.json is committed")
    k, n = (int(x) for x in a.shard.split("/"))
    out = C.D20 / "scores" / a.tag
    out.mkdir(parents=True, exist_ok=True)
    st = pd.read_parquet(C.BENCH / "strata.parquet")
    st = st[(st.half == a.half) & st.stratum.isin(a.strata.split(","))]
    if a.clean_only:
        st = st[~st.mirror_seen]
    if a.seen_only:
        st = st[st.mirror_seen]
    mids = sorted(st.molecule_id)
    mids = [m for i, m in enumerate(mids) if i % n == k][: a.limit or None]
    te = pd.read_parquet(C.BENCH / "test.parquet")
    te = te[te.molecule_id.isin(mids)]
    remap = dict(x.split(":", 1) for x in a.remap.split(",") if ":" in x)
    if a.only_remapped:
        te = te[te.adduct.isin(set(remap))]
        mids = [m for m in mids if m in set(te.molecule_id)]
    allowed = set(ADDUCTS[a.model].replace("trained", "[M+Cl]-,[M+H]+,[M+K]+,[M+NH4]+,[M+Na]+,[M-H2O+H]+,[M-H]-,[M]+").split(","))
    if remap:
        allowed |= set(remap)
    t0 = time.time()
    todo = [m for m in mids if not (out / f"{m}.npz").exists()]
    if todo and a.model == "mirror" and not (out / "parity_ok.json").exists():
        # built-in parity gate: the v2 runner must reproduce the v1 runner (exp017-mirror-v1) on a small sample before any GPU hour is spent
        pm = todo[:2]
        pitems = []
        for m in pm:
            d = pd.read_parquet(C.D20 / f"cand/mol/{m}.parquet", columns=["smiles", "fz", "fp1", "pop", "lpf"])
            smis = d.smiles.to_numpy()[order_candidates(d, a.pre, a.a0, a.cf)[:60]].tolist()
            for r in te[(te.molecule_id == m) & te.adduct.isin(allowed)].itertuples(index=False):
                sp = dict(mz=[float(x) for x in r.ms2_mzs], it=[float(x) for x in r.ms2_normalized_intensities], prec=float(r.precursor_mz), adduct=r.adduct, mode=r.ionization_mode,
                          instrument=r.instrument_type, ce_ev=[float(x) for x in r.collision_energy_ev] if r.collision_energy_ev is not None else None,
                          ce_orig=r.collision_energy_orig, ce_units=r.collision_energy_orig_units)
                pitems.append(dict(mid=f"{m}|{r.spectrum_id}", spectra=[sp], cands=smis))
        pw = out / f"parity_{a.shard.replace('/', 'of')}"
        pw.mkdir(exist_ok=True)
        (pw / "in.json").write_text(json.dumps(pitems))
        got = {}
        for name, pkg, extra in (("v1", C.MIRROR_PKG, []), ("v2", V2, ["--workers", str(a.workers), "--bs", str(a.bs)])):
            subprocess.run([str(C.GPU_PY), str(pkg / "gl_runner.py"), str(pkg), str(pw / "in.json"), str(pw / f"{name}.json"), "--device", "cuda", "--site", str(SITE), "--wheels", str(WHEELS),
                            "--adducts", "trained", "--quiet"] + extra, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
            got[name] = json.loads((pw / f"{name}.json").read_text())
        diffs = [abs(v - got["v2"][mid][smi]) for mid, row in got["v1"].items() for smi, v in row.items() if v is not None and got["v2"][mid].get(smi) is not None]
        nulls = sum((v is None) != (got["v2"][mid].get(smi) is None) for mid, row in got["v1"].items() for smi, v in row.items())
        rec = dict(n=len(diffs), max_abs=max(diffs) if diffs else None, mean_abs=float(np.mean(diffs)) if diffs else None, null_mismatches=nulls,
                   frac_over_1e2=float(np.mean(np.array(diffs) > 1e-2)) if diffs else None)
        print("parity v2 vs v1:", rec, flush=True)
        # bs 32 reproduces v1 bit for bit; bigger batches change padding and differ by ~2e-4 on average, on 0.2% of pairs by > 1e-2 (see experiments/exp020/manifests/mirror_v2_parity.json)
        strict = a.bs == 32
        if not diffs or nulls or (strict and rec["max_abs"] > 1e-9) or (not strict and (rec["mean_abs"] > 1e-3 or rec["frac_over_1e2"] > 0.02)):
            sys.exit(f"v2 runner does not reproduce v1: {rec}")
        (out / "parity_ok.json").write_text(json.dumps(rec))
    print(f"shard {a.shard}: {len(mids)} molecules, {len(todo)} to do", flush=True)
    deadline = t0 + a.budget
    for g0 in range(0, len(todo), a.group):
        grp = todo[g0:g0 + a.group]
        items, meta = [], {}
        for m in grp:
            if (C.D20 / f"cand/mol/{m}.parquet").exists() is False:
                continue
            d = pd.read_parquet(C.D20 / f"cand/mol/{m}.parquet", columns=["smiles", "fz", "fp1", "pop", "lpf"])
            pos = (order_candidates_two_step(d, a.two_step_x, a.a0) if a.two_step_x else order_candidates(d, a.pre, a.a0, a.cf))[: a.nmax]
            smis = d.smiles.to_numpy()[pos].tolist()
            sub = te[(te.molecule_id == m) & te.adduct.isin(allowed)]
            sids = []
            for r in sub.itertuples(index=False):
                ad, prec = r.adduct, float(r.precursor_mz)
                if ad in remap:
                    nm = float(chem.neutral_mass([prec], [ad])[0]); ad = remap[ad]; prec = float(chem.precursor_mz_from_mass(nm, ad))
                sp = dict(mz=[float(x) for x in r.ms2_mzs], it=[float(x) for x in r.ms2_normalized_intensities], prec=prec, adduct=ad, mode=r.ionization_mode,
                          instrument=r.instrument_type, ce_ev=[float(x) for x in r.collision_energy_ev] if r.collision_energy_ev is not None else None,
                          ce_orig=r.collision_energy_orig, ce_units=r.collision_energy_orig_units)
                items.append(dict(mid=f"{m}|{r.spectrum_id}", spectra=[sp], cands=smis))
                sids.append(str(r.spectrum_id))
            meta[m] = (pos, sids, len(te[te.molecule_id == m]))
        if not items:
            for m in grp:
                np.savez_compressed(out / f"{m}.npz", pos=np.zeros(0, int), spectrum_ids=np.array([], dtype=str), S=np.zeros((0, 0), np.float32), n_spectra_total=0)
            continue
        work = out / f"work_{a.shard.replace('/', 'of')}"
        work.mkdir(exist_ok=True)
        inp, res = work / "in.json", work / "out.json"
        inp.write_text(json.dumps(items))
        cmd = [str(C.GPU_PY), str(V2 / "gl_runner.py"), str(V2), str(inp), str(res), "--device", "cuda", "--site", str(SITE), "--wheels", str(WHEELS), "--adducts", ADDUCTS[a.model],
               "--quiet", "--workers", str(a.workers), "--bs", str(a.bs), "--amp", a.amp, "--budget", str(max(60.0, deadline - time.time()))]
        if a.model == "glacier":
            cmd += ["--ckpt", str(GLACIER_CKPT)]
        t1 = time.time()
        r = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
        mj = json.loads(Path(str(res) + ".meta.json").read_text())
        res_d = json.loads(res.read_text())
        print(f"[{time.time()-t0:.0f}s] group {g0//a.group}: {len(grp)} mols, {len(items)} items, {mj.get('status')} n_pred {mj.get('n_pred')} {time.time()-t1:.0f}s "
              f"t_gpu {mj.get('t_gpu')} t_feat {mj.get('t_feat')} wait {mj.get('t_wait_features')}", flush=True)
        if mj.get("status") not in ("ok",):
            print("runner status", mj.get("status"), r.stdout[-800:], flush=True)
            if mj.get("status") == "budget":
                break
            sys.exit(2)
        for m in grp:
            if m not in meta:
                continue
            pos, sids, nsp = meta[m]
            smis_n = len(pos)
            S = np.full((smis_n, len(sids)), np.nan, np.float32)
            d_smiles = pd.read_parquet(C.D20 / f"cand/mol/{m}.parquet", columns=["smiles"]).smiles.to_numpy()[pos]
            for j, sid in enumerate(sids):
                row = res_d.get(f"{m}|{sid}", {})
                S[:, j] = [np.nan if (row.get(s) is None) else row[s] for s in d_smiles]
            np.savez_compressed(out / f"{m}.npz", pos=pos.astype(np.int32), spectrum_ids=np.array(sids), S=S, n_spectra_total=nsp)
        if time.time() > deadline:
            break
    print("done", f"{time.time()-t0:.0f}s", flush=True)


if __name__ == "__main__":
    main()
