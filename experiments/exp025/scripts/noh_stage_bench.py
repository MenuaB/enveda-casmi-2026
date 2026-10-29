"""EXP025: run the packaged NOH stage (stage/noh_stage.py = EXP020's mf_stage.py + a molecule filter) on BENCH v1 for the no-[M+H]+ molecules, with B0's own stage dump as the list source
(formula hypotheses use the same-run PubChem / engine 2 / engine 1 lists exactly as in the notebook), FP configuration (no forward model, CPU). Labels are never read.

    noh_stage_bench.py OUT_DIR [--limit N] [--forward]
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(REPO / "experiments/exp024/scripts"))
sys.path.insert(0, str(REPO / "experiments/exp025/stage"))
import part_c as PC  # noqa: E402

import noh_stage as S  # noqa: E402

D12 = Path("/mnt/weka/mbedrosian/data/enveda-casmi-2026/CASMI_Experiment_012/assets")
D20 = Path("/mnt/weka/mbedrosian/data/enveda-casmi-2026/CASMI_Experiment_020")
D24 = Path("/mnt/weka/mbedrosian/data/enveda-casmi-2026/CASMI_Experiment_024")


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("out", type=Path)
    ap.add_argument("--limit", type=int, default=0)
    ap.add_argument("--forward", action="store_true")
    ap.add_argument("--workers", type=int, default=22)
    a = ap.parse_args()
    labels = PC.add_groups(PC.EB.load_labels())
    mids = sorted(labels[labels.group != "HAS_H"].molecule_id)
    if a.limit:
        mids = mids[: a.limit]
    cfg = dict(mids=mids, test=str(PC.EB.BENCH / "test.parquet"), dump=str(D24 / "runs/bx_bench/exp024_stage_dump.pkl"), universe=str(D20 / "kaggle/exp020-universe-v1"),
               fp_bits=str(D12 / "casmi26-v2-pool/fp_bits.npy"), v3code=str(D12 / "casmi26-v3-models/code"), v3models=str(D12 / "casmi26-v3-models"),
               probe_core=str(D24 / "runs/bx_bench/probe_core2.py"), runner_pkg=str(D20 / "mirror_pkg/exp020-mirror-v2"), site="", wheels="",
               formula_model=str(REPO / "experiments/exp020/manifests/formula_score_T.json"), out=str(a.out), budget_s=12 * 3600, nmax=500, a0=1.0, a=0.5, b=4.0, agg="mean", two_step_x=4000,
               max_spectra=4, forward=bool(a.forward), device="cpu", workers=a.workers, order="lib_max", max_molecules=0, group=8)
    a.out.mkdir(parents=True, exist_ok=True)
    (a.out / "cfg.json").write_text(json.dumps(cfg))
    r = S.main(cfg)
    print(json.dumps({k: r.get(k) for k in ("molecules", "prepared", "scored", "failed_open", "not_reached", "total_s", "fatal")}))


if __name__ == "__main__":
    main()
