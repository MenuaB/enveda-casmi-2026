"""EXP028 E(e): Mirror re-ranking of the pooled generator candidates (DECISIONS 27e).

    # 1. score: Mirror score for the top 50 pooled candidates of every molecule (needs torch + the Mirror package; CPU or GPU)
    rerank_mirror.py --cands DIR/cands_0.jsonl --set g_hold --out DIR/mirror [--device cuda] [--python PY --site SITE --wheels WHEELS | --site none]
    # 2. combine: score = z(frequency) + w * z(Mirror), one re-ranked cands_<shard>.jsonl per weight, each directory readable by gen/score.py
    rerank_mirror.py --combine 0 0.5 1 2 --mirror-in DIR/mirror --out DIR/rerank        ->  DIR/rerank/w0.5/cands_0.jsonl ...   (score.py --cands DIR/rerank/w0.5)

`combine(cands, w)` is a pure function (numpy only; importing this file needs neither pandas nor torch). Labels are never read here.
Only the evaluation set's spectra and the candidates enter the Mirror: it is a spectrum -> candidate scorer (EXP016 Mirror = MassSpecGym GLACIER fine-tuned on fold != 0).

Mirror inference path = the EXP020 `exp020-mirror-v2/gl_runner.py` subprocess (the path mf_stage.py / gen_stage.py of EXP023 use; genlib.py holds only the z-score combiner):
per (molecule, spectrum) one runner item, score of a candidate = mean entropy similarity (0.02 Da) between the Mirror-predicted and the observed spectrum, aggregated over
the molecule's selected spectra by `--agg` (mean by default, EXP023's choice). Spectra are selected exactly as gen/evaluate.py selects them: MIST-supported positive ions,
adduct priority then file order, at most `--max-spectra` (4). A spectrum whose adduct the Mirror cannot encode is ignored by the runner; a candidate without any Mirror score
gets None (contributes 0 in `combine`).

Output record of step 1 (`cands_mirror_<shard>.jsonl`, one line per molecule): the evaluate.py record unchanged, except that `cands` rows of the top `top_n` get a sixth element,
the Mirror score (float or None; None beyond top_n), plus `mirror` = {status, top_n, agg, spectra (selected ids), spectra_scored, per_spectrum {id: [score|None] aligned with cands[:top_n]},
n_scored, coverage}. score.py reads only c[0] and c[1] of a row, so the file is directly scorable (the same order as the generator's, i.e. w = 0).
Fails closed (non-zero exit, output and receipt still written) when the runner errors, falls back from CUDA to CPU, or returns nothing for a group that had supported spectra;
`--allow-partial` turns that into warnings.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import math
import os
import subprocess
import sys
import time
from pathlib import Path

import numpy as np

DATA = Path("/mnt/weka/mbedrosian/data/enveda-casmi-2026")
D28 = DATA / "CASMI_Experiment_028"
MIRROR_PKG = DATA / "CASMI_Experiment_020/mirror_pkg/exp020-mirror-v2"
WHEELS = DATA / "CASMI_Experiment_014/inputs/full/casmi26-iceberg/wheels"
SITE = D28 / "mirror/ice_site"                       # copy of the EXP019 offline site (rdkit 2025.3.6 cp312 + pytorch_lightning + einops + torchmetrics); Python 3.12 only
# Interpreter of the Mirror runner subprocess: the EXP020 / EXP023 reference environment (Python 3.12.3, torch 2.11, numpy 2.5, PyYAML, numba). The EXP015 harness venv lacks PyYAML (pytorch_lightning
# fails to import) and the EXP028 FRIGID venv (Python 3.10, torch 2.6.0, numpy 1.26.4) loads the Mirror but its scores differ from the reference by up to .17 (EXP028 test, see the report).
REFERENCE_PYTHON = "/home/mbedrosian/code/enveda-casmi-2026/CASMI_Experiment_001/.uv-analogue/bin/python"
TOP_N = 50
FORBIDDEN_SETS = ("g_abs", "g_npx", "g_msg")         # never read before the one deferred read (DECISIONS 27a)

# gen/evaluate.py's spectrum selection, without importing mist / torch: S.ion_name(adduct) is not None  <=>  mist.utils.standardize_adduct accepts it
MIST_ADDUCT_NAMES = {"[M+H]+", "[M+Na]+", "[M+K]+", "[M-H2O+H]+", "[M+H3N+H]+", "[M]+", "[M-H4O2+H]+", "[M+NH4]+", "M+H", "M+Na", "M+H-H2O", "M-H2O+H", "M+NH4", "M-2H2O+H", "[M-2H2O+H]+"}
MIRROR_TRAINED = {"[M+H]+", "[M+Na]+", "[M+K]+", "[M+NH4]+", "[M-H2O+H]+", "[M]+", "[M-H]-", "[M+Cl]-"}     # runner TRAINED_ADDUCTS (the ones with EXP016 fine-tune data)
ADDUCT_PRIORITY = {"[M+H]+": 0, "[M+NH4]+": 1, "[M+Na]+": 3, "[M-H2O+H]+": 4, "[M+K]+": 5, "[M]+": 7, "[M-2H2O+H]+": 8}   # gen_lib.ADDUCT_PRIORITY (fillna 9)


# ------------------------------------------------------------------------------------------------------------------------------------------ combine
def _num(v) -> float:
    try:
        f = float(v)
    except (TypeError, ValueError):
        return float("nan")
    return f if math.isfinite(f) else float("nan")


def _z(x) -> np.ndarray:
    """z-score over the finite entries; a missing (non-finite) entry and a constant column give 0."""
    x = np.asarray(x, np.float64)
    ok = np.isfinite(x)
    out = np.zeros(len(x))
    if ok.sum() >= 2:
        sd = x[ok].std()
        if sd > 1e-12:
            out[ok] = (x[ok] - x[ok].mean()) / sd
    return out


def combine(cands, w, mirror=None, top_n: int = TOP_N, keep_mirror: bool = False) -> list:
    """Re-rank the first `top_n` pooled candidates of one molecule by  z(frequency) + w * z(Mirror).

    cands: rows [smiles, key, freq, hyp, pos(, mirror)] in the pooled order of gen_lib.pool_rank (frequency desc, hypothesis rank, position, smiles). The Mirror score is the sixth
           element of a row, or the parallel list/array `mirror` when given (it wins); None / NaN = missing.
    z is over the candidates being re-ranked (the first `top_n`), separately for frequency and Mirror; a missing Mirror score contributes 0 (never a fill-in value);
    all scores missing, or w = 0, gives the pooled order back. Ties keep the original pooled order. Rows after `top_n` follow unchanged.
    Returns the new list of rows, five fields each ([smiles, key, freq, hyp, pos], what evaluate.py writes and score.py reads); `keep_mirror=True` keeps the sixth field.
    """
    rows = [list(r) for r in cands]
    n = len(rows)
    if n == 0:
        return []
    m = n if not top_n else min(n, int(top_n))
    head, tail = rows[:m], rows[m:]
    freq = np.array([_num(r[2]) for r in head])
    if mirror is None:
        mir = np.array([_num(r[5]) if len(r) > 5 else float("nan") for r in head])
    else:
        mv = [_num(v) for v in list(mirror)[:m]]
        mir = np.array(mv + [float("nan")] * (m - len(mv)))
    score = _z(freq) + float(w) * _z(mir)
    order = np.argsort(-np.round(score, 12), kind="stable")
    out = [head[i] for i in order] + tail
    if keep_mirror:
        return [r + [None] * (6 - len(r)) if len(r) < 6 else r for r in out]
    return [r[:5] for r in out]


def rerank_record(rec: dict, w: float, top_n: int = TOP_N) -> dict:
    """The evaluate.py record with `cands` re-ranked (scorable by gen/score.py); the Mirror block is dropped."""
    out = {k: v for k, v in rec.items() if k != "mirror"}
    out["cands"] = combine(rec.get("cands") or [], w, top_n=top_n)
    out["rerank"] = {"w": w, "top_n": top_n, "mirror_status": (rec.get("mirror") or {}).get("status")}
    return out


# ------------------------------------------------------------------------------------------------------------------------------------------ spectra
def _list_or_none(v):
    if v is None:
        return None
    try:
        a = np.atleast_1d(np.asarray(v, dtype=float))
    except (TypeError, ValueError):
        return None
    return [float(x) for x in a]


def select_spectra(te_mol, max_spectra: int = 4):
    """Rows of one molecule's spectra as gen/evaluate.py picks them: MIST-supported positive ions, adduct priority then file order, at most `max_spectra`."""
    rows = te_mol[[str(a).replace(" ", "") in MIST_ADDUCT_NAMES for a in te_mol.adduct]].copy()
    rows["_pri"] = rows.adduct.map(ADDUCT_PRIORITY).fillna(9)
    rows["_ord"] = np.arange(len(rows))
    return rows.sort_values(["_pri", "_ord"], kind="mergesort").head(max_spectra)


