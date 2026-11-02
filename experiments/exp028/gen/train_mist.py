"""EXP028 B1: train MIST-ours (FRIGID venv, one H100).

    train_mist.py --out CASMI_Experiment_028/mist/run1 [--epochs 24] [--batch 256] [--lr 4e-4] [--max-hours 26] [--seed 28]

Model = FRIGID's MSG MIST config (`SpectraEncoderGrowing`: hidden 640, 2 peak-attention layers, 8 heads, pos-cos formula embedding, pairwise features, ms1 CLS,
4 refinement splits, 4096-bit Morgan output) with `embed_instrument` True (the one change, DECISIONS 3). Loss = per-bit BCE + 0.4 x the growing (folded) BCE of the
intermediate predictions (MIST's `iterative_preds growing`, `iterative_loss_weight 0.4`). The magma auxiliary loss is not used (no MAGMA outputs).
Training rows = prep/train_index.parquet with subformula shards (exclusions applied before the index was written). Validation / early stopping = G-HOLD ONLY
(evalsets/g_hold: 2,000 identities of scaffold fold 0, true formula): fingerprint cosine, BCE and the thresholded Tanimoto; G-ABS / G-NPX / G-MSG are never read here.
fp32 with TF32 matmuls (the intermediate predictions are probabilities fed to BCE; bf16 probabilities near 1 round to 1).
Resumable: `last.pt` every 1,000 steps; relaunching the same command continues.
"""
from __future__ import annotations

import argparse
import json
import math
import os
import pickle
import sys
import time
from pathlib import Path

import numpy as np
import pandas as pd
import torch
import torch.nn.functional as F
from torch.utils.data import DataLoader

sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.insert(0, "/mnt/weka/mbedrosian/code/enveda-casmi-2026/wt-exp028/experiments/exp028/prep")
import mist_data as MD  # noqa: E402
import subform as S  # noqa: E402
from mist import utils as mu  # noqa: E402
from mist.models import SpectraEncoderGrowing  # noqa: E402

ENC_KW = dict(form_embedder="pos-cos", output_size=4096, hidden_size=640, spectra_dropout=0.1, peak_attn_layers=2, num_heads=8, set_pooling="cls", refine_layers=4,
              pairwise_featurization=True, embed_instrument=True, inten_transform="float", magma_modulo=2048, inten_prob=0.1, remove_prob=0.5, cls_type="ms1",
              spec_features="peakformula", mol_features="fingerprint", top_layers=1)
THRESH = [0.1, 0.15, 0.187, 0.2, 0.25, 0.3, 0.4]


def bce(p, t):
    p = p.float().clamp(1e-7, 1 - 1e-7)
    return -(t * torch.log(p) + (1 - t) * torch.log(1 - p))


def loss_fn(pred, aux, target, w_iter=0.4):
    fp_loss = bce(pred, target).mean(-1)
    total = fp_loss
    cur = target
    aux_loss = 0.0
    for ip in aux["int_preds"][::-1]:
        shape = ip.shape[-1]
        b_idx, bit = torch.where(cur)
        new = torch.zeros_like(ip.detach().float())
        new[b_idx, bit % shape] += 1
        new = torch.clamp(new, max=1)
        aux_loss = aux_loss + bce(ip, new).mean(-1)
        cur = new
    if isinstance(aux_loss, torch.Tensor):
        total = total + w_iter * aux_loss
    return total.mean(), fp_loss.mean()


def hold_features(prep: Path) -> dict:
    cache = prep / "hold_feats.pkl"
    if cache.exists():
        return pickle.loads(cache.read_bytes())
    ev = MD.D28 / "evalsets/g_hold"
    t = pd.read_parquet(ev / "test.parquet")
    lab = pd.read_parquet(ev / "labels.parquet")
    strata = pd.read_parquet(ev / "strata.parquet")
    assert (t.molecule_id.values == lab.molecule_id.values).all() and (t.molecule_id.values == strata.molecule_id.values).all()
    items, fps, bad = [], [], 0
    for r, l, sr in zip(t.itertuples(), lab.itertuples(), strata.itertuples()):
        o = S.assign(l.formula, np.asarray(r.ms2_mzs), np.asarray(r.ms2_normalized_intensities), float(r.precursor_mz), r.adduct)
        fp = MD.morgan_bits(l.truth_smiles)
        if o is None or fp is None:
            bad += 1
            continue
        it = MD.peak_item(o["form_vec"], o["inten"], mu.formula_to_dense(l.formula).astype(np.float32), mu.ion_to_idx[o["ion"]], MD.instrument_idx(sr.instrument_class))
        it["fp"] = fp
        items.append(it)
    out = {"items": items, "n_bad": bad, "n": len(t)}
    cache.write_bytes(pickle.dumps(out))
    return out


