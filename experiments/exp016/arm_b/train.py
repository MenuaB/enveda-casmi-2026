#!/usr/bin/env python
from __future__ import annotations

import hashlib
import json
import os
import random
import time
from pathlib import Path

import numpy as np
import pandas as pd
import torch
import torch.distributed as dist
from torch.nn.parallel import DistributedDataParallel as DDP
from torch.utils.data import DataLoader, Dataset, DistributedSampler, Subset

from casmi_harness.harness import Harness
from casmi_harness.packed import Packed
from experiments.exp016.arm_b.judge import (JudgeModel, collate_graphs, load_ssl_backbone,
                                             move_graph, spectrum_tensor)


class JudgeDataset(Dataset):
    def __init__(self, frame, packed, n_spec=4, seed=16):
        self.f = frame.reset_index(drop=True)
        self.p = packed
        self.n_spec = n_spec
        self.rng = np.random.default_rng(seed)

    def __len__(self): return len(self.f)

    def __getitem__(self, i):
        r = self.f.iloc[i]
        rows = np.asarray(r.spectra, dtype=np.int64)
        pick = self.rng.choice(rows, size=min(self.n_spec, len(rows)), replace=False)
        specs = []
        for row in pick:
            mz, inten = self.p.peaks(int(row))
            specs.append(spectrum_tensor(mz, inten, float(self.p.meta.precursor_mz.iloc[row])))
        return specs, r.smiles, r.hard_smiles


def collate(batch):
    n = max(len(x[0]) for x in batch)
    spectra = np.zeros((len(batch), n, 61, 2), dtype=np.float32)
    mask = np.zeros((len(batch), n), dtype=bool)
    for i, (spec, _, _) in enumerate(batch):
        spectra[i, :len(spec)] = np.stack(spec)
        mask[i, :len(spec)] = True
    return (torch.from_numpy(spectra), torch.from_numpy(mask),
            collate_graphs([x[1] for x in batch]), collate_graphs([x[2] for x in batch]))


def sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for b in iter(lambda: f.read(1024 * 1024), b""):
            h.update(b)
    return h.hexdigest()


