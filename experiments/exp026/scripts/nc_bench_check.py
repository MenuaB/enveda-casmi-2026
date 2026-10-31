"""EXP026 A6 sanity check on BENCH (labels used for diagnosis only, never as an input): NEG_ONLY POOL / LIB molecules through the NC stage.

Requires truth-in-CAT >= 90% and MIR MRR@25 >= .25 (PLAN.md A6; B0 earns .34 on them with its own engines). This checks the machinery, not the hidden gain.

    python nc_bench_check.py STAGE_OUT_DIR [--min-cat .9] [--min-mrr .25] --json OUT.json
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

REPO = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(REPO))
from casmi_harness.identity import official_key  # noqa: E402

D = Path("/mnt/weka/mbedrosian/data/enveda-casmi-2026")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("out_dir", type=Path); ap.add_argument("--min-cat", type=float, default=0.9); ap.add_argument("--min-mrr", type=float, default=0.25); ap.add_argument("--json", type=Path)
    ap.add_argument("--labels", default=str(D / "CASMI_Experiment_019/bench_v1/labels.parquet"))
    a = ap.parse_args()
    lab = pd.read_parquet(a.labels).set_index("molecule_id")
    lists = json.loads((a.out_dir / "nc_lists.json").read_text())
    rec = json.loads((a.out_dir / "nc_receipt.json").read_text())
    cfg = json.loads((a.out_dir / "cfg.json").read_text())
    mids = sorted(map(str, cfg["mids"]))
    uk = np.load(D / "CASMI_Experiment_020/universe_idx/key.npy", mmap_mode="r")
    want = np.array(sorted({lab.loc[m, "truth_key"] for m in mids}), dtype="S14")
    rows = {}
    for s in range(0, len(uk), 8_000_000):
        ch = np.asarray(uk[s:s + 8_000_000])
        i = np.clip(np.searchsorted(want, ch), 0, len(want) - 1)
        for r in np.flatnonzero(want[i] == ch):
            rows[want[i[r]].decode()] = s + int(r)
    U = D / "CASMI_Experiment_020/kaggle/exp020-universe-v1"
    fid, flags, formulas = np.load(U / "fid.npy", mmap_mode="r"), np.load(U / "flags.npy", mmap_mode="r"), json.loads((U / "formulas.json").read_text())
    tier = np.load(D / "CASMI_Experiment_026/assets/tier.npy", mmap_mode="r")
    in_cat, mrr, per = 0, [], {}
    for m in mids:
        tk = lab.loc[m, "truth_key"]
        r = rows.get(tk)
        ent = lists.get(m)
        ok = False
        if r is not None and ent:
            fl, tr = int(flags[r]), int(tier[r])
            cat = bool(fl & 64) and (bool(fl & (2 | 8 | 16 | 32)) or bool(tr & 1) or (cfg["tier_mode"] == "CATPLUS" and bool(tr & 2)))
            ok = cat and formulas[int(fid[r])] in ent["formulas"]
        in_cat += ok
        rr = 0.0
        if ent:
            keys = [official_key(x, timeout_s=5) for x in ent["smiles"][:25]]
            rr = next((1.0 / (j + 1) for j, k in enumerate(keys) if k == tk), 0.0)
        mrr.append(rr)
        per[m] = dict(truth_in_cat=bool(ok), rr=rr, stage_entry=bool(ent))
    out = dict(n=len(mids), stage_entries=len(lists), truth_in_cat=in_cat, truth_in_cat_rate=in_cat / max(1, len(mids)), mrr25=float(np.mean(mrr)), min_cat=a.min_cat, min_mrr=a.min_mrr,
               passes=bool(in_cat / max(1, len(mids)) >= a.min_cat and np.mean(mrr) >= a.min_mrr), receipt={k: rec.get(k) for k in ("molecules", "prepared", "scored", "failed_open", "not_reached", "total_s", "fatal")}, per_molecule=per)
    if a.json:
        a.json.write_text(json.dumps(out, indent=1))
    print(json.dumps({k: v for k, v in out.items() if k != "per_molecule"}))


if __name__ == "__main__":
    main()
