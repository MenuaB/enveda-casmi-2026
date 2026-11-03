"""EXP028 E2 (DECISIONS 27b): train a DreaMS-initialised fingerprint encoder (FRIGID venv, one H100, <= 12 H100-h).

    # once, on a CPU node (about 2 minutes; writes CASMI_Experiment_028/e2/cache_v1): sbatch scripts/cpu_job_frigid.slurm gen/train_fp_dreams.py --build-cache
    # then, one H100 (the GPU template; resumable: relaunching the same command continues from last.pt):
    #   sbatch --job-name=exp028-e2 --time=12:00:00 --cpus-per-task=8 --mem=64G scripts/gpu_job_frigid.slurm gen/train_fp_dreams.py --out $D/e2/run1
    # throughput first (3 minutes, no files written):       ... gen/train_fp_dreams.py --out $D/e2/bench --bench-steps 100
    # CPU code-path proof (two optimiser steps + one eval): $D/venv/bin/python gen/train_fp_dreams.py --out $D/e2/smoke --smoke --device cpu

Target / data / validation are those of gen/train_mist.py: the 4096-bit radius-2 Morgan fingerprint of the stereo-free identity SMILES (mist_data.morgan_bits, prep/fingerprints_packed.npy);
the training rows are the MIST-ours rows (prep/train_index_final.parquet with a subformula-shard entry); validation and early stopping are G-HOLD ONLY (evalsets/g_hold: 2,000 identities
of scaffold fold 0): fingerprint cosine, BCE and the thresholded Tanimoto on the same threshold grid; early stop on the G-HOLD cosine with the same patience rule (an eval that does
not beat the best cosine counts as bad; `patience` bad evals stop the run). result.json has the history format of train_mist.py, so gen/pick_threshold.py reads it unchanged.
G-ABS, G-NPX and G-MSG are never opened (the only evaluation path in this file is the hard-coded g_hold directory).

The encoder sees the peak list, the precursor m/z, the adduct and the instrument and NOTHING else (no formula, no label); see encoder_e2.py for the model, the featuriser and the numerics.
Training augmentation = MIST's (peak removal weighted by exp(intensity), random intensity rescale; probability .5) + adduct / instrument dropout (p = .1 each, to the "unknown" id).
Guards (EXP027 lessons): SDPA pinned to EFFICIENT_ATTENTION on CUDA, output layer and Fourier phase in fp32, a non-finite loss or gradient skips the step (dump of the first 5 batches,
fail closed after 50), parameters are checked finite every 100 steps and before every checkpoint (no checkpoint with non-finite weights is ever written).
LR schedule: linear warm-up, cosine to 5 %; the cosine position is max(step share, wall-clock share of --max-hours), so that a slower-than-expected GPU still anneals inside the budget.
The DreaMS backbone is frozen for `--freeze-steps` and then trained at `--backbone-lr`; everything new at `--lr`.
"""
from __future__ import annotations

import argparse
import glob
import hashlib
import json
import math
import os
import sys
import time
from pathlib import Path

import numpy as np
import pandas as pd
import torch
import torch.nn.functional as F
from torch.utils.data import DataLoader, Dataset

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parent / "prep"))
import encoder_e2 as E  # noqa: E402
import mist_data as MD  # noqa: E402  (morgan_bits only: the SAME target function as train_mist.py)

D28 = Path("/mnt/weka/mbedrosian/data/enveda-casmi-2026/CASMI_Experiment_028")
A15 = Path("/mnt/weka/mbedrosian/data/enveda-casmi-2026/CASMI_Experiment_015")
MSG_TSV = Path("/mnt/weka/mbedrosian/data/enveda-casmi-2026/external_v2/massspecgym/MassSpecGym1.5.tsv")
HOLD_DIR = D28 / "evalsets/g_hold"      # the one and only evaluation set this script opens
THRESH = E.THRESH_GRID


