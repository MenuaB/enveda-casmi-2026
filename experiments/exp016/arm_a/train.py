#!/usr/bin/env python
"""One four-H100 GLACIER fine-tune from the MassSpecGym checkpoint."""
from __future__ import annotations

import hashlib
import json
import os
import random
import sys
import time
import types
from pathlib import Path

import numpy as np
import pandas as pd
import torch
from torch import nn
import torch.distributed as dist
from torch.nn.parallel import DistributedDataParallel as DDP
from torch.utils.data import DataLoader, DistributedSampler, Subset

sys.modules.setdefault("rdkit.Chem.Draw", types.ModuleType("rdkit.Chem.Draw"))
from casmi_exp009 import pygmtools_compat, torch_scatter_compat
sys.modules.setdefault("torch_scatter", torch_scatter_compat)
sys.modules.setdefault("pygmtools", pygmtools_compat)

from casmi_harness.harness import Harness
from ms_pred.glacier import dataset as gd, joint_model
from ms_pred.glacier.predict_smis_joint import GraphormerFeatDataset, _batch_to_device, collate_predict
import ms_pred.common as common


PACKED = None
ANN = None


def make_target(row, max_peaks=128):
    mz, inten = PACKED.peaks(int(row))
    keep = np.isfinite(mz) & np.isfinite(inten) & (mz > 0) & (inten > 0)
    mz, inten = mz[keep], inten[keep]
    if len(mz) > max_peaks:
        take = np.argpartition(inten, -max_peaks)[-max_peaks:]
        mz, inten = mz[take], inten[take]
    order = np.argsort(mz); mz, inten = mz[order], inten[order]
    if len(inten): inten = inten / max(float(inten.max()), 1e-12)
    out = np.zeros((max_peaks, 2), dtype=np.float32)
    out[:len(mz), 0] = mz; out[:len(mz), 1] = inten
    return out


def collate_train(items):
    batch = collate_predict(items)
    rows = np.asarray([int(x) for x in batch["pred_names"]], dtype=np.int64)
    batch["targets"] = torch.from_numpy(np.stack([make_target(r) for r in rows]))
    batch["annotation_weight"] = torch.from_numpy(np.asarray([0.5 + 0.5 * ANN.get(int(r), 0.0) for r in rows], dtype=np.float32))
    return batch


class MirrorFineTune(nn.Module):
    def __init__(self, glacier):
        super().__init__(); self.glacier = glacier

    def forward(self, batch):
        g = self.glacier
        pred = g.forward(graphormer_input=batch.get("graphormer_input"), num_atoms=batch["num_atoms"],
            adducts=batch["adducts"], collision_engs=batch["collision_engs"],
            root_form_vecs=batch["root_form_vecs"], masses=batch["masses"],
            adduct_mass_shifts=batch["adduct_mass_shifts"], atom_form_vecs=batch["atom_form_vecs"],
            adj_matrices=batch["adj_matrices"], atom_hs=batch["atom_hs"], total_hs=batch["total_hs"],
            instruments=batch["instruments"] if g.embed_instrument else None,
            include_magma=False, frag_targs=None, num_frag_targs=None)
        per = g.inten_loss_fn(pred["inten_pred_end_to_end"]["output"], batch["targets"],
                              parent_mass=batch["precursor_mzs"])["loss"]
        return (per * batch["annotation_weight"]).mean(), per.detach().mean()


def sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for b in iter(lambda: f.read(1024 * 1024), b""): h.update(b)
    return h.hexdigest()


def save_checkpoint(base, model, path):
    ckpt = torch.load(base, map_location="cpu", weights_only=False)
    ckpt["state_dict"] = {k: v.detach().cpu() for k, v in model.state_dict().items()}
    ckpt["optimizer_states"] = []
    ckpt["lr_schedulers"] = []
    torch.save(ckpt, path)


