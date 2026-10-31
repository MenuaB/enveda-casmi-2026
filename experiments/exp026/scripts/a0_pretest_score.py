"""EXP026 Part A0, phase 2 (one H100): score the pre-test candidate sets with the Mirror v2 runner (native adducts), as the A3 MIR scorer does.

Reads $D26/pretest/items.json (one runner item per molecule and spectrum, written by a0_pretest_sets.py), runs the runner in groups of GROUP molecules (resumable: a group whose
output exists is skipped), writes $D26/pretest/mirror_scores.json = {"<mid>|<spectrum_id>": {smiles: score}} and mirror_receipt.json. Never raises out of main().

    python a0_pretest_score.py [--group 40] [--budget 3000] [--device cuda]
"""
from __future__ import annotations

import argparse
import json
import sys
import time
import traceback
from pathlib import Path

REPO = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(REPO / "experiments/exp025/stage"))
import noh_stage as S  # noqa: E402

D = Path("/mnt/weka/mbedrosian/data/enveda-casmi-2026")
D26 = D / "CASMI_Experiment_026/pretest"
RUNNER = dict(
    runner_pkg=str(D / "CASMI_Experiment_020/mirror_pkg/exp020-mirror-v2"),
    site=str(D / "CASMI_Experiment_019/runs/bench_g1i/ice_site"),
    wheels=str(D / "CASMI_Experiment_014/inputs/full/casmi26-iceberg/wheels"),
    workers=2,
)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--group", type=int, default=40)
    ap.add_argument("--budget", type=float, default=3000.0)
    ap.add_argument("--device", default="cuda")
    a = ap.parse_args()
    t0 = time.time()
    receipt = dict(stage="exp026-a0-pretest-mirror", started_utc=time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()), group=a.group, budget_s=a.budget, device=a.device, groups=[], errors={})
    scores: dict = {}
    try:
        items = json.loads((D26 / "items.json").read_text())
        mids = sorted({it["mid"].split("|")[0] for it in items})
        receipt.update(molecules=len(mids), items=len(items), candidates=sum(len(it["cands"]) for it in items))
        cfg = dict(RUNNER, device=a.device, runner_adducts=None)
        gdir = D26 / "mirror_groups"
        gdir.mkdir(exist_ok=True)
        for g0 in range(0, len(mids), a.group):
            gm = set(mids[g0:g0 + a.group])
            gi = g0 // a.group
            f = gdir / f"group_{gi:03d}.json"
            if f.exists():
                scores.update(json.loads(f.read_text()))
                receipt["groups"].append(dict(group=gi, skipped=True))
                continue
            left = a.budget - (time.time() - t0)
            if left < 120:
                receipt["stopped_by_budget"] = True
                break
            sub = [it for it in items if it["mid"].split("|")[0] in gm]
            t = time.time()
            out, meta, tail = S.run_runner(cfg, sub, gdir / f"work_{gi:03d}", left - 30)
            n_ok = sum(1 for it in sub if out.get(it["mid"]))
            receipt["groups"].append(dict(group=gi, molecules=len(gm), items=len(sub), items_scored=n_ok, secs=round(time.time() - t, 1), status=meta.get("status"), n_pred=meta.get("n_pred")))
            print(f"[{time.time() - t0:7.1f}s] group {gi}: {n_ok}/{len(sub)} items, status {meta.get('status')}", flush=True)
            if meta.get("status") != "ok" and not out:
                receipt["errors"][f"group_{gi}"] = (meta.get("status"), tail[-400:])
                continue
            f.write_text(json.dumps(out))
            scores.update(out)
            if meta.get("status") == "budget":
                receipt["stopped_by_budget"] = True
                break
        (D26 / "mirror_scores.json").write_text(json.dumps(scores))
    except BaseException as e:  # noqa: BLE001
        receipt["fatal"] = repr(e)[:400]
        receipt["tb"] = traceback.format_exc()[-1500:]
    receipt["items_scored"] = sum(1 for v in scores.values() if v)
    receipt["total_s"] = round(time.time() - t0, 1)
    (D26 / "mirror_receipt.json").write_text(json.dumps(receipt, indent=1, default=str))
    print("done", {k: receipt.get(k) for k in ("molecules", "items", "items_scored", "total_s", "fatal", "stopped_by_budget")})


if __name__ == "__main__":
    main()
