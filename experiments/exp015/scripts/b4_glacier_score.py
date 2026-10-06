"""B4: score candidates with the frozen MassSpecGym GLACIER forward model.

Usage: b4_glacier_score.py --pairs IN.parquet --obs OBS.parquet --out OUT.parquet [--batch N]
Run with the EXP009 env python and PYTHONPATH (see manifests/b4_glacier_notes.md).
Needs a GPU. Predictions are made once per (canonical smiles, adduct) at CE 10/20/40.
"""
from __future__ import annotations
import argparse, math, sys, time, types, hashlib
from pathlib import Path
import numpy as np
import pandas as pd

EXP009 = Path("/mnt/weka/mbedrosian/code/enveda-casmi-2026/CASMI_Experiment_001/experiments/exp009")
PRIVATE = Path("/mnt/weka/mbedrosian/data/enveda-casmi-2026/CASMI_Experiment_009")
CKPT = PRIVATE / "models/msg_glacier/best.ckpt"
HARNESS = Path(__file__).resolve().parents[3]  # worktree root (contains casmi_harness)
ENERGIES = (10.0, 20.0, 40.0)


def setup_imports():
    sys.path.insert(0, str(EXP009))
    sys.path.insert(0, str(PRIVATE / "sources/ms-pred/src"))
    sys.path.insert(0, str(HARNESS))
    from casmi_exp009 import pygmtools_compat, torch_scatter_compat
    sys.modules.setdefault("torch_scatter", torch_scatter_compat)
    sys.modules.setdefault("pygmtools", pygmtools_compat)
    sys.modules.setdefault("rdkit.Chem.Draw", types.ModuleType("rdkit.Chem.Draw"))


def canon(smi, valid_atoms):
    from rdkit import Chem
    try:
        m = Chem.MolFromSmiles(smi)
        if m is None or m.GetNumHeavyAtoms() > 100: return None
        if any(a.GetAtomicNum() not in valid_atoms for a in m.GetAtoms()): return None
        return Chem.MolToSmiles(Chem.RemoveHs(m))
    except Exception:
        return None


