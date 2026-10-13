"""A packaged MF/FP notebook run (local rehearsal) is reproduced EXACTLY by replay20 from the run's own post-forward dump plus its Mirror-first lists (mf/mf_lists.json).
    python check_run_vs_replay_mf.py RUN_DIR BENCH_DIR W3 LIB_TAU [K]"""
import json, sys
from pathlib import Path
import pandas as pd
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "replay"))
import state20 as S20

run, bench, w3, lib_tau = Path(sys.argv[1]), Path(sys.argv[2]), float(sys.argv[3]), float(sys.argv[4])
k = int(sys.argv[5]) if len(sys.argv) > 5 else 25
ids = list(pd.read_csv(bench / "sample_submission.csv").molecule_id.astype(str))
state = S20.FR.load_post_state(run, ids)
R = S20.resolver()
mf = json.loads((run / "mf/mf_lists.json").read_text()) if (run / "mf/mf_lists.json").exists() else {}
S = S20.F20.settings20(S20.R_OVERRIDES, base={})
S.eng3 = {m: (list(v["all"]["smiles"][:k]), None) for m, v in mf.items() if m in state.base_pre and state.base_pre[m][2] < lib_tau and v["all"]["smiles"]}
S.eng3_w, S.eng3_k = w3, k
lists, st, _ = S20.F20.replay20(state, S, R, from_post=True)
real = S20.FR.read_submission(run / "submission.csv")
cmp_ = S20.FR.compare(lists, real)
print("third-engine molecules:", len(S.eng3), "| replay vs notebook:", {k_: cmp_[k_] for k_ in ("molecules", "exact", "n_mismatched")}, cmp_["mismatched"][:3])
(run / "replay_vs_notebook_mf.json").write_text(json.dumps(dict(cmp_, third_engine_molecules=len(S.eng3), w3=w3, lib_tau=lib_tau, k=k)))
sys.exit(0 if cmp_["n_mismatched"] == 0 else 1)
