#!/usr/bin/env python
"""Score candidate/observation tables with the fine-tuned, bipolar Mirror."""
from __future__ import annotations

import argparse
import sys
import time
import types
from pathlib import Path

import numpy as np
import pandas as pd

EXP009 = Path("/mnt/weka/mbedrosian/code/enveda-casmi-2026/CASMI_Experiment_001/experiments/exp009")
PRIVATE = Path("/mnt/weka/mbedrosian/data/enveda-casmi-2026/CASMI_Experiment_009")
ROOT = Path(__file__).resolve().parents[3]


def setup():
    sys.path[:0] = [str(EXP009), str(PRIVATE / "sources/ms-pred/src"), str(ROOT)]
    from casmi_exp009 import pygmtools_compat, torch_scatter_compat
    sys.modules.setdefault("torch_scatter", torch_scatter_compat)
    sys.modules.setdefault("pygmtools", pygmtools_compat)
    sys.modules.setdefault("rdkit.Chem.Draw", types.ModuleType("rdkit.Chem.Draw"))


def canon(smi, valid_atoms):
    from rdkit import Chem
    try:
        mol = Chem.MolFromSmiles(smi)
        if mol is None or mol.GetNumHeavyAtoms() > 100: return None
        if any(a.GetAtomicNum() not in valid_atoms for a in mol.GetAtoms()): return None
        return Chem.MolToSmiles(Chem.RemoveHs(mol))
    except Exception:
        return None


def predict(reqs, checkpoint, batch, workers):
    import torch
    from torch.utils.data import DataLoader
    from ms_pred.glacier import dataset as gd, joint_model
    from ms_pred.glacier.predict_smis_joint import GraphormerFeatDataset, _batch_to_device, collate_predict
    from casmi_harness.entropy import prep
    model = joint_model.JointModel.load_from_checkpoint(str(checkpoint), map_location="cpu")
    model.eval().freeze()
    proc = gd.TreeProcessor(pe_embed_k=model.pe_embed_k, root_encode="graphormer",
                            embed_elem_group=model.embed_elem_group,
                            multi_hop_max_dist=model.multi_hop_max_dist)
    entries = [(s, str(i), ce, adduct, instrument, "exp016")
               for i, (s, adduct, instrument, ce) in enumerate(reqs)]
    data = GraphormerFeatDataset(entries, proc, sort_for_batching=True, feat_cache_size=2048)
    kw = dict(batch_size=batch, num_workers=workers, collate_fn=collate_predict, shuffle=False)
    if workers: kw.update(multiprocessing_context="fork", prefetch_factor=2)
    iterator = iter(DataLoader(data, **kw))
    model = model.to("cuda:0")
    out = {}; n = 0; t0 = time.time()
    with torch.inference_mode():
        for b in iterator:
            b = _batch_to_device(b, "cuda:0")
            pred = model.predict_inten_frag_batch_sparse(b, sparse_k=200)
            for name, mass, inten, count in zip(b["pred_names"], pred["masses"], pred["intens"], pred["counts"]):
                count = int(count); mass = np.asarray(mass[:count]); inten = np.asarray(inten[:count])
                keep = inten > 0; mass, inten = mass[keep], inten[keep]
                order = np.argsort(mass); out[int(name)] = prep(mass[order], inten[order])
            n += len(b["pred_names"])
            if n % (batch * 100) < batch:
                print(f"predicted {n}/{len(entries)} in {time.time()-t0:.0f}s", flush=True)
    return {reqs[i]: value for i, value in out.items()}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--pairs", required=True); ap.add_argument("--obs", required=True)
    ap.add_argument("--checkpoint", required=True); ap.add_argument("--out", required=True)
    ap.add_argument("--batch", type=int, default=64); ap.add_argument("--workers", type=int, default=8)
    args = ap.parse_args(); setup()
    import torch
    import ms_pred.common as common
    from casmi_harness.entropy import entropy_sim, prep
    assert torch.cuda.is_available()
    pairs = pd.read_parquet(args.pairs); obs = pd.read_parquet(args.obs).reset_index(drop=True)
    supported = set(common.ion2onehot_pos)
    obs["supported"] = obs.adduct.isin(supported)
    inst_map = {"timsTOF": "QTOF", "QTOF": "QTOF", "Orbitrap": "Orbitrap",
                "IonTrap": "IT-FT", "IT-FT": "IT-FT"}
    obs["model_instrument"] = obs.instrument.map(inst_map).fillna("Unknown")
    obs["model_ce"] = obs.ce_ev.fillna(30.0).clip(0, 200).astype(float)
    by_q = {q: list(g.itertuples()) for q, g in obs.groupby("qid", sort=False)}
    smi_map = {s: canon(s, set(common.chem_utils.VALID_ATOM_NUM)) for s in pairs.smiles.unique()}
    pairs["csmi"] = pairs.smiles.map(smi_map)
    reqs = set()
    for q, g in pairs.groupby("qid"):
        specs = [r for r in by_q.get(q, []) if r.supported]
        for smi in g.csmi.dropna().unique():
            for r in specs:
                reqs.add((smi, r.adduct, r.model_instrument, float(r.model_ce)))
    reqs = sorted(reqs)
    print(f"pairs={len(pairs)} requests={len(reqs)} obs={len(obs)}", flush=True)
    preds = predict(reqs, args.checkpoint, args.batch, args.workers)
    rows = []
    for q, g in pairs.groupby("qid", sort=False):
        specs = [r for r in by_q.get(q, []) if r.supported]
        for p in g.itertuples():
            scores = []
            scores_pos = []
            scores_neg = []
            if p.csmi is not None:
                for r in specs:
                    pred = preds.get((p.csmi, r.adduct, r.model_instrument, float(r.model_ce)))
                    if pred is None: continue
                    mz, inten = np.asarray(r.mz), np.asarray(r.inten)
                    keep = inten > 0; order = np.argsort(mz[keep])
                    observed = prep(mz[keep][order], inten[keep][order])
                    value = entropy_sim(pred, observed)
                    scores.append(value)
                    (scores_pos if r.polarity > 0 else scores_neg).append(value)
            rows.append((q, p.key,
                         float(np.mean(scores)) if scores else float("nan"),
                         float(np.mean(scores_pos)) if scores_pos else float("nan"),
                         float(np.mean(scores_neg)) if scores_neg else float("nan"),
                         len(scores), len(scores_pos), len(scores_neg), len(by_q.get(q, []))))
    pd.DataFrame(rows, columns=["qid", "key", "score", "score_pos", "score_neg",
                                "n_scored", "n_scored_pos", "n_scored_neg", "n_obs"]).to_parquet(args.out, index=False)
    print(f"wrote {args.out} rows={len(rows)}", flush=True)


if __name__ == "__main__": main()
