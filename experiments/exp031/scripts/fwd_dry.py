"""EXP031 FWD dry run on one H100: the forward re-rank cell alone, with the real runners, on the final lists of a 48-molecule replay.

    fwd_dry.py --lists RUNS/replay48_<name>/submission.csv [--before-vt RUNS/replay48_<name>/submission_before_vt.csv] [--vt-lists RUNS/replay48_<name>/vt_lists.json]
               --input-root INPUTS/<root> --out NEW_DIR [--opts JSON]

The cell is fwd_port.body_text(opts): the notebook's cell without the fast-path wrapper. Its work folder gets what the replay gives it: the rehearsal's spectra table
and the main stage's two score files (A0's 48-molecule H100 rehearsal), plus that rehearsal's wheel site, so the runners start as they do after the main stage.
A packaging check (does the runner path score the candidates the main stage never saw, and what does the rule then do to the lists), not a gate on the idea.
"""
from __future__ import annotations

import argparse
import json
import os
import shutil
import sys
import time
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import fwd_port as FW  # noqa: E402

A0RUN = FW.D31.parent / "CASMI_Experiment_025/runs/a0_mini"


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--lists", type=Path, required=True)
    ap.add_argument("--before-vt", type=Path)
    ap.add_argument("--input-root", type=Path, required=True)
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("--opts", default="{}")
    ap.add_argument("--vt-lists", type=Path, help="deep form: the library step's record of the replay (vt_lists.json)")
    a = ap.parse_args()
    out = a.out.resolve()
    if out.exists():
        raise SystemExit(f"refusing existing output {out}")
    assert FW.local_pins_ok(a.input_root), "the input root does not hold the pinned runner files"
    import torch
    assert torch.cuda.is_available(), "no GPU: this run is for the runner path"
    out.mkdir(parents=True)
    shutil.copy2(a.lists, out / "submission.csv")
    shutil.copy2(A0RUN / "effective_query_spectra.parquet", out / "effective_query_spectra.parquet")
    if a.vt_lists:
        shutil.copy2(a.vt_lists, out / "vt_lists.json")
    for rel in ("ice_work/ice_out.json", "gl_work/gl_out.json"):
        (out / rel).parent.mkdir()
        shutil.copy2(A0RUN / rel, out / rel)
    shutil.copytree(A0RUN / "ice_site", out / "ice_site", symlinks=True)
    opts = json.loads(a.opts)
    if "mirror_lam" in opts:      # the Mirror form: the notebook's verification cell hands the mount over in this variable
        os.environ["EXP027_MIRROR_ROOT"] = str(a.input_root.resolve() / "exp020-mirror-v2")
        assert (a.input_root / "exp020-mirror-v2/ckpt/mirror.pt").is_file(), "the input root holds no Mirror package"
    ns = {"ROOT": out, "INPUT": a.input_root.resolve(), "NB_T0": time.time(), "IS_RERUN": True, "pd": pd, "json": json, "time": time, "os": os}
    exec(compile(FW.body_text(opts), "fwd_cell", "exec"), ns)
    rec = ns["EXP031_FWD"]
    before = dict(pd.read_csv(a.lists, dtype=str, keep_default_na=False).values)
    after = dict(pd.read_csv(out / "submission.csv", dtype=str, keep_default_na=False).values)
    moved = {"up": 0, "down": 0, "same": 0, "to_rank1": 0, "to_rank2": 0, "from_rank1": 0}
    if a.before_vt:      # where the tier's new structures (not in the list before the tier) sit before and after the re-rank
        pre = dict(pd.read_csv(a.before_vt, dtype=str, keep_default_na=False).values)
        for m in before:
            b, c, old = before[m].split(";"), after[m].split(";"), set(pre.get(m, "").split(";"))
            for s in [x for x in b[:25] if x not in old]:
                i, j = b.index(s), c.index(s)
                moved["up" if j < i else "down" if j > i else "same"] += 1
                moved["to_rank1"] += int(j == 0 and i != 0)
                moved["to_rank2"] += int(j == 1 and i != 1)
                moved["from_rank1"] += int(i == 0 and j != 0)
    summ = {"receipt": rec, "opts": opts, "lists_changed": sum(before[m] != after[m] for m in before),
            "deep_lifted": {"lists": sum(bool(set(after[m].split(";")) - set(before[m].split(";"))) for m in before),
                            "structures": sum(len(set(after[m].split(";")) - set(before[m].split(";"))) for m in before),
                            "to_top3": sum(len(set(after[m].split(";")[:3]) - set(before[m].split(";"))) for m in before)},
            "rank1_changed": sum(before[m].split(";")[0] != after[m].split(";")[0] for m in before),
            "top3_changed": sum(before[m].split(";")[:3] != after[m].split(";")[:3] for m in before), "tier_new_structures": moved,
            "runner_meta": {k: (json.loads((out / f"fwd_{k}/{k}_out.json.meta.json").read_text()) if (out / f"fwd_{k}/{k}_out.json.meta.json").is_file() else None)
                            for k in ("ice", "gl")}}
    for k in ("ice", "gl"):
        if summ["runner_meta"][k]:
            summ["runner_meta"][k] = {x: summ["runner_meta"][k].get(x) for x in ("status", "n_mols", "n_mols_covered", "n_mols_scored", "n_cands", "n_scored", "seconds",
                                                                                 "pred_per_s", "device", "rdkit", "max_mem_gb", "errors")}
    (out / "fwd_dry_summary.json").write_text(json.dumps(summ, indent=1, default=str) + "\n")
    print(json.dumps(summ, default=str)[:3000])


if __name__ == "__main__":
    main()
