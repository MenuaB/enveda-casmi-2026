import os, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", ".."))
from casmi_harness.harness import Harness
from casmi_harness import b2
reg, fold = sys.argv[1], (None if sys.argv[2] == "none" else int(sys.argv[2]))
H = Harness(); m = b2.B3Fusion(); m.fit(H.view(reg, fold)); print("B3 weights", reg, fold, m.w.tolist())