def main():
    art = Path(os.environ["EXP016_ART"])
    rank = int(os.environ.get("RANK", 0)); local_rank = int(os.environ.get("LOCAL_RANK", 0))
    world = int(os.environ.get("WORLD_SIZE", 1))
    if world > 1:
        dist.init_process_group("nccl")
    torch.cuda.set_device(local_rank)
    device = torch.device("cuda", local_rank)
    seed = int(os.environ.get("JUDGE_SEED", "16"))
    torch.manual_seed(seed + rank); np.random.seed(seed + rank); random.seed(seed + rank)
    torch.set_float32_matmul_precision("high")
    # Repeat the leakage check in every training process before loading rows.
    h = Harness(); view = h.view("C2", 0); assert view.audit()
    frame = pd.read_parquet(art / "arm_b" / "train_index.parquet")
    is_val = frame.key.map(lambda k: int(hashlib.sha256(k.encode()).hexdigest()[:8], 16) % 50 == 0).to_numpy()
    ds = JudgeDataset(frame, h.ds.P, seed=seed + rank)
    train_idx, val_idx = np.flatnonzero(~is_val), np.flatnonzero(is_val)
    train_set, val_set = Subset(ds, train_idx), Subset(ds, val_idx)
    sampler = DistributedSampler(train_set, num_replicas=world, rank=rank, shuffle=True, seed=seed) if world > 1 else None
    loader = DataLoader(train_set, batch_size=8, sampler=sampler, shuffle=sampler is None,
                        num_workers=0, collate_fn=collate, drop_last=True)
    vloader = DataLoader(val_set, batch_size=8, shuffle=False, num_workers=0, collate_fn=collate)
    ssl = art / "models" / "dreams" / "ssl_model.ckpt"
    model = JudgeModel(load_ssl_backbone(ssl)).to(device)
    initial = os.environ.get("JUDGE_INIT")
    if initial:
        state = torch.load(initial, map_location="cpu", weights_only=True)
        model.load_state_dict(state["state"])
    if world > 1:
        model = DDP(model, device_ids=[local_rank], broadcast_buffers=False, find_unused_parameters=False)
    core = model.module if isinstance(model, DDP) else model
    head = [p for n, p in core.named_parameters() if not n.startswith("backbone.")]
    backbone = [p for n, p in core.named_parameters() if n.startswith("backbone.")]
    backbone_lr = float(os.environ.get("JUDGE_BACKBONE_LR", "2e-6"))
    head_lr = float(os.environ.get("JUDGE_HEAD_LR", "2e-4"))
    opt = torch.optim.AdamW([{"params": backbone, "lr": backbone_lr}, {"params": head, "lr": head_lr}], weight_decay=1e-4)
    scaler = None
    best = -1.0; steps = 0; t0 = time.time(); history = []
    out_dir = Path(os.environ.get("JUDGE_OUT", art / "models" / "judge"))
    out_dir.mkdir(parents=True, exist_ok=True)
    # Five passes fit the single-run, 12-hour allocation on four H100s; the
    # original 15-pass draft could not complete inside the fixed allocation.
    epochs = int(os.environ.get("JUDGE_EPOCHS", "5"))
    for epoch in range(epochs):
        if sampler is not None: sampler.set_epoch(epoch)
        model.train(); opt.zero_grad(set_to_none=True); accs = []; losses = []
        for bi, batch in enumerate(loader):
            spectra, mask, truth, hard = batch
            spectra, mask = spectra.to(device), mask.to(device)
            truth, hard = move_graph(truth, device), move_graph(hard, device)
            with torch.autocast(device_type="cuda", dtype=torch.bfloat16):
                loss, metrics = model(spectra, mask, truth, hard)
                loss = loss / 4
            if not torch.isfinite(loss):
                raise FloatingPointError(f"non-finite Judge loss at epoch={epoch} batch={bi}")
            loss.backward()
            if (bi + 1) % 4 == 0:
                torch.nn.utils.clip_grad_norm_(model.parameters(), 1.0)
                opt.step(); opt.zero_grad(set_to_none=True); steps += 1
            losses.append(float(loss.detach()) * 4); accs.append(float(metrics["acc"]))
            if rank == 0 and (bi + 1) % 200 == 0:
                print(f"epoch={epoch} batch={bi+1}/{len(loader)} step={steps} loss={np.mean(losses[-200:]):.4f} acc={np.mean(accs[-200:]):.3f}", flush=True)
        # Small deterministic internal validation.
        model.eval(); vacc = []
        with torch.inference_mode():
            for vi, batch in enumerate(vloader):
                if vi >= 100: break
                spectra, mask, truth, hard = batch
                spectra, mask = spectra.to(device), mask.to(device)
                truth, hard = move_graph(truth, device), move_graph(hard, device)
                with torch.autocast(device_type="cuda", dtype=torch.bfloat16):
                    _, met = core.loss(spectra, mask, truth, hard)
                vacc.append(float(met["acc"]))
        score = float(np.mean(vacc)) if vacc else 0.0
        if world > 1:
            x = torch.tensor([score], device=device); dist.all_reduce(x); score = float(x / world)
        if rank == 0:
            rec = {"epoch": epoch, "step": steps, "train_loss": float(np.mean(losses)),
                   "train_acc": float(np.mean(accs)), "val_retrieval_acc": score,
                   "elapsed_hours": (time.time() - t0) / 3600}
            history.append(rec); print(json.dumps(rec), flush=True)
            if score > best:
                best = score
                torch.save({"state": core.state_dict(), "epoch": epoch, "val_retrieval_acc": score}, out_dir / "best.pt")
            (out_dir / "training.json").write_text(json.dumps({"fold": 0, "audit_passed": True,
                "ssl_checkpoint": str(ssl), "ssl_sha256": sha256(ssl), "world_size": world,
                "initial_checkpoint": initial, "initial_sha256": sha256(initial) if initial else None,
                "seed": seed, "backbone_learning_rate": backbone_lr, "head_learning_rate": head_lr,
                "epochs_requested": epochs, "history": history,
                "best_val_retrieval_acc": best}, indent=2) + "\n")
    if world > 1: dist.destroy_process_group()


if __name__ == "__main__":
    main()
