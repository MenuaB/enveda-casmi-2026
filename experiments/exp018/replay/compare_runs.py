"""EXP018 B2: cross-run comparisons (e.g. G2 = G1 settings on the G2J dump versus F3 on the F3 dump), CPU only.

    python compare_runs.py rr   --run RUN --arm F3 --tag g2j --settings F3,C3_W80+FB+MF+ST --out DIR [--pc-truncate 25]
    python compare_runs.py gain --out DIR --a f3run:F3 --b g2j:C3_W80+FB+MF+ST --half S1          # S1, Mirror-clean (screen)
    python compare_runs.py gain --out DIR --a f3run:F3 --b g2j:C3_... --half S2 --label G2         # S2: ledgered, once

Evaluation set: Mirror-clean molecules of the named half. `--all` evaluates every molecule of the half instead (reported separately)."""

from __future__ import annotations

import argparse
import json
import sys
import time
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import evaluate as EV  # noqa: E402
import fusion_replay as FR  # noqa: E402
import screen_g as SG  # noqa: E402


def cmd_rr(a) -> None:
    labels = EV.load_labels()
    kc = EV.KeyCache()
    grid = {k: SG.GRID[k] for k in a.settings.split(",")}
    sample_ids = list(pd.read_csv(a.run / "submission.csv").molecule_id)
    R = FR.Resolver(a.cache)
    state = FR.load_post_state(a.run, sample_ids)
    smiles = set()
    for tup in state.base_pre.values():
        smiles.update(tup[0])
    for p in state.pc_pre.values():
        smiles.update(p.get("pc", []))
    for e in state.eng.values():
        smiles.update(e.get("smiles", []))
    R.prefill(sorted(smiles))
    a.out.mkdir(parents=True, exist_ok=True)
    for name, over in grid.items():
        final, stats, _ = FR.replay(state, SG.make_settings(a.arm, over), R, from_post=True)
        df = EV.per_molecule_rr(final, labels, kc)
        df.to_parquet(a.out / f"rr_{a.tag}__{name}.parquet", index=False)
        (a.out / f"lists_{a.tag}__{name}.json").write_text(json.dumps(final))
        print(a.tag, name, "MRR all", round(float(df.rr.mean()), 4), stats["stage3"])
    R.save()


def cmd_gain(a) -> None:
    labels = EV.load_labels()
    ta, na = a.a.split(":", 1)
    tb, nb = a.b.split(":", 1)
    rr = {"A": pd.read_parquet(a.out / f"rr_{ta}__{na}.parquet"), "B": pd.read_parquet(a.out / f"rr_{tb}__{nb}.parquet")}
    lab = labels.set_index("molecule_id")
    mask = (lab.half == a.half) & (True if a.all else ~lab.mirror_seen)
    if a.half == "S2":
        if not a.label:
            raise SystemExit("S2 needs --label (it is ledgered)")
        seen = [json.loads(x) for x in SG.LEDGER.read_text().splitlines()] if SG.LEDGER.exists() else []
        if any(r["name"] == a.label and not r.get("again") for r in seen) and not a.again:
            raise SystemExit(f"S2 for {a.label} was already looked at")
        SG.LEDGER.parent.mkdir(parents=True, exist_ok=True)
        with SG.LEDGER.open("a") as f:
            f.write(json.dumps({"utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()), "run": a.b, "name": a.label, "vs": a.a, "all": bool(a.all), "again": bool(a.again)}) + "\n")
    t = SG.gains({"A": rr["A"], "B": rr["B"]}, labels, mask, base="A")["B"]
    out = {"a": a.a, "b": a.b, "half": a.half, "set": "all molecules" if a.all else "Mirror-clean", **t}
    print(json.dumps(out, indent=2))
    if a.half == "S2":
        (a.out / f"confirm_s2_{a.label}.json").write_text(json.dumps(out, indent=2) + "\n")


def main() -> None:
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("rr")
    p.add_argument("--run", type=Path, required=True)
    p.add_argument("--arm", choices=("F1", "F3"), default="F3")
    p.add_argument("--tag", required=True)
    p.add_argument("--settings", required=True)
    p.add_argument("--out", type=Path, required=True)
    p.add_argument("--cache", type=Path, default=None)
    q = sub.add_parser("gain")
    q.add_argument("--out", type=Path, required=True)
    q.add_argument("--a", required=True)
    q.add_argument("--b", required=True)
    q.add_argument("--half", choices=("S1", "S2"), required=True)
    q.add_argument("--label", default=None)
    q.add_argument("--all", action="store_true")
    q.add_argument("--again", action="store_true")
    a = ap.parse_args()
    {"rr": cmd_rr, "gain": cmd_gain}[a.cmd](a)


if __name__ == "__main__":
    main()