def runner_spectrum(r) -> dict:
    return dict(mz=[float(x) for x in r.ms2_mzs], it=[float(x) for x in r.ms2_normalized_intensities], prec=float(r.precursor_mz), adduct=r.adduct, mode=r.ionization_mode,
                instrument=r.instrument_type, ce_ev=_list_or_none(r.collision_energy_ev), ce_orig=r.collision_energy_orig, ce_units=r.collision_energy_orig_units)


def build_items(recs: list, by_mol: dict, top_n: int, max_spectra: int):
    """One runner item per (molecule, selected spectrum); by_mol = {molecule_id: that molecule's spectra rows}. Returns (items, sel) with sel[mid] = [(item_mid, spectrum_id, adduct)]."""
    items, sel = [], {}
    for rec in recs:
        mid = rec["mid"]
        if rec.get("status") != "ok" or not rec.get("cands") or mid not in by_mol:
            continue
        cands = [r[0] for r in rec["cands"][:top_n]]
        used = set()
        for r in select_spectra(by_mol[mid], max_spectra).itertuples(index=False):
            sid = str(r.spectrum_id)
            imid = f"{mid}|{sid}"
            k = 1
            while imid in used:
                k += 1
                imid = f"{mid}|{sid}#{k}"
            used.add(imid)
            items.append(dict(mid=imid, spectra=[runner_spectrum(r)], cands=cands))
            sel.setdefault(mid, []).append((imid, sid, str(r.adduct)))
    return items, sel


