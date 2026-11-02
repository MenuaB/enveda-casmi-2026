"""EXP027 Part M: train the spectrum-candidate cross-encoder (M3). torchrun --nproc_per_node=N train.py ... ; N <= 2 H100s.

Listwise softmax cross-entropy over the 64 candidates (+ 4 in-batch truths) per instance, bf16, AdamW, cosine schedule, resumable (last.pt), early stopping on fold-0 validation
(the mean of validation MRR on the clean set and on the hypothesis-formula set). The proxy sets (NPX, CAT2, ABS) are never read here.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import math
import os
import subprocess
import sys
import time
from pathlib import Path

import numpy as np
import torch
import torch.distributed as dist
from torch.nn.parallel import DistributedDataParallel as DDP

sys.path.insert(0, str(Path(__file__).resolve().parent))
import data as DT  # noqa: E402
from model import Matcher, listwise_loss  # noqa: E402


DREAMS_CKPT = "/mnt/weka/mbedrosian/data/enveda-casmi-2026/CASMI_Experiment_016/models/dreams/ssl_model.ckpt"


def sha256(p: Path) -> str:
    h = hashlib.sha256()
    with p.open("rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""):
            h.update(b)
    return h.hexdigest()


@torch.no_grad()
def evaluate(model, store, device, sets, bs=16):
    model.eval()
    out = {}
    for name, instances in sets.items():
        mrr, top1, loss, n = 0.0, 0.0, 0.0, 0
        for lo in range(0, len(instances), bs):
            chunk = instances[lo:lo + bs]
            b = DT.to_device(DT.collate(chunk, n_inbatch=0), device)
            with torch.autocast("cuda", dtype=torch.bfloat16):
                s = model(b)
            if not bool(torch.isfinite(s[b["valid"]]).all()):
                raise RuntimeError("non-finite validation scores; the model is broken, nothing is saved")
            l, m, t = listwise_loss(s)
            k = len(chunk)
            mrr, top1, loss, n = mrr + float(m) * k, top1 + float(t) * k, loss + float(l) * k, n + k
        out[name] = {"mrr": mrr / n, "top1": top1 / n, "loss": loss / n, "n": n}
    model.train()
    return out


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("--pools", type=Path, default=DT.D27 / "pools")
    ap.add_argument("--twins", type=Path, default=DT.D27 / "twins")
    ap.add_argument("--cat", type=Path, default=DT.D27 / "cat")
    ap.add_argument("--no-twins", action="store_true", help="ablation: spectral twins are not added as negatives")
    ap.add_argument("--seed", type=int, default=27)
    ap.add_argument("--batch", type=int, default=16, help="instances per GPU")
    ap.add_argument("--lr", type=float, default=3e-4)
    ap.add_argument("--warmup", type=int, default=1000)
    ap.add_argument("--total-steps", type=int, default=120000)
    ap.add_argument("--max-steps", type=int, default=0, help="smoke: stop after N steps")
    ap.add_argument("--max-hours", type=float, default=22.0)
    ap.add_argument("--val-every", type=int, default=4000)
    ap.add_argument("--val-n", type=int, default=1500)
    ap.add_argument("--patience", type=int, default=6)
    ap.add_argument("--workers", type=int, default=4)
    ap.add_argument("--spec-layers", type=int, default=4)
    ap.add_argument("--spec-init", default="none", choices=["none", "dreams"])
    ap.add_argument("--inject-nan-at", type=int, default=0, help="smoke only: make the scores NaN at this step to exercise the non-finite guard")
    ap.add_argument("--backbone-lr", type=float, default=0.1, help="learning-rate factor of the DreaMS backbone (M-B)")
    a = ap.parse_args()

    rank, world = int(os.environ.get("RANK", 0)), int(os.environ.get("WORLD_SIZE", 1))
    local = int(os.environ.get("LOCAL_RANK", 0))
    device = torch.device("cuda", local)
    torch.cuda.set_device(device)
    if world > 1:
        dist.init_process_group("nccl", timeout=__import__("datetime").timedelta(hours=2))
    a.out.mkdir(parents=True, exist_ok=True)
    torch.manual_seed(a.seed + rank)
    t_start = time.time()

    store = DT.Store(a.pools, None if a.no_twins else a.twins, a.cat, a.seed, dreams=(a.spec_init == "dreams"))
    val = {}
    if rank == 0:
        val = {"val_clean": DT.validation_set(store, a.val_n, hyp=False, seed=a.seed), "val_hyp": DT.validation_set(store, a.val_n, hyp=True, seed=a.seed)}
        print("validation instances", {k: len(v) for k, v in val.items()}, flush=True)

    backbone = None
    if a.spec_init == "dreams":
        sys.path.insert(0, str(DT.REPO))
        from experiments.exp016.arm_b.judge import load_ssl_backbone
        backbone = load_ssl_backbone(DREAMS_CKPT)
    model = Matcher(spec_layers=a.spec_layers, backbone=backbone).to(device)
    n_total, n_pair = sum(p.numel() for p in model.parameters()), model.n_pair_params()
    if rank == 0:
        print(f"params total {n_total / 1e6:.1f}M, per-pair {n_pair / 1e6:.1f}M", flush=True)
    bb = [p for n, p in model.named_parameters() if n.startswith("spec.backbone.")]
    rest = [p for n, p in model.named_parameters() if not n.startswith("spec.backbone.")]
    groups = [{"params": rest, "lr_scale": 1.0}] + ([{"params": bb, "lr_scale": a.backbone_lr} ] if bb else [])
    opt = torch.optim.AdamW(groups, lr=a.lr, betas=(0.9, 0.98), weight_decay=0.01)
    step, best, bad, resumes, skipped = 0, -1.0, 0, 0, 0
    last = a.out / "last.pt"
    if last.exists():
        ck = torch.load(last, map_location=device, weights_only=False)
        model.load_state_dict(ck["model"])
        opt.load_state_dict(ck["opt"])
        step, best, bad, resumes = ck["step"], ck["best"], ck["bad"], ck.get("resumes", 0) + 1
        if rank == 0:
            print("resumed at step", step, "best", best, flush=True)
    dmodel = DDP(model, device_ids=[local]) if world > 1 else model

    stream = DT.TrainStream(store, a.batch, a.seed + 1000 * resumes, rank, world)
    loader = torch.utils.data.DataLoader(stream, batch_size=None, collate_fn=DT.identity, num_workers=a.workers, prefetch_factor=4, persistent_workers=True)
    it = iter(loader)

    def lr_at(s):
        if s < a.warmup:
            return a.lr * (s + 1) / a.warmup
        p = min(1.0, (s - a.warmup) / max(1, a.total_steps - a.warmup))
        return a.lr * (0.1 + 0.9 * 0.5 * (1 + math.cos(math.pi * p)))

    log = (a.out / "log.jsonl").open("a") if rank == 0 else None
    agg = {"loss": 0.0, "mrr": 0.0, "top1": 0.0, "n": 0, "k": 0, "gmax": 0.0}
    t_log = time.time()
    model.train()
    stop = False
    while step < a.total_steps and not stop:
        nb = next(it)
        b = DT.to_device(nb, device)
        for g in opt.param_groups:
            g["lr"] = lr_at(step) * g.get("lr_scale", 1.0)
        with torch.autocast("cuda", dtype=torch.bfloat16):
            s = dmodel(b)
        if a.inject_nan_at and step == a.inject_nan_at:
            s = s * float("nan")
        loss, mrr, top1 = listwise_loss(s)
        opt.zero_grad(set_to_none=True)
        # non-finite guard (DECISIONS 18): a bad forward still runs a zero-loss backward so DDP stays in step, the optimiser step is skipped, the batch is dumped.
        finite = bool(torch.isfinite(loss))
        (loss if finite else sum(p.sum() for p in model.parameters()) * 0.0).backward()
        gnorm = float(torch.nn.utils.clip_grad_norm_(dmodel.parameters(), 1.0))
        if finite and math.isfinite(gnorm):
            opt.step()
            agg["loss"] += float(loss)
            agg["mrr"] += float(mrr)
            agg["top1"] += float(top1)
            agg["gmax"] = max(agg["gmax"], gnorm)
            agg["k"] += 1
        else:
            opt.zero_grad(set_to_none=True)
            skipped += 1
            if rank == 0 and skipped <= 5:
                torch.save({"step": step, "loss_finite": finite, "gnorm": gnorm, "scores_nonfinite": int((~torch.isfinite(s[b["valid"]])).sum()), "batch": nb}, a.out / f"bad_batch_{step}_r{rank}.pt")
            print(f"rank {rank} step {step}: non-finite {'loss' if not finite else 'gradient'} (gnorm {gnorm}), step skipped ({skipped} so far)", flush=True)
            if skipped > 50:
                raise RuntimeError("more than 50 non-finite steps; stopping (fail closed)")
        step += 1
        agg["n"] += 1
        if step % 100 == 0 and not all(bool(torch.isfinite(p).all()) for p in model.parameters()):
            raise RuntimeError(f"rank {rank} step {step}: non-finite parameters; stopping before they reach a checkpoint")
        if step % 100 == 0 and rank == 0:
            k = max(agg["k"], 1)
            rec = {"step": step, "lr": lr_at(step), "loss": agg["loss"] / k, "train_mrr": agg["mrr"] / k, "train_top1": agg["top1"] / k, "grad_norm_max": agg["gmax"], "skipped_total": skipped,
                   "inst_per_s": agg["n"] * a.batch * world / (time.time() - t_log), "hours": (time.time() - t_start) / 3600}
            print(json.dumps(rec), flush=True)
            log.write(json.dumps(rec) + "\n")
            log.flush()
            agg, t_log = {"loss": 0.0, "mrr": 0.0, "top1": 0.0, "n": 0, "k": 0, "gmax": 0.0}, time.time()
        flag = torch.zeros(1, device=device)
        if rank == 0 and (time.time() - t_start) / 3600 > a.max_hours:
            flag += 1
        if (step % a.val_every == 0) or (a.max_steps and step >= a.max_steps):
            if rank == 0:
                res = evaluate(model, store, device, val)
                score = 0.5 * (res["val_clean"]["mrr"] + res["val_hyp"]["mrr"])
                rec = {"step": step, "val": res, "score": score, "best": best}
                print(json.dumps(rec), flush=True)
                log.write(json.dumps(rec) + "\n")
                log.flush()
                if score > best:
                    best, bad = score, 0
                    torch.save({"model": model.state_dict(), "step": step, "score": score, "args": vars(a) | {"out": str(a.out), "pools": str(a.pools), "twins": str(a.twins), "cat": str(a.cat)}},
                               a.out / "best.pt.tmp")
                    os.replace(a.out / "best.pt.tmp", a.out / "best.pt")
                else:
                    bad += 1
                if bad >= a.patience:
                    flag += 1
            if world > 1:
                dist.barrier()
        if rank == 0 and (step % 1000 == 0 or flag.item() > 0 or (a.max_steps and step >= a.max_steps)):
            torch.save({"model": model.state_dict(), "opt": opt.state_dict(), "step": step, "best": best, "bad": bad, "resumes": resumes}, a.out / "last.pt.tmp")
            os.replace(a.out / "last.pt.tmp", last)
        if world > 1:
            dist.all_reduce(flag)
        if flag.item() > 0 or (a.max_steps and step >= a.max_steps):
            stop = True
    if rank == 0:
        man = {"steps": step, "best_val_score": best, "args": {k: str(v) for k, v in vars(a).items()}, "params_total": n_total, "params_per_pair": n_pair,
               "skipped_nonfinite_steps": skipped, "hours": (time.time() - t_start) / 3600, "git": subprocess.run(["git", "rev-parse", "HEAD"], capture_output=True, text=True, cwd=str(Path(__file__).parent)).stdout.strip(),
               "pools_sha256": sha256(a.pools / "pools.parquet"), "best_sha256": sha256(a.out / "best.pt") if (a.out / "best.pt").exists() else None,
               "stopped_by": "patience" if bad >= a.patience else ("time" if (time.time() - t_start) / 3600 > a.max_hours else "steps")}
        (a.out / "train_manifest.json").write_text(json.dumps(man, indent=1))
        print(json.dumps(man, indent=1))
    if world > 1:
        dist.destroy_process_group()


if __name__ == "__main__":
    main()
