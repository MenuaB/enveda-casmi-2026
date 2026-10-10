import os, sys, time, numpy as np
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", ".."))
from casmi_harness.harness import Harness
from casmi_harness import b2
H = Harness(); v = H.view("C2", 0); m = b2.B2Fingerprint(device="cpu"); m.fit(v); print("ready", flush=True)
rng = np.random.default_rng(0)
for s in v.query_structs[:4]:
    q, _ = H.make_query(int(s), 3, rng, v); c = H.candidates(q, v)
    t = time.time(); z = m.encode(q); t1 = time.time()
    sm = c.U.smiles_of(c.idx); t2 = time.time()
    F = m._fps(list(c.keys), list(sm)); t3 = time.time()
    print(f"n={len(c)} encode {t1-t:.2f} smiles {t2-t1:.2f} fps {t3-t2:.2f}", flush=True)
