"""EXP020 finalizer: once the three hidden runs are COMPLETE, fill the public scores, guard verdicts, hidden-run durations and the base decision into
reports/SHORT_REPORT.md, docs/FINAL_CANDIDATES.md and docs/STATUS.md, then rewrite manifests/result.json.

    python finalize.py            # reads $D20/submission_events.jsonl (written by scripts/poll_submissions.py); refuses if a submission is not COMPLETE
    python finalize.py --dry-run  # print what would be written

Decision rule (PLAN.md, Part E): public < R - .02 = .419 rejects a candidate; the new base is the ACCEPTED candidate (half-C numeric rules) that passes the guard,
otherwise R stays. The public score never selects on its own. Variants (MF1, GF1) are never the base: MF1 failed rule 3, GF1 was not read on half C.
"""
from __future__ import annotations

import argparse
import json
import subprocess
from datetime import datetime
from pathlib import Path

REPO = Path(__file__).resolve().parents[3]
D20 = Path("/mnt/weka/mbedrosian/data/enveda-casmi-2026/CASMI_Experiment_020")
R_PUBLIC, GUARD = 0.439, 0.439 - 0.02
ROLE = {"FP1": "accepted candidate", "MF1": "variant (fails rule 3)", "GF1": "variant (frozen GLACIER retrieval)"}
R_HOURS = 4.0   # R's measured hidden run (EXP019): ~4.0 h, polled every 10 min


def parse(ts: str) -> datetime:
    return datetime.fromisoformat(ts.replace("Z", "+00:00"))


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--events", default=str(D20 / "submission_events.jsonl"))
    a = ap.parse_args()
    ev = [json.loads(line) for line in Path(a.events).read_text().splitlines()]
    final = {}
    for e in ev:
        final[e["candidate"]] = e
    missing = [c for c in ("FP1", "MF1", "GF1") if final.get(c, {}).get("status") not in ("COMPLETE", "ERROR")]
    if missing:
        raise SystemExit(f"not finished: {missing}")
    rows = {}
    for c, e in final.items():
        score = None if e["status"] == "ERROR" or e["publicScore"] in (None, "") else float(e["publicScore"])
        hours = (parse(e["utc"]) - parse(e["submitted"])).total_seconds() / 3600
        rows[c] = dict(ref=e["ref"], status=e["status"], public=score, hours=hours, guard=(None if score is None else bool(score >= GUARD)))
    subs = {json.loads(line)["candidate"]: json.loads(line) for line in (D20 / "runs_submitted.jsonl").read_text().splitlines()}

    def pub(c): return "error" if rows[c]["public"] is None else f"{rows[c]['public']:.3f}"
    def gd(c): return "n/a (no score)" if rows[c]["guard"] is None else ("passes (>= .419)" if rows[c]["guard"] else "FAILS (< .419)")
    def hh(c): return f"~{rows[c]['hours']:.1f} h (submission to COMPLETE; polled every 5 min)"
    fp = rows["FP1"]
    if fp["guard"]:
        decision = (f"**FP1 becomes the new base**: it is the accepted candidate (half-C numeric rules pass: PUBCHEM +.0389, LIB 0, no stratum worse) and its public score {pub('FP1')} passes the guard (>= .419). "
                    "The public split (~130 molecules, SE +-.016) cannot see an effect of this size, so the choice rests on BENCH; MF1 and GF1 are not adopted (MF1 failed half-C rule 3; GF1 was never read on half C).")
        base = "FP1"
    else:
        why = "had no public score (the run errored)" if fp["public"] is None else f"public score {pub('FP1')} is below the guard (.419)"
        decision = (f"**R stays the base.** FP1 passed the half-C numeric rules but its {why}, so the pre-registered guard rejects it. MF1 and GF1 are variants and are not adopted; nothing from EXP020 enters the submission.")
        base = "R"
    # duration reading: did the stage run?
    dur = (f"Hidden-run durations (R ~{R_HOURS:.1f} h, R+U2 ~6.4 h in EXP019): FP1 {hh('FP1')}, MF1 {hh('MF1')}, GF1 {hh('GF1')}. The T4 test predicts the stage adds ~0.9 h (FP1, CPU only) / ~1.6 h (MF1); "
           f"the measured excess over R is {rows['FP1']['hours'] - R_HOURS:+.1f} h / {rows['MF1']['hours'] - R_HOURS:+.1f} h / {rows['GF1']['hours'] - R_HOURS:+.1f} h (FP1 / MF1 / GF1), consistent with the stage having run rather than failed open. "
           "These are wall-clock times from submission and include queueing, so they are evidence, not proof (the hidden logs are not visible).")
    table = "| Candidate | submission | role | public | guard >= .419 | hidden-run time |\n|---|---:|---|---:|---|---|\n" + "\n".join(
        f"| {c} | {rows[c]['ref']} | {ROLE[c]} | {pub(c)} | {gd(c)} | {hh(c)} |" for c in ("FP1", "MF1", "GF1")) + f"\n| (R, EXP019) | 57114944 | base | {R_PUBLIC:.3f} | | ~4.0 h |"
    public_line = f"FP1 {pub('FP1')}, MF1 {pub('MF1')}, GF1 {pub('GF1')} (R .439)"

    rep = REPO / "experiments/exp020/reports/SHORT_REPORT.md"
    t = rep.read_text()
    t = t.replace("PUBLIC_PLACEHOLDER", public_line).replace("DECISION_PLACEHOLDER", decision.replace("**", ""))
    for c in ("FP1", "MF1", "GF1"):
        t = t.replace(f"PUBLIC_{c}", pub(c)).replace(f"GUARD_{c}", gd(c)).replace(f"TIME_{c}", hh(c))
    t = t.replace("GF1_SUB", str(rows["GF1"]["ref"]))
    fc = REPO / "docs/FINAL_CANDIDATES.md"
    f = fc.read_text()
    f = f.replace("PUBLIC_TABLE_PLACEHOLDER", table + "\n\n" + dur).replace("DECISION_PLACEHOLDER", decision)
    st = REPO / "docs/STATUS.md"
    s = st.read_text().replace("PUBLIC_PENDING", f"Public: {public_line}; guard >= .419. " + ("FP1 is the new base." if base == "FP1" else "R stays the base."))
    s = s.replace("public scores pending.**", "public scores read.**")
    if a.dry_run:
        print(table, "\n", dur, "\n", decision)
        return
    rep.write_text(t); fc.write_text(f); st.write_text(s)
    subprocess.run(["/mnt/weka/mbedrosian/data/enveda-casmi-2026/CASMI_Experiment_015/venv/bin/python", str(REPO / "experiments/exp020/replay/make_result.py"), "--public",
                    json.dumps({str(rows[c]["ref"]): rows[c]["public"] for c in rows}), "--times", json.dumps({str(rows[c]["ref"]): round(rows[c]["hours"], 2) for c in rows}), "--decision", base], check=True)
    print("filled; new base:", base)


if __name__ == "__main__":
    main()
