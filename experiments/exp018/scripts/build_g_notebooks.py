"""EXP018 B1: build the G2 notebook family from the EXP017 F3 final notebook.

G2J = F3 + the PubChem join, ported from huseyinemreaksoy/casmi26-v4n-fusion-pubchem-on-public-0-421 (v1 scored 0.420 there):
  * the join module `pc_join.py` is embedded byte-for-byte (sha256 recorded);
  * the PubChem channel lists 50 proposals (CASMI_PC_K=50); the notebook keeps the deep list for the join and truncates the
    list the gate/merge/forward models see to 25, exactly as before;
  * `pc_join.install(E, V, 'first')` wraps the engine; per molecule with lib_max < 0.7 the top-50 PubChem-only proposals are
    injected into engine 1's candidate set and ranked by its LightGBM; a failure falls back to the molecule without injection.
Every inserted block is asserted to be a substring of the pinned source notebook (or a documented adaptation of one).
The fusion cell is unchanged here: settings of the final fusion are replay settings (see replay/fusion_replay.py) and are
patched in by a separate step once they are chosen.
"""

from __future__ import annotations

import argparse
import ast
import hashlib
import json
import sys
import textwrap
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
D17 = Path("/mnt/weka/mbedrosian/data/enveda-casmi-2026/CASMI_Experiment_017")
D18 = Path("/mnt/weka/mbedrosian/data/enveda-casmi-2026/CASMI_Experiment_018")
F3_FINAL = D17 / "deployment/final/f3/exp017_f3.ipynb"
F3_SHA = "ec4b1b2e9791c36f5d5295c39e90d5ec05792e12cf9db9241ca17ee4fc0cdf91"
JOIN_NB = D18 / "sources/huseyinemreaksoy_casmi26-v4n-fusion-pubchem-on-public-0-421/casmi26-v4n-fusion-pubchem-on-public-0-421.ipynb"
JOIN_NB_SHA = "a88baef1c106c1032fc5c8340509daba3211e6824418870d4a4fe65ece5330d0"
WRAP = "if not EXP017_FAST_COMMIT:\n"

PC_JOIN_N, PC_JOIN_ORDER, PC_JOIN_MAX_LIB = 50, "first", 0.7


def sha(text: str) -> str:
    return hashlib.sha256(text.encode()).hexdigest()


