"""EXP028 A6a repair (DECISIONS 24): G-MSG-S = 803 spectra drawn uniformly (seed 28) from the 17,556 test-fold spectra, on the reference preprocessed inputs; split into shards for CPU runs.
    a6a2_inputs.py [--shards 24]   (harness venv)  -> CASMI_Experiment_028/a6a2/data/shard_XX/{labels.tsv, split.tsv, spec_files/, subformulae/default_subformulae/}, a6a2/sample.parquet
"""
import argparse, os, subprocess
from pathlib import Path
import numpy as np, pandas as pd, yaml

D28 = Path("/mnt/weka/mbedrosian/data/enveda-casmi-2026/CASMI_Experiment_028")
REF = D28 / "assets/diffms_msg"
ap = argparse.ArgumentParser(); ap.add_argument("--shards", type=int, default=24); ap.add_argument("--n", type=int, default=803); a = ap.parse_args()
s = pd.read_csv(REF / "msg/split.tsv", sep="\t"); l = pd.read_csv(REF / "msg/labels.tsv", sep="\t")
t = s[s.split == "test"].merge(l, left_on="name", right_on="spec").sort_values("name").reset_index(drop=True)
rng = np.random.default_rng(28)
pick = t.iloc[np.sort(rng.choice(len(t), size=a.n, replace=False))].reset_index(drop=True)
(D28 / "a6a2").mkdir(exist_ok=True); pick.to_parquet(D28 / "a6a2/sample.parquet", index=False)
print("sample", len(pick), pick.ionization.value_counts().to_dict(), "unique smiles", pick.smiles.nunique())
members = D28 / "a6a2/members.txt"
members.write_text("".join(f"msg/spec_files/{n}.ms\nmsg/subformulae/default_subformulae/{n}.json\n" for n in pick.name))
subprocess.run(["tar", "xzf", str(REF / "msg_preprocessed.tar.gz"), "-T", str(members)], cwd=REF, check=True)
base = yaml.safe_load(open(D28 / "a6a/config_msg.yaml"))
for i, chunk in enumerate(np.array_split(np.arange(len(pick)), a.shards)):
    sh = D28 / f"a6a2/data/shard_{i:02d}"
    (sh / "spec_files").mkdir(parents=True, exist_ok=True); (sh / "subformulae/default_subformulae").mkdir(parents=True, exist_ok=True)
    sub = pick.iloc[chunk]
    sub[["dataset", "spec", "ionization", "formula", "smiles", "inchikey", "instrument"]].to_csv(sh / "labels.tsv", sep="\t", index=False)
    pd.DataFrame({"name": sub.name, "split": "test"}).to_csv(sh / "split.tsv", sep="\t", index=False)
    for n in sub.name:
        for src, dst in ((REF / f"msg/spec_files/{n}.ms", sh / f"spec_files/{n}.ms"), (REF / f"msg/subformulae/default_subformulae/{n}.json", sh / f"subformulae/default_subformulae/{n}.json")):
            if not dst.exists():
                os.symlink(src, dst)
    cfg = dict(base)
    cfg["data"] = dict(base["data"], datadir=str(sh), labels_file=str(sh / "labels.tsv"), split_file=str(sh / "split.tsv"), spec_folder=str(sh / "spec_files"), subform_folder=str(sh / "subformulae/default_subformulae"))
    cfg["output"] = {"results_dir": str(D28 / f"a6a2/results/shard_{i:02d}")}
    yaml.safe_dump(cfg, open(sh / "config.yaml", "w"))
print("shards", a.shards)