# ------------------------------------------------------------------------------------------------------------------------------------------- training rows
def read_entries():
    """The MIST-ours training rows: positions in train_index.parquet that have a subformula-shard entry AND survive the peak-level exclusion (== MistStore.entries)."""
    prep = D28 / "prep"
    final = pd.read_parquet(prep / "train_index_final.parquet", columns=["shard_pos"]).shard_pos.to_numpy()
    pos = np.concatenate([np.load(f)["index"] for f in sorted(glob.glob(str(D28 / "subform/shard_*.npz")))])
    entries = np.intersect1d(pos, final)
    ti = pd.read_parquet(prep / "train_index.parquet").iloc[entries].reset_index(drop=True)
    return entries, ti


def build_spec_rows(ti: pd.DataFrame) -> dict:
    """Peak lists of the rows of `ti` (src 0: packed_v1 store, already cleaned; src 1: MassSpecGym 1.5 TSV) -> DreaMS tensors + adduct / instrument ids + identity."""
    mz = np.load(A15 / "packed_v1/mz.npy", mmap_mode="r")
    it = np.load(A15 / "packed_v1/inten.npy", mmap_mode="r")
    off = np.load(A15 / "packed_v1/off.npy")
    src, row, pidx, prec = ti.src.to_numpy(), ti.row.to_numpy(), ti.pidx.to_numpy(), ti.precursor_mz.to_numpy()
    msg = None
    if (src == 1).any():
        msg = pd.read_csv(MSG_TSV, sep="\t", usecols=["mzs", "intensities"])
    spec = np.zeros((len(ti), E.N_TOK, 2), np.float32)
    n_empty = 0
    for i in range(len(ti)):
        if src[i] == 0:
            a, b = off[pidx[i]], off[pidx[i] + 1]
            m, v = np.asarray(mz[a:b]), np.asarray(it[a:b])
        else:
            m = np.array(msg.mzs.iat[int(row[i])].split(","), dtype=np.float64)
            v = np.array(msg.intensities.iat[int(row[i])].split(","), dtype=np.float64)
        spec[i] = E.spectrum_tensor(m, v, prec[i])
        n_empty += int(not (spec[i, 1:, 0] > 0).any())
    return {"spec": spec, "adduct": np.array([E.adduct_id(a) for a in ti.adduct], np.uint8), "instr": np.array([E.instrument_idx(c) for c in ti.instrument_class], np.uint8),
            "identity": ti.identity.to_numpy().astype(np.int32), "n_empty": n_empty}


def build_cache(cache: Path):
    t0 = time.time()
    entries, ti = read_entries()
    print(f"entries {len(entries)} (src 0: {(ti.src == 0).sum()}, src 1: {(ti.src == 1).sum()}); building spectra...", flush=True)
    r = build_spec_rows(ti)
    cache.mkdir(parents=True, exist_ok=True)
    np.save(cache / "spec.tmp.npy", r["spec"])
    np.savez(cache / "meta.tmp.npz", pos=entries, adduct=r["adduct"], instr=r["instr"], identity=r["identity"], src=ti.src.to_numpy(), row=ti.row.to_numpy())
    # bit frequencies (row-weighted) for the output-bias initialisation
    fp = np.load(D28 / "prep/fingerprints_packed.npy")
    cnt = np.bincount(r["identity"], minlength=len(fp)).astype(np.float64)
    freq = np.zeros(E.N_BITS)
    for lo in range(0, len(fp), 20000):
        freq += cnt[lo:lo + 20000] @ np.unpackbits(fp[lo:lo + 20000], axis=1).astype(np.float64)
    np.save(cache / "bit_freq.tmp.npy", freq / cnt.sum())
    for n in ("spec", "bit_freq"):
        os.replace(cache / f"{n}.tmp.npy", cache / f"{n}.npy")
    os.replace(cache / "meta.tmp.npz", cache / "meta.npz")
    (cache / "manifest.json").write_text(json.dumps({"rows": int(len(entries)), "rows_without_peaks": int(r["n_empty"]), "seconds": round(time.time() - t0)}, indent=1))
    print(f"cache written to {cache} in {time.time() - t0:.0f}s; rows without any valid peak: {r['n_empty']}", flush=True)


