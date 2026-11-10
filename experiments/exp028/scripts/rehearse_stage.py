"""EXP028 Part C3: replay the P-GEN generation stage on a finished A0 run directory (EXP027's `runs/full48_pcf`: the 48-molecule visible slice and A0's own stage dump), under the Kaggle-like Python
(3.13 / torch 2.11, `CASMI_Experiment_028/kaggle_like`) and from the dataset folder that will be uploaded (`kaggle_assets/exp028-gen-assets-v3`): the code, wheels and weights are unpacked exactly as the
notebook cell does, the config is the one the cell writes (same keys), and the stage runs as a subprocess with the cell's environment. Nothing here reads a label or a hidden spectrum.

    rehearse_stage.py --tag NAME [--max-molecules N] [--device cpu|cuda] [--threads T] [--budget S] [--assets DIR]

Output: CASMI_Experiment_028/rehearsal/<tag>/ (gen_lists.json, gen_receipt.json, stage.log). `--device cpu` is a rehearsal convenience (the Kaggle stage runs on the T4); numerics differ from CUDA's.
"""
from __future__ import annotations

import argparse
import json
import os
import subprocess
import sys
import tarfile
import time
from pathlib import Path

import pandas as pd

D = Path("/mnt/weka/mbedrosian/data/enveda-casmi-2026")
D28 = D / "CASMI_Experiment_028"
RUN = D / "CASMI_Experiment_027/runs/full48_pcf"
PY = D28 / "kaggle_like_cn/bin/python"
REPO = Path(__file__).resolve().parents[3]
STAGE = REPO / "experiments/exp028/stage/gen028_stage.py"
SETTINGS = dict(max_attempts=50, n_required=10, hyps=1, max_spectra=2, keep=100)      # as build_pgen.py (DECISIONS 18)


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--tag", required=True)
    ap.add_argument("--max-molecules", type=int, default=0)
    ap.add_argument("--device", default="cpu")
    ap.add_argument("--threads", type=int, default=6)
    ap.add_argument("--budget", type=int, default=10800)
    ap.add_argument("--assets", type=Path, default=D28 / "kaggle_assets/exp028-gen-assets-v3")
    ap.add_argument("--dlm", default="dlm_gb1_inference.ckpt")
    ap.add_argument("--threshold", type=float, default=0.3)
    a = ap.parse_args()
    root = D28 / "rehearsal" / a.tag
    pT = root / "p_T"
    out = root / "gen"
    out.mkdir(parents=True, exist_ok=True)
    for n in ("code.tar.bin", "vendor_site.tar.bin", "hf_hub.tar.bin", "extra_lib.tar.bin"):
        with tarfile.open(a.assets / n) as tf:
            tf.extractall(pT)
    g23 = D / "CASMI_Experiment_023/kaggle/exp023-gen-assets"
    uni = D / "CASMI_Experiment_020/kaggle/exp020-universe-v1"
    sub = pd.read_csv(RUN / "submission.csv", dtype=str, keep_default_na=False)
    json.dump({str(m): [x for x in str(s).split(";") if x] for m, s in zip(sub.molecule_id, sub.smiles)}, open(out / "a0_rows.json", "w"))
    (out / "formula_model.json").write_text((g23 / "formula_model.json").read_text())
    (out / "gen028_stage.py").write_text(STAGE.read_text())
    w = a.assets / "weights"
    cfg = dict(test=str(RUN / "canonical_comp/test.parquet"), dump=str(RUN / "exp025_stage_dump.pkl"), a0_rows=str(out / "a0_rows.json"), universe=str(uni), formula_model=str(out / "formula_model.json"),
               v3code=str(RUN / "v43_v4code"), keys_sorted=str(g23 / "keys_sorted.npy"), mist_ckpt=str(w / "mist_ours.pt"), mist_kind="ours", dlm_ckpt=str(w / a.dlm),
               encoder="ee", e2_ckpt=str(w / "e2_best.pt"), e2_precision="fp32", fusion="pool",
               token_model=str(w / "ngb_corpus.joblib"), threshold=a.threshold,
               code_dirs=[str(pT / "vendor_site"), str(pT / "code" / "frigid_src"), str(pT / "code" / "exp028" / "prep"), str(pT / "code" / "exp028" / "gen"), str(pT / "code" / "exp023" / "stage"), str(pT / "code")],
               out=str(out), budget_s=a.budget, settings=SETTINGS, device=a.device, order="lib_max", max_molecules=a.max_molecules, flush=1)
    json.dump(cfg, open(out / "cfg.json", "w"), indent=1)
    env = {**os.environ, "PYTHONHASHSEED": "0", "HF_HOME": str(pT / "hf_hub"), "HF_HUB_CACHE": str(pT / "hf_hub"), "HF_HUB_OFFLINE": "1", "TOKENIZERS_PARALLELISM": "false",
           "LD_LIBRARY_PATH": str(pT / "extra_lib") + ":" + os.environ.get("LD_LIBRARY_PATH", ""), "OMP_NUM_THREADS": str(a.threads), "MKL_NUM_THREADS": str(a.threads)}
    for k in ("PYTHONPATH", "PYTHONHOME", "VIRTUAL_ENV"):
        env.pop(k, None)
    t0 = time.time()
    with open(root / "stage.log", "w") as lf:
        r = subprocess.run([str(PY), str(out / "gen028_stage.py"), str(out / "cfg.json")], stdout=lf, stderr=subprocess.STDOUT, env=env, cwd=str(out))
    print(json.dumps({"rc": r.returncode, "seconds": round(time.time() - t0, 1), "out": str(out)}))
    rec = json.load(open(out / "gen_receipt.json")) if (out / "gen_receipt.json").exists() else {}
    print(json.dumps({k: rec.get(k) for k in ("molecules", "reached", "no_hypothesis", "no_spectrum", "no_novel", "failed_open", "not_reached", "runs", "stopped_by_budget", "total_s", "fatal", "phases", "errors")}, default=str)[:1500])


if __name__ == "__main__":
    main()
