"""EXP028 A6a repair: split a slow CPU shard into sub-shards (same spectra, same config) so that they spread over faster nodes. Usage: a6a2_resplit.py SHARD NSUB"""
import os, sys
from pathlib import Path
import numpy as np, pandas as pd, yaml
D28 = Path("/mnt/weka/mbedrosian/data/enveda-casmi-2026/CASMI_Experiment_028")
sh, nsub = sys.argv[1], int(sys.argv[2])
src = D28 / f"a6a2/data/shard_{sh}"
lab = pd.read_csv(src / "labels.tsv", sep="\t")
cfg0 = yaml.safe_load(open(src / "config.yaml"))
for j, chunk in enumerate(np.array_split(np.arange(len(lab)), nsub)):
    dst = D28 / f"a6a2/data/shard_{sh}x{j}"
    (dst / "spec_files").mkdir(parents=True, exist_ok=True); (dst / "subformulae/default_subformulae").mkdir(parents=True, exist_ok=True)
    sub = lab.iloc[chunk]; sub.to_csv(dst / "labels.tsv", sep="\t", index=False)
    pd.DataFrame({"name": sub.spec, "split": "test"}).to_csv(dst / "split.tsv", sep="\t", index=False)
    for n in sub.spec:
        for a, b in ((src / f"spec_files/{n}.ms", dst / f"spec_files/{n}.ms"), (src / f"subformulae/default_subformulae/{n}.json", dst / f"subformulae/default_subformulae/{n}.json")):
            if not b.exists():
                os.symlink(os.path.realpath(a), b)
    cfg = dict(cfg0); cfg["data"] = dict(cfg0["data"], datadir=str(dst), labels_file=str(dst / "labels.tsv"), split_file=str(dst / "split.tsv"), spec_folder=str(dst / "spec_files"), subform_folder=str(dst / "subformulae/default_subformulae"))
    cfg["output"] = {"results_dir": str(D28 / f"a6a2/results/shard_{sh}x{j}")}
    yaml.safe_dump(cfg, open(dst / "config.yaml", "w"))
    print(f"shard_{sh}x{j}", len(sub))
