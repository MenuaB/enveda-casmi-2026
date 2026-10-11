"""EXP018 A3: prove the replay reproduces a finished run's submission.csv exactly.

    python verify_replay.py --run RUN_DIR --arm {P,F1,F3} --out report.json [--cache cache.pkl]
Two proofs per run: (a) stages 2-3 from the notebook's own post-rerank dump; (b) stages 1-3 from the raw state (pre-rerank
dump for P; raw pc_lists.json for F1/F3). Comparison is exact on the ranked SMILES strings."""

from __future__ import annotations

import argparse
import hashlib
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import fusion_replay as FR  # noqa: E402


def sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--run", type=Path, required=True)
    ap.add_argument("--arm", choices=("P", "F1", "F3"), required=True)
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("--cache", type=Path, default=None)
    ap.add_argument("--pc-truncate", type=int, default=None, help="G2: PubChem lists are truncated to this depth after loading")
    a = ap.parse_args()
    sub = FR.read_submission(a.run / "submission.csv")
    mids = list(sub)
    R = FR.Resolver(a.cache)
    S = FR.Settings.for_arm(a.arm)
    report = {"run": str(a.run), "arm": a.arm, "submission_sha256": sha(a.run / "submission.csv"), "molecules": len(mids),
              "settings": {k: v for k, v in S.__dict__.items() if k != "extras"},
              "pinned": {"fuse.py": sha(FR.ICE_PKG / "fuse.py"), "gl_fuse.py": sha(FR.GL_PKG / "gl_fuse.py"), "chem.py": sha(FR.CHEM_PY)}}
    if (a.run / "exp018_pre_dump.pkl").exists() or a.arm != "P":
        pass
    # (a) from the notebook's post-rerank dump
    post = FR.load_post_state(a.run, mids)
    final, stats, _ = FR.replay(post, S, R, from_post=True)
    report["from_post_dump"] = {**FR.compare(final, sub), "stats": stats}
    # (b) from the raw state
    raw = FR.load_state(a.run, a.arm, mids, pc_truncate=a.pc_truncate)
    final_b, stats_b, _ = FR.replay(raw, S, R, from_post=False)
    report["from_raw_state"] = {**FR.compare(final_b, sub), "stats": stats_b}
    report["exact"] = bool(report["from_post_dump"]["n_mismatched"] == 0 and report["from_raw_state"]["n_mismatched"] == 0)
    R.save()
    a.out.parent.mkdir(parents=True, exist_ok=True)
    a.out.write_text(json.dumps(report, indent=2, sort_keys=True, default=str) + "\n")
    print(json.dumps({k: (v if not isinstance(v, dict) else {kk: vv for kk, vv in v.items() if kk in ("exact", "molecules", "n_mismatched", "stats")}) for k, v in report.items() if k in ("arm", "exact", "from_post_dump", "from_raw_state")}, indent=1, default=str))


if __name__ == "__main__":
    main()
