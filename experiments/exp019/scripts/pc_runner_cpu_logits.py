# EXP019: copy of the pinned pc_runner.py (EXP018 shadow_g2j) whose ONLY change is the CPU-logits escape hatch below. Analysis tooling.
"""Run the unchanged parent PubChem arm and persist its immutable S0 cache.

This file is embedded into the private notebook.  It executes in the pinned
v3-model environment and imports ``probe_core2``, which is the exact EXP012
core plus a diagnostic-only return of S0 indices/scores and partial scores.
"""

from __future__ import annotations

import glob
import hashlib
import json
import os
import sys
import time

import numpy as np
import pandas as pd


def sha256(path: str) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as stream:
        for block in iter(lambda: stream.read(1 << 22), b""):
            h.update(block)
    return h.hexdigest()


def cache_fields(models, bits_path, test_path, probe_path, rdkit_version, mids):
    return {
        "schema": "exp013-pubchem-s0-cache-v1",
        "checkpoint_sha256": [sha256(path) for path in models],
        "probe_source_sha256": sha256(probe_path),
        "bits_sha256": sha256(bits_path),
        "test_sha256": sha256(test_path),
        "rdkit": rdkit_version,
        "molecule_ids_sha256": hashlib.sha256(
            json.dumps(list(map(str, mids)), separators=(",", ":")).encode()
        ).hexdigest(),
        "preprocessing": {
            "spectrum_cap": 16,
            "single_and_merged_logits": "0.5*(mean_single+mean_merged)",
            "target": "median_native_neutral_mass",
            "ppm": 10.0,
            "partial_topk": 5000,
            "popularity_union": 200,
            "popularity_weight": 0.25,
        },
    }


