"""EXP019 A2: observation-only forward-model stage on a finished instrumented run (G1i or P).

Scores every candidate any replay variant can put in a fused list -- the 60-long base list, the PubChem list, engine 2's top 40 (all read from the
run's pre-rerank dump) -- with the three frozen forward models, using the packaged runners UNCHANGED:
  ice     ICEBERG, molecule level (mean over the molecule's [M+H]+/[M+Na]+ positive spectra), as the pipeline computes it
  gl      frozen GLACIER, one runner item per SPECTRUM ([M+H]+/[M+Na]+ positive): the item's single-spectrum mean is that spectrum's score
  mirror  the EXP016 Mirror, one runner item per SPECTRUM, adducts the Mirror was trained on (--adducts trained, both polarities)
Per-spectrum items are what lets the replay route GLACIER and Mirror per spectrum (U1) and average over any subset of spectra without a new GPU run.
The pipeline's own scoring is untouched; nothing here is read by a pipeline stage.

    python obs_forward.py --run RUN --bench BENCH_DIR --model {ice,gl,mirror} --out OUT.json [--limit N] [--budget S]
Run with the system python 3.12 (the notebook's), on one GPU, after the notebook has finished (the run's ice_site is reused).
"""

from __future__ import annotations

import argparse
import json
import pickle
import sys
import time
from pathlib import Path

import pandas as pd

D14 = Path("/mnt/weka/mbedrosian/data/enveda-casmi-2026/CASMI_Experiment_014/inputs/full")
ICE_PKG = D14 / "casmi26-iceberg"
GL_PKG = D14 / "casmi26-glacier"
MIRROR_PKG = Path("/mnt/weka/mbedrosian/data/enveda-casmi-2026/CASMI_Experiment_017/mirror_pkg/exp017-mirror-v1")
sys.path.insert(0, str(ICE_PKG))
sys.path.insert(0, str(GL_PKG))
import fuse as ice_fuse  # noqa: E402
import gl_fuse  # noqa: E402

MIRROR_ADDUCTS = {"[M+Cl]-", "[M+H]+", "[M+K]+", "[M+NH4]+", "[M+Na]+", "[M-H2O+H]+", "[M-H]-", "[M]+"}
GL_COVERED = {"[M+H]+", "[M+Na]+"}


def superset(dump: dict) -> dict:
    """mid -> ordered unique SMILES: base top-60, PubChem list, engine 2 top-40."""
    out = {}
    base, pc, eng = dump["BASE_PRE"], dump["PC_PRE"], dump["ENG"]
    for m in base:
        s = list(base[m][0][:60])
        p = pc.get(m) if isinstance(pc, dict) else None
        if p and p.get("pc"):
            s += list(p["pc"])
        e = eng.get(str(m)) or eng.get(m)
        if e and e.get("smiles"):
            s += list(e["smiles"][:40])
        out[str(m)] = list(dict.fromkeys(str(x) for x in s))
    return out


