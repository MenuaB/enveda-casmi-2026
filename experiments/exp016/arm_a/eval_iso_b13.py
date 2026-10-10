#!/usr/bin/env python
import json
import os
from pathlib import Path

from casmi_harness import iso
from casmi_harness.b2 import B3Fusion
from casmi_harness.baselines import B1Prior
from casmi_harness.harness import Harness


def main():
    h = Harness()
    assert h.view("C2", 0).audit()
    out = []
    for ranker in (B1Prior(), B3Fusion()):
        for count in (3, 6):
            r = iso.evaluate_iso(h, ranker, counts=count, draws=5, tag="iso_v1.1_fold0")
            out.append(r)
            print(json.dumps(r), flush=True)
    p = Path(os.environ["EXP016_ART"]) / "manifests" / "iso_b13_v11.json"
    p.write_text(json.dumps(out, indent=2) + "\n")


if __name__ == "__main__":
    main()

