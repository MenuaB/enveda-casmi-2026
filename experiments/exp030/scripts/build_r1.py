"""EXP030 Part C 3.2 (built only if all five gates pass): R1 = the base after Rule N + our reranker stage before the external-library overlay + receipt D11.

    build_r1.py --base f0|n1|n1b --model DIR/model.json --out DIR

The base notebook is taken byte for byte from its package (F0: EXP029 package f0; N1 / N1b: EXP030 packages). Changes:
  * the header cell (EXP030 R1 description);
  * ONE stage cell right before the extlib overlay cell (after the v8 rank-1 rule and, when the base has it, N-1c + D10), wrapped under the fast-path switch like every
    driver cell (D6), holding: the module texts r1_features.py / r1_stage.py (+ n1c_audited.py / r1_network.py when the model uses the neighbour score) with their sha256,
    the model JSON with its sha256, and the stage, which fails closed (any error restores the incoming list and is written to the receipt);
  * the final receipt carries `reranker` and reads "degraded: reranker ..." when the stage did not run.
The arm label, the fixture dataset and every other cell stay the base's (so the fast-path proof and the fixture apply unchanged); the kernel id is exp030-r1.
In a fast commit the cell does not run (D6); in a full run without evidence files it records "skipped: no evidence files".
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
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(REPO / "experiments/exp025/scripts"))
import build_a0 as A  # noqa: E402

BASES = {"f0": Path("/mnt/weka/mbedrosian/data/enveda-casmi-2026/CASMI_Experiment_029/package/f0"),
         "n1": Path("/mnt/weka/mbedrosian/data/enveda-casmi-2026/CASMI_Experiment_030/package/n1"),
         "n1b": Path("/mnt/weka/mbedrosian/data/enveda-casmi-2026/CASMI_Experiment_030/package/n1b")}
FLAG = A.FLAG


def stage_cell(model: dict, model_sha: str, use_nbr: bool) -> str:
    mods = ["r1_features.py", "r1_stage.py"] + (["n1c_audited.py", "r1_network.py"] if use_nbr else [])
    src = {n: [(HERE / n).read_text(), hashlib.sha256((HERE / n).read_text().encode()).hexdigest()] for n in mods}
    body = json.dumps(model, sort_keys=True, separators=(",", ":"), default=float)
    assert hashlib.sha256(body.encode()).hexdigest() == model_sha
    return f"""# EXP030 D11: R1, our reranker of the chain's own candidates (model sha256 {model_sha[:16]}...), placed before the extlib overlay so a measured reference-spectrum
