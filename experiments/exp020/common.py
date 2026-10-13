"""EXP020 shared paths and small helpers (no heavy imports)."""
from __future__ import annotations

from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
D20 = Path("/mnt/weka/mbedrosian/data/enveda-casmi-2026/CASMI_Experiment_020")
D19 = Path("/mnt/weka/mbedrosian/data/enveda-casmi-2026/CASMI_Experiment_019")
D17 = Path("/mnt/weka/mbedrosian/data/enveda-casmi-2026/CASMI_Experiment_017")
D15 = Path("/mnt/weka/mbedrosian/data/enveda-casmi-2026/CASMI_Experiment_015")
D14 = Path("/mnt/weka/mbedrosian/data/enveda-casmi-2026/CASMI_Experiment_014/inputs/full")
BENCH = D19 / "bench_v1"
UNIVERSE = D15 / "universe_v1/universe.parquet"
UIDX = D20 / "universe_idx"
PC_STORE = D14 / "casmi26-pubchem-tier"
POOL_DIR = D14 / "casmi26-v2-pool"
MIRROR_PKG = D17 / "mirror_pkg/exp017-mirror-v1"
G1_RUN = D19 / "runs/bench_g1i"
MAN = REPO / "experiments/exp020/manifests"
CPU_PY = D15 / "venv/bin/python"
GPU_PY = Path("/home/mbedrosian/code/enveda-casmi-2026/CASMI_Experiment_001/.uv-analogue/bin/python")
STRATA = ("LIB", "POOL", "PUBCHEM", "ABSENT")