def main() -> None:
    if len(sys.argv) != 10:
        raise SystemExit(
            "usage: pc_runner.py V3CODE V3MOD POOL_DIR PC_DIR TEST OUT_JSON "
            "CACHE_NPZ CACHE_JSON N_WORKERS"
        )
    v3code, v3mod, pool_dir, pc_dir, test, out, cache_npz, cache_json, nw = sys.argv[1:]
    nw = int(nw)
    sys.path.insert(0, v3code)
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    import torch
    import rdkit
    import probe_core2 as pc
    from casmi import chem, fpnet

    started = time.time()
    models = sorted(glob.glob(os.path.join(v3mod, "fpnet_*.pt")))
    if len(models) != 2:
        raise RuntimeError(f"expected two parent checkpoints, got {models}")
    device = "cuda" if torch.cuda.is_available() else "cpu"
    if device != "cuda":
        # EXP019 (analysis copy only, never packaged): allow CPU logits for the U2 deep-list data when asked explicitly.
        if os.environ.get("EXP019_ALLOW_CPU_LOGITS") != "1":
            raise RuntimeError("parent PubChem logits require CUDA")
        torch.set_num_threads(int(os.environ.get("OMP_NUM_THREADS", "8")))
    bank = fpnet.ModelBank(models, device=device)
    bits_path = os.path.join(pool_dir, "fp_bits.npy")
    bits = np.load(bits_path)
    nbits = len(bits)
    pmass = pd.read_parquet(
        os.path.join(pool_dir, "pool_meta.parquet"), columns=["mass"]
    ).mass.values.astype(np.float64)
    if not np.all(np.diff(pmass) >= 0):
        raise RuntimeError("pool is not mass-sorted")
    pfp = np.load(os.path.join(pool_dir, "pool_fp.npy"), mmap_mode="r")
    test_df = pd.read_parquet(test)
    test_df["nm"] = chem.neutral_mass(
        test_df.precursor_mz.values.astype(np.float64), test_df.adduct.values
    )

    tasks = []
    extra = {}
    for mid, sub in test_df.groupby("molecule_id", sort=False):
        nms = sub.nm.values[np.isfinite(sub.nm.values)]
        if not len(nms):
            continue
        target = float(np.median(nms))
        spectra = []
        for row in sub.itertuples():
            ce = row.collision_energy_ev
            ce_arr = (
                np.atleast_1d(np.asarray(ce, dtype=float))
                if ce is not None
                else np.zeros(0)
            )
            spectra.append(
                {
                    "mz": np.asarray(row.ms2_mzs, np.float64),
                    "it": np.asarray(row.ms2_normalized_intensities, np.float64),
                    "mode": 1 if row.ionization_mode == "positive" else -1,
                    "adduct": row.adduct,
                    "prec": float(row.precursor_mz),
                    "ce": float(ce_arr.mean()) if len(ce_arr) else np.nan,
                    "ce_n": int(len(ce_arr)) if len(ce_arr) else 1,
                }
            )
        spectra = spectra[:16]
        try:
            z = pc.molecule_logits(bank, spectra)
        except Exception as error:
            print("ERROR logits", mid, repr(error), flush=True)
            z = None
        if z is None:
            continue
        tol = target * 10e-6
        a = np.searchsorted(pmass, target - tol, "left")
        b = np.searchsorted(pmass, target + tol, "right")
        if b <= a:
            tol = target * 30e-6
            a = np.searchsorted(pmass, target - tol, "left")
            b = np.searchsorted(pmass, target + tol, "right")
        if b > a:
            unpacked = np.unpackbits(np.asarray(pfp[a:b]), axis=1)[:, :nbits].astype(
                np.float64
            )
            best = float((unpacked @ z.astype(np.float64)).max())
        else:
            best = float("nan")
        mid_string = str(mid)
        extra[mid_string] = {"best_pool_fz": best, "target": target}
        tasks.append((mid, target, z))

    del bank
    torch.cuda.empty_cache()
    print(f"logits for {len(tasks)} molecules {time.time()-started:.0f}s", flush=True)
    results = {}
    cache_rows = {}
    import multiprocessing as mp

    context = mp.get_context("fork" if sys.platform != "win32" else "spawn")
    initargs = (
        pc_dir,
        bits_path,
        os.path.join(pool_dir, "pool_meta.parquet"),
        v3code,
    )
    with context.Pool(nw, initializer=pc.init_worker, initargs=initargs) as pool:
        for index, (mid, smiles, scores, keys, diag) in enumerate(
            pool.imap_unordered(pc.probe_one, tasks, chunksize=1)
        ):
            key = str(mid)
            results[key] = {
                "pc": smiles,
                "pc_fz": scores,
                "pc_keys": keys,
                "fz_top": diag.get("fz_top"),
                "S": diag.get("S"),
                "top_pop": diag.get("top_pop", 0.0),
                **extra[key],
            }
            cache_rows[key] = {
                "s0_idx": np.asarray(diag.pop("_s0_idx", []), dtype=np.int32),
                "s0_fz": np.asarray(diag.pop("_s0_fz", []), dtype=np.float64),
                "partial": np.asarray(diag.pop("_partial_scores", []), dtype=np.float32),
                "diag": diag,
            }
            if (index + 1) % 25 == 0 or index + 1 == len(tasks):
                print(
                    f"  parent pubchem {index+1}/{len(tasks)} "
                    f"{time.time()-started:.0f}s",
                    flush=True,
                )
    ordered_mids = [str(task[0]) for task in tasks]
    if set(ordered_mids) != set(cache_rows) or set(ordered_mids) != set(results):
        raise RuntimeError("parent PubChem work is incomplete")

    s0_offsets = [0]
    window_offsets = [0]
    s0_indices = []
    s0_scores = []
    partial_scores = []
    diagnostics = {}
    for mid in ordered_mids:
        row = cache_rows[mid]
        if len(row["s0_idx"]) != len(row["s0_fz"]):
            raise RuntimeError(f"unaligned S0 cache for {mid}")
        s0_indices.append(row["s0_idx"])
        s0_scores.append(row["s0_fz"])
        partial_scores.append(row["partial"])
        s0_offsets.append(s0_offsets[-1] + len(row["s0_idx"]))
        window_offsets.append(window_offsets[-1] + len(row["partial"]))
        diagnostics[mid] = row["diag"]
    logits = np.stack([np.asarray(task[2], dtype=np.float32) for task in tasks])
    np.savez_compressed(
        cache_npz,
        mids=np.asarray(ordered_mids),
        targets=np.asarray([task[1] for task in tasks], dtype=np.float64),
        logits=logits,
        s0_offsets=np.asarray(s0_offsets, dtype=np.int64),
        s0_indices=np.concatenate(s0_indices) if s0_indices else np.empty(0, np.int32),
        s0_scores=np.concatenate(s0_scores) if s0_scores else np.empty(0, np.float64),
        window_offsets=np.asarray(window_offsets, dtype=np.int64),
        partial_scores=(
            np.concatenate(partial_scores) if partial_scores else np.empty(0, np.float32)
        ),
    )
    fields = cache_fields(
        models,
        bits_path,
        test,
        os.path.join(os.path.dirname(os.path.abspath(__file__)), "probe_core2.py"),
        rdkit.__version__,
        ordered_mids,
    )
    fields["cache_npz_sha256"] = sha256(cache_npz)
    fields["diagnostics"] = diagnostics
    fields["compatibility_key"] = hashlib.sha256(
        json.dumps(
            {k: v for k, v in fields.items() if k not in {"diagnostics", "compatibility_key"}},
            sort_keys=True,
            separators=(",", ":"),
        ).encode()
    ).hexdigest()
    with open(cache_json, "w") as stream:
        json.dump(fields, stream, indent=2, sort_keys=True)
    with open(out, "w") as stream:
        json.dump(results, stream)
    print("pc_runner done", len(results), f"{time.time()-started:.0f}s", flush=True)


if __name__ == "__main__":
    main()
