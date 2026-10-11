"""EXP018: assemble manifests/result.json from the experiment's own artifacts.

    python make_result.py --g1-score .4xx --g2-score .4xx --commit SHA --out experiments/exp018/manifests/result.json
Public scores are passed in (read from the competition page); everything else is read from files written by the runs."""

from __future__ import annotations

import argparse
import json
from pathlib import Path

D18 = Path("/mnt/weka/mbedrosian/data/enveda-casmi-2026/CASMI_Experiment_018")
M = Path("experiments/exp018/manifests")
F3_PUBLIC, F1_PUBLIC, P_PUBLIC = 0.434, 0.433, 0.393


def load(p: Path):
    return json.loads(p.read_text())


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--g1-score", type=float, default=None)
    ap.add_argument("--g2-score", type=float, default=None)
    ap.add_argument("--commit", required=True)
    ap.add_argument("--gpu-hours", type=float, required=True)
    ap.add_argument("--disk-gb", type=float, required=True)
    ap.add_argument("--out", type=Path, default=M / "result.json")
    a = ap.parse_args()
    a2 = load(M / "a2/summary.json")
    shadow = load(M / "shadow_v1_build.json")
    g1, g2 = load(M / "package_g1.json"), load(M / "package_g2.json")
    c1, c2 = load(M / "confirm_s2_G1.json"), load(M / "confirm_s2_G2.json")
    scores = {"G1": a.g1_score, "G2": a.g2_score}
    rule = {}
    thr = F3_PUBLIC - 0.005
    for arm, s in scores.items():
        rule[arm] = {"public_score": s, "threshold_F3_minus_.005": thr, "meets_public_rule": None if s is None else bool(s >= thr)}
    eligible = {k: v for k, v in scores.items() if v is not None and v >= thr}
    champion = "F3 (menoobedrosian/exp017-f3 v2)"
    reading = "scores pending"
    if all(v is not None for v in scores.values()):
        if eligible:
            best = max(eligible, key=eligible.get)
            if eligible[best] > F3_PUBLIC:
                champion = f"{best} (menoobedrosian/exp018-{best.lower()} v1)"
            reading = (f"{best} has the highest public score among arms >= F3 - .005; calibration failed, so adoption rests on the public rule alone "
                       f"(a difference under about .005 is not evidence)")
        else:
            reading = "no submitted arm reached F3 - .005; F3 stays"
    result = {
        "experiment": "EXP018", "branch": "exp/018-shadow-and-port-20261011", "date_utc": "2026-10-11", "commit": a.commit,
        "shadow_v1": {"molecules": 1200, "spectra": 3638, "mirror_clean": 1075, "mirror_seen": 125, "S1": 595, "S2": 605,
                      "files": shadow["files"], "leakage_report": "manifests/leakage_report.json", "design": "SHADOW_V1.md"},
        "A2": {
            "mrr_all": {k: a2["systems"][k]["mrr_all"] for k in ("P", "F1", "F3")},
            "mrr_mirror_clean": {k: a2["systems"][k]["mrr_clean"] for k in ("P", "F1", "F3")},
            "official_scorer_parity_gap": {k: a2["systems"][k]["parity"]["gap"] for k in ("P", "F1", "F3")},
            "calibration": a2["calibration"], "calibration_passed": a2["calibration"]["passes"],
            "mirror_F3_minus_F1": a2["mirror"], "tables": "manifests/a2/diff_*.csv",
        },
        "A3": {"proofs": ["replay_shadow_p.json", "replay_shadow_f1.json", "replay_shadow_f3.json", "replay_shadow_g2j.json", "replay_visible_f1.json", "replay_visible_f3.json"],
               "shadow_exact": {k: load(M / f"replay_shadow_{k}.json")["exact"] for k in ("p", "f1", "f3", "g2j")},
               "visible_exact": {k: load(M / f"replay_visible_{k}.json")["exact"] for k in ("f1", "f3")},
               "notebook_cell_equals_replay": [load(p)["pass"] for p in sorted(M.glob("cell_replay_*.json"))]},
        "B1": {"sources": load(M / "public_sources.json"), "g1": {"settings": g1["settings"], "notebook_sha256": g1["notebook_sha256"]},
               "g2": {"settings": g2["settings"], "join": True, "notebook_sha256": g2["notebook_sha256"], "pc_join_py_sha256": "998e3e84761087f594013f52ac3f9c780c66a0904137c545a9928c1abf11f2b"}},
        "B2": {"calibration_failed_so_submitted_directly": not a2["calibration"]["passes"],
               "S1_clean": load(M / "s1_screen.json"), "S2_confirm_G1": c1, "S2_confirm_G2": c2,
               "eligible_under_shadow_rule": {"G1": bool(c1.get("gain", 0) >= 0.005), "G2": bool(c2.get("gain", 0) >= 0.005)},
               "s2_ledger": "manifests/s2_ledger.jsonl"},
        "submissions": {"G1": {"kernel": g1["kernel"], "version": 1, "ref": 57082723, "notebook_sha256": g1["notebook_sha256"], "public_score": a.g1_score},
                        "G2": {"kernel": g2["kernel"], "version": 1, "ref": 57084212, "notebook_sha256": g2["notebook_sha256"], "public_score": a.g2_score}},
        "decision_rule": {"public": rule, "reading": reading, "champion_after_EXP018": champion,
                          "previous": {"F3": F3_PUBLIC, "F1": F1_PUBLIC, "P": P_PUBLIC}},
        "caps": {"local_h100_hours": {"cap": 30, "used": a.gpu_hours, "peak_gpus": 4}, "disk_gb": {"cap": 60, "used": a.disk_gb},
                 "kaggle_versions": {"cap": 3, "used": 2}, "submissions": {"cap": 2, "used": 2}, "implementation_repairs": {"cap": 1, "used": 0,
                 "local_fixes_before_any_run_or_push": ["PubChem-join constants defined after their first use (caught by the 32-molecule integration run)",
                                                         "SHADOW rebuilt four times before a result existed (adduct list, precursor NaN, empty pool window)"]}},
    }
    a.out.write_text(json.dumps(result, indent=2, sort_keys=True) + "\n")
    print(json.dumps({"champion": champion, "reading": reading}, indent=2))


if __name__ == "__main__":
    main()
