"""EXP027 Part Q: Kaggle-like local input root for an A0 run on a proxy set (wraps EXP025's make_inputs with a train.parquet override).

    make_proxy_inputs.py --out ROOT --competition DIR [--train FILE]

DIR holds test.parquet and sample_submission.csv only (labels never enter the root). --train defaults to the real train.parquet; the NPX run passes the filtered file.
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(REPO / "experiments/exp025/scripts"))
import make_inputs as MI  # noqa: E402

D25 = MI.D25
A0_FIXTURE = D25 / "package/a0_final/fixture_a0"

if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("--competition", type=Path, required=True)
    ap.add_argument("--train", type=Path, default=MI.TRAIN)
    a = ap.parse_args()
    MI.TRAIN = a.train
    res = MI.build(a.out, a.competition, A0_FIXTURE, "exp025-fixture-a0", {})
    comp = a.out / "competitions" / MI.SLUG
    assert sorted(p.name for p in comp.iterdir()) == ["sample_submission.csv", "test.parquet", "train.parquet"], list(comp.iterdir())
    print(json.dumps(res, indent=1))