@torch.no_grad()
def evaluate(model, items, device, bs=256):
    model.eval()
    cos, bces, tani = [], [], {t: [] for t in THRESH}
    for i in range(0, len(items), bs):
        b = MD.collate(items[i:i + bs])
        b = {k: v.to(device) for k, v in b.items()}
        pred, _ = model(b)
        t = b["mols"]
        pred = pred.float()
        cos.append(F.cosine_similarity(pred, t, dim=-1).cpu())
        bces.append(bce(pred, t).mean(-1).cpu())
        for th in THRESH:
            pb = (pred >= th).float()
            inter = (pb * t).sum(-1)
            uni = (pb + t - pb * t).sum(-1)
            tani[th].append((inter / uni.clamp(min=1)).cpu())
    model.train()
    return {"cos": float(torch.cat(cos).mean()), "bce": float(torch.cat(bces).mean()), "tanimoto": {str(t): float(torch.cat(v).mean()) for t, v in tani.items()}}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", required=True)
    ap.add_argument("--epochs", type=int, default=24)
    ap.add_argument("--batch", type=int, default=256)
    ap.add_argument("--lr", type=float, default=4e-4)
    ap.add_argument("--wd", type=float, default=1e-6)
    ap.add_argument("--warmup", type=int, default=1000)
    ap.add_argument("--workers", type=int, default=10)
    ap.add_argument("--eval-every", type=int, default=2000)
    ap.add_argument("--patience", type=int, default=8)
    ap.add_argument("--max-hours", type=float, default=26.0)
    ap.add_argument("--seed", type=int, default=28)
    ap.add_argument("--smoke", type=int, default=0, help="train on this many rows for a few steps and stop")
    ap.add_argument("--device", default="cuda")
    args = ap.parse_args()
    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    torch.manual_seed(args.seed)
    np.random.seed(args.seed)
    torch.backends.cuda.matmul.allow_tf32 = True
    torch.backends.cudnn.allow_tf32 = True
    device = torch.device(args.device)
    prep = MD.D28 / "prep"
    store = MD.MistStore()
    n = len(store)
    ds_idx = store.entries if not args.smoke else np.random.default_rng(0).choice(store.entries, args.smoke, replace=False)
    train_ds = MD.MistTrainSet(store, ds_idx, train=True, seed=args.seed)
    loader = DataLoader(train_ds, batch_size=args.batch, shuffle=True, num_workers=args.workers, collate_fn=MD.collate_fn, drop_last=True, persistent_workers=args.workers > 0,
                        prefetch_factor=4 if args.workers > 0 else None)
    hold = hold_features(prep)
    print(f"train rows {len(ds_idx)} (store {n}), identities {store.n_ident}, hold items {len(hold['items'])} (bad {hold['n_bad']})", flush=True)
    model = SpectraEncoderGrowing(**ENC_KW).to(device)
    n_par = sum(p.numel() for p in model.parameters())
    opt = torch.optim.AdamW(model.parameters(), lr=args.lr, weight_decay=args.wd, betas=(0.9, 0.999))
    steps_per_epoch = len(loader)
    total = args.epochs * steps_per_epoch if not args.smoke else 60

    def lr_at(s):
        if s < args.warmup:
            return args.lr * (s + 1) / args.warmup
        return args.lr * (0.05 + 0.95 * 0.5 * (1 + math.cos(math.pi * min(1.0, (s - args.warmup) / max(1, total - args.warmup)))))

    state = {"step": 0, "best_cos": -1.0, "bad_evals": 0, "elapsed_h": 0.0, "history": []}
    last = out / "last.pt"
    if last.exists():
        ck = torch.load(last, map_location="cpu", weights_only=False)
        model.load_state_dict(ck["model"])
        opt.load_state_dict(ck["opt"])
        state = ck["state"]
        print(f"resumed at step {state['step']}", flush=True)
    t_start = time.time() - state["elapsed_h"] * 3600
    log = open(out / "log.jsonl", "a")
    model.train()
    step = state["step"]
    done = False
    ema_loss = None
    while not done:
        for batch in loader:
            batch = {k: v.to(device, non_blocking=True) for k, v in batch.items()}
            for g in opt.param_groups:
                g["lr"] = lr_at(step)
            pred, aux = model(batch)
            loss, fp_loss = loss_fn(pred, aux, batch["mols"])
            if not torch.isfinite(loss):
                print("non-finite loss at step", step, flush=True)
                torch.save({"batch": {k: v.cpu() for k, v in batch.items()}, "step": step}, out / f"nonfinite_{step}.pt")
                opt.zero_grad(set_to_none=True)
                step += 1
                continue
            opt.zero_grad(set_to_none=True)
            loss.backward()
            torch.nn.utils.clip_grad_norm_(model.parameters(), 1.0)
            opt.step()
            step += 1
            ema_loss = float(loss) if ema_loss is None else 0.98 * ema_loss + 0.02 * float(loss)
            if step % 200 == 0:
                rec = {"step": step, "loss": ema_loss, "lr": lr_at(step), "hours": (time.time() - t_start) / 3600}
                print(json.dumps(rec), flush=True)
                log.write(json.dumps(rec) + "\n"); log.flush()
            hours = (time.time() - t_start) / 3600
            if step % args.eval_every == 0 or step >= total or hours > args.max_hours or args.smoke:
                m = evaluate(model, hold["items"], device)
                rec = {"step": step, "eval": m, "hours": hours, "epoch": step / steps_per_epoch}
                print(json.dumps(rec), flush=True)
                log.write(json.dumps(rec) + "\n"); log.flush()
                state["history"].append(rec)
                if m["cos"] > state["best_cos"]:
                    state.update(best_cos=m["cos"], bad_evals=0, best_step=step)
                    torch.save(model.state_dict(), out / "best.pt")
                else:
                    state["bad_evals"] += 1
                if state["bad_evals"] >= args.patience:
                    print("early stop (G-HOLD cosine)", flush=True)
                    done = True
            if step % 1000 == 0 or done or step >= total or hours > args.max_hours:
                state.update(step=step, elapsed_h=(time.time() - t_start) / 3600)
                torch.save({"model": model.state_dict(), "opt": opt.state_dict(), "state": state}, last)
            if step >= total or hours > args.max_hours:
                done = True
            if done:
                break
    state.update(step=step, elapsed_h=(time.time() - t_start) / 3600, params=n_par, args=vars(args), enc_kw=ENC_KW)
    (out / "result.json").write_text(json.dumps(state, indent=1))
    print("finished", json.dumps({k: state[k] for k in ("step", "best_cos", "elapsed_h")}), flush=True)


if __name__ == "__main__":
    main()