# match still takes rank 1. Fail closed: any error restores the incoming list and is written to exp030_r1_receipt.json. Module texts and the model are hash-checked.
EXP030_R1 = {{'status': 'not run', 'model_sha256': {model_sha!r}, 'use': {json.dumps(model['use'])!r}, 'kind': {model['kind']!r}, 'neighbour_score': {use_nbr!r}}}
_EXP030_R1_SRC = {src!r}
_EXP030_R1_MODEL = {body!r}
def _exp030_r1():
    import sys as _s, json as _j, hashlib as _h, time as _t, shutil as _sh, glob as _g
    _t0 = _t.time()
    _d = ROOT / 'exp030_r1'
    _d.mkdir(exist_ok=True)
    for _n, (_txt, _sha) in _EXP030_R1_SRC.items():
        assert _h.sha256(_txt.encode()).hexdigest() == _sha, 'EXP030 R1: module text differs: ' + _n
        (_d / _n).write_text(_txt)
    assert _h.sha256(_EXP030_R1_MODEL.encode()).hexdigest() == EXP030_R1['model_sha256'], 'EXP030 R1: model differs'
    if str(_d) not in _s.path:
        _s.path.insert(0, str(_d))
    import r1_features as _RF, r1_stage as _ST
    _m = _j.loads(_EXP030_R1_MODEL)
    _sp, _nfp, _ofp = ROOT / 'submission.csv', ROOT / 'neural_candidate_features.parquet', ROOT / 'outsider_neural_features.parquet'
    if not _nfp.is_file():
        EXP030_R1['status'] = 'skipped: no evidence files'
        return
    _sh.copyfile(_sp, ROOT / 'submission_pre_r1.csv')
    _sub = pd.read_csv(_sp, dtype=str, keep_default_na=False)
    _L1 = {{str(a): [x for x in b.split(';') if x] for a, b in zip(_sub.molecule_id, _sub.smiles)}}
    _te = pd.read_parquet(COMP / 'test.parquet')
    _pop = sorted(_g.glob(str(INPUT / '**' / 'pool_popularity.csv'), recursive=True))
    assert _pop, 'EXP030 R1: pool_popularity.csv not mounted'
    _nf = pd.read_parquet(_nfp)
    _of = pd.read_parquet(_ofp) if _ofp.is_file() else None
    _fr = pd.read_csv(ROOT / 'spectral_parallax_audit.csv') if (ROOT / 'spectral_parallax_audit.csv').is_file() else None
    _nbr = None
    if EXP030_R1['neighbour_score']:
        import n1c_audited as _NA, r1_network as _RN
        _p0 = ROOT / 'submission_pre_n1c.csv'
        _s0 = pd.read_csv(_p0 if _p0.is_file() else _sp, dtype=str, keep_default_na=False)
        _L0 = {{str(a): [x for x in b.split(';') if x] for a, b in zip(_s0.molecule_id, _s0.smiles)}}
        _E = _RN.edges_only(_L0, _te, sorted(_L0))
        _c = pd.concat([_nf[['molecule_id', 'smiles']]] + ([_of[['molecule_id', 'smiles']]] if _of is not None else []))
        _cands = _c.assign(m=_c.molecule_id.astype(str)).groupby('m').smiles.agg(lambda x: list(dict.fromkeys(x))).to_dict()
        _nbr = _RN.nbr_for({{k: list(dict.fromkeys(_cands.get(k, []) + _L0[k])) for k in _L0}}, _L0, _E, _NA.FP())
    _T = _RF.build_table(_L1, _nf, _of, _te, _RF.load_priors(_pop[0]), _fr, _nbr)
    _T.to_parquet(ROOT / 'exp030_r1_table.parquet', index=False)
    _X = _T[_m['features']].to_numpy(dtype=float)
    _sc = _ST.score(_m, _X)
    _idx = _T.groupby('molecule_id', sort=False).indices
    _sm, _ins, _lp = _T.smiles.to_numpy(), _T.inside.to_numpy(), _T.log_pos.to_numpy()
    _lib = _T.groupby('molecule_id', sort=False).library_max.first().to_dict()
    _out, _acted, _ch, _t1, _promo, _below = [], 0, 0, 0, 0, 0
    for _mid in _sub.molecule_id.astype(str):
        _ix = _idx.get(_mid)
        _inc = _L1[_mid]
        if _ix is None:
            _out.append(';'.join(_inc)); continue
        _lm = float(_lib.get(_mid, float('nan')))
        _g0 = _m['use'].get('gate')
        _below += int(_g0 is None or not (_lm == _lm and _lm >= _g0))
        _new, _a, _ = _ST.molecule_list(_sm[_ix], _ins[_ix], _lp[_ix], _sc[_ix], _lm, _inc, _m['use'])
        _acted += int(_a)
        _ch += int(_new != _inc[:25])
        _t1 += int(bool(_new) and bool(_inc) and _new[0] != _inc[0])
        _promo += sum(1 for x in _new if x not in set(_inc))
        _out.append(';'.join(_new))
    _sub['smiles'] = _out
    _sub.to_csv(_sp, index=False)
    EXP030_R1.update({{'status': 'ran', 'molecules': len(_sub), 'below_gate': _below, 'acted': _acted, 'lists_changed': _ch, 'rank1_changes': _t1,
                      'outsiders_promoted_into_25': _promo, 'rows': int(len(_T)), 'seconds': round(_t.time() - _t0, 1)}})
try:
    _exp030_r1()
except Exception:
    import traceback as _tb, shutil as _sh2
    _tb.print_exc()
    if (ROOT / 'submission_pre_r1.csv').is_file():
        _sh2.copyfile(ROOT / 'submission_pre_r1.csv', ROOT / 'submission.csv')
    EXP030_R1.update({{'status': 'exception', 'exception': _tb.format_exc()[-3000:]}})
    print('[r1] FAILED -> submission unchanged', flush=True)
