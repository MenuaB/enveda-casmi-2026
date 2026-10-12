"""EXP019: the U2 forward scores the notebook computed on the 48-molecule BENCH slice (U2_FWD in exp019_u2_dump.pkl) against the observation-stage scores the
half-T / half-C evidence was built on (same molecules, same candidates). Also: the notebook's R+U2 lists against the replay's R+U2 lists on BENCH for those molecules."""
from __future__ import annotations

import json
import pickle
import sys
from pathlib import Path

import numpy as np

REPO = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(REPO / "experiments/exp019/replay"))
import run_audit as RA  # noqa: E402

D19 = RA.D19


def main() -> None:
    run = D19 / "runs/mini_ru2"
    d = pickle.load(open(run / "exp019_u2_dump.pkl", "rb"))
    nb = d["U2_FWD"]
    U2, sc, raw, ctx = RA.u2_context()
    diffs, n_none = [], 0
    for m, row in nb.items():
        ref = ctx.fwd.get(m) or {}
        for smi, v in row.items():
            r = ref.get(smi)
            if v is None or r is None:
                n_none += int((v is None) != (r is None))
                continue
            diffs.append(abs(v - r))
    a = np.array(diffs)
    out = {"molecules": len(nb), "candidate_scores_compared": int(len(a)), "none_mismatch": int(n_none),
           "abs_diff": {"median": float(np.median(a)), "p99": float(np.quantile(a, .99)), "max": float(a.max()), "frac_gt_1e-3": float((a > 1e-3).mean()), "frac_gt_1e-2": float((a > 1e-2).mean())}}
    nb_lists = {m: s.split(";") for m, s in zip(*[__import__("pandas").read_csv(run / "submission.csv")[c] for c in ("molecule_id", "smiles")])}
    bench_lists = RA.read_lists("R+U2")
    same = sum(nb_lists[m] == bench_lists[m] for m in nb_lists)
    top1 = sum(nb_lists[m][:1] == bench_lists[m][:1] for m in nb_lists)
    out["notebook_vs_bench_replay_R+U2_lists"] = {"molecules": len(nb_lists), "identical": int(same), "top1_identical": int(top1)}
    (REPO / "experiments/exp019/manifests/compare_u2_fwd.json").write_text(json.dumps(out, indent=2, sort_keys=True) + "\n")
    print(json.dumps(out, indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