def spectrum_items(te: pd.DataFrame, cands: dict, adducts: set, positive_only: bool) -> list:
    """One runner item per (molecule, spectrum): mid = '<molecule_id>|<spectrum_id>', one spectrum, the molecule's full candidate list."""
    items = []
    g = lambda r, k: getattr(r, k, None)  # noqa: E731
    for r in te.itertuples(index=False):
        mid = str(r.molecule_id)
        if mid not in cands:
            continue
        ad = ice_fuse._str(g(r, "adduct"))
        mode = ice_fuse._str(g(r, "ionization_mode"))
        if ad not in adducts or (positive_only and mode != "positive"):
            continue
        sp = dict(mz=ice_fuse._flist(r.ms2_mzs) or [], it=ice_fuse._flist(r.ms2_normalized_intensities) or [], prec=float(r.precursor_mz), adduct=ad,
                  mode=mode, instrument=ice_fuse._str(g(r, "instrument_type")), ce_ev=ice_fuse._flist(g(r, "collision_energy_ev")),
                  ce_orig=ice_fuse._str(g(r, "collision_energy_orig")), ce_units=ice_fuse._str(g(r, "collision_energy_orig_units")))
        items.append(dict(mid=f"{mid}|{r.spectrum_id}", spectra=[sp], cands=list(cands[mid])))
    return items


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--run", type=Path, required=True, help="the run dir (its ice_site is reused; its pre-rerank dump gives the superset)")
    ap.add_argument("--bench", type=Path, required=True)
    ap.add_argument("--model", choices=("ice", "gl", "mirror"), required=True)
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("--limit", type=int, default=0, help="smoke test: first N molecules only")
    ap.add_argument("--budget", type=float, default=3 * 3600.0)
    ap.add_argument("--device", default="cuda", help="cuda | cpu (cpu only for smoke tests)")
    ap.add_argument("--cands", default=None, help="JSON {molecule_id: [smiles]}: score exactly these candidates instead of the run's superset (U2 deep tail)")
    a = ap.parse_args()
    te = pd.read_parquet(a.bench / "test.parquet")
    if a.cands:  # U2: an explicit {molecule_id: [smiles]} (the deep PubChem tail), no dump needed
        cands = {str(m): list(v) for m, v in json.loads(Path(a.cands).read_text()).items() if v}
    else:
        cands = superset(pickle.load(open(a.run / "exp018_pre_dump.pkl", "rb")))
    if a.limit:  # smoke test: the first N molecules that have a spectrum every model covers ([M+H]+ / [M+Na]+, positive)
        covered = set(te[(te.ionization_mode == "positive") & te.adduct.isin(GL_COVERED)].molecule_id.astype(str))
        keep = [m for m in cands if m in covered][: a.limit]
        cands = {m: cands[m] for m in keep}
    te = te[te.molecule_id.astype(str).isin(cands)]
    if a.model == "ice" and not a.cands:
        # ICEBERG only enters a z-score inside a same-formula group of >= 2 members, and every variant's fused list is drawn from this union, so a union
        # singleton can never be re-ranked by any variant: skip it (GLACIER / Mirror keep the full union: U2 needs their absolute scores).
        from rdkit import Chem
        from rdkit.Chem.rdMolDescriptors import CalcMolFormula

        def formula(smi):
            try:
                return CalcMolFormula(Chem.MolFromSmiles(smi))
            except Exception:
                return smi
        before = sum(len(v) for v in cands.values())
        kept = {}
        for m, smis in cands.items():
            forms = {x: formula(x) for x in smis}
            count = {}
            for x in smis:
                count[forms[x]] = count.get(forms[x], 0) + 1
            kept[m] = [x for x in smis if count[forms[x]] >= 2]
        cands = {m: v for m, v in kept.items() if v}
        print(f"ICE union filter: {before} -> {sum(len(v) for v in cands.values())} candidates (same-formula groups of >= 2)", flush=True)
    work = a.out.parent / f"work_{a.model}"
    site = str(a.run / "ice_site")
    t0 = time.time()
    if a.model == "ice":
        items = ice_fuse.build_ice_input(te, cands, covered_only=True)
        scores = ice_fuse.run_ice(str(ICE_PKG), items, workdir=str(work), device=a.device, budget_s=a.budget, site=site)
        meta_f = work / "ice_out.json.meta.json"
    elif a.model == "gl":
        items = spectrum_items(te, cands, GL_COVERED, positive_only=True)
        scores = gl_fuse.run_gl(str(GL_PKG), items, workdir=str(work), device=a.device, budget_s=a.budget, site=site, wheels=str(ICE_PKG / "wheels"))
        meta_f = work / "gl_out.json.meta.json"
    else:
        items = spectrum_items(te, cands, MIRROR_ADDUCTS, positive_only=False)
        scores = gl_fuse.run_gl(str(MIRROR_PKG), items, workdir=str(work), device=a.device, budget_s=a.budget, site=site, wheels=str(ICE_PKG / "wheels"),
                                extra_args=["--adducts", "trained"])
        meta_f = work / "gl_out.json.meta.json"
    meta = json.loads(meta_f.read_text()) if meta_f.exists() else {}
    attempted = sum(len(it["cands"]) for it in items if it["spectra"])  # an item without a covered spectrum is never attempted
    done = sum(v is not None for row in scores.values() if isinstance(row, dict) for v in row.values())
    rec = {"model": a.model, "run": str(a.run), "molecules": len(cands), "items": len(items), "attempted_candidates": attempted, "non_null_scores": done,
           "candidates_total": sum(len(v) for v in cands.values()), "ice_union_filter": a.model == "ice" and not a.cands, "seconds": round(time.time() - t0, 1), "meta": {k: meta.get(k) for k in (
               "status", "n_mols", "n_mols_covered", "n_mols_scored", "n_cands", "n_scored", "seconds", "pred_per_s", "device", "rdkit", "max_mem_gb", "errors")}}
    if meta.get("status") != "ok" or (attempted and done == 0):
        print("UNHEALTHY forward stage", json.dumps(rec, default=str)[:2000], file=sys.stderr)
        a.out.parent.mkdir(parents=True, exist_ok=True)
        a.out.with_suffix(".failed.json").write_text(json.dumps(rec, default=str))
        return 2
    a.out.parent.mkdir(parents=True, exist_ok=True)
    tmp = a.out.with_suffix(".tmp")
    tmp.write_text(json.dumps({"receipt": rec, "scores": scores}))
    tmp.replace(a.out)
    print(json.dumps(rec, default=str, indent=1))
    return 0


if __name__ == "__main__":
    sys.exit(main())
