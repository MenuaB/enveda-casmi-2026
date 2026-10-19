"""EXP021 Part C input: what R earns on BENCH v1, split exactly like the hidden probes split it.

Per BENCH molecule (R's replayed lists, EXP019): stratum, half, lib_max band, core adduct (>= 1 [M+H]+ or [M-H]- spectrum), reciprocal rank of the truth, rank, and the
CLASS of the truth candidate (TRAIN > GEN > PUBCHEM > OTHER, the probes' precedence) from R's own stage dump. Engine-1 candidates are pool structures (pid >= 0) or generated
ones (pid < 0, never in the pool), so GEN = engine-1 key not in the pool here; the notebook's capture is exact. Labels are read only in this evaluation script.

    bench_profile.py --out-prefix experiments/exp021/manifests/bench_profile_R
"""

from __future__ import annotations

import argparse
import json
import pickle
import sys
from pathlib import Path

import numpy as np
import pandas as pd

REPO = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(REPO / "experiments/exp019/replay"))
import evaluate_bench as EB  # noqa: E402

D19 = Path("/mnt/weka/mbedrosian/data/enveda-casmi-2026/CASMI_Experiment_019")
D14 = Path("/mnt/weka/mbedrosian/data/enveda-casmi-2026/CASMI_Experiment_014")
RUN = D19 / "runs/bench_g1i"
CORE = {"[M+H]+", "[M-H]-"}


def band(x: float) -> str:
    return "HI" if x >= 0.9 else ("MID" if x >= 0.7 else "LOW")


def summarize(frame: pd.DataFrame, by: list[str]) -> list[dict]:
    rows = []
    for key, g in frame.groupby(by, dropna=False):
        key = key if isinstance(key, tuple) else (key,)
        rows.append({**dict(zip(by, key)), "n": int(len(g)), "mrr": round(float(g.rr.mean()), 4), "top1": round(float((g["rank"] == 1).mean()), 4),
                     "in_list": round(float(g["rank"].notna().mean()), 4), "credit_sum": round(float(g.rr.sum()), 4)})
    return rows


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--out-prefix", type=Path, required=True)
    a = ap.parse_args()
    labels = EB.load_labels()
    lists = json.load(open(D19 / "eval/lists/R.json"))
    kc = EB.key_cache()
    rr = EB.per_molecule_rr(lists, labels, kc)
    dump = pickle.load(open(RUN / "exp017_stage_dump.pkl", "rb"))
    BASE, PC, ENG = dump["BASE"], dump["PC"], dump["ENG"]
    pool = set(pd.read_parquet(RUN / "work/pool_meta.parquet", columns=["key"]).key.astype(str))
    train = set(Path(D14 / "assets/exp014-probe-assets/train_keys.txt").read_text().split())
    rows = []
    for mid, truth in zip(labels.molecule_id, labels.truth_key):
        b = BASE.get(mid) or BASE.get(str(mid))
        lib = float(b[2]) if b else 0.0
        base = {str(k) for k in b[1]} if b else set()
        pcs = {str(k) for k in (PC.get(mid) or {}).get("pc_keys", [])}
        eng = {str(k) for k in ((ENG.get(mid) or {}).get("keys") or []) if k}
        gen = {k for k in base if k not in pool}
        if truth in train:
            cls = "TRAIN"
        elif truth in gen:
            cls = "GEN"
        elif truth in pcs and truth not in pool and truth not in eng:
            cls = "PUBCHEM"
        else:
            cls = "OTHER"
        rows.append((mid, lib, band(lib), cls))
    cls = pd.DataFrame(rows, columns=["molecule_id", "lib_max", "lib_band", "truth_class_if_listed"])
    adducts = labels.set_index("molecule_id").adducts.to_dict()
    frame = labels[["molecule_id", "stratum", "half", "adduct_group"]].merge(rr, on="molecule_id").merge(cls, on="molecule_id")
    frame["core"] = frame.molecule_id.map(lambda m: bool(CORE & set(str(adducts[m]).split("|"))))
    listed = frame["rank"].notna()
    frame["truth_class"] = np.where(listed, frame.truth_class_if_listed, "MISS")
    # credit by class (the analogue of P1-P4 on BENCH) and by band / adduct group
    out = {"n": int(len(frame)), "R_mrr": round(float(frame.rr.mean()), 4), "top1": round(float((frame["rank"] == 1).mean()), 4),
           "by_stratum": summarize(frame, ["stratum"]), "by_stratum_core": summarize(frame, ["stratum", "core"]),
           "by_stratum_band": summarize(frame, ["stratum", "lib_band"]), "by_band": summarize(frame, ["lib_band"]), "by_core": summarize(frame, ["core"]),
           "by_truth_class": summarize(frame, ["truth_class"]), "by_stratum_truth_class": summarize(frame, ["stratum", "truth_class"]),
           "by_stratum_band_core": summarize(frame, ["stratum", "lib_band", "core"]),
           "note": "BENCH truths are not training identities (identity-disjoint), so there is no TRAIN class here; GEN = engine-1 key outside the pool."}
    a.out_prefix.parent.mkdir(parents=True, exist_ok=True)
    Path(f"{a.out_prefix}.json").write_text(json.dumps(out, indent=2, sort_keys=True) + "\n")
    frame.drop(columns=["truth_class_if_listed"]).to_csv(f"{a.out_prefix}_per_molecule.csv", index=False)
    print(json.dumps({k: out[k] for k in ("n", "R_mrr", "top1", "by_stratum", "by_truth_class", "by_band", "by_core")}, indent=1))


if __name__ == "__main__":
    main()
