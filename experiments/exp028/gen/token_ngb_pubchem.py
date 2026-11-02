"""EXP028 A6a repair (DECISIONS 24): FRIGID's token-length "Option B" (PubChem auxiliary) for the MassSpecGym benchmark, built from the EXP015 universe. FRIGID venv.

    token_ngb_pubchem.py --out CASMI_Experiment_028/token_models/ngb_msgpubchem
Rows = universe structures (single fragment) whose formula equals a MassSpecGym test-fold formula, **every test identity excluded** (official key and first-block key, with key twins from
prep/exclusions.json MSG_TEST), at most 200 per formula (deterministic hash order). SAFE token counts as the released `token_utils`; NGBoost as decision 5. Used ONLY by the A6a sanity run: it encodes
the benchmark's test formulas, which is what the published number rests on; no EXP028 evaluation set uses it.
"""
import argparse, hashlib, json, re, sys
from collections import defaultdict
from multiprocessing import Pool
from pathlib import Path
import numpy as np, pandas as pd, pyarrow.parquet as pq

D = Path("/mnt/weka/mbedrosian/data/enveda-casmi-2026")
D28 = D / "CASMI_Experiment_028"
FEATURES = ["Br", "C", "Cl", "F", "H", "I", "N", "O", "P", "S"]
G = {}


def init():
    import safe as sf
    from dlm.utils.utils_data import get_tokenizer
    G["tok"] = get_tokenizer(str(D28 / "hf_home/hub"))
    G["conv"] = sf.SAFEConverter(ignore_stereo=True)


def ntok(smi):
    try:
        return len(G["tok"].encode(G["conv"].encoder(smi, allow_empty=True)))
    except Exception:
        return None


def counts(f):
    d = defaultdict(int)
    for e, n in re.findall(r"([A-Z][a-z]?)(\d*)", f):
        d[e] += int(n) if n else 1
    return [d.get(x, 0) for x in FEATURES]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", required=True)
    ap.add_argument("--cap", type=int, default=200)
    ap.add_argument("--seed", type=int, default=28)
    a = ap.parse_args()
    ref = D28 / "assets/diffms_msg/msg"
    s = pd.read_csv(ref / "split.tsv", sep="\t"); l = pd.read_csv(ref / "labels.tsv", sep="\t")
    t = s[s.split == "test"].merge(l, left_on="name", right_on="spec")
    forms = set(t.formula)
    ex = json.loads((D28 / "prep/exclusions.json").read_text())
    test_keys = set(ex["expanded"]["MSG_TEST"]) | set(t.inchikey.str.upper().str.split("-").str[0])
    print("test formulas", len(forms), "test keys", len(test_keys), flush=True)
    pf = pq.ParquetFile(str(D / "CASMI_Experiment_015/universe_v1/universe.parquet"))
    keep = {}
    for b in pf.iter_batches(batch_size=2_000_000, columns=["key", "smiles", "formula", "n_frag"]):
        df = b.to_pandas()
        df = df[df.formula.isin(forms) & (df.n_frag.fillna(1) == 1) & ~df.key.isin(test_keys)]
        for k, smi, f in zip(df.key, df.smiles, df.formula):
            keep.setdefault(f, []).append((int(hashlib.sha256(f"{a.seed}:{k}".encode()).hexdigest()[:8], 16), smi))
    rows = []
    for f, lst in keep.items():
        lst.sort()
        rows += [(f, smi) for _, smi in lst[: a.cap]]
    print("aux structures", len(rows), "formulas with aux", len(keep), flush=True)
    with Pool(16, initializer=init) as p:
        nt = p.map(ntok, [r[1] for r in rows], chunksize=500)
    df = pd.DataFrame({"formula": [r[0] for r in rows], "n_tokens": nt}).dropna()
    from ngboost import NGBRegressor
    from ngboost.distns import Normal
    from ngboost.scores import LogScore
    from sklearn.tree import DecisionTreeRegressor
    import joblib
    X = np.array([counts(f) for f in df.formula], float); y = df.n_tokens.to_numpy(float)
    rng = np.random.default_rng(a.seed); perm = rng.permutation(len(X)); te, tr = perm[: len(X) // 10], perm[len(X) // 10:]
    m = NGBRegressor(Dist=Normal, Score=LogScore, Base=DecisionTreeRegressor(criterion="friedman_mse", max_depth=8, min_samples_leaf=20), n_estimators=600, learning_rate=0.03, minibatch_frac=0.5,
                     col_sample=1.0, natural_gradient=True, verbose=False, random_state=a.seed)
    m.fit(X[tr], y[tr])
    dist = m.pred_dist(X[te])
    out = Path(a.out); out.parent.mkdir(parents=True, exist_ok=True)
    joblib.dump(m, str(out) + ".joblib"); Path(str(out) + "_features.json").write_text(json.dumps(FEATURES))
    rep = {"rows": int(len(X)), "formulas": int(df.formula.nunique()), "nll_test": float(-dist.logpdf(y[te]).mean()), "mae_test": float(np.abs(dist.loc - y[te]).mean()), "mean_sigma": float(dist.scale.mean())}
    Path(str(out) + "_report.json").write_text(json.dumps(rep, indent=1)); print(json.dumps(rep))


if __name__ == "__main__":
    main()
