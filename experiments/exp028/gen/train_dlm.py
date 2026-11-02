"""EXP028 B3: G-B = FRIGID-base continued on the A5 corpus (FRIGID venv; 1-2 H100, DDP, bf16).

    train_dlm.py --out CASMI_Experiment_028/dlm/gb1 [--steps 30000] [--global-batch 2048] [--micro-batch 256] [--lr 1e-4] [--devices 2]
    train_dlm.py --smoke --device cpu        (two optimiser steps on 8 structures: code-path check)

The released config is read from the checkpoint's own `hyper_parameters` (hidden 896, 12 layers, shared cross-attention by default; it differs from the repo yaml).
Changes (all recorded in DECISIONS): data = the A5 corpus as one SAFE string per line (stereo already removed; `exclude_inchikeys_file` null because the corpus is
verified clean from files, leakage.json C1 / C1b = 0), continued from the EMA backbone weights (the weights the released sampler uses; the conditioners keep their raw
weights, as at sampling), AdamW lr 1e-4 with 1,000 warm-up steps and cosine to 1e-6, EMA 0.9999, grad clip 1.0, bf16. Resumable via `last.ckpt`.
The repo's `UserDataset` indexes with a list (a dict comprehension over an int fails in a DataLoader), so a plain Dataset is used with FRIGID's own Collator.
"""
from __future__ import annotations

import argparse
import itertools
import json
import os
import sys
import time
from pathlib import Path

import torch

D28 = Path("/mnt/weka/mbedrosian/data/enveda-casmi-2026/CASMI_Experiment_028")
sys.path.insert(0, "/mnt/weka/mbedrosian/data/enveda-casmi-2026/external_v2/code/FRIGID/src")

import lightning as L  # noqa: E402
from lightning.pytorch.callbacks import ModelCheckpoint  # noqa: E402
from lightning.pytorch.strategies import DDPStrategy  # noqa: E402
from omegaconf import OmegaConf, open_dict  # noqa: E402

from dlm.model import DLM  # noqa: E402
from dlm.utils.utils_data import Collator  # noqa: E402