# ------------------------------------------------------------------------------------------------------------------------------------------ runner
def run_runner(items: list, work: Path, a, budget_s: float = 0.0):
    work.mkdir(parents=True, exist_ok=True)
    fin, fout = work / "in.json", work / "out.json"
    fin.write_text(json.dumps(items))
    for f in (fout, Path(str(fout) + ".meta.json")):
        if f.exists():
            f.unlink()
    pkg = Path(a.pkg)
    cmd = [a.python, str(pkg / "gl_runner.py"), str(pkg), str(fin), str(fout), "--device", a.device, "--site", a.site, "--adducts", a.adducts, "--quiet", "--workers", str(a.workers),
           "--bs", str(a.bs)]
    if a.site.lower() != "none" and a.wheels:
        cmd += ["--wheels", a.wheels]
    if a.threads:
        cmd += ["--threads", str(a.threads)]
    if budget_s > 0:
        cmd += ["--budget", str(max(30.0, budget_s))]
    if a.ckpt:
        cmd += ["--ckpt", a.ckpt]
    env = dict(os.environ, PYTHONDONTWRITEBYTECODE="1")
    try:
        r = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, env=env, timeout=(budget_s + 600) if budget_s > 0 else None)
        tail = r.stdout[-1500:]
    except subprocess.TimeoutExpired as e:
        tail = "TIMEOUT " + str(e.stdout or "")[-800:]
    mp = Path(str(fout) + ".meta.json")
    meta = json.loads(mp.read_text()) if mp.exists() else {}
    out = json.loads(fout.read_text()) if fout.exists() else {}
    return out, meta, tail


