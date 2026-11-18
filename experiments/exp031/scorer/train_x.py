"""EXP031 scorer: our trainer for the public spectrum-candidate kit (sanpier/casmi-spectrum-model-v1; `kit/` holds its files unchanged).

Same model (kit/model.py), same features, same loss (in-batch positives + hard negatives of the same formula / nearest mass, auxiliary fingerprint loss),
same molecule-balanced sampling (one random spectrum per molecule). Differences from kit/train.py:
  - one stage with a fixed number of steps, warm-up and cosine decay of the learning rate (the kit: constant rate, early stopping, then a full refit);
  - a small validation holdout (1 % of the identities, the kit's hash rule) so that no refit is needed;
  - resumable: `state.pt` every `ckpt_every` steps, on the time limit and on SIGTERM; the job is resubmitted until DONE exists;
  - arrays in RAM and vectorised batch construction (the kit loops in Python per molecule);
  - optional instrument emphasis: `inst_mol_p` = the share of each batch drawn from molecules that have `inst_lib` spectra (the test's instrument; their natural
    share is about two thirds), and with probability `inst_p` the spectrum of such a molecule is drawn from its `inst_lib` spectra;
  - a second diagnostic on `inst_lib` query spectra only.
The diagnostic is the kit's (true structure against 255 same-formula / nearest-mass known structures; ties count against the truth). It tracks training and
picks the checkpoint; it is not a gate: every trained model is read on the hidden board.

    python train_x.py --config configs/l1.json --cache .../scorer/cache/full --out .../scorer/runs/l1 [--time-limit-s 3300] [--smoke]
"""
from __future__ import annotations

import argparse
import collections
import hashlib
import json
import math
import os
import signal
import sys
import time
from pathlib import Path

import numpy as np
import pandas as pd
import torch
from torch.nn import functional as F

KIT = Path(__file__).resolve().parent / "kit"
sys.path.insert(0, str(KIT))
import train as kit                              # noqa: E402  (kit/train.py: hard_pools for the equality check, atomic_save)
from model import SpectrumCandidateModel         # noqa: E402

T0 = time.time()
MODEL_KEYS = ("fp_bits", "max_peaks", "min_peaks", "width", "heads", "layers", "embedding", "dropout", "temperature", "aux_weight", "fp_score_weight")
BASE = {  # the public v80 run's config ...
    "seed": 20261023, "fp_bits": 2048, "max_peaks": 96, "min_peaks": 3, "width": 192, "heads": 6, "layers": 3, "embedding": 192, "dropout": 0.1,
    "temperature": 0.1, "aux_weight": 0.5, "fp_score_weight": 2.0, "batch_size": 96, "hard_negatives": 16, "negative_pool": 128, "lr": 2e-4,
    "weight_decay": 0.01, "val_candidates": 256,
    # ... and ours
    "total_steps": 120000, "warmup_steps": 1000, "lr_min_frac": 0.05, "eval_every": 2000, "ckpt_every": 500, "val_fraction": 0.01,
    "max_validation_molecules": 3000, "inst_lib": "enveda-180", "inst_p": None, "inst_mol_p": None, "select": "all", "final": "best", "require_gpu": True, "threads": 8}
STOP = {"flag": False}


def log(*a: object) -> None:
    print(f"[{time.time()-T0:7.0f}s]", *a, flush=True)


def pools_for(mol: pd.DataFrame, allowed: np.ndarray, count: int, ids: np.ndarray) -> dict:
    """kit.train.hard_pools with the per-molecule loop restricted to `ids` (the same pool for each of those molecules)."""
    allowed = np.asarray(allowed)
    groups = collections.defaultdict(list)
    formulas, mass_values = mol.formula.values, mol.mass.values
    for i in allowed:
        groups[formulas[i]].append(int(i))
    order = allowed[np.argsort(mass_values[allowed], kind="stable")]
    masses = mass_values[order]
    pools = {}
    for i in ids:
        same = [j for j in groups[formulas[i]] if j != i]
        pos = int(np.searchsorted(masses, mass_values[i]))
        nearby = order[max(0, pos - count):min(len(order), pos + count + 1)].tolist()
        nearby.sort(key=lambda j: (abs(mass_values[j] - mass_values[i]), j))
        seen, out = {int(i)}, []
        for j in same + nearby:
            if j not in seen:
                seen.add(j)
                out.append(j)
            if len(out) >= count:
                break
        assert out, "Need at least two distinct molecules"
        pools[int(i)] = np.asarray(out, np.int64)
    return pools


