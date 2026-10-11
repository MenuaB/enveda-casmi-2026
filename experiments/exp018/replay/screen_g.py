"""EXP018 B2: screen replay settings on S1 and confirm on S2, on the Mirror-clean molecules, CPU only.

    python screen_g.py screen   --run D18/runs/shadow_f3 --arm F3 --out D18/eval/screen_g1       # S1 only
    python screen_g.py confirm  --run ... --arm F3 --name C3 --out D18/eval/screen_g1             # S2, once, ledgered

Rules (fixed in PLAN.md and START_AGENT.md): tuning uses S1 only; S2 is looked at once per candidate; a candidate is eligible only if it
beats F3 on S1 and the paired gain on S2 is >= +.005 in the same direction. Evaluation is on the Mirror-clean molecules (the Mirror
was trained on the others); `--all-molecules` adds the unfiltered numbers for the record. S2 numbers are never written by `screen`,
and `confirm` refuses a second look at the same (run, name) unless `--again` is given, which is itself recorded.
"""

from __future__ import annotations

import argparse
import json
import sys
import time
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import evaluate as EV  # noqa: E402
import fusion_replay as FR  # noqa: E402

# Replay settings screened. The three bundles are the candidates for G1; the singles are diagnostics (they cannot become G1).
BASE = dict(window=40, ice_fallback="off", metric_fusion=False, safe_tail=False)
GRID = {
    "F3": {},
    "W80": dict(window=80),
    "FB": dict(ice_fallback="blind"),
    "MF": dict(metric_fusion=True),
    "ST": dict(safe_tail=True),
    "C1_W80+FB": dict(window=80, ice_fallback="blind"),
    "C2_MF+ST": dict(metric_fusion=True, safe_tail=True),
    "C3_W80+FB+MF+ST": dict(window=80, ice_fallback="blind", metric_fusion=True, safe_tail=True),
}
BUNDLES = ["C1_W80+FB", "C2_MF+ST", "C3_W80+FB+MF+ST"]
S2_MIN_GAIN = 0.005
LEDGER = EV.D18 / "eval/s2_ledger.jsonl"


def make_settings(arm: str, over: dict) -> FR.Settings:
    s = FR.Settings.for_arm(arm)
    for k, v in {**BASE, **over}.items():
        setattr(s, k, v)
    return s


def replay_all(run: Path, arm: str, grid: dict, cache: Path, labels: pd.DataFrame, from_post: bool = True):
    sample_ids = list(pd.read_csv(run / "submission.csv").molecule_id)
    R = FR.Resolver(cache)
    state = FR.load_post_state(run, sample_ids) if from_post else FR.load_state(run, arm, sample_ids)
    # warm every cache the screen will need in parallel before the serial replays
    smiles = set()
    for tup in state.base_pre.values():
        smiles.update(tup[0])
    for p in state.pc_pre.values():
        smiles.update(p.get("pc", []))
    for e in state.eng.values():
        smiles.update(e.get("smiles", []))
    R.prefill(sorted(smiles))
    out = {}
    for name, over in grid.items():
        final, stats, _ = FR.replay(state, make_settings(arm, over), R, from_post=from_post)
        out[name] = {"lists": final, "stats": stats}
    R.save()
    return out


def gains(rr_by: dict, labels: pd.DataFrame, mask: pd.Series, base: str = "F3", n: int = 10000, seed: int = 18) -> dict:
    lab = labels.set_index("molecule_id")
    res = {}
    ids = lab.index[mask.reindex(lab.index).fillna(False).to_numpy()]
    scaf = lab.loc[ids, "scaffold"].fillna("")
    clus = scaf.where(scaf != "", "acyc:" + pd.Series(ids, index=ids)).to_numpy()
    b = rr_by[base].set_index("molecule_id").loc[ids, "rr"].to_numpy()
    for name, df in rr_by.items():
        d = df.set_index("molecule_id").loc[ids, "rr"].to_numpy() - b
        mol = EV.paired_bootstrap(d, None, n=n, seed=seed)
        clu = EV.paired_bootstrap(d, clus, n=n, seed=seed)
        res[name] = {"n": int(len(ids)), "mrr": float(df.set_index("molecule_id").loc[ids, "rr"].mean()), "gain": mol["mean"], "lo": mol["lo"], "hi": mol["hi"],
                     "lo_cluster": clu["lo"], "hi_cluster": clu["hi"]}
    return res


