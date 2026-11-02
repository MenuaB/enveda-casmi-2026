"""EXP028 B2/B3 + A6a: the NGBoost token-length model (released: absent; DECISIONS 5). FRIGID venv.

    token_ngb.py --source corpus|msgtrain --out CASMI_Experiment_028/token_models/NAME [--max-rows 400000]
Features Br C Cl F H I N O P S (element counts of the molecular formula), target = number of SAFE tokens (tokenizer.encode incl. special tokens, as the released
`token_utils`). Normal NGBoost, depth-8 regression tree base learner, 600 estimators, learning rate 0.03, minibatch .5, fixed (no Optuna); 90/10 split by seed for the
reported NLL / MAE. `msgtrain` uses MassSpecGym 1.5 `fold == train` structures only (nothing from the MassSpecGym test fold), `corpus` the A5 corpus.
"""
import argparse
import json
import re
import sys
from collections import defaultdict
from pathlib import Path

import joblib
import numpy as np
import pandas as pd

D28 = Path("/mnt/weka/mbedrosian/data/enveda-casmi-2026/CASMI_Experiment_028")
FEATURES = ["Br", "C", "Cl", "F", "H", "I", "N", "O", "P", "S"]


def counts(formula):
    d = defaultdict(int)
    for el, n in re.findall(r"([A-Z][a-z]?)(\d*)", formula):
        d[el] += int(n) if n else 1
    return [d.get(f, 0) for f in FEATURES]


def msg_train_frame():
    import safe as sf
    from dlm.utils.utils_data import get_tokenizer
    from rdkit import Chem
    from rdkit.Chem.rdMolDescriptors import CalcMolFormula
    tok = get_tokenizer(str(D28 / "hf_home/hub"))
    conv = sf.SAFEConverter(ignore_stereo=True)
    m = pd.read_csv("/mnt/weka/mbedrosian/data/enveda-casmi-2026/external_v2/massspecgym/MassSpecGym1.5.tsv", sep="\t", usecols=["smiles", "fold"])
    smis = sorted(m[m.fold == "train"].smiles.unique())
    rows = []
    for s in smis:
        mol = Chem.MolFromSmiles(s)
        if mol is None:
            continue
        try:
            safe_s = conv.encoder(s, allow_empty=True)
            rows.append((CalcMolFormula(mol), len(tok.encode(safe_s))))
        except Exception:
            continue
    return pd.DataFrame(rows, columns=["formula", "n_tokens"])


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--source", required=True, choices=["corpus", "msgtrain"])
    ap.add_argument("--out", required=True)
    ap.add_argument("--max-rows", type=int, default=400000)
    ap.add_argument("--seed", type=int, default=28)
    a = ap.parse_args()
    from ngboost import NGBRegressor
    from ngboost.distns import Normal
    from ngboost.scores import LogScore
    from sklearn.tree import DecisionTreeRegressor
    df = pd.read_parquet(D28 / "corpus/corpus.parquet", columns=["formula", "n_tokens"]) if a.source == "corpus" else msg_train_frame()
    if len(df) > a.max_rows:
        df = df.sample(a.max_rows, random_state=a.seed)
    X = np.array([counts(f) for f in df.formula], dtype=float)
    y = df.n_tokens.to_numpy(float)
    rng = np.random.default_rng(a.seed)
    perm = rng.permutation(len(X))
    ntest = max(1, len(X) // 10)
    te, tr = perm[:ntest], perm[ntest:]
    model = NGBRegressor(Dist=Normal, Score=LogScore, Base=DecisionTreeRegressor(criterion="friedman_mse", max_depth=8, min_samples_leaf=20), n_estimators=600,
                         learning_rate=0.03, minibatch_frac=0.5, col_sample=1.0, natural_gradient=True, verbose=False, random_state=a.seed)
    model.fit(X[tr], y[tr])
    dist = model.pred_dist(X[te])
    nll = float(-dist.logpdf(y[te]).mean())
    mae = float(np.abs(dist.loc - y[te]).mean())
    out = Path(a.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    joblib.dump(model, str(out) + ".joblib")
    Path(str(out) + "_features.json").write_text(json.dumps(FEATURES))
    rep = {"source": a.source, "rows": int(len(X)), "nll_test": nll, "mae_test": mae, "mean_sigma": float(dist.scale.mean()), "features": FEATURES,
           "hyper": {"base": "DecisionTreeRegressor(max_depth=8,min_samples_leaf=20)", "n_estimators": 600, "learning_rate": 0.03, "minibatch_frac": 0.5}}
    Path(str(out) + "_report.json").write_text(json.dumps(rep, indent=1))
    print(json.dumps(rep))


if __name__ == "__main__":
    main()
