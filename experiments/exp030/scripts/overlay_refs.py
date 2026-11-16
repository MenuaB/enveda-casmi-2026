"""EXP030 Part C (DECISIONS 8): every reference the extlib overlay qualifies per molecule, so the overlay can be emulated with held-out identities removed from its library.

    overlay_refs.py --replay RUNDIR --input-root ROOT --out RUNDIR/exp030_overlay_refs.json

Runs F0's packaged overlay cell standalone (the cell is self-contained: its function reads `work` / `inp`), on a scratch working directory holding the replay's pre-overlay
submission and its neural features (for library_max), with the local path substitution of every replay and ONE replay-only line: each reference that passes the cell's
own bar (>= K_PEAKS matched peaks and cosine >= TAU) is appended to EXP030_OV_ALL[molecule] in the cell's encounter order. Check (fail closed): for every molecule, the first
reference with the largest cosine in that record equals the match the replay recorded (exp030_overlay_hits.json), and molecules without a recorded match have no record.
"""
from __future__ import annotations

import argparse
import json
import shutil
import tempfile
from pathlib import Path

F0_NB = Path("/mnt/weka/mbedrosian/data/enveda-casmi-2026/CASMI_Experiment_029/package/f0/kaggle/exp029_f0.ipynb")
ANCHOR = "if n_matched >= K_PEAKS and cos > best_match[0]:"


def cell_text() -> str:
    nb = json.loads(F0_NB.read_text())
    s = next("".join(c["source"]) for c in nb["cells"] if "EXP029_OVERLAY_COUNTS = {}" in "".join(c["source"]))
    assert s.startswith("if not EXP017_FAST_COMMIT:\n")
    body = "\n".join(l[4:] if l.startswith("    ") else l for l in s.split("\n", 1)[1].split("\n"))
    lines = body.split("\n")
    hit = [i for i, l in enumerate(lines) if l.strip() == ANCHOR]
    assert len(hit) == 1
    ind = lines[hit[0]][: len(lines[hit[0]]) - len(lines[hit[0]].lstrip())]
    rec = ind + "if n_matched >= K_PEAKS and cos >= TAU: EXP030_OV_ALL.setdefault(mid, []).append([float(cos), int(n_matched), ref[5]])   # REPLAY ONLY"
    lines.insert(hit[0], rec)
    return "EXP030_OV_ALL = {}\n" + "\n".join(lines)


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--replay", type=Path, required=True)
    ap.add_argument("--input-root", type=Path, required=True)
    ap.add_argument("--out", type=Path, required=True)
    a = ap.parse_args()
    hits = json.loads((a.replay / "exp030_overlay_hits.json").read_text())
    with tempfile.TemporaryDirectory(dir=str(a.replay.parent)) as d:
        work = Path(d)
        shutil.copyfile(a.replay / "submission_pre_apex_extlib.csv", work / "submission.csv")
        for n in ("neural_candidate_features.parquet", "frozen_candidate_evidence.parquet"):     # the cell reads library_max from the frozen evidence
            shutil.copyfile(a.replay / n, work / n)
        text = cell_text().replace("/kaggle/input", str(a.input_root.resolve())).replace("/kaggle/working", str(work))
        ns: dict = {"__name__": "exp030_overlay_refs"}
        exec(compile(text, "exp030_overlay_refs", "exec"), ns)
        allrefs = ns["EXP030_OV_ALL"]
        after = (work / "submission.csv").read_bytes()
    want = (a.replay / "submission.csv").read_bytes()
    bad = []
    for m in set(hits) | set(allrefs):
        r = allrefs.get(m, [])
        best = None
        for cos, n, smi in r:
            if best is None or cos > best[0]:
                best = (cos, n, smi)
        h = hits.get(m)
        if (h is None) != (best is None) or (h is not None and h[0] != best[2]):
            bad.append(m)
    res = {"molecules_with_refs": len(allrefs), "recorded_hits": len(hits), "refs_total": sum(len(v) for v in allrefs.values()), "mismatches": len(bad),
           "standalone_output_equals_replay": after == want}
    if bad or not res["standalone_output_equals_replay"]:
        raise SystemExit(f"overlay record check failed: {res} {bad[:3]}")
    a.out.write_text(json.dumps(allrefs) + "\n")
    print(json.dumps(res, indent=1))


if __name__ == "__main__":
    main()
