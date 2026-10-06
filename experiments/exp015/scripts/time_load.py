import os, sys, time
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", ".."))
t = time.time()
from casmi_harness.universe import Universe
U = Universe(); print("universe", round(time.time() - t), len(U), flush=True)
from casmi_harness.harness import Harness
t = time.time(); H = Harness(U and None) if False else Harness(); print("harness", round(time.time() - t), flush=True)
import numpy as np
v = H.view("C2", 0); print("view", round(time.time() - t), flush=True)
rng = np.random.default_rng(0)
for s in v.query_structs[:3]:
    t = time.time(); q, _ = H.make_query(int(s), 3, rng, v); c = H.candidates(q, v); print("cand", len(c), round(time.time() - t, 2), flush=True)
