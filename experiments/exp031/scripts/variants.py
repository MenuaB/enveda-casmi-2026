"""EXP031 - fast hidden readings (user order 2026-11-17: use the five daily submissions on fast, simple ideas; the hidden set judges an idea, no local proxy gate).

One variant = the N1b notebook (EXP030 package n1b, public .492) with declared text edits in named cells and / or the EXP030 reranker stage (build_r1.py) with a
chosen `use`. Mounts, fixture dataset (exp030-fixture-n1b), guard, fast-path switch and arm label are N1b's, byte for byte, so the checks that protect a submission
slot (48-molecule replay, fast-path proof) run on every variant with N1b's inputs.

    variants.py --list
    variants.py --name ov70      -> CASMI_Experiment_031/package/ov70/{kaggle/exp031_ov70.ipynb, kaggle/kernel-metadata.json, package_record.json}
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
sys.path.insert(0, str(REPO / "experiments/exp030/scripts"))
import build_a0 as A      # noqa: E402
import build_r1 as BR     # noqa: E402

D30 = Path("/mnt/weka/mbedrosian/data/enveda-casmi-2026/CASMI_Experiment_030")
D31 = Path("/mnt/weka/mbedrosian/data/enveda-casmi-2026/CASMI_Experiment_031")
BASE = D30 / "package/n1b"
R1_MODEL = D30 / "r1_train/model.json"
FLAG = A.FLAG

# cell markers (a substring that exactly one code cell holds)
NET = "def _n1c(work='/kaggle/working', inp='/kaggle/input', LAM=0.35, TAU=0.6):"
OVL = "def _apex_extlib_overlay(work='/kaggle/working', inp='/kaggle/input'):"

OV3_HELPER_OLD = "        LIB_TAU = 0.90      # Protect queries already strong in pipeline library\n"
OV3_HELPER_NEW = OV3_HELPER_OLD + """        _ov3_k14 = {}
        def _ov3_key(s):   # EXP031 OV3: InChIKey14 of a SMILES (the string itself when RDKit cannot read it)
            if s not in _ov3_k14:
                try:
                    from rdkit import Chem as _C3
                    _m3 = _C3.MolFromSmiles(s)
                    _k3 = _C3.MolToInchiKey(_m3)[:14] if _m3 is not None else ''
                    _ov3_k14[s] = _k3 if _k3 else s
                except Exception:
                    _ov3_k14[s] = s
            return _ov3_k14[s]
"""
OV3_INIT_OLD = "                best_match = (0.0, 0, None)  # (cosine, n_peaks, smi)\n"
OV3_INIT_NEW = OV3_INIT_OLD + "                _ov3 = {}   # EXP031 OV3: best cosine per library structure that passes TAU and K_PEAKS\n"
OV3_LOOP_OLD = "                            best_match = (cos, n_matched, ref[5])\n"
OV3_LOOP_NEW = OV3_LOOP_OLD + ("                        if n_matched >= K_PEAKS and cos >= TAU and cos > _ov3.get(ref[5], 0.0):\n"
                               "                            _ov3[ref[5]] = cos   # EXP031 OV3\n")
OV3_PROMO_OLD = ("                        new_smis = ([match_smi] + smis)[:25]\n"
                 "                        promoted_count += 1\n")
OV3_PROMO_NEW = OV3_PROMO_OLD + """                    # EXP031 OV3: the next two library structures (cosine >= TAU, >= K_PEAKS peaks, distinct by InChIKey14) take ranks 2 and 3
                    _seen3 = {_ov3_key(match_smi)}; _extra3 = []
                    for _s3, _c3 in sorted(_ov3.items(), key=lambda kv: -kv[1]):
                        _k3 = _ov3_key(_s3)
                        if _k3 in _seen3:
                            continue
                        _seen3.add(_k3); _extra3.append(_s3)
                        if len(_extra3) == 2:
                            break
                    if _extra3:
                        _ek3 = {_ov3_key(s) for s in _extra3}
                        new_smis = ([new_smis[0]] + _extra3 + [s for s in new_smis[1:] if _ov3_key(s) not in _ek3])[:25]
                        EXP029_OVERLAY_COUNTS['ov3_molecules'] = EXP029_OVERLAY_COUNTS.get('ov3_molecules', 0) + 1
                        EXP029_OVERLAY_COUNTS['ov3_inserted'] = EXP029_OVERLAY_COUNTS.get('ov3_inserted', 0) + len(_extra3)
