#!/usr/bin/env python3
"""usage: train_b2.py REGIME FOLD [epochs]   (REGIME in C2, C3-time; FOLD int or 'none'). One GPU. Saves harness_v1/b2/{REGIME}_{FOLD}.pt"""
import os, sys, time, json
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", ".."))
import numpy as np, torch
from casmi_harness import paths, b2
from casmi_harness.harness import Harness
reg, fold = sys.argv[1], (None if sys.argv[2] == "none" else int(sys.argv[2])); epochs = int(sys.argv[3]) if len(sys.argv) > 3 else 8
d = paths.HARNESS + "/b2"; z = np.load(d + "/feats.npz"); indptr, ind, val, meta = z["indptr"], z["ind"], z["val"], z["meta"]
fps = np.load(d + "/fps.npy")
H = Harness(); ds = H.ds; view = H.view(reg, fold); view.audit()
mask = view.train_spectra_mask() & ds.s_query_ok
rows = np.where(mask)[0]; st = ds.s_struct[rows]
# 2% of training structures held out for validation loss (structure-disjoint)
rng = np.random.default_rng(0); us = np.unique(st); val_s = set(rng.choice(us, size=max(1, len(us) // 50), replace=False))
isv = np.array([s in val_s for s in st]); tr, va = rows[~isv], rows[isv]
print(f"{reg} fold {fold}: train spectra {len(tr)} structures {len(us)-len(val_s)} | val spectra {len(va)}", flush=True)
dev = "cuda"; net = b2.make_net().to(dev); opt = torch.optim.AdamW(net.parameters(), lr=1e-3, weight_decay=1e-2)
bs = 1024; steps = epochs * (len(tr) // bs); sched = torch.optim.lr_scheduler.OneCycleLR(opt, max_lr=1e-3, total_steps=steps)
def target(rs):
    return torch.from_numpy(np.unpackbits(fps[ds.s_struct[rs]], axis=1)[:, :b2.FP_DIM].astype(np.float32)).to(dev)
t0 = time.time(); step = 0
for ep in range(epochs):
    net.train(); perm = rng.permutation(tr); tot = 0.0
    for i in range(0, len(perm) - bs + 1, bs):
        rs = perm[i:i + bs]
        X = b2.to_dense(indptr, ind, val, meta, rs, dev)
        loss = torch.nn.functional.binary_cross_entropy_with_logits(net(X), target(rs))
        opt.zero_grad(); loss.backward(); opt.step(); sched.step(); tot += loss.item(); step += 1
    net.eval(); vl = 0.0; n = 0
    with torch.no_grad():
        for i in range(0, min(len(va), 50000), 2048):
            rs = va[i:i + 2048]; vl += torch.nn.functional.binary_cross_entropy_with_logits(net(b2.to_dense(indptr, ind, val, meta, rs, dev)), target(rs)).item() * len(rs); n += len(rs)
    print(f"epoch {ep} train {tot/(len(perm)//bs):.4f} val {vl/max(n,1):.4f} {time.time()-t0:.0f}s", flush=True)
torch.save({"state": net.state_dict(), "regime": reg, "fold": fold, "epochs": epochs, "n_train_spectra": int(len(tr))}, d + f"/{reg}_{'none' if fold is None else fold}.pt")
json.dump({"seconds": time.time() - t0, "gpu": torch.cuda.get_device_name(0)}, open(d + f"/{reg}_{'none' if fold is None else fold}.json", "w"))