def load_cache(cache: Path):
    if not (cache / "manifest.json").exists():
        print(f"WARNING: {cache} is missing; building it now (run --build-cache on a CPU node to keep this out of the GPU hours)", flush=True)
        build_cache(cache)
    m = np.load(cache / "meta.npz")
    return {"spec": np.load(cache / "spec.npy", mmap_mode="r"), "adduct": m["adduct"], "instr": m["instr"], "identity": m["identity"], "bit_freq": np.load(cache / "bit_freq.npy")}


class TrainSet(Dataset):
    def __init__(self, rows: dict, fp_packed: np.ndarray, seed: int, aug_p=0.5, drop_p=0.1):
        self.r, self.fp, self.seed, self.aug_p, self.drop_p, self._rng = rows, fp_packed, seed, aug_p, drop_p, None

    def __len__(self):
        return len(self.r["identity"])

    def __getitem__(self, i):
        if self._rng is None:
            info = torch.utils.data.get_worker_info()
            self._rng = np.random.default_rng([self.seed, info.id if info else 0, int(torch.initial_seed() % 2**31)])
        rng = self._rng
        spec = np.array(self.r["spec"][i], dtype=np.float32)
        if rng.random() < self.aug_p:
            spec = augment(spec, rng)
        a, ins = int(self.r["adduct"][i]), int(self.r["instr"][i])
        if rng.random() < self.drop_p:
            a = 0
        if rng.random() < self.drop_p:
            ins = 4
        return spec, a, ins, np.unpackbits(self.fp[int(self.r["identity"][i])])


def augment(spec: np.ndarray, rng: np.random.Generator, remove_prob=0.5, inten_prob=0.1) -> np.ndarray:
    """mist_data.augment on the peak rows of a DreaMS tensor: keep Binomial(n, 1 - remove_prob) peaks drawn without replacement with weights exp(intensity), rescale the intensity of
    10 % of the kept peaks by max(N(1, 1), 0), renormalise by the maximum; the precursor token is untouched."""
    n = int((spec[1:, 0] > 0).sum())
    if n == 0:
        return spec
    keep = max(1, int(rng.binomial(n, 1 - remove_prob)))
    p = np.exp(spec[1:1 + n, 1].astype(np.float64) + 1e-5)
    idx = np.sort(rng.choice(n, size=keep, replace=False, p=p / p.sum()))
    mz, it = spec[1 + idx, 0], spec[1 + idx, 1].astype(np.float64)
    scale = rng.normal(1.0, 1.0, size=keep)
    scale[scale <= 0] = 0
    scale[rng.random(keep) >= inten_prob] = 1.0
    it = it * scale
    if it.max() <= 0:
        it = spec[1 + idx, 1].astype(np.float64)
    it = it / it.max()
    out = np.zeros_like(spec)
    out[0] = spec[0]
    out[1:1 + keep, 0] = mz
    out[1:1 + keep, 1] = it
    return out


def collate_train(items):
    return {"spec": torch.from_numpy(np.stack([x[0] for x in items])), "adduct": torch.tensor([x[1] for x in items], dtype=torch.long),
            "instr": torch.tensor([x[2] for x in items], dtype=torch.long), "fp": torch.from_numpy(np.stack([x[3] for x in items]))}


# ------------------------------------------------------------------------------------------------------------------------------------------- G-HOLD
def hold_set(limit=0):
    """G-HOLD items through the deployment path (E2.spectrum_item's featuriser). Labels (SMILES -> fingerprint) are read ONLY to score."""
    t = pd.read_parquet(HOLD_DIR / "test.parquet")
    lab = pd.read_parquet(HOLD_DIR / "labels.parquet")
    assert (t.molecule_id.values == lab.molecule_id.values).all()
    if limit:
        t, lab = t.iloc[:limit], lab.iloc[:limit]
    items, fps, bad = [], [], 0
    for r, l in zip(t.itertuples(index=False), lab.itertuples(index=False)):
        fp = MD.morgan_bits(l.truth_smiles)
        spec = E.spectrum_tensor(r.ms2_mzs, r.ms2_normalized_intensities, r.precursor_mz)
        if fp is None or not (spec[1:, 0] > 0).any():
            bad += 1
            continue
        items.append({"spec": spec, "adduct": E.adduct_id(r.adduct), "instr": E.instrument_idx(E.instrument_class(r.instrument_type))})
        fps.append(fp)
    return {"items": items, "fp": torch.from_numpy(np.stack(fps)).float(), "n_bad": bad, "n": len(t), "labels": lab}


