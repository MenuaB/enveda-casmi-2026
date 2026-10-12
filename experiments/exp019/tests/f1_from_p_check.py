"""EXP019: how well does 'F1 replayed from P's pre-rerank dump' reproduce a REAL F1 run? Both exist on SHADOW (EXP018).
BENCH has no real F1 run: its F1 arm for the A3 sanity check is this replay, so its error must be known. Writes manifests/f1_from_p_check.json."""
from __future__ import annotations

import importlib.util
import json
import shutil
import sys
from pathlib import Path

import pandas as pd

REPO = Path(__file__).resolve().parents[3]
D18 = Path("/mnt/weka/mbedrosian/data/enveda-casmi-2026/CASMI_Experiment_018")
D19 = Path("/mnt/weka/mbedrosian/data/enveda-casmi-2026/CASMI_Experiment_019")
sys.path.insert(0, str(REPO / "experiments/exp018/replay"))
spec = importlib.util.spec_from_file_location("fr19", REPO / "experiments/exp019/replay/fusion_replay19.py")
FR = importlib.util.module_from_spec(spec)
sys.modules["fr19"] = FR
spec.loader.exec_module(FR)
import evaluate as EV  # noqa: E402


def main() -> int:
    cache = D19 / "cache/resolver_f1_from_p.pkl"
    if not cache.exists():
        cache.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(D18 / "cache/resolver_p.pkl", cache)
    real = FR.read_submission(D18 / "runs/shadow_f1/submission.csv")
    real_p = FR.read_submission(D18 / "runs/shadow_p/submission.csv")
    mids = list(real_p)
    R = FR.Resolver(cache)
    state = FR.load_state(D18 / "runs/shadow_p", "P", mids)
    smiles = set()
    for tup in state.base_pre.values():
        smiles.update(tup[0])
    for p in state.pc_pre.values():
        smiles.update(p.get("pc", []))
    for e in state.eng.values():
        smiles.update(e.get("smiles", []))
    R.prefill(sorted(smiles))
    final, _, _ = FR.replay(state, FR.Settings.for_arm("F1"), R)
    R.save()
    cmp = FR.compare(final, real)
    kc = EV.KeyCache()
    labels = EV.load_labels()
    rr = {n: EV.per_molecule_rr(l, labels, kc) for n, l in (("F1_replayed_from_P", final), ("F1_real", real), ("P_real", real_p))}
    top1_diff = sum(final[m][:1] != real[m][:1] for m in mids)
    top25_set_diff = sum(set(final[m]) != set(real[m]) for m in mids)
    out = {"molecules": len(mids), "lists_identical": cmp["exact"], "lists_different": cmp["n_mismatched"], "top1_different": int(top1_diff),
           "top25_set_different": int(top25_set_diff),
           "mrr": {n: float(df.rr.mean()) for n, df in rr.items()},
           "mrr_abs_error_F1_replay_vs_real": abs(float(rr["F1_replayed_from_P"].rr.mean()) - float(rr["F1_real"].rr.mean())),
           "paired_F1_replay_minus_real": EV.paired_bootstrap((rr["F1_replayed_from_P"].rr - rr["F1_real"].rr).to_numpy(), None, n=5000, seed=19)}
    p = REPO / "experiments/exp019/manifests/f1_from_p_check.json"
    p.write_text(json.dumps(out, indent=2, sort_keys=True) + "\n")
    print(json.dumps(out, indent=2, sort_keys=True))
    return 0


if __name__ == "__main__":
    sys.exit(main())