def main():
    global PACKED, ANN
    art = Path(os.environ["EXP016_ART"])
    rank = int(os.environ.get("RANK", 0)); local_rank = int(os.environ.get("LOCAL_RANK", 0)); world = int(os.environ.get("WORLD_SIZE", 1))
    seed = int(os.environ.get("MIRROR_SEED", "16"))
    torch.manual_seed(seed + rank); np.random.seed(seed + rank); random.seed(seed + rank)
    torch.set_float32_matmul_precision("high")
    h = Harness(); view = h.view("C2", 0); assert view.audit(); PACKED = h.ds.P
    frame = pd.read_parquet(art / "arm_a" / "subset.parquet")
    ann = pd.read_parquet(art / "arm_a" / "annotations.parquet", columns=["row", "annotated_intensity_fraction"])
    ANN = dict(zip(ann.row.astype(int), ann.annotated_intensity_fraction.astype(float)))
    base = Path(os.environ.get("MIRROR_BASE",
        "/mnt/weka/mbedrosian/data/enveda-casmi-2026/CASMI_Experiment_009/models/msg_glacier/best.ckpt"))
    glacier = joint_model.JointModel.load_from_checkpoint(str(base), map_location="cpu")
    glacier.train()
    proc = gd.TreeProcessor(pe_embed_k=glacier.pe_embed_k, root_encode="graphormer",
                            embed_elem_group=glacier.embed_elem_group,
                            multi_hop_max_dist=glacier.multi_hop_max_dist)
    inst_map = {"timsTOF": "QTOF", "QTOF": "QTOF", "Orbitrap": "Orbitrap",
                "IonTrap": "IT-FT", "IT-FT": "IT-FT"}
    entries = []
    split_by_row = {}
    supported = set(common.ion2onehot_pos)
    for r in frame.itertuples():
        if r.adduct not in supported: continue
        ce = float(r.ce_ev) if np.isfinite(r.ce_ev) else 30.0
        entries.append((r.smiles, str(r.row), ce, r.adduct, inst_map.get(r.instrument, "Unknown"), "exp016"))
        split_by_row[int(r.row)] = r.split
    data = GraphormerFeatDataset(entries, proc, sort_for_batching=True, feat_cache_size=2048)
    train_idx, val_idx = [], []
    for i, entry in enumerate(data.entries):
        name = entry[1]
        (val_idx if split_by_row[int(name)] == "val" else train_idx).append(i)
    train_set, val_set = Subset(data, train_idx), Subset(data, val_idx)
    sampler = DistributedSampler(train_set, num_replicas=world, rank=rank, shuffle=True, seed=seed) if world > 1 else None
    # One train and one validation worker per rank: eight workers total for the job.
    common_dl = dict(batch_size=16, num_workers=1, collate_fn=collate_train, multiprocessing_context="fork", persistent_workers=True)
    loader = DataLoader(train_set, sampler=sampler, shuffle=sampler is None, drop_last=True, **common_dl)
    vloader = DataLoader(val_set, shuffle=False, drop_last=False, **common_dl)
    # Fork CPU-only workers before any CUDA initialisation in the parent.
    _train_workers = iter(loader); _val_workers = iter(vloader)
    if world > 1: dist.init_process_group("nccl")
    torch.cuda.set_device(local_rank); device = torch.device("cuda", local_rank)
    wrapper = MirrorFineTune(glacier).to(device)
    model = DDP(wrapper, device_ids=[local_rank], broadcast_buffers=False, find_unused_parameters=True) if world > 1 else wrapper
    core = model.module if isinstance(model, DDP) else model
    lr = float(os.environ.get("MIRROR_LR", "2e-5"))
    opt = torch.optim.AdamW(model.parameters(), lr=lr, weight_decay=1e-5)
    epochs = int(os.environ.get("MIRROR_EPOCHS", "8")); best = float("inf"); history = []; step = 0; t0 = time.time()
    out = Path(os.environ.get("MIRROR_OUT", art / "models" / "mirror")); out.mkdir(parents=True, exist_ok=True)
    for epoch in range(epochs):
        if sampler is not None: sampler.set_epoch(epoch)
        model.train(); opt.zero_grad(set_to_none=True); losses = []
        for bi, batch in enumerate(loader):
            batch = _batch_to_device(batch, device)
            with torch.autocast(device_type="cuda", dtype=torch.bfloat16):
                loss, raw = model(batch); loss = loss / 2
            loss.backward()
            if (bi + 1) % 2 == 0:
                torch.nn.utils.clip_grad_norm_(model.parameters(), 2.0); opt.step(); opt.zero_grad(set_to_none=True); step += 1
            losses.append(float(raw))
            if rank == 0 and (bi + 1) % 200 == 0:
                print(f"epoch={epoch} batch={bi+1}/{len(loader)} step={step} raw_loss={np.mean(losses[-200:]):.4f}", flush=True)
        model.eval(); vals = []
        with torch.inference_mode():
            for vi, batch in enumerate(vloader):
                if vi >= 200: break
                batch = _batch_to_device(batch, device)
                with torch.autocast(device_type="cuda", dtype=torch.bfloat16): _, raw = core(batch)
                vals.append(float(raw))
        val = float(np.mean(vals)) if vals else float("inf")
        if world > 1:
            x = torch.tensor([val], device=device); dist.all_reduce(x); val = float((x / world).cpu())
        if rank == 0:
            rec = {"epoch": epoch, "step": step, "train_loss": float(np.mean(losses)), "val_loss": val,
                   "elapsed_hours": (time.time() - t0) / 3600}; history.append(rec); print(json.dumps(rec), flush=True)
            if val < best:
                best = val; save_checkpoint(base, core.glacier, out / "best.ckpt")
            (out / "training.json").write_text(json.dumps({"fold": 0, "audit_passed": True,
                "base_checkpoint": str(base), "base_sha256": sha256(base), "seed": seed, "learning_rate": lr,
                "n_entries": len(data),
                "n_train": len(train_set), "n_val": len(val_set), "both_polarities": True,
                "instrument_mapping": inst_map, "world_size": world, "history": history,
                "best_val_loss": best}, indent=2) + "\n")
    if world > 1: dist.destroy_process_group()


if __name__ == "__main__":
    main()