def leak_checks(ti: pd.DataFrame, hold: dict) -> dict:
    """G-HOLD identities and rows must be absent from the training rows (cheap, labels used only for this check)."""
    ident = pd.read_parquet(D28 / "prep/identities.parquet", columns=["key"])
    keys_in_train = set(ident.key.iloc[np.unique(ti.identity.to_numpy())])
    lab = hold["labels"]
    n_key = int(lab.truth_key.isin(keys_in_train).sum())
    tr_rows = set(ti.row[ti.src == 0].tolist())
    n_row = int(lab.train_row.isin(tr_rows).sum())
    out = {"hold_identities_in_training": n_key, "hold_rows_in_training": n_row}
    if n_key or n_row:
        raise RuntimeError(f"G-HOLD leaks into the training rows: {out}")
    return out


@torch.no_grad()
def evaluate(net, hold, device, precision, bs=128):
    net.eval()
    cos, bces, tani = [], [], {t: [] for t in THRESH}
    for i in range(0, len(hold["items"]), bs):
        logits = forward_checked(net, E.collate_items(hold["items"][i:i + bs]), device, precision)
        t = hold["fp"][i:i + bs].to(device)
        pred = torch.sigmoid(logits)
        cos.append(F.cosine_similarity(pred, t, dim=-1).cpu())
        p = pred.clamp(1e-7, 1 - 1e-7)
        bces.append((-(t * torch.log(p) + (1 - t) * torch.log(1 - p))).mean(-1).cpu())
        for th in THRESH:
            pb = (pred >= th).float()
            inter = (pb * t).sum(-1)
            uni = (pb + t - pb * t).sum(-1)
            tani[th].append((inter / uni.clamp(min=1)).cpu())
    net.train()
    return {"cos": float(torch.cat(cos).mean()), "bce": float(torch.cat(bces).mean()), "tanimoto": {str(t): float(torch.cat(v).mean()) for t, v in tani.items()}, "n": len(hold["items"])}


def forward_checked(net, batch, device, precision):
    logits = E.forward_logits(net, batch, device, precision)
    if not bool(torch.isfinite(logits).all()):
        raise RuntimeError("non-finite logits in evaluation; the model is broken, nothing is saved")
    return logits


# ------------------------------------------------------------------------------------------------------------------------------------------- helpers
def params_finite(net) -> bool:
    return bool(torch.stack([torch.isfinite(p).all() for p in net.parameters()]).all())


def save_atomic(obj, path: Path):
    tmp = path.with_name(path.name + ".tmp")
    torch.save(obj, tmp)
    os.replace(tmp, path)


def sha256(path, block=1 << 24) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for b in iter(lambda: f.read(block), b""):
            h.update(b)
    return h.hexdigest()


def make_optimizer(net, lr, backbone_lr, wd, fused):
    groups = {(bb, dec): [] for bb in (True, False) for dec in (True, False)}
    for n, p in net.named_parameters():
        bb = n.startswith("backbone.")
        dec = p.ndim >= 2 and not n.startswith(("adduct.", "instr."))
        groups[(bb, dec)].append(p)
    pg = [{"params": ps, "lr_mult": (backbone_lr if bb else lr) / lr, "weight_decay": wd if dec else 0.0, "backbone": bb} for (bb, dec), ps in groups.items() if ps]
    return torch.optim.AdamW(pg, lr=lr, betas=(0.9, 0.999), fused=fused)