def cmd_screen(a) -> None:
    labels = EV.load_labels()
    kc = EV.KeyCache()
    res = replay_all(a.run, a.arm, GRID, a.out.parent / f"resolver_{a.run.name}.pkl", labels, from_post=True)
    rr = {k: EV.per_molecule_rr(v["lists"], labels, kc) for k, v in res.items()}
    a.out.mkdir(parents=True, exist_ok=True)
    for k, df in rr.items():
        df.to_parquet(a.out / f"rr_{k}.parquet", index=False)
    clean = ~labels.set_index("molecule_id").mirror_seen
    s1 = labels.set_index("molecule_id").half == "S1"
    table = gains(rr, labels, clean & s1)
    best = max(BUNDLES, key=lambda k: table[k]["gain"])
    report = {"run": str(a.run), "arm": a.arm, "screen_set": "S1 & Mirror-clean", "grid": {k: v for k, v in GRID.items()},
              "S1_clean": table, "selected_on_S1": best, "selected_S1_gain": table[best]["gain"],
              "beats_F3_on_S1": bool(table[best]["gain"] > 0),
              "replay_stats": {k: v["stats"] for k, v in res.items()}}
    if a.all_molecules:
        report["S1_all_molecules"] = gains(rr, labels, s1)
    (a.out / "screen_s1.json").write_text(json.dumps(report, indent=2, sort_keys=True) + "\n")
    pd.set_option("display.width", 200)
    print(pd.DataFrame(table).T.round(4).to_string())
    print("selected on S1:", best, "S1 gain", round(table[best]["gain"], 4))


def cmd_confirm(a) -> None:
    labels = EV.load_labels()
    rr = {}
    for name in ("F3", a.name):
        rr[name] = pd.read_parquet(a.out / f"rr_{name}.parquet")
    seen = [json.loads(line) for line in LEDGER.read_text().splitlines()] if LEDGER.exists() else []
    if any(r["run"] == str(a.run) and r["name"] == a.name for r in seen) and not a.again:
        raise SystemExit(f"S2 for {a.name} on {a.run} was already looked at; --again is recorded and is not allowed by the rules")
    LEDGER.parent.mkdir(parents=True, exist_ok=True)
    with LEDGER.open("a") as f:
        f.write(json.dumps({"utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()), "run": str(a.run), "name": a.name, "again": bool(a.again)}) + "\n")
    clean = ~labels.set_index("molecule_id").mirror_seen
    s2 = labels.set_index("molecule_id").half == "S2"
    t = gains(rr, labels, clean & s2)[a.name]
    s1 = json.loads((a.out / "screen_s1.json").read_text())["S1_clean"][a.name]
    verdict = {"name": a.name, "S1_clean": s1, "S2_clean": t, "eligible": bool(s1["gain"] > 0 and t["gain"] >= S2_MIN_GAIN),
               "rule": f"S1 gain > 0 and S2 gain >= +{S2_MIN_GAIN} (paired, same direction)"}
    (a.out / f"confirm_s2_{a.name}.json").write_text(json.dumps(verdict, indent=2, sort_keys=True) + "\n")
    print(json.dumps(verdict, indent=2))


def main() -> None:
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)
    for name in ("screen", "confirm"):
        p = sub.add_parser(name)
        p.add_argument("--run", type=Path, required=True)
        p.add_argument("--arm", choices=("F1", "F3"), default="F3")
        p.add_argument("--out", type=Path, required=True)
        p.add_argument("--all-molecules", action="store_true")
        if name == "confirm":
            p.add_argument("--name", required=True)
            p.add_argument("--again", action="store_true")
    a = ap.parse_args()
    {"screen": cmd_screen, "confirm": cmd_confirm}[a.cmd](a)


if __name__ == "__main__":
    main()