"""

# OVG: a third reference source for the overlay (the wider GNPS table of build_gnps_wide.py), used only where sources A / B give no hit
GNPS_WIDE = D31 / "libs/gnps_wide"
GNPS_WIDE_SLUG = "menoobedrosian/exp031-gnps-wide"
OVG_LOAD_OLD = "        if not refs:\n            print('[apex-extlib] No external reference spectra available; keeping submission untouched.')\n"
OVG_LOAD_NEW = """        # EXP031 OVG, Source C: the wider GNPS reference table (GNPS no-propagated export, NIST-named libraries left out; the stored precursor is the
        # theoretical m/z of the structure's adduct). Rows carry an 8th field and are kept apart: a Source C structure is used only when sources A / B give
        # no hit. Missing file, wrong hash or a read error -> Source C is skipped and the overlay runs as before.
        _ovg_files = sorted(glob.glob(inp + '/**/exp031_gnps_wide.parquet', recursive=True), key=len)
        if _ovg_files:
            try:
                import hashlib
                _h = hashlib.sha256()
                with open(_ovg_files[0], 'rb') as _f:
                    for _b in iter(lambda: _f.read(1 << 24), b''): _h.update(_b)
                assert _h.hexdigest() == '__GNPS_WIDE_SHA256__', 'exp031_gnps_wide.parquet: hash differs'
                _g = pd.read_parquet(_ovg_files[0], columns=['smiles', 'precursor_mz', 'ion_mode', 'mzs', 'intensities'])
                _c = []
                for row in _g.itertuples(index=False):
                    mz_p = np.asarray(row.mzs, dtype=np.float64); it_p = np.asarray(row.intensities, dtype=np.float64)
                    if len(mz_p) < 3: continue
                    _c.append((int(row.ion_mode), float(row.precursor_mz), mz_p, it_p, '', str(row.smiles), 0.0, 'C'))
                refs.extend(_c); del _g
                EXP029_OVERLAY_COUNTS['source_c'] = len(_c); EXP029_OVERLAY_COUNTS['source_c_file'] = _ovg_files[0]
                print(f'[apex-extlib] EXP031 OVG: {len(_c)} Source C reference spectra.')
            except Exception as e:
                EXP029_OVERLAY_COUNTS['source_c_error'] = repr(e)[:300]
                print(f'[apex-extlib] EXP031 OVG: Source C not loaded: {e}')
        else:
            EXP029_OVERLAY_COUNTS['source_c_error'] = 'file not found'
            print('[apex-extlib] EXP031 OVG: Source C file not found.')