def predict(reqs, batch, workers, log):
    """reqs: list of (smiles, adduct). Returns {(smiles, adduct): [prepped spectrum per ENERGIES]}."""
    import torch
    from torch.utils.data import DataLoader
    from ms_pred.glacier import dataset as gd, joint_model
    from ms_pred.glacier.predict_smis_joint import GraphormerFeatDataset, _batch_to_device, collate_predict
    from casmi_harness.entropy import prep
    model = joint_model.JointModel.load_from_checkpoint(str(CKPT), map_location="cpu")
    model.eval().freeze()
    proc = gd.TreeProcessor(pe_embed_k=model.pe_embed_k, root_encode="graphormer",
                            embed_elem_group=model.embed_elem_group,
                            multi_hop_max_dist=model.multi_hop_max_dist)
    entries = [(s, f"{i}|{e:g}", e, a, "Orbitrap", "x") for i, (s, a) in enumerate(reqs) for e in ENERGIES]
    data = GraphormerFeatDataset(entries, proc, sort_for_batching=True, feat_cache_size=512)
    kw = dict(batch_size=batch, num_workers=workers, collate_fn=collate_predict, shuffle=False)
    if workers: kw.update(multiprocessing_context="fork", prefetch_factor=2)
    it = iter(DataLoader(data, **kw))  # fork before CUDA init
    model = model.to("cuda:0")
    out = {}; n = 0; t0 = time.time()
    with torch.inference_mode():
        for b in it:
            b = _batch_to_device(b, "cuda:0")
            o = model.predict_inten_frag_batch_sparse(b, sparse_k=200)
            for name, m, w, c in zip(b["pred_names"], o["masses"], o["intens"], o["counts"]):
                i, e = name.split("|"); c = int(c)
                m = np.asarray(m[:c], dtype=np.float64); w = np.asarray(w[:c], dtype=np.float64)
                k = w > 0; m, w = m[k], w[k]
                idx = np.argsort(m); m, w = m[idx], w[idx]
                out.setdefault(int(i), {})[float(e)] = prep(m, w) if len(m) else (m, w)
            n += len(b["pred_names"])
            if (n // batch) % 50 == 0: log(f"predicted {n}/{len(entries)} entries {time.time()-t0:.0f}s")
    return {reqs[i]: [d[e] for e in ENERGIES] for i, d in out.items()}, torch.cuda.max_memory_allocated() / 2**30


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--pairs", required=True); ap.add_argument("--obs", required=True)
    ap.add_argument("--out", required=True); ap.add_argument("--batch", type=int, default=64)
    ap.add_argument("--workers", type=int, default=6)
    ap.add_argument("--ce-mode", choices=["max", "nearest"], default="max",
                    help="max: best of CE 10/20/40 predictions per observed spectrum; "
                         "nearest: nearest CE bin when ce_ev is finite, else max")
    a = ap.parse_args()
    log = lambda s: print(s, flush=True)
    setup_imports()
    import torch
    assert torch.cuda.is_available(), "GPU required"
    import ms_pred.common as common
    from casmi_harness.entropy import prep, entropy_sim
    valid_atoms = set(common.chem_utils.VALID_ATOM_NUM)
    # the embedding table also has negative-mode slots, but the MSG checkpoint is trained on positive mode only
    supported = {k for k in common.ion2onehot_pos if k.endswith('+')}
    pairs = pd.read_parquet(a.pairs); obs = pd.read_parquet(a.obs)
    obs = obs.reset_index(drop=True)
    obs["sup"] = obs.adduct.isin(supported)
    o_prep = {}; by_q = {}
    for r in obs.itertuples():
        by_q.setdefault(r.qid, []).append(r)
    n_obs = {q: len(v) for q, v in by_q.items()}
    smi_u = {s: canon(s, valid_atoms) for s in pairs.smiles.unique()}
    pairs = pairs.assign(csmi=pairs.smiles.map(smi_u))
    reqs = set()
    for q, g in pairs.groupby("qid"):
        ads = {r.adduct for r in by_q.get(q, []) if r.sup}
        for s in g.csmi.dropna().unique():
            for ad in ads: reqs.add((s, ad))
    reqs = sorted(reqs)
    log(f"pairs={len(pairs)} unique (smiles,adduct) to predict={len(reqs)} invalid smiles={sum(v is None for v in smi_u.values())}")
    t0 = time.time()
    preds, peak = predict(reqs, a.batch, a.workers, log) if reqs else ({}, 0.0)
    tp = time.time() - t0
    log(f"predict time {tp:.1f}s  {len(reqs)/max(tp,1e-9):.2f} (smiles,adduct)/s  peak GPU {peak:.2f} GiB")
    t1 = time.time()
    rows = []
    for q, g in pairs.groupby("qid", sort=False):
        specs = [r for r in by_q.get(q, []) if r.sup]
        ob = []
        for r in specs:
            mz = np.asarray(r.mz, dtype=np.float64); it = np.asarray(r.inten, dtype=np.float64)
            k = it > 0; mz, it = mz[k], it[k]; idx = np.argsort(mz)
            ob.append((r, prep(mz[idx], it[idx]) if len(mz) else (mz, it)))
        for p in g.itertuples():
            sc = []
            if p.csmi is not None:
                for r, op in ob:
                    P = preds.get((p.csmi, r.adduct))
                    if P is None: continue
                    ce = r.ce_ev
                    if a.ce_mode == "nearest" and ce is not None and np.isfinite(ce):
                        sc.append(entropy_sim(P[int(np.argmin([abs(ce - e) for e in ENERGIES]))], op))
                    else:
                        sc.append(max(entropy_sim(x, op) for x in P))
            rows.append((q, p.key, float(np.mean(sc)) if sc else float("nan"), len(sc), n_obs.get(q, 0)))
    res = pd.DataFrame(rows, columns=["qid", "key", "score", "n_scored", "n_obs"])
    res.to_parquet(a.out, index=False)
    log(f"scoring time {time.time()-t1:.1f}s; wrote {a.out} rows={len(res)}; total pairs/s={len(res)/(time.time()-t0):.1f}")


if __name__ == "__main__":
    main()