# ------------------------------------------------------------------------------------------------------------------------------------------- main
def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default=None, help="run directory (required unless --build-cache)")
    ap.add_argument("--cache-dir", default=str(D28 / "e2/cache_v1"))
    ap.add_argument("--build-cache", action="store_true", help="build the spectrum cache (CPU, about 2 minutes) and exit")
    ap.add_argument("--epochs", type=int, default=24, help="same number of passes as MIST-ours; the cosine position is also tied to --max-hours")
    ap.add_argument("--batch", type=int, default=256)
    ap.add_argument("--lr", type=float, default=3e-4, help="peak learning rate of the new layers (pool / mix / embeddings / MLP head)")
    ap.add_argument("--backbone-lr", type=float, default=5e-5, help="peak learning rate of the DreaMS backbone")
    ap.add_argument("--freeze-steps", type=int, default=500, help="steps with the backbone frozen (head warm-up)")
    ap.add_argument("--wd", type=float, default=0.01)
    ap.add_argument("--warmup", type=int, default=1500)
    ap.add_argument("--hid", type=int, default=2048)
    ap.add_argument("--head-dropout", type=float, default=0.1)
    ap.add_argument("--workers", type=int, default=6)
    ap.add_argument("--eval-every", type=int, default=2000)
    ap.add_argument("--ckpt-every", type=int, default=2000)
    ap.add_argument("--patience", type=int, default=8)
    ap.add_argument("--max-hours", type=float, default=11.0, help="hard wall-clock stop (budget for E2 is 12 H100-h including start-up and evaluation)")
    ap.add_argument("--precision", default="bf16", choices=["bf16", "fp32"])
    ap.add_argument("--seed", type=int, default=28)
    ap.add_argument("--smoke", action="store_true", help="CPU code-path proof: 64 training rows, two optimiser steps, one eval on 64 G-HOLD rows")
    ap.add_argument("--bench-steps", type=int, default=0, help="GPU throughput probe: time this many steps after 10 warm-up steps and exit (writes nothing)")
    ap.add_argument("--device", default="cuda")
    args = ap.parse_args()

    cache = Path(args.cache_dir)
    if args.build_cache:
        build_cache(cache)
        return
    if not args.out:
        ap.error("--out is required")
    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    torch.manual_seed(args.seed)
    np.random.seed(args.seed)
    device = torch.device(args.device)
    if device.type == "cuda" and not torch.cuda.is_available():
        raise RuntimeError("CUDA requested but not available (fail closed, no CPU fallback)")
    if args.smoke:
        torch.set_num_threads(int(os.environ.get("OMP_NUM_THREADS", "16")))
        args.batch, args.workers, args.precision = 32, 0, "fp32"
        args.freeze_steps, args.warmup, args.lr, args.backbone_lr = 0, 1, 1e-4, 1e-5        # exercise every parameter group in the two smoke steps
    if args.bench_steps:
        args.eval_every = args.ckpt_every = 10**9
    precision = args.precision if device.type == "cuda" else "fp32"

    # ---- data
    fp_packed = np.load(D28 / "prep/fingerprints_packed.npy")
    if args.smoke:
        entries, ti_all = read_entries()
        rng = np.random.default_rng(0)
        pick = np.concatenate([rng.choice(np.flatnonzero(ti_all.src.to_numpy() == 0), 56, replace=False), rng.choice(np.flatnonzero(ti_all.src.to_numpy() == 1), 8, replace=False)])
        ti = ti_all.iloc[pick].reset_index(drop=True)
        rows = build_spec_rows(ti)
        rows["bit_freq"] = np.load(cache / "bit_freq.npy") if (cache / "bit_freq.npy").exists() else np.full(E.N_BITS, 0.01)
        n_rows = len(ti)
        ti_for_check = ti_all
    else:
        entries, ti_all = read_entries()
        rows = load_cache(cache)
        n_rows = len(rows["identity"])
        ti_for_check = ti_all
        assert n_rows == len(entries), f"cache has {n_rows} rows but the training index has {len(entries)}: rebuild the cache"
    hold = hold_set(64 if args.smoke else 0)
    checks = leak_checks(ti_for_check, hold)
    train_ds = TrainSet(rows, fp_packed, args.seed)
    loader = DataLoader(train_ds, batch_size=args.batch, shuffle=True, num_workers=args.workers, collate_fn=collate_train, drop_last=True, persistent_workers=args.workers > 0,
                        prefetch_factor=4 if args.workers > 0 else None, pin_memory=device.type == "cuda")
    steps_per_epoch = len(loader)
    total = 2 if args.smoke else args.epochs * steps_per_epoch
    print(f"train rows {n_rows} (training index {len(entries)}), hold items {len(hold['items'])} of {hold['n']} (bad {hold['n_bad']}), leak checks {checks}, "
          f"steps/epoch {steps_per_epoch}, total steps {total}, device {device}, precision {precision}", flush=True)

    # ---- model
    net = E.E2Net(hid=args.hid, dropout=args.head_dropout)
    last = out / "last.pt"
    ssl_info = None
    if not last.exists():
        ssl_info = E.load_ssl_into(net.backbone)
        ssl_info["ssl_sha256"] = sha256(E.DREAMS_CKPT)
        net.init_output_bias(rows["bit_freq"])
    net = net.to(device)
    n_par = sum(p.numel() for p in net.parameters())
    opt = make_optimizer(net, args.lr, args.backbone_lr, args.wd, fused=device.type == "cuda")
    state = {"step": 0, "best_cos": -1.0, "bad_evals": 0, "elapsed_h": 0.0, "history": [], "skipped_nonfinite": 0, "ssl": ssl_info, "leak_checks": checks}
    if last.exists():
        ck = torch.load(last, map_location="cpu", weights_only=False)
        net.load_state_dict(ck["model"])
        opt.load_state_dict(ck["opt"])
        state = ck["state"]
        print(f"resumed at step {state['step']}", flush=True)
    print(f"params {n_par / 1e6:.1f} M", flush=True)

    def lr_at(s, hours):
        if s < args.warmup:
            return args.lr * (s + 1) / args.warmup
        prog = min(1.0, max((s - args.warmup) / max(1, total - args.warmup), hours / args.max_hours))
        return args.lr * (0.05 + 0.95 * 0.5 * (1 + math.cos(math.pi * prog)))

    def snapshot(step):
        return {"state_dict": {k: v.detach().cpu() for k, v in net.state_dict().items()}, "arch": net.arch, "step": step, "best_cos": state["best_cos"], "format": "e2_v1",
                "thresholds": THRESH, "ssl": state.get("ssl")}

    probe = {n: p.detach().clone() for n, p in net.named_parameters() if n in ("backbone.transformer_encoder.atts.0.weights", "backbone.ff_peak.ff.0.weight", "fc1.weight", "out.bias")} if args.smoke else {}
    t_start = time.time() - state["elapsed_h"] * 3600
    log = open(out / "log.jsonl", "a") if not args.bench_steps else None
    net.train()
    step, done, ema, bench_t0, bench_n = state["step"], False, None, None, 0
    t_win, step_win = time.time(), step
    while not done:
        for batch in loader:
            hours = (time.time() - t_start) / 3600
            if args.bench_steps and step == 10:
                if device.type == "cuda":
                    torch.cuda.synchronize()
                bench_t0 = time.time()
            batch = {k: v.to(device, non_blocking=True) for k, v in batch.items()}
            for g in opt.param_groups:
                g["lr"] = 0.0 if (g["backbone"] and step < args.freeze_steps) else lr_at(step, hours) * g["lr_mult"]
            logits = E.forward_logits(net, batch, device, precision)
            loss = F.binary_cross_entropy_with_logits(logits, batch["fp"].float())
            opt.zero_grad(set_to_none=True)
            ok = bool(torch.isfinite(loss))
            if ok:
                loss.backward()
                gn = float(torch.nn.utils.clip_grad_norm_(net.parameters(), 1.0))
                ok = math.isfinite(gn)
            if not ok:
                state["skipped_nonfinite"] += 1
                opt.zero_grad(set_to_none=True)
                print(f"step {step}: non-finite {'loss' if not torch.isfinite(loss) else 'gradient'}, step skipped ({state['skipped_nonfinite']} so far)", flush=True)
                if state["skipped_nonfinite"] <= 5:
                    torch.save({"step": step, "batch": {k: v.cpu() for k, v in batch.items()}}, out / f"nonfinite_{step}.pt")
                if state["skipped_nonfinite"] > 50:
                    raise RuntimeError("more than 50 non-finite steps; stopping (fail closed)")
            else:
                opt.step()
                ema = float(loss) if ema is None else 0.98 * ema + 0.02 * float(loss)
            step += 1
            if step % 100 == 0 and not params_finite(net):
                raise RuntimeError(f"step {step}: non-finite parameters; stopping before they reach a checkpoint")
            if args.bench_steps and step == 10 + args.bench_steps:
                if device.type == "cuda":
                    torch.cuda.synchronize()
                dt = (time.time() - bench_t0) / args.bench_steps
                print(json.dumps({"bench": True, "batch": args.batch, "seconds_per_step": dt, "samples_per_s": args.batch / dt, "steps_per_epoch": steps_per_epoch,
                                  "hours_per_epoch": dt * steps_per_epoch / 3600, "projected_hours_for_epochs": dt * steps_per_epoch * args.epochs / 3600,
                                  "peak_mem_gb": (torch.cuda.max_memory_allocated() / 2**30) if device.type == "cuda" else None}), flush=True)
                return
            if step % 200 == 0:
                now = time.time()
                rec = {"step": step, "loss": ema, "lr": lr_at(step, hours), "hours": hours, "sec_per_step": (now - t_win) / max(1, step - step_win), "skipped": state["skipped_nonfinite"]}
                t_win, step_win = now, step
                print(json.dumps(rec), flush=True)
                if log:
                    log.write(json.dumps(rec) + "\n")
                    log.flush()
            hours = (time.time() - t_start) / 3600
            if step % args.eval_every == 0 or step >= total or hours > args.max_hours:
                m = evaluate(net, hold, device, precision)
                rec = {"step": step, "eval": m, "hours": hours, "epoch": step / steps_per_epoch}
                print(json.dumps(rec), flush=True)
                if log:
                    log.write(json.dumps(rec) + "\n")
                    log.flush()
                state["history"].append(rec)
                if m["cos"] > state["best_cos"]:
                    if not params_finite(net):
                        raise RuntimeError("non-finite parameters at a best-checkpoint write; nothing saved")
                    state.update(best_cos=m["cos"], bad_evals=0, best_step=step)
                    save_atomic(snapshot(step), out / "best.pt")
                else:
                    state["bad_evals"] += 1
                if state["bad_evals"] >= args.patience:
                    print("early stop (G-HOLD cosine)", flush=True)
                    done = True
            if step % args.ckpt_every == 0 or done or step >= total or hours > args.max_hours:
                if not params_finite(net):
                    raise RuntimeError("non-finite parameters at a checkpoint write; nothing saved")
                state.update(step=step, elapsed_h=(time.time() - t_start) / 3600)
                save_atomic({"model": net.state_dict(), "opt": opt.state_dict(), "state": state}, last)
            if step >= total or hours > args.max_hours:
                done = True
            if done:
                break
    state.update(step=step, elapsed_h=(time.time() - t_start) / 3600, params=n_par, args=vars(args), enc_kw=net.arch, thresholds=THRESH)
    (out / "result.json").write_text(json.dumps(state, indent=1))
    if args.smoke:
        moved = {n: float((p.detach() - probe[n]).abs().max()) for n, p in net.named_parameters() if n in probe}
        print("smoke: max |parameter change| after the 2 steps", json.dumps(moved), "finite params", params_finite(net), "skipped steps", state["skipped_nonfinite"], flush=True)
    print("finished", json.dumps({k: state[k] for k in ("step", "best_cos", "elapsed_h")}), flush=True)


if __name__ == "__main__":
    main()