def sha256(path, block=1 << 22) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for b in iter(lambda: f.read(block), b""):
            h.update(b)
    return h.hexdigest()


# ------------------------------------------------------------------------------------------------------------------------------------------ scoring one shard
def score_shard(path: Path, by_mol: dict, a, out_dir: Path) -> dict:
    shard = path.stem[len("cands_"):]
    recs = [json.loads(l) for l in path.read_text().splitlines() if l.strip()]
    if a.max_molecules:
        recs = recs[:a.max_molecules]
    out_path = out_dir / f"cands_mirror_{shard}.jsonl"
    done = set()
    if out_path.exists():
        done = {json.loads(l)["mid"] for l in out_path.read_text().splitlines() if l.strip()}
    todo = [r for r in recs if r["mid"] not in done]
    rc = dict(shard=shard, source=str(path), molecules=len(recs), resumed=len(done), python=a.python, device_requested=a.device, top_n=a.top_n, max_spectra=a.max_spectra, agg=a.agg,
              adducts=a.adducts, groups=[], molecules_scored=0, molecules_no_candidates=0, molecules_no_spectrum=0, molecules_all_null=0, problems=[], started_utc=time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()))
    t0 = time.time()
    with open(out_path, "a") as fo:
        for gi in range(0, len(todo), a.group):
            grp = todo[gi:gi + a.group]
            items, sel = build_items(grp, by_mol, a.top_n, a.max_spectra)
            scores, meta, tail = ({}, {"status": "no_items"}, "") if not items else run_runner(items, out_dir / f"work_{shard}", a, (a.budget_s - (time.time() - t0)) if a.budget_s else 0.0)
            g = {"molecules": len(grp), "items": len(items), "status": meta.get("status"), "device": meta.get("device"), "rdkit": meta.get("rdkit"), "torch": meta.get("torch"),
                 "n_pred": meta.get("n_pred"), "pred_per_s": meta.get("pred_per_s"), "seconds": meta.get("seconds"), "unsupported_adducts": meta.get("unsupported_adducts"),
                 "by_adduct": {k: {x: v.get(x) for x in ("n_spectra", "n_cands_scored")} for k, v in (meta.get("by_adduct") or {}).items()}, "errors": (meta.get("errors") or [])[:3]}
            rc["groups"].append(g)
            if items and meta.get("status") not in ("ok",):
                rc["problems"].append(f"runner status {meta.get('status')}: {(tail or ' | '.join(str(e)[-400:] for e in (meta.get('errors') or [])[-1:]))[-400:]}")
            if items and a.device.startswith("cuda") and meta.get("device") and not str(meta["device"]).startswith("cuda"):
                rc["problems"].append(f"CUDA requested but the runner used {meta['device']}")
            n_group_scored = n_group_expected = 0
            for rec in grp:
                mid = rec["mid"]
                top = (rec.get("cands") or [])[:a.top_n]
                sp = sel.get(mid, [])
                per = {}
                for imid, sid, _ad in sp:
                    row = scores.get(imid) or {}
                    per[sid] = [None if row.get(r[0]) is None else float(row[r[0]]) for r in top]
                agg = []
                for j in range(len(top)):
                    v = [per[sid][j] for _, sid, _ad in sp if per[sid][j] is not None]
                    agg.append(None if not v else float(np.mean(v) if a.agg == "mean" else np.max(v)))
                n_sc = sum(x is not None for x in agg)
                n_group_expected += int(any(ad in MIRROR_TRAINED for _, _, ad in sp))
                if rec.get("status") != "ok" or not rec.get("cands"):
                    status = "no_candidates"
                    rc["molecules_no_candidates"] += 1
                elif not sp:
                    status = "no_spectrum_selected"           # no MIST-supported spectrum in the evaluation set for this molecule
                    rc["molecules_no_spectrum"] += 1
                elif n_sc == 0:
                    status = "all_null"
                    rc["molecules_all_null"] += 1
                else:
                    status = "ok"
                    rc["molecules_scored"] += 1
                    n_group_scored += 1
                out = dict(rec)
                out["cands"] = [list(r[:5]) + [agg[i] if i < len(agg) else None] for i, r in enumerate(rec.get("cands") or [])]
                runs_sp = {str(x) for m in (rec.get("runs") or []) for x in (m.get("spectra") or [m.get("spectrum")]) if x not in (None, "mean")}   # `--fusion mean` runs list `spectra`
                out["mirror"] = dict(status=status, top_n=a.top_n, agg=a.agg, spectra=[sid for _, sid, _ad in sp], spectra_scored=[sid for _, sid, _ad in sp if any(x is not None for x in per[sid])],
                                     per_spectrum=per, n_scored=n_sc, coverage=round(n_sc / len(top), 4) if top else 0.0,
                                     runs_spectra_not_in_selection=sorted(runs_sp - {sid for _, sid, _ad in sp}))
                # a failed / budget-stopped runner call must not leave all-null records that a resume would trust: unreached molecules are not written (they are retried)
                runner_ok = (not items) or meta.get("status") == "ok"
                if runner_ok or n_sc > 0 or status in ("no_candidates", "no_spectrum_selected"):
                    fo.write(json.dumps(out, allow_nan=False) + "\n")
                else:
                    rc.setdefault("not_written", []).append(mid)
            fo.flush()
            if n_group_expected and n_group_scored == 0:
                rc["problems"].append(f"group {gi // a.group}: {n_group_expected} molecules with a Mirror-supported spectrum, none got a Mirror score")
    rc.update(seconds=round(time.time() - t0, 1), output=str(out_path))
    return rc


