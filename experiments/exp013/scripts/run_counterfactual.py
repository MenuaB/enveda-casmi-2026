"""Run a labelled test-only weak-library replay using profiled E retrieval.

This generates a temporary script from the exact packaged notebook. It changes
only copied ``BASE_RAW`` gate metadata: 16 queries are set just below .9 and 16
at .9. The deployable notebook is never modified and these outputs are not
accuracy evidence.
"""

from __future__ import annotations

import hashlib
import json
import os
import subprocess
import sys
import time
from pathlib import Path


PRIVATE = Path("/mnt/weka/mbedrosian/data/enveda-casmi-2026/CASMI_Experiment_013")
NOTEBOOK = PRIVATE / "deployment/exhaustive/exp013_exhaustive_pubchem.ipynb"
INPUT = PRIVATE / "inputs/smoke_stress"
PROFILE = PRIVATE / "runs/retrieval_profile"
OUTPUT = PRIVATE / "runs/counterfactual"


def sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main() -> None:
    OUTPUT.mkdir(parents=True, exist_ok=True)
    if (OUTPUT / "exp013_receipt.json").exists():
        print("counterfactual already complete")
        return
    unexpected = [path for path in OUTPUT.iterdir() if path.name != "run_state.json"]
    if unexpected:
        raise RuntimeError(f"refusing incomplete output: {unexpected[:5]}")
    notebook = json.loads(NOTEBOOK.read_text())
    blocks = []
    for index, cell in enumerate(notebook["cells"]):
        if cell["cell_type"] != "code":
            continue
        value = cell.get("source", "")
        code = "".join(value) if isinstance(value, list) else value
        code = code.replace("/kaggle/input", str(INPUT.resolve())).replace(
            "/kaggle/working", str(OUTPUT.resolve())
        )
        blocks.append(f"\n# ===== NOTEBOOK CELL {index} =====\n{code}\n")
    script_text = "".join(blocks)
    start = script_text.index("# EXP013 freezes the unmodified parent inputs")
    stop_line = "print('EXP013 genuine weak-library queries', len(EXP013_WEAK_IDS), 'of', len(BASE))"
    stop = script_text.index(stop_line, start) + len(stop_line)
    replacement = f'''# EXP013 TEST-ONLY COUNTERFACTUAL ROUTING; NEVER DEPLOY.
import copy as _copy
BASE_RAW = _copy.deepcopy(BASE)
PC_P_RAW = _copy.deepcopy(PC)
_ordered_counterfactual = [str(m) for m in BASE_RAW]
_below = set(_ordered_counterfactual[:16])
for _m in list(BASE_RAW):
    _smis, _keys, _lib, _scores, _forms = BASE_RAW[_m]
    _test_lib = 0.899 if str(_m) in _below else 0.9
    BASE_RAW[_m] = (_smis, _keys, _test_lib, _scores, _forms)
EXP013_WEAK_IDS = sorted(_below)
_profile = {str(PROFILE.resolve())!r}
_profile_receipt = json.load(open(os.path.join(_profile, 'enumeration_receipt.json')))
_current_cache = json.load(open({str((OUTPUT / 'exp013_s0_cache.json').resolve())!r}))
_profile_cache_manifest = json.load(open(os.path.join(_profile, 's0_cache.json')))
# The local notebook materialization rewrites /kaggle/working in the probe
# docstring and canonicalizes test-row order.  Those byte hashes therefore
# differ from the standalone profile even when every scientific cache
# array is identical.  Compare those arrays by molecule below instead.
_nonsemantic = {{
    'diagnostics', 'compatibility_key', 'cache_npz_sha256',
    'molecule_ids_sha256', 'probe_source_sha256', 'test_sha256',
}}
for _field, _value in _profile_cache_manifest.items():
    if _field not in _nonsemantic and _current_cache.get(_field) != _value:
        raise RuntimeError(f'counterfactual cache manifest mismatch: {{_field}}')
_profile_arrays = np.load(os.path.join(_profile, 's0_cache.npz'), allow_pickle=False)
_current_arrays = np.load({str((OUTPUT / 'exp013_s0_cache.npz').resolve())!r}, allow_pickle=False)
if set(_profile_arrays.files) != set(_current_arrays.files):
    raise RuntimeError('counterfactual cache array names differ')
_pmids = [str(x) for x in _profile_arrays['mids']]
_cmids = [str(x) for x in _current_arrays['mids']]
if len(_pmids) != len(set(_pmids)) or set(_pmids) != set(_cmids):
    raise RuntimeError('counterfactual cache molecule identities differ')
_pindex, _cindex = {{m:i for i,m in enumerate(_pmids)}}, {{m:i for i,m in enumerate(_cmids)}}
for _mid in _pmids:
    _pi, _ci = _pindex[_mid], _cindex[_mid]
    for _name in ('targets', 'logits'):
        if not np.array_equal(_profile_arrays[_name][_pi], _current_arrays[_name][_ci], equal_nan=True):
            raise RuntimeError(f'counterfactual cache array differs for {{_mid}}: {{_name}}')
    for _offset_name, _value_names in (
        ('s0_offsets', ('s0_indices', 's0_scores')),
        ('window_offsets', ('partial_scores',)),
    ):
        _pa, _pb = _profile_arrays[_offset_name][_pi:_pi+2]
        _ca, _cb = _current_arrays[_offset_name][_ci:_ci+2]
        for _name in _value_names:
            if not np.array_equal(
                _profile_arrays[_name][_pa:_pb], _current_arrays[_name][_ca:_cb], equal_nan=True
            ):
                raise RuntimeError(f'counterfactual cache slice differs for {{_mid}}: {{_name}}')
_all_updates = json.load(open(os.path.join(_profile, 'pc_lists_exhaustive.json')))
PC_E_RAW = _copy.deepcopy(PC_P_RAW)
PC_E_RAW.update({{mid: _all_updates[mid] for mid in EXP013_WEAK_IDS}})
_exhaustive_summary = dict(_profile_receipt)
_exhaustive_summary['test_only_counterfactual'] = True
_exhaustive_summary['accuracy_claim'] = False
_exhaustive_summary['weak_queries'] = len(EXP013_WEAK_IDS)
PC = _copy.deepcopy(PC_P_RAW)
EXP012_STAGE_RECEIPTS['exp013_exhaustive_retrieval'] = _exhaustive_summary
print('EXP013 TEST-ONLY routing below=.899', len(EXP013_WEAK_IDS), 'at=.9', len(BASE_RAW)-len(EXP013_WEAK_IDS))'''
    script_text = script_text[:start] + replacement + script_text[stop:]
    script_text = script_text.replace(
        "'test_only_routing_override': False",
        "'test_only_routing_override': True, 'accuracy_claim': False",
    )
    script = OUTPUT / "counterfactual_notebook.py"
    script.write_text(script_text)
    state = {
        "status": "running", "test_only_counterfactual": True, "accuracy_claim": False,
        "started_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        "notebook_sha256": sha(NOTEBOOK), "script_sha256": sha(script),
    }
    (OUTPUT / "run_state.json").write_text(json.dumps(state, indent=2) + "\n")
    env = os.environ.copy()
    env.update(
        EXP012_INPUT_ROOT=str(INPUT.resolve()), OMP_NUM_THREADS="8", MKL_NUM_THREADS="8",
        OPENBLAS_NUM_THREADS="8", NUMEXPR_NUM_THREADS="8", HF_HUB_OFFLINE="1",
        PYTHONDONTWRITEBYTECODE="1", PYTHONUNBUFFERED="1",
    )
    started = time.monotonic()
    with (OUTPUT / "notebook.log").open("w") as log:
        result = subprocess.run(
            [sys.executable, str(script)], cwd=OUTPUT, env=env,
            stdout=log, stderr=subprocess.STDOUT,
        )
    state.update(
        status="complete" if result.returncode == 0 else "failed",
        returncode=result.returncode, wall_s=time.monotonic() - started,
        finished_utc=time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
    )
    if (OUTPUT / "exp013_receipt.json").exists():
        state["receipt"] = json.load(open(OUTPUT / "exp013_receipt.json"))
        state["receipt_sha256"] = sha(OUTPUT / "exp013_receipt.json")
    (OUTPUT / "run_state.json").write_text(json.dumps(state, indent=2, sort_keys=True) + "\n")
    if result.returncode:
        raise RuntimeError((OUTPUT / "notebook.log").read_text(errors="replace")[-10000:])
    print(json.dumps(state, indent=2, default=str))


if __name__ == "__main__":
    main()
