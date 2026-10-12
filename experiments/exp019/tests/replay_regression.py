"""EXP019: the extended replay (fusion_replay19) with default settings must equal EXP018's fusion_replay exactly, and both must reproduce the
real EXP018 SHADOW runs. Run on CPU (cpu_job.slurm). Writes experiments/exp019/manifests/replay_regression.json; exits non-zero on any mismatch.
"""
from __future__ import annotations

import importlib.util
import json
import shutil
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[3]
D18 = Path("/mnt/weka/mbedrosian/data/enveda-casmi-2026/CASMI_Experiment_018")
D19 = Path("/mnt/weka/mbedrosian/data/enveda-casmi-2026/CASMI_Experiment_019")


def load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    sys.modules[name] = mod
    spec.loader.exec_module(mod)
    return mod


def main() -> int:
    old = load("fr18", REPO / "experiments/exp018/replay/fusion_replay.py")
    new = load("fr19", REPO / "experiments/exp019/replay/fusion_replay19.py")
    out = {}
    ok = True
    for arm, run in (("F3", "shadow_f3"), ("P", "shadow_p"), ("F1", "shadow_f1")):
        cache = D19 / f"cache/resolver_{arm.lower()}_regress.pkl"
        src = D18 / f"cache/resolver_{arm.lower()}.pkl"
        if not cache.exists() and src.exists():
            cache.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(src, cache)
        rd = D18 / "runs" / run
        sub = old.read_submission(rd / "submission.csv")
        mids = list(sub)
        R = old.Resolver(cache)
        res = {}
        for tag, mod in (("exp018", old), ("exp019", new)):
            raw = mod.load_state(rd, arm, mids)
            S = mod.Settings.for_arm(arm)
            final, _, _ = mod.replay(raw, S, R)
            res[tag] = final
        R.save()
        same = res["exp018"] == res["exp019"]
        vs_real = {t: old.compare(res[t], sub) for t in res}
        out[arm] = {"molecules": len(mids), "exp019_equals_exp018": same, "vs_real_submission": {t: {k: v for k, v in c.items() if k != "mismatched"} for t, c in vs_real.items()}}
        ok = ok and same and all(c["n_mismatched"] == 0 for c in vs_real.values())
        print(arm, out[arm], flush=True)
    out["passed"] = bool(ok)
    p = REPO / "experiments/exp019/manifests/replay_regression.json"
    p.write_text(json.dumps(out, indent=2, sort_keys=True) + "\n")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