class Data:
    def __init__(self, cache: Path, cfg: dict):
        self.cfg = cfg
        self.mol = pd.read_parquet(cache / "molecules.parquet")
        self.spec = pd.read_parquet(cache / "spectra.parquet")
        n = len(self.spec)
        self.x = np.fromfile(cache / "peaks.bin", dtype="<f2").reshape(n, cfg["max_peaks"], 4)
        self.meta = np.fromfile(cache / "metadata.bin", dtype="<f4").reshape(n, 4)
        self.fp = np.load(cache / "fingerprints.npy")
        assert self.fp.shape == (len(self.mol), cfg["fp_bits"]) and self.fp.dtype == np.uint8
        self.lengths = self.spec.length.values.astype(np.int64)
        self.adduct = self.spec.adduct_id.values.astype(np.int64)
        mi = self.spec.mol_idx.values.astype(np.int64)
        self.rows = np.argsort(mi, kind="stable")                       # spectrum rows grouped by molecule
        self.ptr = np.r_[0, np.cumsum(np.bincount(mi, minlength=len(self.mol)))]
        self.is_inst = self.spec.ingest_lib.values == cfg["inst_lib"]
        self.irows = self.rows[self.is_inst[self.rows]]                 # the same, instrument spectra only
        self.iptr = np.r_[0, np.cumsum(np.bincount(mi[self.irows], minlength=len(self.mol)))]
        # validation identities: the kit's rule (hash of seed + key), a smaller share
        keys = self.mol.key.tolist()
        order = sorted(keys, key=lambda k: hashlib.sha256((str(cfg["seed"]) + k).encode()).hexdigest())
        hold = set(order[:max(2, int(len(keys) * cfg["val_fraction"]))])
        is_val = np.fromiter((k in hold for k in keys), dtype=bool, count=len(keys))
        self.train, self.val = np.where(~is_val)[0], np.where(is_val)[0]

    def batch(self, rows: np.ndarray, device: torch.device, augment: bool = False) -> tuple:
        x = torch.from_numpy(self.x[rows].astype(np.float32)).to(device)
        if augment:   # the kit's: intensity jitter only; peak positions and padding stay
            it = (x[:, :, 1].square() * torch.exp(.08 * torch.randn_like(x[:, :, 1]))).clamp_min(0)
            it = it / it.max(dim=1, keepdim=True).values.clamp_min(1e-8)
            x[:, :, 1] = it.sqrt()
            x[:, :, 2] = torch.log1p(100 * it) / np.log(101)
        return (x, torch.from_numpy(self.lengths[rows]).to(device), torch.from_numpy(self.meta[rows]).to(device), torch.from_numpy(self.adduct[rows]).to(device))


@torch.inference_mode()
def validate(model: torch.nn.Module, data: Data, candidates: dict, device: torch.device, cfg: dict, inst_only: bool = False) -> dict:
    """The kit's diagnostic: gold at index 0, pessimistic ties, the mean embedding over the molecule's query spectra."""
    model.eval()
    ranks = []
    for i, ids in candidates.items():
        sr = data.rows[data.ptr[i]:data.ptr[i + 1]]
        if inst_only:
            sr = sr[data.is_inst[sr]]
        if not len(sr):
            continue
        zsum, psum, n = 0, 0, 0
        for st in range(0, len(sr), 256):
            b = sr[st:st + 256]
            z, p = model.encode_spectra(*data.batch(b, device))
            zsum, psum, n = zsum + z.sum(0), psum + p.sum(0), n + len(b)
        fp = torch.from_numpy(data.fp[ids]).to(device).float()
        scores = ((model.encode_molecules(fp) @ (zsum / n)) / cfg["temperature"] + cfg["fp_score_weight"] * (fp @ (psum / n)) / cfg["fp_bits"]).float().cpu().numpy()
        ranks.append(1 + int(np.sum(scores[1:] >= scores[0])))
    r = np.asarray(ranks)
    return {"mrr25": float(np.mean(np.where(r <= 25, 1.0 / r, 0.0))), "top1": float(np.mean(r == 1)), "molecules": int(len(r))}