json.dump(EXP030_R1, open(ROOT / 'exp030_r1_receipt.json', 'w'), indent=2, sort_keys=True, default=str)
print('EXP030 R1 receipt', {{k: v for k, v in EXP030_R1.items() if k != 'exception'}}, flush=True)
"""


def build(base: str, model_path: Path, out: Path) -> dict:
    if out.exists():
        raise SystemExit(f"refusing existing output {out}")
    shipped = json.loads(model_path.read_text())
    model, msha = shipped["model"], shipped["sha256"]
    use_nbr = any(f in ("nbr", "z_nbr") for f in model["features"])
    rec0 = json.loads((BASES[base] / "package_record.json").read_text())
    nbp = Path(rec0["notebook"])
    assert A.digest(nbp) == rec0["notebook_sha256"]
    nb = json.loads(nbp.read_text())
    cells = nb["cells"]
    ov = [i for i, c in enumerate(cells) if c["cell_type"] == "code" and A.src(c).startswith(f"if not {FLAG}:\n    EXP029_OVERLAY_COUNTS = {{}}")]
    assert len(ov) == 1
    wrapped = A.wrap_cell(stage_cell(model, msha, use_nbr))
    assert "exp025_cell" not in wrapped, "the stage must wrap without the exec fallback"
    cells.insert(ov[0], A.code_cell(wrapped))
    rc = [i for i, c in enumerate(cells) if c["cell_type"] == "code" and "write the machine-readable receipt" in A.src(c) and "'overlay': EXP029_OVERLAY_RECEIPT," in A.src(c)]
    assert len(rc) == 1
    body = A.src(cells[rc[0]])
    assert body.startswith(f"if not {FLAG}:\n")
    inner = "\n".join(l[4:] if l.startswith("    ") else l for l in body.split("\n", 1)[1].split("\n"))
    inner = A.replace_once(inner, "    'overlay': EXP029_OVERLAY_RECEIPT,\n", "    'overlay': EXP029_OVERLAY_RECEIPT,\n    'reranker': {k: v for k, v in EXP030_R1.items() if k != 'exception'} | {'exception': str(EXP030_R1.get('exception', ''))[-600:]},\n", "receipt reranker")
    inner = A.replace_once(inner, "json.dump(_receipt, open(ROOT / 'exp017_receipt.json', 'w')",
                           "if str(EXP030_R1.get('status')) != 'ran':\n    _receipt['status'] = 'degraded: reranker ' + str(EXP030_R1.get('status'))\njson.dump(_receipt, open(ROOT / 'exp017_receipt.json', 'w')", "receipt r1 status")
    cells[rc[0]] = A.code_cell(A.wrap_cell(inner))
    cells[0] = A.md_cell(f"# EXP030 R1: the base ({base.upper()}) + our reranker of the chain's own candidates (D11)\n\n"
                         f"Base notebook sha256 `{rec0['notebook_sha256']}`. One stage cell before the external-library overlay: a {model['kind']} model on the pipeline's own "
                         f"evidence columns (model sha256 `{msha}`), use {json.dumps(model['use'])}; fitted with nested identity-grouped cross-validation on labelled strata and "
                         "adopted through five fixed gates (EXP030 PLAN 3). Every other cell is the base's.\n\n---\n")
    kd = out / "kaggle"
    kd.mkdir(parents=True)
    nb["cells"] = cells
    p = kd / "exp030_r1.ipynb"
    p.write_text(json.dumps(nb, indent=1) + "\n")
    meta = json.loads((BASES[base] / "kaggle/kernel-metadata.json").read_text())
    meta.update({"id": f"{A.OWNER}/exp030-r1", "title": "EXP030 R1", "code_file": p.name})
    (kd / "kernel-metadata.json").write_text(json.dumps(meta, indent=2) + "\n")
    commit = subprocess.run(["git", "-C", str(REPO), "rev-parse", "--short", "HEAD"], capture_output=True, text=True).stdout.strip()
    rec = dict(rec0)
    rec.update({"experiment": "EXP030", "arm_label_kept": rec0["arm"], "base": base, "base_notebook_sha256": rec0["notebook_sha256"], "notebook": str(p), "notebook_sha256": A.digest(p),
                "kernel": meta["id"], "kernel_metadata_sha256": A.digest(kd / "kernel-metadata.json"), "cells": len(cells), "r1_cell_index": ov[0], "receipt_cell_index": rc[0],
                "model_sha256": msha, "model_kind": model["kind"], "model_use": model["use"], "neighbour_score": use_nbr, "code_commit": commit,
                "deviations": list(rec0.get("deviations", [])) + ["D11"]})
    (out / "package_record.json").write_text(json.dumps(rec, indent=2, sort_keys=True) + "\n")
    shutil.copyfile(model_path, out / "model.json")
    return rec


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--base", choices=sorted(BASES), required=True)
    ap.add_argument("--model", type=Path, required=True)
    ap.add_argument("--out", type=Path, required=True)
    a = ap.parse_args()
    rec = build(a.base, a.model, a.out)
    print(json.dumps({k: v for k, v in rec.items() if k != "dataset_sources"}, indent=1, default=str))


if __name__ == "__main__":
    main()
