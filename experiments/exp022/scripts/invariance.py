"""EXP022 Part A gate: are R's final lists byte-identical with the observation stage?

Compares an OBS run (R + observation stage) with earlier runs of R without it:
  * submission_R.csv / submission.csv bytes (the gate), plus row-level and top-1 differences;
  * the stage outputs the stage could touch upstream: eng_lists.json (engine 2's runner was extended), pc_lists.json (untouched; reported),
    and the stage dump (BASE after the forward re-rank, PC, ENG, ICE / GLACIER scores) to localise any difference.
R itself is not run-to-run byte-reproducible on the visible fixture (EXP019 and EXP021 visible R runs differ in 2 of 400 rows through a PubChem f.z tie and
the GPU forward-model stages), so a difference is attributed stage by stage and compared with the drift between the two R runs.

    invariance.py --run DIR --ref NAME=DIR [--ref ...] --out JSON
"""

from __future__ import annotations

import argparse
import csv
import hashlib
import json
import pickle
from pathlib import Path


def digest(path: Path) -> str | None:
    return hashlib.sha256(path.read_bytes()).hexdigest() if path.exists() else None


def rows(path: Path) -> dict:
    return {r["molecule_id"]: r["smiles"] for r in csv.DictReader(open(path))}


def dict_diff(a: dict, b: dict) -> list:
    return sorted(str(k) for k in set(a) | set(b) if a.get(k) != b.get(k))


def compare(run: Path, ref: Path) -> dict:
    out = {"ref": str(ref)}
    ref_sub = ref / "submission_R.csv" if (ref / "submission_R.csv").exists() else ref / "submission.csv"
    a, b = rows(run / "submission_R.csv"), rows(ref_sub)
    out["submission_R_bytes_identical"] = digest(run / "submission_R.csv") == digest(ref_sub)
    out["same_ids_and_order"] = list(a) == list(b)
    diff = [m for m in a if a[m] != b.get(m)]
    out["rows_differ"] = len(diff)
    out["rows_differ_ids"] = diff[:20]
    out["top1_differ"] = sum(a[m].split(";")[0] != b.get(m, "").split(";")[0] for m in a)
    out["set_differ_rows"] = sum(set(a[m].split(";")) != set(b.get(m, "").split(";")) for m in a)
    for name in ("eng_lists.json", "pc_lists.json"):
        x, y = run / name, ref / name
        if x.exists() and y.exists():
            dx, dy = json.load(open(x)), json.load(open(y))
            out[name] = {"bytes_identical": digest(x) == digest(y), "molecules_differ": dict_diff(dx, dy)[:20], "n_differ": len(dict_diff(dx, dy))}
    x, y = run / "exp017_stage_dump.pkl", ref / "exp017_stage_dump.pkl"
    if x.exists() and y.exists():
        dx, dy = pickle.load(open(x, "rb")), pickle.load(open(y, "rb"))
        stages = {}
        for key in dx:
            if isinstance(dx[key], dict) and isinstance(dy.get(key), dict):
                try:
                    d = dict_diff(dx[key], dy[key])
                except Exception as error:  # noqa: BLE001
                    d = [f"uncomparable: {error!r}"]
                stages[key] = {"n_differ": len(d), "ids": d[:10]}
        out["stage_dump"] = stages
        out["differing_rows_explained_by_stage_diffs"] = sorted(set(diff) - {m for s in stages.values() for m in s["ids"]}) == [] if diff else True
    return out


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--run", type=Path, required=True)
    ap.add_argument("--ref", action="append", default=[], help="NAME=DIR of an R run without the stage")
    ap.add_argument("--out", type=Path, required=True)
    a = ap.parse_args()
    receipt = json.load(open(a.run / "exp022_probe_receipt.json"))
    result = {"run": str(a.run), "obs_submission_equals_R": digest(a.run / "submission.csv") == digest(a.run / "submission_R.csv"),
              "submission_R_sha256": digest(a.run / "submission_R.csv"), "receipt_probe": receipt["probe"], "refs": {}}
    for item in a.ref:
        name, path = item.split("=", 1)
        result["refs"][name] = compare(a.run, Path(path))
    names = list(result["refs"])
    if len(names) >= 2:   # drift between the references themselves (both without the stage)
        result["ref_vs_ref"] = compare(Path(a.ref[0].split("=", 1)[1]), Path(a.ref[1].split("=", 1)[1])) if (Path(a.ref[0].split("=", 1)[1]) / "submission_R.csv").exists() else None
    result["byte_identical_to_any_ref"] = any(r["submission_R_bytes_identical"] for r in result["refs"].values())
    a.out.parent.mkdir(parents=True, exist_ok=True)
    a.out.write_text(json.dumps(result, indent=2, sort_keys=True) + "\n")
    print(json.dumps(result, indent=2, sort_keys=True)[:5000])


if __name__ == "__main__":
    main()
