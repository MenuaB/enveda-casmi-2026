"""EXP020 C0: candidate lists for the ICEBERG observation stage on the Mirror-first lists (union of the top lists of a few recipes), as {molecule_id: [smiles]}.
    python c0_ice_cands.py --tag mirror_T10k --half T --clean-only --out $D20/obs/ice_cands_T.json
Run the scorer with exp019's obs_forward.py:  --run $G1_RUN --bench $BENCH --model ice --cands <json> --out <obs json>"""
import argparse, json, sys
from pathlib import Path
import pandas as pd
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import mf_lists as MFL
import evaluate_exp020 as EV
D20 = Path("/mnt/weka/mbedrosian/data/enveda-casmi-2026/CASMI_Experiment_020")

if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--tag", default="mirror_T10k"); ap.add_argument("--half", default="T"); ap.add_argument("--clean-only", action="store_true")
    ap.add_argument("--n", type=int, default=1000); ap.add_argument("--out", required=True)
    ap.add_argument("--recipes", default="0.5:3,0:2,1:4,0:3")
    a = ap.parse_args()
    lab = EV.load_labels(); lab = lab[lab.half == a.half]
    if a.clean_only:
        lab = lab[~lab.mirror_seen]
    out = {}
    for rec in a.recipes.split(","):
        aa, bb = (float(x) for x in rec.split(":"))
        mf = MFL.mf_state(a.tag, lab.molecule_id.tolist(), aa, bb, "mean", a.n)
        for m, v in mf.items():
            cur = out.setdefault(m, {})
            for s in v["all"]["smiles"][:40] + v["nonpool"]["smiles"][:25]:
                cur[s] = None
    out = {m: list(d) for m, d in out.items()}
    Path(a.out).parent.mkdir(parents=True, exist_ok=True)
    Path(a.out).write_text(json.dumps(out))
    print(len(out), "molecules", sum(len(v) for v in out.values()), "candidates")