def digest(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def unwrap(text: str) -> tuple[str, bool]:
    if text.startswith(WRAP):
        return textwrap.dedent(text[len(WRAP):]), True
    return text, False


def rewrap(text: str, wrapped: bool) -> str:
    if not wrapped:
        return text
    return WRAP + "".join("    " + line if line.strip() else line for line in text.splitlines(keepends=True))


def replace_once(text: str, old: str, new: str, what: str) -> str:
    if text.count(old) != 1:
        raise RuntimeError(f"{what}: expected one anchor match, got {text.count(old)}: {old[:90]!r}")
    return text.replace(old, new)


def embedded_files(join_nb: dict) -> dict:
    cell2 = "".join(join_nb["cells"][2]["source"])
    for node in ast.parse(cell2).body:
        if isinstance(node, ast.Assign) and getattr(node.targets[0], "id", "") == "EMBED":
            return ast.literal_eval(node.value)
    raise RuntimeError("EMBED not found in the join notebook")


def build(out_dir: Path) -> dict:
    if digest(F3_FINAL) != F3_SHA or digest(JOIN_NB) != JOIN_NB_SHA:
        raise RuntimeError("pinned source notebook hash changed")
    f3 = json.loads(F3_FINAL.read_text())
    join = json.loads(JOIN_NB.read_text())
    jc = {i: "".join(c["source"]) for i, c in enumerate(join["cells"]) if c["cell_type"] == "code"}
    pc_join_src = embedded_files(join)["pc_join.py"]
    if "/kaggle/" in pc_join_src:
        raise RuntimeError("pc_join.py mentions /kaggle/ (the local runner rewrites such strings)")
    cells = {i: "".join(c["source"]) for i, c in enumerate(f3["cells"]) if c["cell_type"] == "code"}
    wrapped = {i: unwrap(t)[1] for i, t in cells.items()}
    body = {i: unwrap(t)[0] for i, t in cells.items()}
    ported = {}

    def record(name: str, block: str) -> None:
        ported[name] = {"sha256": sha(block), "chars": len(block)}

    # ---- cell 11: PubChem channel -> 50 proposals, deep list kept for the join -----------------------------------------------
    c11 = body[11]
    tree = ast.parse(c11)
    core_node = next(n for n in tree.body if isinstance(n, ast.Assign) and getattr(n.targets[0], "id", "") == "CORE")
    core = core_node.value.value
    k_old, k_new = "\nK = 25\n", "\nK = int(os.environ.get('CASMI_PC_K', 25))\n"
    pjc2 = (D18 / "join_src/pc__probe_core2.py").read_text()
    if "K = int(os.environ.get('CASMI_PC_K', 25))" not in pjc2:
        raise RuntimeError("expected K line not in the join notebook's probe core")
    core = replace_once(core, k_old, k_new, "CORE K")
    record("cell11_probe_core_K", "K = int(os.environ.get('CASMI_PC_K', 25))")
    lines = c11.splitlines(keepends=True)
    lines[core_node.lineno - 1] = f"CORE = {core!r}\n"
    for k in range(core_node.lineno, core_node.end_lineno):
        lines[k] = ""
    c11 = "".join(lines)
    run_old = "capture_output=True, text=True, timeout=4 * 3600)\nprint(rr.stdout[-5000:]); print(rr.stderr[-5000:])\nif rr.returncode != 0 or not os.path.exists('/kaggle/working/pc_lists.json')"
    run_new = ("capture_output=True, text=True, timeout=4 * 3600,\n"
               "                    env=dict(os.environ, CASMI_PC_K=str(max(25, PC_JOIN_N))))\n"
               "print(rr.stdout[-5000:]); print(rr.stderr[-5000:])\nif rr.returncode != 0 or not os.path.exists('/kaggle/working/pc_lists.json')")
    c11 = replace_once(c11, run_old, run_new, "cell11 runner env")
    deep_old = "_pc_missing = sorted(set(map(str, EXP012_EXPECTED_IDS)) - set(PC))\n"
    const_line = "PC_JOIN_N, PC_JOIN_ORDER, PC_JOIN_MAX_LIB = %d, %r, %r   # EXP018 G2: the PubChem join (huseyinemreaksoy 0.420: N 50, lib gate 0.7)\n" % (
        PC_JOIN_N, PC_JOIN_ORDER, PC_JOIN_MAX_LIB)
    c11 = replace_once(c11, "_pc_t0 = time.time()\n", const_line + "_pc_t0 = time.time()\n", "cell11 constants")
    deep_new = ("PC_DEEP = {}\n"
                "for _m, _p in PC.items():          # the join reads the deep list; every later stage sees the first 25, as before\n"
                "    PC_DEEP[_m] = dict(pc=list(_p['pc']), pc_fz=list(_p['pc_fz']), pc_keys=list(_p['pc_keys']), best_pool_fz=_p.get('best_pool_fz'))\n"
                "    for _k in ('pc', 'pc_fz', 'pc_keys'):\n"
                "        _p[_k] = _p[_k][:25]\n")
    for line in ("PC_DEEP = {}\n", "    PC_DEEP[_m] = dict(pc=list(_p['pc']), pc_fz=list(_p['pc_fz']), pc_keys=list(_p['pc_keys']), best_pool_fz=_p.get('best_pool_fz'))\n",
                 "        _p[_k] = _p[_k][:25]\n"):
        if line.strip() not in jc[12]:
            raise RuntimeError(f"join notebook does not contain: {line!r}")
    c11 = replace_once(c11, deep_old, deep_new + deep_old, "cell11 deep list")
    record("cell11_deep_list", deep_new)
    body[11] = c11

    # ---- cell 14: engine setup -> embed + install the join -----------------------------------------------------------------------
    c14 = body[14]
    install_block = (
        "# EXP018 G2: the PubChem join module (huseyinemreaksoy/casmi26-v4n-fusion-pubchem-on-public-0-421, embedded byte-for-byte)\n"
        f"PC_JOIN_SRC = {pc_join_src!r}\n"
        "assert hashlib.sha256(PC_JOIN_SRC.encode()).hexdigest() == %r, 'pc_join.py hash'\n"
        "open('/kaggle/working/pc_join.py', 'w').write(PC_JOIN_SRC)\n"
        "sys.path.insert(0, '/kaggle/working')\n"
        "import pc_join\n"
        "from casmi import frag as fragmod\n"
        "pc_join.install(E, V, PC_JOIN_ORDER)\n"
        "print('PubChem join: N', PC_JOIN_N, 'order', PC_JOIN_ORDER, 'max lib', PC_JOIN_MAX_LIB)\n") % sha(pc_join_src)
    for needle in ("import pc_join\n", "from casmi import frag as fragmod\n", "pc_join.install(E, V, CFG['PC_JOIN_ORDER'])\n"):
        if needle.strip() not in jc[14]:
            raise RuntimeError(f"join notebook does not contain {needle!r}")
    anchor = "print('engine ready; ranker features', len(RK_FEATS), 'boosters', len(RK_B), f'{time.time()-T0:.0f}s')"
    if not c14.rstrip("\n").endswith(anchor):
        raise RuntimeError("cell 14 does not end with the engine-ready print")
    c14 = replace_once(c14, anchor, anchor + "\n" + install_block.rstrip("\n"), "cell14 install") + "\n"
    record("cell14_install", install_block)
    body[14] = c14

    # ---- cell 16: base lists -> inject before the engine pass ----------------------------------------------------------------------
    c16 = body[16]
    c16 = replace_once(c16, "BASE, n_err = {}, 0\n", "BASE, n_err = {}, 0\nn_join, n_join_mol, n_join_err = 0, 0, 0\n", "cell16 counters")
    run_old = "            C, X, F, names, info = V.run(spectra, target)\n            lib_max = float(info.get('lib_max', 0.0))\n"
    run_new = '''            recs, _out = [], {}
            try:                                    # EXP018 G2: PubChem join (verbatim logic of the 0.420 notebook, constants for CFG)
                _p = PC_DEEP.get(mid) or PC_DEEP.get(str(mid))
                if _p and pc_join.library_max(E, spectra, target) < PC_JOIN_MAX_LIB:
                    _ix = pc_join.select_injection(_p, PC_JOIN_N, min_rel=None)
                    recs = pc_join.build_records([_p['pc'][i] for i in _ix], [_p['pc_keys'][i] for i in _ix], chem, fragmod,
                                                 P.bits, fz=[_p['pc_fz'][i] for i in _ix])
                    recs = [r for r in recs if abs(r['mass'] - target) <= target * 30e-6]   # never the 'CCO' fallback
            except Exception as e:                  # never lose the molecule
                print('PC JOIN FAILED -> no injection', mid, repr(e)); recs = []; n_join_err += 1
            pc_join.set_injection(E, recs)
            try:
                C, X, F, names, info = V.run(spectra, target)
            except Exception as e:
                if not recs:
                    raise
                print('JOINED RUN FAILED -> run without injection', mid, repr(e)); n_join_err += 1
                pc_join.set_injection(E, []); C, X, F, names, info = V.run(spectra, target)
            lib_max = float(info.get('lib_max', 0.0))
            _ji = pc_join.injected_info(E)
            n_join += len(_ji); n_join_mol += int(len(_ji) > 0)
            _out = {len(C.pid) - len(_ji) + t: d['pc_smiles'] for t, d in enumerate(_ji)}   # tier SMILES: one forward-model job per structure
            if (gi + 1) % 50 == 0:                  # per-SMILES caches of pid < 0 rows (33 MB per molecule at N 50)
                for _fm, _c in (('fragnet', '_GEN'), ('frag2', '_GF'), ('frag2', '_GC')):
                    if _fm in V.mods and hasattr(V.mods[_fm], _c):
                        getattr(V.mods[_fm], _c).clear()
'''
    for frag in ("pc_join.set_injection(E, recs)", "recs = pc_join.build_records([_p['pc'][i] for i in _ix], [_p['pc_keys'][i] for i in _ix], chem, fragmod,",
                 "_out = {len(C.pid) - len(_ji) + t: d['pc_smiles'] for t, d in enumerate(_ji)}",
                 "getattr(V.mods[_fm], _c).clear()", "recs = [r for r in recs if abs(r['mass'] - target) <= target * 30e-6]"):
        if frag not in jc[16]:
            raise RuntimeError(f"join notebook cell 16 does not contain {frag!r}")
    c16 = replace_once(c16, run_old, run_new, "cell16 injection")
    place_old = "seen.add(k); smis.append(C.smiles[i]); keys.append(k); scs.append(float(score[i])); forms.append(C.formula[i]); pids_.append(int(C.pid[i]))\n"
    place_new = "seen.add(k); smis.append(_out.get(int(i), C.smiles[i])); keys.append(k); scs.append(float(score[i])); forms.append(C.formula[i]); pids_.append(int(C.pid[i]))\n"
    if "smis.append(_out.get(int(i), C.smiles[i]))" not in jc[16]:
        raise RuntimeError("join notebook placement line not found")
    c16 = replace_once(c16, place_old, place_new, "cell16 placement")
    health = '''print('PubChem join: injected rows', n_join, 'in', n_join_mol, 'molecules, failures', n_join_err, 'of', len(mols))
if n_join_err > max(2, int(0.02 * len(mols))):
    raise RuntimeError(f'PubChem join failed for {n_join_err} of {len(mols)} molecules')
_weak = sum(1 for m_ in BASE if BASE[m_][2] < PC_JOIN_MAX_LIB)
if _weak and n_join_mol == 0:
    raise RuntimeError(f'PubChem join injected nothing although {_weak} molecules are below the library gate')
json.dump(dict(N=PC_JOIN_N, order=PC_JOIN_ORDER, max_lib=PC_JOIN_MAX_LIB, injected_rows=n_join, molecules_with_injection=n_join_mol,
               failures=n_join_err, molecules=len(mols), below_gate=_weak), open('/kaggle/working/exp018_join_receipt.json', 'w'), indent=2, sort_keys=True)
'''
    tail = "print('errors', n_err, '| popularity re-ranked lists', n_pp)\n"
    c16 = replace_once(c16, tail, tail + health, "cell16 health")
    record("cell16_injection", run_new)
    record("cell16_placement", place_new)
    body[16] = c16

    for i in (11, 14, 16):
        ast.parse(body[i])
    new_cells = []
    for i, cell in enumerate(f3["cells"]):
        if cell["cell_type"] == "markdown":
            text = "".join(cell["source"])
            if i == 0:
                text = ("# EXP018 G2J = EXP017 F3 + the PubChem join (huseyinemreaksoy 0.420 port)\n\nFinal fusion unchanged: its settings are "
                        "replay settings.\n\n---\n\n" + text)
            new_cells.append({"cell_type": "markdown", "metadata": {}, "source": text})
        elif i in (11, 14, 16):
            new_cells.append({"cell_type": "code", "execution_count": None, "metadata": {}, "outputs": [], "source": rewrap(body[i], wrapped[i])})
        else:
            new_cells.append(cell)
    notebook = dict(f3)
    notebook["cells"] = new_cells
    out_dir.mkdir(parents=True, exist_ok=True)
    path = out_dir / "exp018_g2j.ipynb"
    path.write_text(json.dumps(notebook, indent=1) + "\n")
    return {"arm": "G2J", "notebook": str(path), "sha256": digest(path), "base_f3_sha256": F3_SHA, "join_source_sha256": JOIN_NB_SHA,
            "pc_join_py_sha256": sha(pc_join_src), "ported_blocks": ported,
            "constants": {"PC_JOIN_N": PC_JOIN_N, "PC_JOIN_ORDER": PC_JOIN_ORDER, "PC_JOIN_MAX_LIB": PC_JOIN_MAX_LIB}}


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", type=Path, default=D18 / "notebooks/g2j")
    a = ap.parse_args()
    res = build(a.out)
    path = ROOT / "experiments/exp018/manifests/build_g2j.json"
    path.write_text(json.dumps(res, indent=2, sort_keys=True) + "\n")
    print(json.dumps({k: v for k, v in res.items() if k != "ported_blocks"}, indent=2))


if __name__ == "__main__":
    sys.exit(main())


# ================================================================================ final-fusion settings patch (G1) ===
SAMANYU_NB = D18 / "sources/samanyu1808_casmi26-iceberg-where-glacier-is-blind-lb-0-438/casmi26-iceberg-where-glacier-is-blind-lb-0-438.ipynb"
SAMANYU_SHA = "506cfb296838f152f89a7f7eb4a95d38ad6ff9411f123e8325dcdaa84b097750"
CANQIANG_NB = D18 / "sources/canqiang_casmi26-e006-window-40-ice-fallback-true/casmi26-e006-window-40-ice-fallback-true.ipynb"
CANQIANG_SHA = "ee55b55c7f5bdb08f1a8154396b18fdb0203fb7178b3a52429e0999e69ad7e53"
FUSION_CELL = 22          # the final two-engine fusion cell of the F3 final notebook
F3_DEFAULTS = dict(window=40, ice_fallback=False, metric_fusion=False, safe_tail=False)


def _public_blocks() -> tuple[str, str]:
    """Verbatim public code: V1.1 metric identity + safe_extend (samanyu/obstacledeveloper cell 21) and nursrijan's metric_fusion
    (canqiang cell 28). Asserted byte-identical slices of the pinned notebooks."""
    if digest(SAMANYU_NB) != SAMANYU_SHA or digest(CANQIANG_NB) != CANQIANG_SHA:
        raise RuntimeError("pinned public notebook hash changed")
    sm = json.loads(SAMANYU_NB.read_text())
    cq = json.loads(CANQIANG_NB.read_text())
    sm21 = "".join(sm["cells"][21]["source"])
    start = sm21.index("from functools import lru_cache")
    end = sm21.index("def first_ranks(smiles):")
    v11 = sm21[start:end].rstrip("\n") + "\n"
    cq28 = "".join(cq["cells"][28]["source"])
    a = cq28.index("def metric_fusion(")
    b = cq28.index("EXPERIMENT = ")
    mf = cq28[a:b].rstrip("\n") + "\n"
    assert v11 in sm21 and mf in cq28
    return v11, mf


def fusion_settings_cell(cell_text: str, settings: dict) -> tuple[str, dict]:
    """Patch the F3 fusion cell (unwrapped text) with the G settings block; returns (new text, record)."""
    v11, mf = _public_blocks()
    s = cell_text
    block = (
        "# ---- EXP018 G: final-fusion settings. F3 = window 40, no ICEBERG fallback, no metric fusion, no safe tail.\n"
        "#   window / ice_fallback: samanyu1808 casmi26-iceberg-where-glacier-is-blind (v13: GLACIER window 40 -> 80; v14: ICEBERG where the\n"
        "#   forward model has no scores). metric_fusion: nursrijan's one-vote-per-metric-identity fusion. safe_tail: public V1.1 tail.\n"
        f"G = {json.dumps(settings)!r}\n"
        "G = json.loads(G)\n"
        "# public code, verbatim (V1.1 metric identity; samanyu1808 cell 21, canqiang cell 28):\n"
        + v11 + "\n"
        "\n" + mf + "\n")
    if "def safe_extend(" not in v11 or "def metric_identity(" not in v11:
        raise RuntimeError("public V1.1 block lacks safe_extend / metric_identity")
    anchor = "from rdkit.Chem.rdMolDescriptors import CalcMolFormula as _CMF2\n"
    s = replace_once(s, anchor, block + anchor, "fusion settings block")
    s = replace_once(s, "def fuse2(v_smis, e_smis, e_keys, n=40):", "def fuse2(v_smis, e_smis, e_keys, n=G['window']):", "fuse2 window")
    s = replace_once(
        s, "            fsm, fk, fsc = fuse2(vs, e['smiles'], e['keys'])\n",
        "            if G['metric_fusion']:\n"
        "                fsm, fsc, _collapsed = metric_fusion(vs, e['smiles'], metric_identity, alpha=ALPHA, offset=KRR, limit=G['window'])\n"
        "                fk = [chem.score_key(x) or x for x in fsm]\n"
        "            else:\n"
        "                fsm, fk, fsc = fuse2(vs, e['smiles'], e['keys'])\n", "fusion call")
    s = replace_once(
        s, "o = ice_fuse.rerank(fsm, fk, fsc, [_form2(x) for x in fsm], (ice if CELL19_ICE else {}), lam=ICE_LAM, top_n=len(fsm))",
        "o = ice_fuse.rerank(fsm, fk, fsc, [_form2(x) for x in fsm], (ice if (CELL19_ICE or (G['ice_fallback'] and not gl_of(mid))) else {}), lam=ICE_LAM, top_n=len(fsm))",
        "ice fallback")
    s = replace_once(
        s, "            vs = fsm[:25]\n        out.append(",
        "            _overflow = list(fsm[25:])\n"
        "            vs = fsm[:25]\n"
        "            if G['safe_tail']:\n"
        "                vs = safe_extend(vs[:25], _overflow + [x for x in s.split(';') if x] + list(e['smiles'])\n"
        "                                 + list((PC.get(mid) or PC.get(str(mid)) or {}).get('pc', [])))\n"
        "        elif G['safe_tail'] and vs:\n"
        "            vs = safe_extend(vs, [])\n"
        "        out.append(", "safe tail")
    ast.parse(s)
    return s, {"settings": settings, "public_blocks": {"v11_metric_identity": sha(v11), "metric_fusion": sha(mf)},
               "sources": {"samanyu": SAMANYU_SHA, "canqiang": CANQIANG_SHA}}


def apply_fusion_settings(notebook_path: Path, out_path: Path, settings: dict) -> dict:
    nb = json.loads(notebook_path.read_text())
    cell = nb["cells"][FUSION_CELL]
    text, wrapped = unwrap("".join(cell["source"]))
    if "def fuse2(" not in text:
        raise RuntimeError("fusion cell not at the expected index")
    new, record = fusion_settings_cell(text, settings)
    nb["cells"][FUSION_CELL] = {"cell_type": "code", "execution_count": None, "metadata": {}, "outputs": [], "source": rewrap(new, wrapped)}
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(json.dumps(nb, indent=1) + "\n")
    record.update({"notebook": str(out_path), "sha256": digest(out_path), "base": str(notebook_path), "base_sha256": digest(notebook_path)})
    return record


# ======================================================================================= Kaggle packaging (fast path) ===
def _read_json(p: Path) -> dict:
    return json.loads(p.read_text())


def package_arm(arm: str, settings: dict, join: bool, visible_csv: Path, source_note: str, out: Path) -> dict:
    """Notebook + fixture dataset + kernel metadata for one G arm, derived from the F3 final notebook.

    The scientific cells are F3's plus (a) the fusion-settings patch and (b) when `join`, the PubChem-join patches. The guard,
    fixture and receipt constants are rewritten for the arm; nothing else changes (asserted)."""
    import re
    import shutil
    out.mkdir(parents=True, exist_ok=True)
    tmp = out / "_tmp"
    base_path = F3_FINAL
    if join:
        base_path = Path(build(tmp / "g2j")["notebook"])
    fused = out / "_fused.ipynb"
    fuse_record = apply_fusion_settings(base_path, fused, settings)
    nb = json.loads(fused.read_text())

    # ---- fixture dataset ---------------------------------------------------------------------------------------------------
    fixture_dir = out / f"fixture_{arm.lower()}"
    fixture_dir.mkdir(exist_ok=True)
    fixture_file = f"fixture_{arm}.csv"
    shutil.copyfile(visible_csv, fixture_dir / fixture_file)
    manifest = {"arm": arm, "schema": "exp017-fixture-v1", "source_run": source_note,
                "files": {fixture_file: {"bytes": (fixture_dir / fixture_file).stat().st_size, "sha256": digest(fixture_dir / fixture_file)}}}
    (fixture_dir / "FIXTURE_MANIFEST.json").write_text(json.dumps(manifest, indent=2, sort_keys=True) + "\n")
    dataset_name = f"exp018-fixture-{arm.lower()}"
    (fixture_dir / "dataset-metadata.json").write_text(json.dumps({
        "title": f"EXP018 fixture {arm}", "id": f"menoobedrosian/{dataset_name}", "licenses": [{"name": "other"}],
        "description": f"Private EXP018 {arm} visible-fixture output for the quota-saving fast commit. Not a prediction for hidden data."},
        indent=2) + "\n")
    manifest_sha = digest(fixture_dir / "FIXTURE_MANIFEST.json")

    # ---- guard / receipt constants -------------------------------------------------------------------------------------------
    def sub_cell(index: int, pairs: list[tuple[str, str]], regexes: list[tuple[str, str]] = ()) -> None:
        text = "".join(nb["cells"][index]["source"])
        for old, new in pairs:
            text = replace_once(text, old, new, f"cell {index}: {old[:50]}")
        for pattern, new in regexes:
            text, n = re.subn(pattern, new, text)
            if n != 1:
                raise RuntimeError(f"cell {index}: regex {pattern!r} matched {n} times")
        ast.parse(unwrap(text)[0])
        nb["cells"][index]["source"] = text

    sub_cell(5, [('EXP017_ARM = "F3"', f'EXP017_ARM = "{arm}"'), ("'fixture_F3.csv'", f"'{fixture_file}'"),
                 ("'**/exp017-fixture-f3'", f"'**/{dataset_name}'")],
             [(r'EXP017_ASSET_MANIFEST_SHA256 = "[0-9a-f]{64}"', f'EXP017_ASSET_MANIFEST_SHA256 = "{manifest_sha}"')])
    sub_cell(24, [("'arm': 'F3'", f"'arm': '{arm}'"), ("'submission_F3.csv'", f"'submission_{arm}.csv'"),
                  ("json.dump(_receipt, open('exp017_receipt.json', 'w'), indent=2, sort_keys=True, default=str)",
                   "_receipt['exp018'] = {'arm': '%s', 'g_settings': globals().get('G'), 'pubchem_join': (json.load(open('exp018_join_receipt.json')) "
                   "if os.path.exists('exp018_join_receipt.json') else None)}\n    json.dump(_receipt, open('exp017_receipt.json', 'w'), indent=2, sort_keys=True, default=str)" % arm)])
    head = "".join(nb["cells"][0]["source"]) if nb["cells"][0]["cell_type"] == "markdown" else ""
    nb["cells"][0]["source"] = (f"# EXP018 {arm}: EXP017 F3 + " + ("PubChem join + " if join else "") +
                                f"final-fusion settings {json.dumps(settings)}\n\n---\n\n" + head)
    folder = out / "kaggle"
    folder.mkdir(exist_ok=True)
    nb_path = folder / f"exp018_{arm.lower()}.ipynb"
    nb_path.write_text(json.dumps(nb, indent=1) + "\n")
    meta = _read_json(F3_FINAL.with_name("kernel-metadata.json"))
    sources = [s for s in meta["dataset_sources"] if s != "menoobedrosian/exp017-fixture-f3"] + [f"menoobedrosian/{dataset_name}"]
    meta.update({"id": f"menoobedrosian/exp018-{arm.lower()}", "title": f"EXP018 {arm}", "code_file": nb_path.name, "dataset_sources": sources})
    (folder / "kernel-metadata.json").write_text(json.dumps(meta, indent=2) + "\n")

    # ---- what differs from the F3 final notebook, cell by cell -------------------------------------------------------------------
    base = json.loads(F3_FINAL.read_text())
    changed = [i for i, (x, y) in enumerate(zip(base["cells"], nb["cells"])) if "".join(x["source"]) != "".join(y["source"])]
    expected = {0, 5, 22, 24} | ({11, 14, 16} if join else set())
    if set(changed) != expected:
        raise RuntimeError(f"unexpected cells changed vs F3 final: {changed} (expected {sorted(expected)})")
    shutil.rmtree(tmp, ignore_errors=True)
    (out / "_fused.ipynb").unlink()
    record = {"arm": arm, "settings": settings, "join": join, "notebook": str(nb_path), "notebook_sha256": digest(nb_path),
              "kernel_metadata_sha256": digest(folder / "kernel-metadata.json"), "kernel": meta["id"], "fixture_dataset": f"menoobedrosian/{dataset_name}",
              "fixture_manifest_sha256": manifest_sha, "fixture_file_sha256": manifest["files"][fixture_file]["sha256"],
              "changed_cells_vs_f3_final": changed, "fusion_patch": fuse_record, "base_f3_sha256": F3_SHA,
              "dataset_sources": sources, "fixture_dir": str(fixture_dir)}
    (out / "package_record.json").write_text(json.dumps(record, indent=2, sort_keys=True) + "\n")
    return record
