"""EXP020 evaluation: EXP019's evaluate_bench (per-stratum paired contrasts, two bootstrap CIs, ledgered half-C reads) with EXP020's own ledger and key cache.

Every read of half C goes through EB.contrast / EB.mrr_by_cell with candidate= and purpose=, which append to experiments/exp020/manifests/c_ledger.jsonl BEFORE the numbers are
computed. One acceptance read per candidate (EB.c_reads)."""
from __future__ import annotations

import shutil
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1] / "exp019/replay"))
sys.path.insert(0, str(HERE.parents[1] / "exp018/replay"))
import evaluate_bench as EB  # noqa: E402

REPO = HERE.parents[2]
D20 = Path("/mnt/weka/mbedrosian/data/enveda-casmi-2026/CASMI_Experiment_020")
EB.C_LEDGER = REPO / "experiments/exp020/manifests/c_ledger.jsonl"
EB.CACHE = D20 / "cache/official_keys.pkl"
if not EB.CACHE.exists():
    EB.CACHE.parent.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(EB.D19 / "cache/official_keys.pkl", EB.CACHE)

load_labels, key_cache, per_molecule_rr, contrast, mrr_by_cell, c_reads, log_c_read = (
    EB.load_labels, EB.key_cache, EB.per_molecule_rr, EB.contrast, EB.mrr_by_cell, EB.c_reads, EB.log_c_read)
