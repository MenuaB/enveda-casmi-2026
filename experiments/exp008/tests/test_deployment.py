import ast
import importlib.util
import json
from pathlib import Path
import numpy as np

ROOT = Path(__file__).resolve().parents[3]
spec = importlib.util.spec_from_file_location('exp008_build', ROOT / 'experiments/exp008/scripts/build.py')
build = importlib.util.module_from_spec(spec)
spec.loader.exec_module(build)


def functions(arm):
    path = ROOT / f'experiments/exp008/notebooks/{arm}/exp008_{arm}.ipynb'
    text = ''.join(json.loads(path.read_text())['cells'][22]['source'])
    tree = ast.parse(text)
    keep = [n for n in tree.body if isinstance(n, ast.FunctionDef)]
    ns = {'np': np, 'Any': object}
    exec(compile(ast.Module(body=keep, type_ignores=[]), str(path), 'exec'), ns)
    return ns


def test_legacy_features_are_verbatim_exp006():
    source = build.adapter_source()
    nb = json.loads((ROOT / 'experiments/exp008/notebooks/adapter/exp008_adapter.ipynb').read_text())
    assert source in ''.join(nb['cells'][22]['source'])


def test_legacy_fallback_keeps_preeligibility_decision():
    ns = functions('adapter')
    pool = {'mass': np.array([100.0005, 100.002]), 'sources': [('same',), None]}
    selected, window = ns['_candidate_indices'](pool, 100., 'same', 'legacy')
    assert not len(selected) and window == 'tight'
    selected, window = ns['_candidate_indices'](pool, 100., 'same', 'shared')
    assert selected.tolist() == [1] and window == 'fallback'
    selected, _ = ns['_candidate_indices'](pool, 100., '__hidden_deployment__', 'legacy')
    assert selected.tolist() == [0]


def test_legacy_merged_row_metadata_and_peak_selection():
    ns = functions('adapter')
    views = [dict(ms2_mzs=[50., 75.], ms2_normalized_intensities=[1., .2],
                  precursor_mz=101., ionization_mode='positive', collision_energy_ev=10., adduct='[M+H]+'),
             dict(ms2_mzs=[50.002, 80.], ms2_normalized_intensities=[.2, 1.],
                  precursor_mz=103., ionization_mode='negative', collision_energy_ev=40., adduct='[M-H]-')]
    merged = ns['_exact_merged_row'](views)
    assert merged['collision_energy_ev'] == 25.
    assert merged['ionization_mode'] == 'negative'
    assert merged['precursor_mz'] == 102.
    assert merged['adduct'] == '[M+H]+'
    np.testing.assert_array_equal(merged['ms2_mzs'], [50., 75., 80.])


def test_dynamic_grouping_has_no_fixed_test_count_or_cached_logits():
    for arm in ['a', 'adapter']:
        nb = json.loads((ROOT / f'experiments/exp008/notebooks/{arm}/exp008_{arm}.ipynb').read_text())
        code = ''.join(nb['cells'][22]['source'])
        assert "test.groupby('molecule_id', sort=True)" in code
        assert 'dummy_logits' not in code and '400' not in code
        assert '_exact_encoder_forward(per_view_entries)' in code
    # Check the third-party notebook's Python cells, including writefile magics.
    manifest = json.loads((ROOT / 'experiments/exp008/manifests/public.json').read_text())
    public = json.loads(Path(manifest['notebook_path']).read_text())
    for cell in public['cells']:
        if cell['cell_type'] != 'code':
            continue
        code = ''.join(cell['source'])
        if code.startswith('%%writefile '):
            code = code.split('\n', 1)[1]
        ast.parse(code)