def lr_at(step: int, cfg: dict) -> float:
    if step < cfg["warmup_steps"]:
        return cfg["lr"] * (step + 1) / cfg["warmup_steps"]
    t = min(1.0, (step - cfg["warmup_steps"]) / max(1, cfg["total_steps"] - cfg["warmup_steps"]))
    return cfg["lr"] * (cfg["lr_min_frac"] + (1 - cfg["lr_min_frac"]) * 0.5 * (1 + math.cos(math.pi * t)))


def sha(p: Path) -> str:
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for b in iter(lambda: f.read(8 << 20), b""):
            h.update(b)
    return h.hexdigest()


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--config", type=Path, required=True)
    ap.add_argument("--cache", type=Path, required=True)
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("--time-limit-s", type=float, default=0.0, help="save the state and exit 0 after this many seconds (0: none)")
    ap.add_argument("--max-steps-this-piece", type=int, default=0, help="smoke: leave after this many steps of this process")
    ap.add_argument("--smoke", action="store_true", help="tiny run on CPU or GPU: 60 steps, 50 validation molecules, pool equality check against the kit")
    a = ap.parse_args()
    cfg = dict(BASE)
    over = json.loads(a.config.read_text())
    unknown = set(over) - set(BASE) - {"note"}
    assert not unknown, f"unknown config keys {unknown}"
    cfg.update({k: v for k, v in over.items() if k != "note"})
    if a.smoke:
        cfg.update(total_steps=60, warmup_steps=10, eval_every=30, ckpt_every=20, max_validation_molecules=50, require_gpu=False)
    assert cfg["select"] in ("all", "inst") and cfg["final"] in ("best", "last")
    a.out.mkdir(parents=True, exist_ok=True)
    if (a.out / "DONE").exists():
        log("DONE exists; nothing to do")
        return 0
    signal.signal(signal.SIGTERM, lambda *_: STOP.update(flag=True))
    device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
    if cfg["require_gpu"] and device.type != "cuda":
        raise RuntimeError("this run needs a GPU (require_gpu)")
    torch.set_num_threads(int(cfg["threads"]))
    log("device", device, torch.cuda.get_device_name(0) if device.type == "cuda" else f"cpu x{torch.get_num_threads()}", "| torch", torch.__version__)
    log("config", json.dumps(cfg, sort_keys=True))

    data = Data(a.cache, cfg)
    n_inst_mol = int(np.sum(np.diff(data.iptr) > 0))
    log(f"spectra {len(data.spec)} molecules {len(data.mol)} train {len(data.train)} validation {len(data.val)} | {cfg['inst_lib']}: spectra {int(data.is_inst.sum())} molecules {n_inst_mol}")
    P, K, B = cfg["negative_pool"], cfg["hard_negatives"], cfg["batch_size"]
    pools_d = pools_for(data.mol, data.train, P, data.train)
    if a.smoke:   # the restricted loop must give the kit's pools
        ref = kit.hard_pools(data.mol, data.train, P)
        assert set(ref) == set(pools_d) and all(np.array_equal(ref[i], pools_d[i]) for i in ref), "pools differ from kit.hard_pools"
        log("pool equality with kit.hard_pools: ok,", len(ref), "molecules")
    assert all(len(v) == P for v in pools_d.values()), "a short negative pool (the vectorised sampler assumes full pools)"
    pools = np.full((len(data.mol), P), -1, np.int64)
    for i, v in pools_d.items():
        pools[i] = v
    del pools_d
    val_ids = data.val[:cfg["max_validation_molecules"]]
    cand = {int(i): np.r_[i, v] for i, v in pools_for(data.mol, np.arange(len(data.mol)), cfg["val_candidates"] - 1, val_ids).items()}
    counts = np.zeros(cfg["fp_bits"], np.float64)
    for st in range(0, len(data.train), 4096):
        counts += data.fp[data.train[st:st + 4096]].sum(0)
    pos_weight = torch.tensor(np.clip((len(data.train) - counts) / (counts + 1), 1, 20), device=device, dtype=torch.float32)
    log(f"pools and {len(cand)} validation candidate sets ready")

    torch.manual_seed(cfg["seed"])
    rng = np.random.default_rng(cfg["seed"])
    model = SpectrumCandidateModel({k: cfg[k] for k in MODEL_KEYS}).to(device)
    opt = torch.optim.AdamW(model.parameters(), lr=cfg["lr"], weight_decay=cfg["weight_decay"])
    use_amp = device.type == "cuda"
    scaler = torch.amp.GradScaler("cuda", enabled=use_amp)
    step, best, best_step, history = 0, -1.0, 0, []
    cfg_sha = hashlib.sha256(json.dumps(cfg, sort_keys=True).encode()).hexdigest()
    state_p = a.out / "state.pt"
    if state_p.exists():
        st = torch.load(state_p, map_location=device, weights_only=False)
        assert st["cfg_sha"] == cfg_sha, "the run folder holds a state of another config"
        model.load_state_dict(st["model"])
        opt.load_state_dict(st["opt"])
        scaler.load_state_dict(st["scaler"])
        rng.bit_generator.state = st["np_rng"]
        torch.set_rng_state(st["torch_rng"].cpu())          # map_location moves the saved generator states to the device; torch wants them on the CPU
        if device.type == "cuda" and st.get("cuda_rng") is not None:
            torch.cuda.set_rng_state_all([t.cpu() for t in st["cuda_rng"]])
        step, best, best_step, history = st["step"], st["best"], st["best_step"], st["history"]
        log(f"resumed at step {step} (best {best:.4f} at {best_step})")
    log(f"parameters {sum(p.numel() for p in model.parameters())/1e6:.2f} M")

    def save_state() -> None:
        kit.atomic_save({"model": model.state_dict(), "opt": opt.state_dict(), "scaler": scaler.state_dict(), "np_rng": rng.bit_generator.state,
                         "torch_rng": torch.get_rng_state(), "cuda_rng": torch.cuda.get_rng_state_all() if device.type == "cuda" else None,
                         "step": step, "best": best, "best_step": best_step, "history": history, "cfg_sha": cfg_sha}, state_p)
        (a.out / "progress.json").write_text(json.dumps({"step": step, "total_steps": cfg["total_steps"], "best": best, "best_step": best_step}) + "\n")

    start_step, losses, t_log = step, [], time.time()
    icount = np.diff(data.iptr)
    train_inst, train_other = data.train[icount[data.train] > 0], data.train[icount[data.train] == 0]
    log(f"training molecules with {cfg['inst_lib']} spectra {len(train_inst)}, without {len(train_other)} (natural share {len(train_inst)/len(data.train):.3f})")
    arange_b = np.arange(B)[:, None]
    target = torch.arange(B, device=device)
    last_irow = max(0, len(data.irows) - 1)
    while step < cfg["total_steps"]:
        if STOP["flag"] or (a.time_limit_s and time.time() - T0 > a.time_limit_s) or (a.max_steps_this_piece and step - start_step >= a.max_steps_this_piece):
            save_state()
            log(f"PIECE_END step {step} of {cfg['total_steps']} (state saved)")
            return 0
        model.train()
        for g in opt.param_groups:
            g["lr"] = lr_at(step, cfg)
        # molecule-balanced batch: one random spectrum per molecule (the kit's rule); with inst_p, from the instrument's spectra when the molecule has any
        if cfg["inst_mol_p"]:
            k = int(rng.binomial(B, cfg["inst_mol_p"]))
            ids = np.concatenate([rng.choice(train_inst, k, replace=False), rng.choice(train_other, B - k, replace=False)])
        else:
            ids = rng.choice(data.train, B, replace=False)
        u = rng.random(B)
        sr = data.rows[data.ptr[ids] + (u * (data.ptr[ids + 1] - data.ptr[ids])).astype(np.int64)]
        if cfg["inst_p"]:
            ic = icount[ids]
            pick = (rng.random(B) < cfg["inst_p"]) & (ic > 0)
            sri = data.irows[np.minimum(data.iptr[ids] + (u * np.maximum(ic, 1)).astype(np.int64), last_irow)]
            sr = np.where(pick, sri, sr)
        neg = pools[ids][arange_b, np.argpartition(rng.random((B, P)), K - 1, axis=1)[:, :K]]      # K distinct hard negatives per query
        dup = np.isin(neg, ids)                                                                   # an in-batch identity gets one vote
        fp = torch.from_numpy(data.fp[ids]).to(device).float()
        negfp = torch.from_numpy(data.fp[neg.reshape(-1)]).to(device).float()
        opt.zero_grad(set_to_none=True)
        with torch.autocast(device_type=device.type, dtype=torch.float16, enabled=use_amp):
            z, pred = model.encode_spectra(*data.batch(sr, device, augment=True))
            m = model.encode_molecules(fp)
            nm = model.encode_molecules(negfp).reshape(B, K, -1)
            positive = z @ m.T / cfg["temperature"]
            negative = torch.einsum("bd,bkd->bk", z, nm) / cfg["temperature"]
            negative = negative.masked_fill(torch.from_numpy(dup).to(device), float("-inf"))
            retrieval = F.cross_entropy(torch.cat([positive, negative], 1), target)
            auxiliary = F.binary_cross_entropy_with_logits(pred, fp, pos_weight=pos_weight)
            loss = retrieval + cfg["aux_weight"] * auxiliary
        if not torch.isfinite(loss):
            raise RuntimeError(f"non-finite loss at step {step}")
        scaler.scale(loss).backward()
        scaler.unscale_(opt)
        torch.nn.utils.clip_grad_norm_(model.parameters(), 1.0)
        scaler.step(opt)
        scaler.update()
        losses.append(float(loss.detach()))
        step += 1
        if step % 500 == 0 or step == cfg["total_steps"] or (a.smoke and step % 20 == 0):
            log(f"step {step} loss {np.mean(losses):.4f} lr {lr_at(step - 1, cfg):.2e} {len(losses)/(time.time()-t_log):.1f} steps/s")
            history.append({"step": step, "loss": float(np.mean(losses)), "steps_per_s": round(len(losses) / (time.time() - t_log), 2)})
            losses, t_log = [], time.time()
        if step % cfg["eval_every"] == 0 or step == cfg["total_steps"]:
            t_e = time.time()
            d_all, d_inst = validate(model, data, cand, device, cfg), validate(model, data, cand, device, cfg, inst_only=True)
            score = (d_inst if cfg["select"] == "inst" else d_all)["mrr25"]
            ck = {"state_dict": {k: v.detach().cpu() for k, v in model.state_dict().items()}, "epoch": step, "stage": "holdout"}
            kit.atomic_save(ck, a.out / "last_validation_model.pt")
            if score > best:
                best, best_step = score, step
                kit.atomic_save(ck, a.out / "best_validation_model.pt")
            history.append({"step": step, "diagnostic_all": d_all, "diagnostic_inst": d_inst, "best": best, "best_step": best_step, "eval_seconds": round(time.time() - t_e, 1)})
            log(f"EVAL step {step}: all mrr25 {d_all['mrr25']:.4f} top1 {d_all['top1']:.3f} (n {d_all['molecules']}) | {cfg['inst_lib']} mrr25 {d_inst['mrr25']:.4f} "
                f"top1 {d_inst['top1']:.3f} (n {d_inst['molecules']}) | best {best:.4f} at {best_step} | {time.time()-t_e:.0f}s")
            (a.out / "history.json").write_text(json.dumps(history, indent=1) + "\n")
            t_log = time.time()
        if step % cfg["ckpt_every"] == 0:
            save_state()
    save_state()

    # the bundle the notebook reads: final_model.pt + config_used.json (model keys as in the kit's config.json)
    src = a.out / ("best_validation_model.pt" if cfg["final"] == "best" else "last_validation_model.pt")
    final = a.out / "final_model.pt"
    kit.atomic_save(torch.load(src, map_location="cpu", weights_only=True), final)
    (a.out / "config_used.json").write_text(json.dumps(cfg, indent=2) + "\n")
    check = SpectrumCandidateModel(json.loads((a.out / "config_used.json").read_text()))        # as the notebook's neural_scores.load_model does
    check.load_state_dict(torch.load(final, map_location="cpu", weights_only=True)["state_dict"])
    evals = [h for h in history if "diagnostic_all" in h]
    result = {"total_steps": cfg["total_steps"], "best_step": best_step, "best_diagnostic_mrr25": best, "select": cfg["select"], "final": cfg["final"],
              "final_step": best_step if cfg["final"] == "best" else step, "last_eval": evals[-1] if evals else None,
              "final_model_sha256": sha(final), "final_model_bytes": final.stat().st_size, "config_sha256": cfg_sha,
              "final_model_training": f"{100*(1-cfg['val_fraction']):.0f} % of the identities; the validation identities never trained (no refit)",
              "parameters": int(sum(p.numel() for p in model.parameters())), "torch": torch.__version__}
    (a.out / "training_result.json").write_text(json.dumps(result, indent=1) + "\n")
    (a.out / "DONE").write_text(result["final_model_sha256"] + "\n")
    log("TRAIN_DONE", json.dumps(result))
    return 0


if __name__ == "__main__":
    sys.exit(main())
