"""EXP023 Part B: per-set, per-variant dev table with the FIXED round-1 weights (Mirror 1, f.z 4, edit prior .5, NP prior 0, GLACIER 0), re-scoring the recorded pools.

Engineering numbers only: they do not select the hidden variants. BENCH ABSENT is the only set whose forward models have not seen its truths; C3-time / C3-absent come from train.parquet sources.
    part_b_table.py  -> manifests/part_b_dev.json and reports/PART_B_DEV.md
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import dev_common as C  # noqa: E402
import eval_dev as E  # noqa: E402

WEIGHTS = {"mirror": 1.0, "fz": 4.0, "np": 0.0, "edit": 0.5}
SETS = {"absent59": "BENCH ABSENT (59; forward-model-clean, timsTOF, drug-like)", "c3time": "C3-time (228; train-library sources, NP-like, post-cutoff structures)",
        "c3abs": "C3-absent (344; train-library sources, NP-like, no PubChem record)"}
RUNS = {"V1": ["r1"], "V2": ["r1"], "V3": ["r1"], "V4": ["r2", "r1"], "V5": ["r1"]}


def latest(dset, variant):
    for tag in RUNS[variant]:
        if (C.DEV / dset / "runs" / f"{variant}_{tag}" / "gen_lists.json").exists():
            return f"{variant}_{tag}"
    return None


def mrr25(rows):
    return float(np.mean([1.0 / r["rank"] if r["rank"] and r["rank"] <= 25 else 0.0 for r in rows])) if rows else float("nan")


def main():
    out, lines = {}, []
    for dset, desc in SETS.items():
        reach = json.loads((C.DEV / dset / "reach_v2.json").read_text())["summary"] if (C.DEV / dset / "reach_v2.json").exists() else {}
        n = len(__import__("pandas").read_parquet(C.DEV / dset / "labels.parquet"))
        npdb = json.loads((C.DEV / dset / "reach_npdbonly.json").read_text())["summary"]["npdb_reach"] if (C.DEV / dset / "reach_npdbonly.json").exists() else None
        reach["npdb_only_reach"] = npdb
        lines += [f"### {desc}", "", f"One-edit reach ceiling with the true formula and no scorer: NP-database + pool + train-library seeds {reach.get('np_reach', 'n/a')}/{n}; NP databases only (COCONUT / LOTUS / NPAtlas, EXP015's definition) {reach.get('npdb_only_reach', 'n/a') if reach.get('npdb_only_reach') is not None else 'n/a (not run)'}; PubChem seeds (top 2,000 by popularity) {reach.get('pubchem_reach', 'n/a')}.", "",
                  "| Variant | run | reached | truth in pool | top-1 | top-10 | top-25 | MRR@25 | MRR@25 (Mirror-clean) | mean pool |", "|---|---|---:|---:|---:|---:|---:|---:|---:|---:|"]
        out[dset] = {"reach": reach}
        for v in RUNS:
            run = latest(dset, v)
            if run is None:
                lines.append(f"| {v} | not run | | | | | | | | |")
                continue
            _s, rows = E.evaluate(dset, run, WEIGHTS)
            clean = [r for r in rows if not r["mirror_seen"]]
            s = E.summarize(rows)
            out[dset][v] = {"run": run, **s, "mrr25": mrr25(rows), "mrr25_clean": mrr25(clean), "n_clean": len(clean)}
            lines.append(f"| {v} | {run} | {s['stage_reached']} | {s['truth_in_pool']} | {s['top1']} | {s['top10']} | {s['top25']} | {mrr25(rows):.3f} | {mrr25(clean):.3f} (n={len(clean)}) | {s['mean_pool']} |")
        lines.append("")
    (C.REPO / "experiments/exp023/manifests/part_b_dev.json").write_text(json.dumps({"weights": WEIGHTS, "sets": out}, indent=1))
    (C.REPO / "experiments/exp023/reports").mkdir(exist_ok=True)
    Path(C.REPO / "experiments/exp023/reports/PART_B_DEV_TABLE.md").write_text("\n".join(lines) + "\n")
    print("\n".join(lines))


if __name__ == "__main__":
    main()