# ------------------------------------------------------------------------------------------------------------------------------------------ CLI
def _guard(*names, allow: bool):
    for s in names:
        if s and not allow and any(f in str(s).lower() for f in FORBIDDEN_SETS):
            sys.exit(f"refused: '{s}' names a hidden-like set ({', '.join(FORBIDDEN_SETS)}); they are read once, by the deferred chain (DECISIONS 27a), with --allow-hidden-sets")


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--cands", help="cands_<shard>.jsonl written by gen/evaluate.py, or a directory holding them")
    ap.add_argument("--set", help="evaluation set under CASMI_Experiment_028/evalsets/<set>/test.parquet (spectra only)")
    ap.add_argument("--test", help="a test.parquet path instead of --set")
    ap.add_argument("--out", help="output directory (default <cands dir>/mirror; score.py's glob of the generator directory never sees it)")
    ap.add_argument("--top-n", type=int, default=TOP_N)
    ap.add_argument("--max-spectra", type=int, default=4, help="as evaluate.py --max-spectra")
    ap.add_argument("--agg", choices=("mean", "max"), default="mean")
    ap.add_argument("--group", type=int, default=100, help="molecules per runner call (resume granularity)")
    ap.add_argument("--max-molecules", type=int, default=0)
    ap.add_argument("--device", default="cuda")
    ap.add_argument("--python", default=REFERENCE_PYTHON,
                    help="interpreter of the runner subprocess (torch >= 2.11 + numpy 2 + PyYAML; numba optional). Default: the EXP020 / EXP023 reference environment; any python with pandas can run this CLI")
    ap.add_argument("--pkg", default=str(MIRROR_PKG))
    ap.add_argument("--site", default=str(SITE), help="offline site dir (rdkit 2025.3.6 cpXY + lightning / einops / torchmetrics) or 'none' = the interpreter's own packages")
    ap.add_argument("--wheels", default=str(WHEELS))
    ap.add_argument("--ckpt", default=None)
    ap.add_argument("--adducts", default="trained")
    ap.add_argument("--workers", type=int, default=4)
    ap.add_argument("--threads", type=int, default=0)
    ap.add_argument("--bs", type=int, default=32)
    ap.add_argument("--budget-s", type=float, default=0.0)
    ap.add_argument("--allow-partial", action="store_true", help="warn instead of exiting non-zero on runner errors / CPU fallback / all-null groups")
    ap.add_argument("--allow-hidden-sets", action="store_true")
    ap.add_argument("--combine", nargs="+", type=float, help="weights w: write re-ranked cands_<shard>.jsonl per w under --out/w<w>/ from --mirror-in")
    ap.add_argument("--mirror-in", help="directory with cands_mirror_<shard>.jsonl (with --combine)")
    a = ap.parse_args(argv)
    if not Path(a.python).exists():
        raise SystemExit(f"runner interpreter {a.python} not found: Mirror scores from another environment differ by up to .17 (DECISIONS 29); refusing to fall back")
    _guard(a.set, a.test, a.cands, a.mirror_in, a.out, allow=a.allow_hidden_sets)

    if a.combine:
        if not a.mirror_in or not a.out:
            sys.exit("--combine needs --mirror-in and --out")
        files = sorted(Path(a.mirror_in).glob("cands_mirror_*.jsonl"))
        if not files:
            sys.exit(f"no cands_mirror_*.jsonl in {a.mirror_in}")
        for w in a.combine:
            d = Path(a.out) / f"w{w:g}"
            d.mkdir(parents=True, exist_ok=True)
            for p in files:
                shard = p.stem[len("cands_mirror_"):]
                with open(d / f"cands_{shard}.jsonl", "w") as fo:
                    for l in p.read_text().splitlines():
                        if l.strip():
                            fo.write(json.dumps(rerank_record(json.loads(l), w, a.top_n), allow_nan=False) + "\n")
            print(f"w={w:g}: {len(files)} shard file(s) -> {d}   (score.py --set <set> --cands {d})")
        return 0

    if not a.cands or not (a.set or a.test):
        sys.exit("score mode needs --cands and --set or --test")
    import pandas as pd
    te_path = Path(a.test) if a.test else D28 / f"evalsets/{a.set}/test.parquet"
    cp = Path(a.cands)
    files = sorted(p for p in cp.glob("cands_*.jsonl") if not p.name.startswith("cands_mirror_")) if cp.is_dir() else [cp]
    if not files:
        sys.exit(f"no cands_<shard>.jsonl at {cp}")
    out_dir = Path(a.out) if a.out else (cp if cp.is_dir() else cp.parent) / "mirror"
    out_dir.mkdir(parents=True, exist_ok=True)
    te = pd.read_parquet(te_path, columns=["molecule_id", "spectrum_id", "ms2_mzs", "ms2_normalized_intensities", "adduct", "ionization_mode", "instrument_type", "precursor_mz",
                                           "collision_energy_orig", "collision_energy_ev", "collision_energy_orig_units"])
    te["molecule_id"] = te.molecule_id.astype(str)
    by_mol = {k: g for k, g in te.groupby("molecule_id", sort=False)}
    ckpt = Path(a.ckpt) if a.ckpt else Path(a.pkg) / "ckpt/mirror.pt"
    if not Path(a.pkg, "gl_runner.py").exists() or not ckpt.exists():
        sys.exit(f"Mirror package or checkpoint missing: {a.pkg} / {ckpt}")
    ck_sha = sha256(ckpt)
    problems = []
    for p in files:
        rc = score_shard(p, by_mol, a, out_dir)
        rc.update(test=str(te_path), pkg=a.pkg, ckpt=str(ckpt), ckpt_sha256=ck_sha, site=a.site)
        (out_dir / f"mirror_receipt_{rc['shard']}.json").write_text(json.dumps(rc, indent=1, default=str))
        print(json.dumps({k: rc[k] for k in ("shard", "molecules", "molecules_scored", "molecules_no_candidates", "molecules_no_spectrum", "molecules_all_null", "seconds", "problems")}, default=str))
        problems += rc["problems"]
    if problems:
        print("PROBLEMS:", *problems, sep="\n  ", file=sys.stderr)
        if not a.allow_partial:
            return 3
    return 0


if __name__ == "__main__":
    sys.exit(main())