for name, fn in (("cwd", os.getcwd), ("device_count", torch.cuda.device_count), ("eval", eval), ("div_up", lambda x, y: (x + y - 1) // y), ("home", lambda: os.path.expanduser("~"))):
    OmegaConf.register_new_resolver(name, fn, replace=True)      # the released config interpolates these (scripts/train.py registers them)


class SpeedLog(L.Callback):
    """seconds per optimiser step (median of the intervals after the first three), written to <out>/speed.json at the end of fit"""
    def __init__(self, path):
        self.path, self.t, self.last = path, [], None

    def on_train_batch_end(self, trainer, pl_module, outputs, batch, batch_idx):
        if self.last != trainer.global_step:
            self.last = trainer.global_step
            self.t.append(time.time())

    def on_train_end(self, trainer, pl_module):
        if trainer.is_global_zero and len(self.t) > 4:
            d = [b - a for a, b in zip(self.t[:-1], self.t[1:])][3:]
            Path(self.path).write_text(json.dumps({"sec_per_step_median": sorted(d)[len(d) // 2], "sec_per_step_mean": sum(d) / len(d), "steps_timed": len(d)}))


class SafeLines(torch.utils.data.Dataset):
    def __init__(self, path, limit=0):
        with open(path) as f:
            self.lines = [l.rstrip("\n") for l in f]
        if limit:
            self.lines = self.lines[:limit]

    def __len__(self):
        return len(self.lines)

    def __getitem__(self, i):
        return {"input": self.lines[i]}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default=str(D28 / "dlm/gb_smoke"))
    ap.add_argument("--ckpt", default=str(D28 / "assets/frigid_ckpt/DLM.ckpt"))
    ap.add_argument("--corpus", default=str(D28 / "corpus/corpus.safe.txt"))
    ap.add_argument("--steps", type=int, default=30000)
    ap.add_argument("--global-batch", type=int, default=2048)
    ap.add_argument("--micro-batch", type=int, default=256)
    ap.add_argument("--lr", type=float, default=1e-4)
    ap.add_argument("--warmup", type=int, default=1000)
    ap.add_argument("--devices", type=int, default=1)
    ap.add_argument("--workers", type=int, default=12)
    ap.add_argument("--save-every", type=int, default=2500)
    ap.add_argument("--seed", type=int, default=28)
    ap.add_argument("--smoke", action="store_true")
    ap.add_argument("--device", default="cuda")
    a = ap.parse_args()
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    L.seed_everything(a.seed, workers=True)
    ck = torch.load(a.ckpt, map_location="cpu", weights_only=False)
    cfg = ck["hyper_parameters"]["config"]
    steps = 2 if a.smoke else a.steps
    accum = max(1, a.global_batch // (a.devices * a.micro_batch)) if not a.smoke else 1
    with open_dict(cfg):
        cfg.data.use_safe_hf = False
        cfg.data.data_path = a.corpus
        cfg.data.remove_stereo = True
        cfg.data.exclude_inchikeys_file = None
        cfg.data.hf_cache_dir = str(D28 / "hf_home/hub")
        cfg.optim.lr = a.lr
        cfg.model.lr_scheduler = OmegaConf.create({"_target_": "torch.optim.lr_scheduler.CosineAnnealingLR", "T_max": steps, "eta_min": 1e-6, "warmup_steps": 5 if a.smoke else a.warmup})
        cfg.trainer.max_steps = steps
        # the saved config interpolates the device count (zero on a CPU node): replace the nodes by concrete numbers
        cfg.trainer.devices = a.devices
        cfg.trainer.num_nodes = 1
        cfg.trainer.accumulate_grad_batches = accum
        cfg.loader.global_batch_size = a.global_batch
        cfg.loader.batch_size = a.micro_batch
    model = DLM(cfg)
    inc = model.load_state_dict(ck["state_dict"], strict=False)
    model.ema.load_state_dict(ck["ema"])
    model.ema.copy_to(itertools.chain(model.backbone.parameters()))      # continue from the EMA backbone
    print("loaded; missing", len(inc.missing_keys), "unexpected", len(inc.unexpected_keys), "released global_step", ck.get("global_step"), flush=True)
    del ck
    ds = SafeLines(a.corpus, limit=8 if a.smoke else 0)
    loader = torch.utils.data.DataLoader(ds, batch_size=2 if a.smoke else a.micro_batch, collate_fn=Collator(cfg), num_workers=0 if a.smoke else a.workers, shuffle=True,
                                         pin_memory=not a.smoke, persistent_workers=not a.smoke, drop_last=True)
    cb = ModelCheckpoint(dirpath=str(out / "checkpoints"), filename="{step}", every_n_train_steps=a.save_every, save_top_k=1, monitor="step", mode="max", save_last=True,
                         auto_insert_metric_name=False, enable_version_counter=False)
    trainer = L.Trainer(accelerator="cpu" if a.device == "cpu" else "cuda", devices=1 if a.device == "cpu" else a.devices, precision="32" if a.device == "cpu" else "bf16", max_steps=steps,
                        accumulate_grad_batches=accum, gradient_clip_val=1.0, log_every_n_steps=50, default_root_dir=str(out), callbacks=[cb, SpeedLog(out / 'speed.json')], enable_progress_bar=False,
                        strategy=DDPStrategy(find_unused_parameters=False) if (a.devices > 1 and a.device != "cpu") else "auto")
    last = out / "checkpoints/last.ckpt"
    t0 = time.time()
    trainer.fit(model, loader, ckpt_path=str(last) if last.exists() else None)
    if trainer.is_global_zero:
        meta = {"steps": int(trainer.global_step), "seconds": round(time.time() - t0), "args": vars(a), "accumulate_grad_batches": accum}
        (out / "result.json").write_text(json.dumps(meta, indent=1))
        print("finished", meta, flush=True)


if __name__ == "__main__":
    main()
