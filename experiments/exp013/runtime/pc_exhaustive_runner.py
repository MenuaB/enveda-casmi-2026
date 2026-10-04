"""Exhaustively full-score selected weak-library PubChem mass windows."""

from __future__ import annotations

import hashlib
import json
import multiprocessing as mp
import os
import sys
import time

import numpy as np


_STATE = {}


def sha256(path: str) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as stream:
        for block in iter(lambda: stream.read(1 << 22), b""):
            h.update(block)
    return h.hexdigest()


def init_worker(pc_dir, bits_path, pool_meta_path, code_dir, retrieval_dir):
    if code_dir not in sys.path:
        sys.path.insert(0, code_dir)
    if retrieval_dir not in sys.path:
        sys.path.insert(0, retrieval_dir)
    import probe_core2 as pc
    import exp013_retrieval as retrieval

    pc.init_worker(pc_dir, bits_path, pool_meta_path, code_dir)
    if "ls" not in pc._W or "lp" not in pc._W:
        raise RuntimeError("public popularity arrays were not initialized")
    _STATE["pc"] = pc
    _STATE["retrieval"] = retrieval


def exhaustive_one(task):
    mid, target, logits, s0_rows, s0_scores, partial = task
    pc = _STATE["pc"]
    retrieval = _STATE["retrieval"]
    started = time.time()
    tol = float(target) * pc.PPM * 1e-6
    global_start = int(np.searchsorted(pc._W["mass"], float(target) - tol, "left"))
    smiles = pc._window(float(target))
    if len(smiles) != len(partial):
        raise RuntimeError(
            f"{mid}: window/cache mismatch {len(smiles)} != {len(partial)}"
        )
    pop = np.asarray(
        pc._W["ls"][global_start : global_start + len(smiles)], np.float32
    ) + np.asarray(
        pc._W["lp"][global_start : global_start + len(smiles)], np.float32
    )
    ranked, diag = retrieval.score_exhaustive_window(
        smiles,
        global_start=global_start,
        logits=np.asarray(logits, dtype=np.float32),
        selected_bits=pc._W["bits"],
        popularity=pop,
        s0_rows=np.asarray(s0_rows, dtype=np.int64),
        s0_full_scores=np.asarray(s0_scores, dtype=np.float64),
        raw_fingerprint=pc._W["chem"].raw_fingerprint,
        pool_keys=pc._W["pool_keys"],
        score_key=pc._W["chem"].score_key,
        limit=pc.K,
    )
    diag.update(molecule_id=str(mid), global_start=global_start, seconds=time.time() - started)
    if ranked is None:
        return str(mid), None, diag
    order = np.argsort(-np.asarray(partial), kind="stable")
    ranks = np.empty(len(order), dtype=np.int64)
    ranks[order] = np.arange(1, len(order) + 1)
    diag["listed_global_rows"] = [global_start + int(row) for row in ranked.local_rows]
    diag["listed_partial_ranks"] = [int(ranks[row]) for row in ranked.local_rows]
    return str(mid), {
        "pc": ranked.smiles,
        "pc_fz": ranked.scores,
        "pc_keys": ranked.keys,
        "fz_top": ranked.raw_fz_top,
    }, diag


def main() -> None:
    if len(sys.argv) != 13:
        raise SystemExit(
            "usage: pc_exhaustive_runner.py V3CODE POOL_DIR PC_DIR TEST "
            "PARENT_JSON CACHE_NPZ CACHE_JSON WEAK_IDS OUT_JSON RECEIPT_JSON "
            "RETRIEVAL_DIR N_WORKERS"
        )
    (
        v3code,
        pool_dir,
        pc_dir,
        test,
        parent_json,
        cache_npz,
        cache_json,
        weak_ids_path,
        out_json,
        receipt_json,
        retrieval_dir,
        nw,
    ) = sys.argv[1:]
    nw = int(nw)
    started = time.time()
    manifest = json.load(open(cache_json))
    if manifest.get("schema") != "exp013-pubchem-s0-cache-v1":
        raise RuntimeError("unsupported S0 cache schema")
    if sha256(cache_npz) != manifest.get("cache_npz_sha256"):
        raise RuntimeError("S0 cache hash mismatch")
    if sha256(test) != manifest.get("test_sha256"):
        raise RuntimeError("S0 cache test input mismatch")
    bits_path = os.path.join(pool_dir, "fp_bits.npy")
    if sha256(bits_path) != manifest.get("bits_sha256"):
        raise RuntimeError("S0 cache selected-bit mismatch")
    parent = json.load(open(parent_json))
    weak_ids = [str(value) for value in json.load(open(weak_ids_path))]
    cache = np.load(cache_npz, allow_pickle=False)
    mids = [str(value) for value in cache["mids"]]
    if len(mids) != len(set(mids)) or not set(weak_ids).issubset(mids):
        raise RuntimeError("weak IDs are absent or duplicated in S0 cache")
    index = {mid: i for i, mid in enumerate(mids)}
    tasks = []
    for mid in weak_ids:
        i = index[mid]
        s0a, s0b = cache["s0_offsets"][i : i + 2]
        wa, wb = cache["window_offsets"][i : i + 2]
        tasks.append(
            (
                mid,
                float(cache["targets"][i]),
                np.asarray(cache["logits"][i]),
                np.asarray(cache["s0_indices"][s0a:s0b]),
                np.asarray(cache["s0_scores"][s0a:s0b]),
                np.asarray(cache["partial_scores"][wa:wb]),
            )
        )
    results = {}
    diagnostics = {}
    context = mp.get_context("fork" if sys.platform != "win32" else "spawn")
    initargs = (
        pc_dir,
        bits_path,
        os.path.join(pool_dir, "pool_meta.parquet"),
        v3code,
        retrieval_dir,
    )
    with context.Pool(nw, initializer=init_worker, initargs=initargs) as pool:
        for done, (mid, candidate, diag) in enumerate(
            pool.imap_unordered(exhaustive_one, tasks, chunksize=1), 1
        ):
            value = dict(parent[mid])
            if candidate is not None:
                value.update(candidate)
            value["exp013_diag"] = diag
            results[mid] = value
            diagnostics[mid] = diag
            print(
                f"  exhaustive {done}/{len(tasks)} {time.time()-started:.0f}s",
                flush=True,
            )
    if set(results) != set(weak_ids):
        raise RuntimeError("exhaustive worker returned incomplete query set")
    sys.path.insert(0, retrieval_dir)
    import exp013_retrieval as retrieval

    aggregate = retrieval.validate_complete_receipt(diagnostics.values())
    aggregate.update(
        status="ok",
        weak_queries=len(weak_ids),
        elapsed_s=time.time() - started,
        cache_compatibility_key=manifest.get("compatibility_key"),
        cache_npz_sha256=manifest.get("cache_npz_sha256"),
        diagnostics=diagnostics,
    )
    with open(out_json, "w") as stream:
        json.dump(results, stream)
    with open(receipt_json, "w") as stream:
        json.dump(aggregate, stream, indent=2, sort_keys=True)
    print("pc_exhaustive_runner done", len(results), f"{time.time()-started:.0f}s")


if __name__ == "__main__":
    main()
