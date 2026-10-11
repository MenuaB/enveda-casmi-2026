"""EXP018: forward-model smoke test on a stratified SHADOW subset, generic decoys only (no labels, no pipeline output).

Checks that the ICEBERG, frozen GLACIER and Mirror runners accept SHADOW's instruments, polarities and adducts before
the multi-hour rehearsals start. Run with the EXP017 local interpreter on a GPU node."""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import sys
import time
from pathlib import Path

import pandas as pd

D14 = Path("/mnt/weka/mbedrosian/data/enveda-casmi-2026/CASMI_Experiment_014/inputs/full")
D17 = Path("/mnt/weka/mbedrosian/data/enveda-casmi-2026/CASMI_Experiment_017")
GENERIC = ["CN1C=NC2=C1C(=O)N(C(=O)N2C)C", "CC(=O)OC1=CC=CC=C1O", "CC(C)CC1=CC=C(C=C1)C(C)C(=O)O",
           "OC(=O)C1=CC=CC=C1O", "C1=CC=C2C(=C1)C=CC=C2", "CCO"]


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--test", type=Path, required=True)
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("--n", type=int, default=60)
    a = ap.parse_args()
    out = a.out.resolve()
    out.mkdir(parents=True, exist_ok=True)
    ice_pkg, gl_pkg, mirror = D14 / "casmi26-iceberg", D14 / "casmi26-glacier", D17 / "mirror_pkg/exp017-mirror-v1"
    sys.path[:0] = [str(ice_pkg), str(gl_pkg)]
    import fuse as ice_fuse
    import gl_fuse

    te = pd.read_parquet(a.test)
    # stratified pick: every (instrument, polarity, adduct) cell gets molecules, then fill by hash
    first = te.drop_duplicates("molecule_id")
    cell = te.groupby("molecule_id").apply(lambda g: (g.instrument_type.iloc[0], g.ionization_mode.iloc[0], g.adduct.iloc[0]), include_groups=False)
    picks = []
    for _, mids in cell.groupby(cell).groups.items():
        picks += sorted(mids, key=lambda m: hashlib.sha256(m.encode()).hexdigest())[:3]
    rest = sorted(set(first.molecule_id) - set(picks), key=lambda m: hashlib.sha256(m.encode()).hexdigest())
    picks = (picks + rest)[: a.n]
    sub = te[te.molecule_id.isin(picks)].copy()
    print("smoke molecules", len(picks), "spectra", len(sub), "cells", len(set(cell[picks])), flush=True)
    items = ice_fuse.build_ice_input(sub, {m: list(GENERIC) for m in picks}, covered_only=False)
    site = out / "ice_site"
    if not site.exists():
        site.symlink_to((D17 / "runs/f1_bootstrap_full/ice_site").resolve(), target_is_directory=True)
    result = {"molecules": len(picks), "spectra": int(len(sub))}
    t0 = time.time()
    ice = ice_fuse.run_ice(str(ice_pkg), items, workdir=str(out / "ice_work"), device="cuda", budget_s=900, site=str(site))
    result["iceberg"] = {"meta": json.load(open(out / "ice_work/ice_out.json.meta.json")), "nonnull_molecules": sum(any(v is not None for v in r.values()) for r in ice.values()), "s": round(time.time() - t0)}
    t0 = time.time()
    hp = [dict(it, spectra=[s for s in it["spectra"] if s.get("adduct") == "[M+H]+"]) for it in items]
    hp = [it for it in hp if it["spectra"]]
    gl = gl_fuse.run_gl(str(gl_pkg), hp, workdir=str(out / "gl_work"), device="cuda", budget_s=900, site=str(site), wheels=str(ice_pkg / "wheels"))
    result["glacier_hplus"] = {"meta": json.load(open(out / "gl_work/gl_out.json.meta.json")), "items": len(hp), "nonnull_molecules": sum(any(v is not None for v in r.values()) for r in gl.values()), "s": round(time.time() - t0)}
    t0 = time.time()
    trained = set(["[M+Cl]-", "[M+H]+", "[M+K]+", "[M+NH4]+", "[M+Na]+", "[M-H2O+H]+", "[M-H]-", "[M]+"])
    mi = [dict(it, spectra=[s for s in it["spectra"] if s.get("adduct") in trained]) for it in items]
    mi = [it for it in mi if it["spectra"]]
    mr = gl_fuse.run_gl(str(mirror), mi, workdir=str(out / "mirror_work"), device="cuda", budget_s=900, site=str(site), wheels=str(ice_pkg / "wheels"), extra_args=["--adducts", "trained"])
    result["mirror"] = {"meta": json.load(open(out / "mirror_work/gl_out.json.meta.json")), "items": len(mi), "nonnull_molecules": sum(any(v is not None for v in r.values()) for r in mr.values()), "s": round(time.time() - t0)}
    (out / "forward_smoke.json").write_text(json.dumps(result, indent=2, default=str) + "\n")
    brief = {k: (v if not isinstance(v, dict) else {kk: vv for kk, vv in v.items() if kk != "meta"}) for k, v in result.items()}
    for k in ("iceberg", "glacier_hplus", "mirror"):
        m = result[k]["meta"]
        brief[k]["status"], brief[k]["errors"], brief[k]["n_mols_scored"] = m.get("status"), (m.get("errors") or [])[:3], m.get("n_mols_scored")
    print(json.dumps(brief, indent=2, default=str))


if __name__ == "__main__":
    main()
