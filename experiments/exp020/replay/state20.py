"""EXP020: load the BENCH replay state (G1i dump + observation-stage forward scores, as EXP019's R was replayed) and a resolver with its own cache file."""
from __future__ import annotations

import pickle
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import fusion_replay20 as F20  # noqa: E402

sys.path.insert(0, str(HERE.parents[1] / "exp019/replay"))
import run_audit as RA  # noqa: E402  (exp019: sample_ids, load_scores)

FR, BV = F20.FR, F20.BV
D20 = Path("/mnt/weka/mbedrosian/data/enveda-casmi-2026/CASMI_Experiment_020")
R_OVERRIDES = {"lib_tau": 1e9}   # R = G1 minus the library gate (manifests/R.json of EXP019)


def resolver(extra_smiles=()):
    cache = D20 / "cache/resolver_exp020.pkl"
    if not cache.exists():
        blob = pickle.load(open(RA.D19 / "cache/resolver_g1i.pkl", "rb"))
        cache.parent.mkdir(parents=True, exist_ok=True)
        pickle.dump(blob, open(cache, "wb"))
    R = FR.Resolver(cache)
    if extra_smiles:
        n0 = len(R.score_key)
        R.prefill(sorted(set(extra_smiles)))
        if len(R.score_key) != n0:
            R.save()
    return R


def load():
    ids = RA.sample_ids()
    sc = RA.load_scores()
    raw = FR.load_state(RA.G1_RUN, "F3", ids)
    state = BV.make_state(raw, sc, "mirror")
    return ids, sc, raw, state
