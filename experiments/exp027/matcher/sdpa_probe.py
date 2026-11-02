"""EXP027 Part M: does CUDA scaled_dot_product_attention give NaN gradients at candidate sequence length 64 (A = 61 atoms + 3 tokens)? Uses the real atom masks of a dumped bad batch.
    sdpa_probe.py BAD_BATCH.pt   (GPU)"""
import sys

import torch
import torch.nn.functional as F
from torch.nn.attention import SDPBackend, sdpa_kernel

dev = torch.device("cuda")
rec = torch.load(sys.argv[1], weights_only=False)
am = torch.from_numpy(rec["batch"]["cand"]["amask"]).to(dev)
N, A = am.shape
mask = torch.cat([am, torch.ones(N, 3, dtype=torch.bool, device=dev)], 1)           # (N, T)
T, H, DH = mask.shape[1], 6, 64
print("N", N, "T", T, "torch", torch.__version__, flush=True)


def run(name, maskfn, backend=None, tlen=None, trials=10, dtype=torch.bfloat16):
    bad = 0
    for i in range(trials):
        g = torch.Generator(device=dev).manual_seed(i)
        m = mask if tlen is None else torch.cat([mask, torch.zeros(N, tlen - T, dtype=torch.bool, device=dev)], 1)
        L = m.shape[1]
        q, k, v = (torch.randn(N, H, L, DH, device=dev, dtype=dtype, generator=g).requires_grad_() for _ in range(3))
        ctx = sdpa_kernel(backend) if backend is not None else torch.autograd.profiler.emit_nvtx(False)
        with ctx:
            o = F.scaled_dot_product_attention(q, k, v, attn_mask=maskfn(m, L))
            o.float().pow(2).mean().backward()
        bad += int(not (torch.isfinite(q.grad).all() and torch.isfinite(k.grad).all() and torch.isfinite(v.grad).all() and torch.isfinite(o).all()))
    print(f"{name:55s} NaN/inf in {bad}/{trials} trials", flush=True)


as_is = lambda m, L: m[:, None, None, :]
expanded = lambda m, L: m[:, None, None, :].expand(-1, H, L, -1).contiguous()
additive = lambda m, L: torch.zeros(m.shape[0], 1, 1, L, device=dev, dtype=torch.bfloat16).masked_fill(~m, float("-inf"))[:, :, :, :]
additive_exp = lambda m, L: additive(m, L).expand(-1, H, L, -1).contiguous()
run("as in model: bool (N,1,1,T)", as_is)
run("as in model, fp32", as_is, dtype=torch.float32)
run("bool expanded (N,H,T,T) contiguous", expanded)
run("additive bf16 (N,1,1,T)", additive)
run("additive bf16 expanded contiguous", additive_exp)
run("bool (N,1,1,T) backend=EFFICIENT", as_is, SDPBackend.EFFICIENT_ATTENTION)
run("bool (N,1,1,T) backend=MATH", as_is, SDPBackend.MATH)
run("bool (N,1,1,T) padded to T=72", as_is, tlen=72)
run("bool (N,1,1,T) padded to T=65", as_is, tlen=65)
run("bool expanded, backend=EFFICIENT", expanded, SDPBackend.EFFICIENT_ATTENTION)
