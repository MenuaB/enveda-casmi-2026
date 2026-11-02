"""EXP027 Part M: replay dumped bad batches (train.py non-finite guard) through a checkpoint, fp32 and bf16, with autograd anomaly detection; names the parameters with non-finite gradients.
    debug_nan.py RUN_DIR [--device cpu|cuda] [--n 3] [--dreams]
"""
from __future__ import annotations

import argparse
import sys
import traceback
from pathlib import Path

import torch

sys.path.insert(0, str(Path(__file__).resolve().parent))
import data as DT  # noqa: E402
from model import Matcher, listwise_loss  # noqa: E402


def bisect(model, a, dev) -> None:
    from torch.nn.attention import SDPBackend, sdpa_kernel
    f = sorted(a.run.glob("bad_batch_*.pt"))[0]
    b = DT.to_device(torch.load(f, weights_only=False)["batch"], dev)
    first = []

    def hook(name):
        def h(mod, gin, gout):
            bad = [i for i, g in enumerate(tuple(gout) + tuple(gin)) if g is not None and not bool(torch.isfinite(g).all())]
            if bad and not first:
                first.append((name, type(mod).__name__, "grad_output" if any(i < len(gout) for i in bad) else "grad_input"))
        return h
    hs = [m.register_full_backward_hook(hook(n)) for n, m in model.named_modules() if n and not list(m.children())]
    for name, backend in [("default", None), ("MATH", SDPBackend.MATH), ("EFFICIENT", SDPBackend.EFFICIENT_ATTENTION), ("CUDNN", SDPBackend.CUDNN_ATTENTION), ("FLASH", SDPBackend.FLASH_ATTENTION)]:
        first.clear()
        model.zero_grad(set_to_none=True)
        try:
            ctx = sdpa_kernel(backend) if backend is not None else torch.autograd.profiler.emit_nvtx(False)
            with ctx, torch.autocast("cuda", dtype=torch.bfloat16):
                s = model(b)
            loss, _, _ = listwise_loss(s)
            loss.backward()
            bad = sum(1 for _, p in model.named_parameters() if p.grad is not None and not torch.isfinite(p.grad).all())
            print(f"backend {name:9s}: loss {float(loss.detach()):.4f} params with non-finite grad {bad}; first non-finite module (backward order): {first[:1]}", flush=True)
        except Exception as e:  # a backend may not support the masks
            print(f"backend {name:9s}: raised {type(e).__name__}: {str(e)[:160]}", flush=True)
    for h in hs:
        h.remove()


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("run", type=Path)
    ap.add_argument("--device", default="cpu")
    ap.add_argument("--n", type=int, default=3)
    ap.add_argument("--dreams", action="store_true")
    ap.add_argument("--bisect", action="store_true", help="bf16 only: backward hooks name the first module (in backward order) whose gradient is non-finite; then re-run with each SDPA backend")
    a = ap.parse_args()
    dev = torch.device(a.device)
    backbone = None
    if a.dreams:
        sys.path.insert(0, str(DT.REPO))
        from experiments.exp016.arm_b.judge import load_ssl_backbone
        from train import DREAMS_CKPT
        backbone = load_ssl_backbone(DREAMS_CKPT)
    model = Matcher(backbone=backbone)
    ck = torch.load(a.run / "last.pt", map_location="cpu", weights_only=False)
    model.load_state_dict(ck["model"])
    model.to(dev).train()
    print("checkpoint step", ck["step"], flush=True)
    if a.bisect:
        bisect(model, a, dev)
        return
    for f in sorted(a.run.glob("bad_batch_*.pt"))[: a.n]:
        rec = torch.load(f, weights_only=False)
        b = DT.to_device(rec["batch"], dev)
        print(f"== {f.name}: dumped loss_finite={rec['loss_finite']} gnorm={rec['gnorm']} nonfinite scores={rec['scores_nonfinite']}", flush=True)
        for mode in ("fp32", "bf16"):
            for anomaly in (False, True):
                model.zero_grad(set_to_none=True)
                try:
                    with torch.autograd.set_detect_anomaly(anomaly), torch.autocast(a.device if a.device != "cpu" else "cpu", dtype=torch.bfloat16, enabled=(mode == "bf16")):
                        s = model(b)
                    loss, mrr, _ = listwise_loss(s)
                    loss.backward()
                    bad = [n for n, p in model.named_parameters() if p.grad is not None and not torch.isfinite(p.grad).all()]
                    print(f"  {mode} anomaly={anomaly}: loss {float(loss):.4f} nonfinite-grad params {len(bad)} {bad[:6]}", flush=True)
                except Exception:
                    print(f"  {mode} anomaly={anomaly}: raised\n" + "".join(traceback.format_exc().splitlines(True)[-14:]), flush=True)


if __name__ == "__main__":
    main()
