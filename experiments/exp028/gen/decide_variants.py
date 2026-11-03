"""EXP028: the G-HOLD / G-HOLD-M variant selections of DECISIONS 27(d), 27(e), 29 and 31, as code (harness venv: needs pandas; labels are read only through score.py's per-molecule files).

    decide_variants.py fusion  --pool DIR --mean DIR  [--out FILE]
    decide_variants.py mirror-w --rerank DIR --flags PARQUET [--weights 0 0.5 1 2] [--out FILE]

fusion (27d): DIR holds the score.py output of G-HOLD-M under `--fusion pool` / `--fusion mean` (`score_main.json`). The mode with the higher identity top-25 count wins; a tie keeps `pool`.
mirror-w (27e as amended by 29): DIR/w<w>/per_molecule_main.csv for each weight (rerank_mirror.py --combine, then score.py --name main on each directory); MRR@25 over the Mirror-clean
molecules only (`mirror_clean` in the flags file; a molecule whose truth is not in the top 25 or not reached counts 0), oracle formula; the highest MRR@25 wins; a tie with w = 0 keeps w = 0,
a tie among non-zero weights keeps the smaller. Every weight must have the same molecules; a missing weight directory is an error (no silent drop).
"""
import argparse
import json
import sys
from pathlib import Path

WEIGHTS = (0.0, 0.5, 1.0, 2.0)


def decide_fusion(pool_score: dict, mean_score: dict) -> dict:
    p, m = pool_score["identities"]["top25"], mean_score["identities"]["top25"]
    n = pool_score["identities"]["n"]
    if mean_score["identities"]["n"] != n:
        raise SystemExit(f"pool and mean score different numbers of identities ({n} vs {mean_score['identities']['n']})")
    chosen = "mean" if m > p else "pool"
    return {"rule": "higher G-HOLD-M identity top-25 count; a tie keeps pool (DECISIONS 27d)", "identities": n, "pool_top25": p, "mean_top25": m, "chosen_fusion": chosen}


def mrr25(ranks) -> float:
    ranks = list(ranks)
    return sum(1.0 / r for r in ranks if 1 <= r <= 25) / len(ranks) if ranks else 0.0


def decide_weight(ranks_by_w: dict, clean_ids: set) -> dict:
    """ranks_by_w[w] = {molecule_id: rank (0 = not in the top 25 / unreached)}; the molecules are restricted to `clean_ids`."""
    ids = None
    for w, r in ranks_by_w.items():
        ids = set(r) if ids is None else ids
        if set(r) != ids:
            raise SystemExit(f"weight {w:g} scores a different molecule set than the others")
    use = sorted(ids & clean_ids)
    if not use:
        raise SystemExit("no Mirror-clean molecule among the scored molecules")
    score = {w: mrr25([ranks_by_w[w].get(m, 0) for m in use]) for w in sorted(ranks_by_w)}
    best = max(score.values())
    chosen = min(w for w, s in score.items() if s == best)         # ties: the smaller weight, so a tie with w = 0 keeps 0
    return {"rule": "highest MRR@25 on Mirror-clean molecules (oracle formula); a tie keeps the smaller weight, so w = 0 on a tie (DECISIONS 27e, 29)", "molecules_scored": len(ids),
            "molecules_clean": len(use), "mrr25": {f"{w:g}": s for w, s in score.items()}, "chosen_w": chosen}


def main(argv=None):
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)
    f = sub.add_parser("fusion")
    f.add_argument("--pool", required=True)
    f.add_argument("--mean", required=True)
    f.add_argument("--out")
    w = sub.add_parser("mirror-w")
    w.add_argument("--rerank", required=True)
    w.add_argument("--flags", required=True)
    w.add_argument("--weights", nargs="+", type=float, default=list(WEIGHTS))
    w.add_argument("--out")
    a = ap.parse_args(argv)
    if a.cmd == "fusion":
        res = decide_fusion(*(json.loads((Path(d) / "score_main.json").read_text()) for d in (a.pool, a.mean)))
    else:
        import pandas as pd
        flags = pd.read_parquet(a.flags)
        clean = set(flags.loc[flags.mirror_clean.astype(bool), "molecule_id"].astype(str))
        by_w = {}
        for x in a.weights:
            p = Path(a.rerank) / f"w{x:g}" / "per_molecule_main.csv"
            if not p.exists():
                raise SystemExit(f"missing {p}: every weight must be scored before the choice")
            df = pd.read_csv(p)
            by_w[x] = dict(zip(df.molecule_id.astype(str), df["rank"].astype(int)))
        res = decide_weight(by_w, clean)
        res["flags"] = str(a.flags)
    text = json.dumps(res, indent=1)
    if a.out:
        Path(a.out).write_text(text)
    print(text)
    return 0


if __name__ == "__main__":
    sys.exit(main())
