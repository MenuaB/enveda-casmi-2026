"""EXP018: execute the notebook's actual final-fusion cell against a finished run's stage dump, on CPU.

    python cell_replay_test.py --notebook NB.ipynb --run RUN --arm F3 --settings '{"window":40,...}' --out report.json

The cell runs unmodified (only /kaggle/working rewritten) in a namespace holding what the notebook would: the stage-2 lists as
submission.csv, ENG, ICE/GL scores, PC, the pinned fuse/gl_fuse/chem modules. Its output is compared with (a) the run's own
submission.csv when the settings are the arm's defaults and (b) the replay tool for any settings."""

from __future__ import annotations

import argparse
import json
import os
import sys
import tempfile
import textwrap
import time
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import fusion_replay as FR  # noqa: E402

WRAP = "if not EXP017_FAST_COMMIT:\n"
FUSION_CELL = 22


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--notebook", type=Path, required=True)
    ap.add_argument("--run", type=Path, required=True)
    ap.add_argument("--arm", choices=("F1", "F3"), required=True)
    ap.add_argument("--settings", required=True, help="G settings JSON used to build the notebook (for the replay comparison)")
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("--cache", type=Path, default=None)
    ap.add_argument("--write-csv", type=Path, default=None, help="write the cell's output as a submission.csv (visible-fixture for the fast path)")
    a = ap.parse_args()
    nb = json.loads(a.notebook.read_text())
    text = "".join(nb["cells"][FUSION_CELL]["source"])
    if text.startswith(WRAP):
        text = textwrap.dedent(text[len(WRAP):])
    text = text.replace("/kaggle/working", ".")
    G = json.loads(a.settings)
    sub_ref = FR.read_submission(a.run / "submission.csv")
    mids = list(sub_ref)
    R = FR.Resolver(a.cache)
    post = FR.load_post_state(a.run, mids)
    S = FR.Settings.for_arm(a.arm)
    v4, st2 = FR.stage2(post.base_pre, post.pc_pre, mids, S)         # stage-2 lists = the notebook's submission.csv at this point
    work = Path(tempfile.mkdtemp(prefix="cellreplay_"))
    pd.DataFrame({"molecule_id": mids, "smiles": [";".join(v4[m]) for m in mids]}).to_csv(work / "submission.csv", index=False)

    def gl_of(m):
        g = post.gl.get(str(m), {}) if isinstance(post.gl, dict) else {}
        return g if isinstance(g, dict) and any(v is not None for v in g.values()) else {}

    ns = {"pd": pd, "json": json, "os": os, "time": time, "T0": time.time(), "chem": FR.chem, "ice_fuse": FR.ice_fuse, "gl_fuse": FR.gl_fuse,
          "ENG": post.eng, "ICE_SCORES": post.ice, "GL_SCORES": post.gl, "gl_of": gl_of, "ICE_LAM": 1.0, "GL_LAM": 1.0, "PC": post.pc_pre}
    cwd = os.getcwd()
    os.chdir(work)
    try:
        exec(compile(text, "<fusion-cell>", "exec"), ns)
        got = FR.read_submission(work / "submission.csv")
    finally:
        os.chdir(cwd)
    if a.write_csv:
        a.write_csv.parent.mkdir(parents=True, exist_ok=True)
        pd.DataFrame({"molecule_id": mids, "smiles": [";".join(got[m]) for m in mids]}).to_csv(a.write_csv, index=False)
    report = {"notebook": str(a.notebook), "run": str(a.run), "settings": G}
    if G == {"window": 40, "ice_fallback": False, "metric_fusion": False, "safe_tail": False}:
        report["cell_vs_run_submission"] = FR.compare(got, sub_ref)
    S2 = FR.Settings.for_arm(a.arm)
    S2.window, S2.ice_fallback = int(G["window"]), ("blind" if G["ice_fallback"] else "off")
    S2.metric_fusion, S2.safe_tail = bool(G["metric_fusion"]), bool(G["safe_tail"])
    final, stats, _ = FR.replay(post, S2, R, from_post=True)
    report["cell_vs_replay"] = FR.compare(got, final)
    R.save()
    report["pass"] = bool(report["cell_vs_replay"]["n_mismatched"] == 0 and report.get("cell_vs_run_submission", {"n_mismatched": 0})["n_mismatched"] == 0)
    a.out.parent.mkdir(parents=True, exist_ok=True)
    a.out.write_text(json.dumps(report, indent=2, sort_keys=True, default=str) + "\n")
    print(json.dumps({k: (v if not isinstance(v, dict) else {kk: vv for kk, vv in v.items() if kk in ("n_mismatched", "exact", "molecules")}) for k, v in report.items()}, indent=1))


if __name__ == "__main__":
    main()
