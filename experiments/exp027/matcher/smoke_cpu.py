"""EXP027 Part M: CPU smoke of the matcher pipeline on the pilot pools (shapes, backward, permutation invariance, instance build time, no proxy identity in any pool)."""
import json
import sys
import time
from pathlib import Path

import numpy as np
import torch

sys.path.insert(0, str(Path(__file__).resolve().parent))
import data as DT  # noqa: E402
from model import Matcher, listwise_loss  # noqa: E402

D = DT.D27
pools = Path(sys.argv[1]) if len(sys.argv) > 1 else D / "pools_pilot"
twins = Path(sys.argv[2]) if len(sys.argv) > 2 else D / "twins_pilot"
cat = Path(sys.argv[3]) if len(sys.argv) > 3 and sys.argv[3] != "none" else None
t0 = time.time()
import os
DREAMS = os.environ.get("SMOKE_DREAMS") == "1"
store = DT.Store(pools, twins, cat, dreams=DREAMS)
print("store", f"{time.time() - t0:.0f}s", "truths with spectra", len(store.keys(False)), "val", len(store.keys(True)), flush=True)
rng = np.random.default_rng(0)
keys = store.keys(False)
t1 = time.time()
ins = []
for k in keys[:40]:
    x = store.instance(k, rng, hard_nearest=False, hyp=(len(ins) % 3 == 0))
    if x is not None:
        ins.append(x)
    if len(ins) == 8:
        break
print("8 instances", f"{time.time() - t1:.2f}s", "cands", [len(i["cands"]) for i in ins], "specs", [len(i["specs"]) for i in ins], flush=True)
b = DT.collate(ins)
print("collate", f"{time.time() - t1:.2f}s", {k: (v.shape if hasattr(v, "shape") else None) for k, v in b.items() if k not in ("cand", "keys")}, "atoms", b["cand"]["atom"].shape, flush=True)
backbone = None
if DREAMS:
    from experiments.exp016.arm_b.judge import load_ssl_backbone
    backbone = load_ssl_backbone('/mnt/weka/mbedrosian/data/enveda-casmi-2026/CASMI_Experiment_016/models/dreams/ssl_model.ckpt')
model = Matcher(d=384, heads=6, spec_layers=4, blocks=4, gnn_layers=6, backbone=backbone)
print("params total %.1fM per-pair %.1fM" % (sum(p.numel() for p in model.parameters()) / 1e6, model.n_pair_params() / 1e6))
tb = DT.to_device(b, torch.device("cpu"))
t2 = time.time()
s = model(tb)
loss, mrr, top1 = listwise_loss(s)
loss.backward()
print("fwd+bwd", f"{time.time() - t2:.1f}s", "loss", float(loss), "mrr", float(mrr), "finite grads", all(torch.isfinite(p.grad).all() for p in model.parameters() if p.grad is not None), flush=True)
# permutation invariance: shuffle the candidates of instance 0 (columns 1..63) and compare the score of each candidate
model.eval()
ins2 = [dict(ins[0], cands=[ins[0]["cands"][0]] + list(reversed(ins[0]["cands"][1:])))]
a1 = DT.to_device(DT.collate([ins[0]], n_inbatch=0), torch.device("cpu"))
a2 = DT.to_device(DT.collate(ins2, n_inbatch=0), torch.device("cpu"))
with torch.no_grad():
    s1, s2 = model(a1)[0], model(a2)[0]
n = int((~torch.isinf(s1)).sum())
ok = torch.allclose(s1[1:n], s2[1:n].flip(0), atol=1e-3)
print("permutation invariant", bool(ok), "max abs diff", float((s1[1:n] - s2[1:n].flip(0)).abs().max()))
# no proxy identity anywhere in the pools / truths
ex = json.load(open(DT.PP.EXCL))
proxy = set(ex["NPX"]) | set(ex["CAT2"]) | set(ex["ABS"])
print("proxy truths in pools:", len(set(store.pools.index) & proxy), "proxy keys among spectra truths:", len(set(store.rows_of) & proxy))