""" + OVG_LOAD_OLD
OVG_INIT_OLD = "                best_match = (0.0, 0, None)  # (cosine, n_peaks, smi)\n"
OVG_INIT_NEW = OVG_INIT_OLD + "                _ovg_best = (0.0, 0, None)   # EXP031 OVG: the best Source C match, kept apart\n"
OVG_LOOP_OLD = ("                        cos, n_matched = calc_cosine(q_mz, q_it, ref[2], ref[3])\n"
                "                        if n_matched >= K_PEAKS and cos > best_match[0]:\n")
OVG_LOOP_NEW = ("                        cos, n_matched = calc_cosine(q_mz, q_it, ref[2], ref[3])\n"
                "                        if len(ref) > 7:   # EXP031 OVG: a Source C row\n"
                "                            if n_matched >= K_PEAKS and cos > _ovg_best[0]: _ovg_best = (cos, n_matched, ref[5])\n"
                "                            continue\n"
                "                        if n_matched >= K_PEAKS and cos > best_match[0]:\n")
OVG_USE_OLD = "                best_cos, best_k, match_smi = best_match\n"
OVG_USE_NEW = ("                if not (best_match[2] is not None and best_match[0] >= TAU) and _ovg_best[2] is not None and _ovg_best[0] >= TAU:   # EXP031 OVG: only when A / B give no hit\n"
               "                    best_match = _ovg_best; EXP029_OVERLAY_COUNTS['source_c_hits'] = EXP029_OVERLAY_COUNTS.get('source_c_hits', 0) + 1\n"
               + OVG_USE_OLD)

VARIANTS: dict[str, dict] = {
    "r1": {"note": "the EXP030 reranker exactly as fitted (logit on the chain's evidence columns; score alone, everywhere, 25 + outsiders), before the library overlay",
           "r1_use": {"alpha": None, "gate": None, "scope": "25+out"}, "edits": []},
    "r1s": {"note": "the EXP030 reranker blended with the chain's order: z(-log position) + 1.0 * z(score), everywhere, 25 + outsiders",
            "r1_use": {"alpha": 1.0, "gate": None, "scope": "25+out"}, "edits": []},
    "ov70": {"note": "external-library overlay: minimum cosine for a rank-1 promotion 0.80 -> 0.70",
             "edits": [(OVL, "TAU = 0.80          # Minimum cosine similarity for direct Rank-1 hit",
                        "TAU = 0.70          # EXP031 OV70: 0.80 -> 0.70 (minimum cosine similarity for a direct rank-1 hit)")]},
    "ov3": {"note": "external-library overlay: after the best library structure takes rank 1, the next two distinct library structures (same thresholds) take ranks 2 and 3",
            "edits": [(OVL, OV3_HELPER_OLD, OV3_HELPER_NEW), (OVL, OV3_INIT_OLD, OV3_INIT_NEW), (OVL, OV3_LOOP_OLD, OV3_LOOP_NEW), (OVL, OV3_PROMO_OLD, OV3_PROMO_NEW)]},
    "nt5": {"note": "network cell: edge threshold (modified cosine) 0.6 -> 0.5, LAM stays 0.35",
            "edits": [(NET, "LAM=0.35, TAU=0.6):", "LAM=0.35, TAU=0.5):")]},
    # day 2
    "nl5": {"note": "network cell: weight of the neighbour score LAM 0.35 -> 0.5 (the public page went 0.25 -> 0.35), TAU stays 0.6",
            "edits": [(NET, "LAM=0.35, TAU=0.6):", "LAM=0.5, TAU=0.6):")]},
    "nta": {"note": "network cell: spectra of every adduct enter the network, not only [M+H]+ / [M-H]- (edges still need a shared adduct)",
            "edits": [(NET, "            if str(ad) not in ('[M+H]+', '[M-H]-') or m not in L: continue\n",
                       "            if m not in L: continue   # EXP031 NTA: every adduct (was: only [M+H]+ / [M-H]-)\n")]},
    "ovk3": {"note": "external-library overlay: minimum matched peaks for a rank-1 promotion 4 -> 3",
             "edits": [(OVL, "K_PEAKS = 4         # Minimum matching peaks", "K_PEAKS = 3         # EXP031 OVK3: 4 -> 3 (minimum matching peaks)")]},
    "ovg": {"note": "external-library overlay: a third reference source, the rest of GNPS's reference libraries (no NIST-named library), used where the two current "
                    "libraries give no hit; same thresholds",
            "extra_datasets": [GNPS_WIDE_SLUG], "replay_input_root": str(D31 / "inputs/ovg_mini"), "gnps_wide_sha": True,
            "edits": [(OVL, OVG_LOAD_OLD, OVG_LOAD_NEW), (OVL, OVG_INIT_OLD, OVG_INIT_NEW), (OVL, OVG_LOOP_OLD, OVG_LOOP_NEW), (OVL, OVG_USE_OLD, OVG_USE_NEW)]},
}


def find_cell(cells: list, marker: str) -> int:
    hit = [i for i, c in enumerate(cells) if c["cell_type"] == "code" and marker in A.src(c)]
    if len(hit) != 1:
        raise RuntimeError(f"marker matches {len(hit)} cells: {marker[:70]!r}")
    return hit[0]


def build(name: str) -> dict:
    v = VARIANTS[name]
    out = D31 / "package" / name
    if out.exists():
        raise SystemExit(f"refusing existing output {out}")
    rec0 = json.loads((BASE / "package_record.json").read_text())
    base_nb = Path(rec0["notebook"])
    assert A.digest(base_nb) == rec0["notebook_sha256"]
    base_cells = json.loads(base_nb.read_text())["cells"]
    r1 = None
    if v.get("r1_use") is not None:
        shipped = json.loads(R1_MODEL.read_text())
        model = dict(shipped["model"])
        model["use"] = v["r1_use"]
        body = json.dumps(model, sort_keys=True, separators=(",", ":"), default=float)
        msha = hashlib.sha256(body.encode()).hexdigest()
        tmp = D31 / "package" / f".{name}_model.json"
        tmp.write_text(json.dumps({"model": model, "sha256": msha}))
        rec_r1 = BR.build("n1b", tmp, out)
        tmp.unlink()
        old = Path(rec_r1["notebook"])
        nb = json.loads(old.read_text())
        old.unlink()
        r1 = {"model_sha256": msha, "fitted_model_sha256": shipped["sha256"], "use": v["r1_use"], "kind": model["kind"], "cell_index": rec_r1["r1_cell_index"],
              "receipt_cell_index": rec_r1["receipt_cell_index"]}
    else:
        (out / "kaggle").mkdir(parents=True)
        nb = json.loads(base_nb.read_text())
    cells = nb["cells"]
    edited = []
    extra = {}
    if v.get("gnps_wide_sha"):
        src = json.loads((GNPS_WIDE / "SOURCE.json").read_text())
        assert A.digest(GNPS_WIDE / "exp031_gnps_wide.parquet") == src["file_sha256"]
        extra["gnps_wide"] = {k: src[k] for k in ("file_sha256", "rows_kept", "structures", "source_sha256")}
    for marker, old_s, new_s in v["edits"]:
        if "gnps_wide" in extra:
            new_s = new_s.replace("__GNPS_WIDE_SHA256__", extra["gnps_wide"]["file_sha256"])
        assert "__GNPS_WIDE_SHA256__" not in new_s
        i = find_cell(cells, marker)
        t = A.replace_once(A.src(cells[i]), old_s, new_s, f"{name} edit in cell {i}")
        assert t.startswith(f"if not {FLAG}:\n"), "an edited cell must stay under the fast-path switch"
        cells[i] = A.code_cell(t)
        edited.append({"cell": i, "old_sha256": hashlib.sha256(old_s.encode()).hexdigest()[:16], "new": new_s if len(new_s) < 400 else new_s[:400] + " ..."})
    assert cells[0]["cell_type"] == "markdown"
    cells[0] = A.md_cell(f"# EXP031 {name.upper()}: N1b (EXP030: the public network chain on our packaging, public .492) with one change\n\n"
                         f"Change: {v['note']}. Base notebook sha256 `{rec0['notebook_sha256']}`; every other cell is the base's. A fast hidden reading "
                         "(EXP031); credits are in the cells below, unchanged.\n\n---\n")
    nb["cells"] = cells
    p = out / "kaggle" / f"exp031_{name}.ipynb"
    p.write_text(json.dumps(nb, indent=1) + "\n")
    meta = json.loads((BASE / "kaggle/kernel-metadata.json").read_text())
    meta.update({"id": f"{A.OWNER}/exp031-{name}", "title": f"EXP031 {name.upper()}", "code_file": p.name})
    meta["dataset_sources"] = list(meta["dataset_sources"]) + list(v.get("extra_datasets", []))
    (out / "kaggle/kernel-metadata.json").write_text(json.dumps(meta, indent=2) + "\n")
    # declared difference against the base: the header, the edited cells, and (R1) one inserted cell + the receipt cell
    inserted = [r1["cell_index"]] if r1 else []
    rest = [c for i, c in enumerate(cells) if i not in inserted]
    assert len(rest) == len(base_cells)
    differing = [i for i, (a, b) in enumerate(zip(rest, base_cells)) if a != b]
    commit = subprocess.run(["git", "-C", str(REPO), "rev-parse", "--short", "HEAD"], capture_output=True, text=True).stdout.strip()
    rec = dict(rec0)
    rec.update({"experiment": "EXP031", "name": name, "note": v["note"], "base": "n1b", "base_notebook": str(base_nb), "base_notebook_sha256": rec0["notebook_sha256"],
                "notebook": str(p), "notebook_sha256": A.digest(p), "kernel": meta["id"], "kernel_metadata_sha256": A.digest(out / "kaggle/kernel-metadata.json"),
                "cells": len(cells), "edits": edited, "r1": r1, "inserted_cells": inserted, "cells_differing_from_base_after_removing_inserted": differing,
                "code_commit": commit, "dataset_sources": meta["dataset_sources"], "extra_datasets": list(v.get("extra_datasets", [])), "extra": extra,
                "replay_input_root": v.get("replay_input_root", str(D30 / "inputs/n1b_mini"))})
    (out / "package_record.json").write_text(json.dumps(rec, indent=2, sort_keys=True, default=str) + "\n")
    return rec


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--name", choices=sorted(VARIANTS))
    ap.add_argument("--list", action="store_true")
    a = ap.parse_args()
    if a.list or not a.name:
        for k, v in VARIANTS.items():
            print(f"{k:6s} {v['note']}")
        return
    rec = build(a.name)
    print(json.dumps({k: rec[k] for k in ("name", "note", "notebook", "notebook_sha256", "kernel", "cells", "edits", "r1", "inserted_cells",
                                          "cells_differing_from_base_after_removing_inserted")}, indent=1, default=str)[:3000])


if __name__ == "__main__":
    main()
