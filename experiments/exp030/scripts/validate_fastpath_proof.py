"""EXP029 (copied from EXP025): assert the four fast-path proof scenarios of a packaged notebook and write the proof manifest."""

from __future__ import annotations

import argparse
import hashlib
import json
import re
from pathlib import Path

D17 = Path("/mnt/weka/mbedrosian/data/enveda-casmi-2026/CASMI_Experiment_030")  # proof runs live under this experiment's data dir


def digest(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def full_decision(log: str) -> dict:
    line = next(row for row in log.splitlines() if row.startswith(("EXP024 full path selected", "EXP025 full path selected")))
    return {
        "fast": "'fast': True" in line,
        "rerun_env_present": "'rerun_env_present': True" in line,
        "checks": dict(re.findall(r"'(molecule_ids|source_bytes|content)': (True|False)", line)),
    }


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--tag", required=True)
    parser.add_argument("--arm", required=True)
    parser.add_argument("--fixtures", type=Path, default=None, help="final fixture dataset dir (fixture_<arm>.csv)")
    parser.add_argument("--fixture-file", type=Path, default=None, help="the exact fixture CSV the fast commit must reproduce (probe kernels: probe_Pn.csv)")
    parser.add_argument("--notebook", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    fixture_sha = digest(args.fixture_file if args.fixture_file else args.fixtures / f"fixture_{args.arm}.csv")
    result = {"arm": args.arm, "notebook": str(args.notebook), "notebook_sha256": digest(args.notebook),
              "fixture_output_sha256": fixture_sha, "scenarios": {}}
    for name, expect_fast in (("fixture_fast", True), ("reencoded_fast", True),
                              ("altered_full", False), ("rerun_env_full", False)):
        folder = D17 / "proof" / f"{args.tag}_{name}"
        state = json.loads((folder / "run_state.json").read_text())
        if state["notebook_sha256"] != result["notebook_sha256"]:
            raise RuntimeError(f"{name}: ran a different notebook")
        row = {"wall_s": state["wall_s"], "status": state["status"]}
        if expect_fast:
            receipt = state["receipt"]
            ok = (state["status"] == "complete" and state["returncode"] == 0 and receipt["path"] == "fast_commit"
                  and receipt["fast_path_decision"]["fast"] and digest(folder / "submission.csv") == fixture_sha)
            row.update(path=receipt["path"], checks=receipt["fast_path_decision"]["checks"],
                       rerun_env_present=receipt["fast_path_decision"]["rerun_env_present"])
        else:
            decision = full_decision((folder / "notebook.log").read_text(errors="replace"))
            started = (folder / "eng/eng_runner.py").exists() and not (folder / "submission.csv").exists()
            ok = (state["status"] == "stopped_by_harness" and not decision["fast"] and started)
            row.update(path="full", heavy_path_started=started, stopped_by=state["stopped_by_harness"], **decision)
        row["ok"] = bool(ok)
        result["scenarios"][name] = row
    result["all_ok"] = all(row["ok"] for row in result["scenarios"].values())
    args.out.write_text(json.dumps(result, indent=2, sort_keys=True) + "\n")
    print(json.dumps(result, indent=2, sort_keys=True))
    if not result["all_ok"]:
        raise SystemExit("fast-path proof failed")


if __name__ == "__main__":
    main()
