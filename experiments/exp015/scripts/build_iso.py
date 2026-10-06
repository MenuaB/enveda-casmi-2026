import os, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", ".."))
from casmi_harness.harness import Harness
from casmi_harness import iso, b2
H = Harness(); df = iso.build_panel(H, b2.B3Fusion(), n_per_fold=int(sys.argv[1]) if len(sys.argv) > 1 else 100)
print(len(df), df.panel.value_counts().to_dict(), "median same-formula pool", df.n_same_formula.median())
