"""EXP030 Part C 3.1: the private measurement kernel `exp030-nit` (never submitted) = F0's packaged notebook run on the NIT spectra, plus the NIT inputs dataset.

    build_nit_kernel.py --nit DIR --out DIR

The base's frozen pipeline needs a GPU; every later stage is replayed on CPU (replay_base.py, validity-checked against F0's T4 run), as for the proxies. This kernel runs the
whole notebook anyway, so its own outputs can be compared with the replay.

How the NIT spectra reach the notebook without touching the competition mount: the mechanism of every local rehearsal of A0 / F0.
  * One first cell (NIT kernel only) builds a mirror input root under /kaggle/working/exp030_nit_input: every /kaggle/input entry mirrored as real directories with file
    symlinks (EXP025 make_inputs.mirror_tree), except the competition folder, which is rebuilt with the NIT test.parquet and sample_submission.csv (sha256-checked, fail
    closed) and the competition's own train.parquet. It sets KAGGLE_IS_COMPETITION_RERUN=1 (full path, as the T4 rehearsal of EXP029) and EXP012_INPUT_ROOT=mirror, so
    D7 rewrites the frozen pipeline's literal /kaggle/input paths to the mirror.
  * In every other code cell the text '/kaggle/input' is replaced by the mirror path (what the local runner does with its input root).
  * A last cell removes the mirror (symlinks only) before Kaggle collects the output.
The NIT dataset holds spectra and anonymous ids only (no structure, no label); labels stay under the data tree.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import shutil
import subprocess
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(REPO / "experiments/exp025/scripts"))
import build_a0 as A  # noqa: E402

F0_PKG = Path("/mnt/weka/mbedrosian/data/enveda-casmi-2026/CASMI_Experiment_029/package/f0")
F0_SHA = "24998e46a3d10fa5d6411a300dea435fc082f5195e94ff7a543346c5a3e652b9"
MIRROR = "/kaggle/working/exp030_nit_input"
OWNER = "menoobedrosian"
DS = "exp030-nit-inputs"


def first_cell(test_sha: str, sample_sha: str, n_mol: int, n_spec: int) -> str:
    return f'''# EXP030 NIT MEASUREMENT KERNEL ONLY (exp030-nit, never submitted; PLAN 3.1): F0 run on the NIT spectra (Enveda-180 structures absent from train; spectra and
# anonymous ids only). Builds a mirror input root whose competition folder holds the NIT files; every later cell reads the mirror (text substitution, as the local runner
# does) and D7 rewrites the frozen pipeline's paths through EXP012_INPUT_ROOT. Every other cell is F0's packaged notebook (sha {F0_SHA[:12]}...).
import os, hashlib as _h, glob as _g
from pathlib import Path as _P
_EXP030_SRC = _P('/kaggle/input')
_EXP030_MIRROR = _P('{MIRROR}')
def _exp030_mirror(src, dst):
    dst.mkdir(parents=True, exist_ok=True)
    for e in sorted(src.iterdir()):
        t = dst / e.name
        if e.is_dir():
            _exp030_mirror(e, t)
        elif not (t.is_symlink() or t.exists()):
            t.symlink_to(e.resolve())
def _exp030_sha(p):
    h = _h.sha256()
    with open(p, 'rb') as f:
        for b in iter(lambda: f.read(1 << 22), b''):
            h.update(b)
    return h.hexdigest()
_nit_t = sorted(_g.glob(str(_EXP030_SRC / '**' / 'nit_test.parquet'), recursive=True))
_nit_s = sorted(_g.glob(str(_EXP030_SRC / '**' / 'nit_sample_submission.csv'), recursive=True))
_comp_train = sorted(_g.glob(str(_EXP030_SRC / '**' / 'enveda-CASMI26-molecule-id-mass-spectra' / 'train.parquet'), recursive=True), key=len)
assert len(_nit_t) == 1 and len(_nit_s) == 1 and _comp_train, (_nit_t, _nit_s, _comp_train)
assert _exp030_sha(_nit_t[0]) == '{test_sha}' and _exp030_sha(_nit_s[0]) == '{sample_sha}', 'EXP030 NIT: input files differ from the pinned ones'
for _e in sorted(_EXP030_SRC.iterdir()):
    if _e.name in ('competitions', 'enveda-CASMI26-molecule-id-mass-spectra', 'enveda-casmi26-molecule-id-mass-spectra') or '{DS}' in _e.name:
        continue
    _exp030_mirror(_e, _EXP030_MIRROR / _e.name)
_c = _EXP030_MIRROR / 'competitions' / 'enveda-CASMI26-molecule-id-mass-spectra'
_c.mkdir(parents=True, exist_ok=True)
for _n, _t in (('test.parquet', _nit_t[0]), ('sample_submission.csv', _nit_s[0]), ('train.parquet', _comp_train[0])):
    if not (_c / _n).is_symlink():
        (_c / _n).symlink_to(_P(_t).resolve())
os.environ['KAGGLE_IS_COMPETITION_RERUN'] = '1'
os.environ['EXP012_INPUT_ROOT'] = str(_EXP030_MIRROR)
import pandas as _pd
_tt = _pd.read_parquet(_c / 'test.parquet', columns=['molecule_id'])
assert _tt.molecule_id.nunique() == {n_mol} and len(_tt) == {n_spec}, 'EXP030 NIT: unexpected test size'
print('EXP030 NIT mirror ready', str(_EXP030_MIRROR), 'molecules', _tt.molecule_id.nunique(), 'spectra', len(_tt), flush=True)
'''


LAST_CELL = f'''# EXP030 NIT kernel only: remove the mirror (symlinks and empty directories; no data file lives there) before Kaggle collects the output.
import shutil as _sh
_sh.rmtree('{MIRROR}', ignore_errors=True)
print('EXP030 NIT mirror removed', flush=True)
'''


def build(nit: Path, out: Path) -> dict:
    if out.exists():
        raise SystemExit(f"refusing existing output {out}")
    rec0 = json.loads((F0_PKG / "package_record.json").read_text())
    nbp = Path(rec0["notebook"])
    assert A.digest(nbp) == F0_SHA
    # --- inputs dataset (spectra + anonymous ids only) ----------------------------------------------------------------------------------
    ds = out / "nit_inputs"
    ds.mkdir(parents=True)
    shutil.copyfile(nit / "test.parquet", ds / "nit_test.parquet")
    shutil.copyfile(nit / "sample_submission.csv", ds / "nit_sample_submission.csv")
    import pandas as pd
    t = pd.read_parquet(ds / "nit_test.parquet")
    assert "truth_key" not in t.columns and "smiles" not in t.columns and set(t.columns) == set(pd.read_parquet("/mnt/weka/mbedrosian/data/enveda-casmi-2026/CASMI_Experiment_017/kaggle_served_competition/test.parquet").columns)
    man = {"what": "EXP030 NIT spectra (Enveda-180 structures absent from train; Zenodo record 21346580, CC BY 4.0). Spectra and anonymous ids only; no structures.",
           "files": {p.name: {"bytes": p.stat().st_size, "sha256": A.digest(p)} for p in sorted(ds.iterdir())}, "molecules": int(t.molecule_id.nunique()), "spectra": int(len(t))}
    (ds / "NIT_MANIFEST.json").write_text(json.dumps(man, indent=2, sort_keys=True) + "\n")
    (ds / "dataset-metadata.json").write_text(json.dumps({"title": "EXP030 NIT inputs", "id": f"{OWNER}/{DS}", "licenses": [{"name": "other"}],
        "description": "Private EXP030 measurement inputs: MS/MS spectra from the Enveda-180 Zenodo release (record 21346580, CC BY 4.0, Enveda), anonymous ids, no structures."}, indent=2) + "\n")
    # --- notebook ---------------------------------------------------------------------------------------------------------------------------
    nb = json.loads(nbp.read_text())
    cells = nb["cells"]
    new = []
    subs = 0
    for c in cells:
        if c["cell_type"] == "code":
            s = A.src(c)
            k = s.count("/kaggle/input")
            if k:
                subs += k
                c = A.code_cell(s.replace("/kaggle/input", MIRROR))
        new.append(c)
    fc = first_cell(man["files"]["nit_test.parquet"]["sha256"], man["files"]["nit_sample_submission.csv"]["sha256"], man["molecules"], man["spectra"])
    new.insert(1, A.code_cell(fc))
    new.append(A.code_cell(LAST_CELL))
    nb["cells"] = new
    kdir = out / "kaggle"
    kdir.mkdir()
    nb_path = kdir / "exp030_nit.ipynb"
    nb_path.write_text(json.dumps(nb, indent=1) + "\n")
    meta = json.loads((F0_PKG / "kaggle/kernel-metadata.json").read_text())
    meta.update({"id": f"{OWNER}/exp030-nit", "title": "EXP030 NIT", "code_file": nb_path.name, "dataset_sources": meta["dataset_sources"] + [f"{OWNER}/{DS}"]})
    (kdir / "kernel-metadata.json").write_text(json.dumps(meta, indent=2) + "\n")
    commit = subprocess.run(["git", "-C", str(REPO), "rev-parse", "--short", "HEAD"], capture_output=True, text=True).stdout.strip()
    rec = {"kernel": meta["id"], "notebook": str(nb_path), "notebook_sha256": A.digest(nb_path), "f0_notebook": str(nbp), "f0_notebook_sha256": F0_SHA,
           "cells": len(new), "path_substitutions": subs, "mirror": MIRROR, "dataset": f"{OWNER}/{DS}", "dataset_dir": str(ds), "nit_manifest": man,
           "dataset_sources": meta["dataset_sources"], "docker_image": meta.get("docker_image"), "code_commit": commit, "never_submitted": True}
    (out / "package_record.json").write_text(json.dumps(rec, indent=2, sort_keys=True) + "\n")
    return rec


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--nit", type=Path, required=True)
    ap.add_argument("--out", type=Path, required=True)
    a = ap.parse_args()
    rec = build(a.nit, a.out)
    print(json.dumps({k: v for k, v in rec.items() if k not in ("dataset_sources", "nit_manifest")}, indent=1))


if __name__ == "__main__":
    main()
