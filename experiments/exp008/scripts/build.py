"""Build frozen deployment derivatives; downloaded third-party sources stay private."""
import ast
import copy
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
EXP = ROOT / 'experiments/exp008'
PRIVATE = Path('/mnt/weka/mbedrosian/data/enveda-casmi-2026/CASMI_Experiment_008')


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def replace_once(text, old, new):
    assert text.count(old) == 1, old
    return text.replace(old, new)


def adapter_source():
    # Extract verbatim functions, not a separately maintained feature implementation.
    path = ROOT / 'experiments/exp006/casmi_exp006/run.py'
    source = path.read_text()
    tree = ast.parse(source)
    wanted = {'_candidate_indices', '_features'}
    parts = [ast.get_source_segment(source, node) for node in tree.body
             if isinstance(node, ast.FunctionDef) and node.name in wanted]
    assert len(parts) == 2
    return 'from typing import Any\n' + '\n\n'.join(parts) + '\n'


def build_pair():
    source = ROOT / 'kaggle_submission_exp003_a/exp003_shared_a_reranker.ipynb'
    base = json.loads(source.read_text())
    meta = json.loads(source.with_name('kernel-metadata.json').read_text())
    result = {}
    for arm in ('a', 'adapter'):
        nb = copy.deepcopy(base)
        nb['cells'][0]['source'] = [f'# EXP008 {arm}\nFrozen submission sprint. See repository experiments/exp008/README.md.\n']
        runtime = ''.join(nb['cells'][22]['source'])
        if arm == 'adapter':
            runtime = replace_once(runtime, 'if not torch.cuda.is_available():', adapter_source() + '\nif not torch.cuda.is_available():')
            runtime = replace_once(runtime,
                "'collision_energy_ev': _exp003_group_collision_energy([type('R', (), view) for view in views])}",
                "'collision_energy_ev': 25.0, 'ionization_mode': 'positive' if np.mean([1.0 if str(view.get('ionization_mode', '')).lower() == 'positive' else -1.0 for view in views]) > 0 else 'negative'}")
            runtime = replace_once(runtime, 'views, audit = shared_usable_views(query_rows)',
                "views = sorted(query_rows, key=lambda row: (int(row['view_rank']), int(row['row_index'])))\n    views = [row for row in views if len(_exact_encoder_prep(row['ms2_mzs'], row['ms2_normalized_intensities'], float(row['precursor_mz']))[0])]\n    audit = {}")
            runtime = replace_once(runtime,
                "identities, features, detail = features_for_query(pool=pool, library=library, query_source='__hidden_deployment__',\n        query_rows=query_rows, logits=logits, reference_excluded_identities=set(), query_content_hashes=set())",
                "identities, features, detail = _features(pool=pool, library=library, query_source='__hidden_deployment__',\n        query_rows=query_rows, logits=logits, excluded=set(), content=set(), view_mode='legacy', candidate_mode='legacy')\n    assert features.shape == (len(identities), 25) and np.isfinite(features).all()")
            runtime = replace_once(runtime,
                "audit['neutral_mass'], len(identities), (audit['anchor_adduct'], audit['anchor_polarity'], audit['anchor_instrument'])",
                "detail['neutral_mass'], len(identities), ('legacy_all_views', 'mean_polarity', 'mixed')")
        # Inert runtime provenance, separate from prediction logic.
        runtime += "\njson.dump({'arm': " + repr(arm) + ", 'rows': len(submission), 'spectra': len(test), 'submission_sha256': hashlib.sha256(open('submission.csv','rb').read()).hexdigest()}, open('exp008_receipt.json','w'), indent=2)\n"
        nb['cells'][22]['source'] = runtime.splitlines(keepends=True)
        for cell in nb['cells']:
            if cell['cell_type'] == 'code':
                cell['outputs'] = []
                cell['execution_count'] = None
                ast.parse(''.join(cell['source']))
        folder = EXP / 'notebooks' / arm
        folder.mkdir(parents=True, exist_ok=True)
        path = folder / f'exp008_{arm}.ipynb'
        path.write_text(json.dumps(nb, indent=1) + '\n')
        m = dict(meta, id=f'menoobedrosian/exp008-{arm}-20260926',
                 title=f'EXP008 {arm} 20260926', code_file=path.name)
        (folder / 'kernel-metadata.json').write_text(json.dumps(m, indent=2) + '\n')
        result[arm] = {'notebook': str(path.relative_to(ROOT)), 'sha256': digest(path), 'kernel': m['id']}
    result['parent'] = {'path': str(source.relative_to(ROOT)), 'sha256': digest(source)}
    result['exp006_feature_source_sha256'] = digest(ROOT / 'experiments/exp006/casmi_exp006/run.py')
    (EXP / 'manifests/pair.json').write_text(json.dumps(result, indent=2) + '\n')


def build_public():
    owner = 'denpugovkin'
    directory = PRIVATE / 'public_sources' / owner
    source = next(directory.glob('*.ipynb'))
    nb = json.loads(source.read_text())
    meta = json.loads((directory / 'kernel-metadata.json').read_text())
    count = 0
    for cell in nb['cells']:
        if cell['cell_type'] == 'code':
            text = ''.join(cell['source'])
            count += text.count('workers=os.cpu_count()')
            cell['source'] = text.replace('workers=os.cpu_count()', 'workers=min(8, os.cpu_count() or 1)').splitlines(keepends=True)
            cell['outputs'] = []; cell['execution_count'] = None
    assert count == 1
    nb['cells'].insert(0, {'cell_type': 'markdown', 'metadata': {}, 'source': [
        '# EXP008 public reproduction\nSource: https://www.kaggle.com/code/denpugovkin/casmi-2026-protected-bio-db-tail\n',
        'Private reproduction of downloaded 2026-09-26 source; author attribution and source retained.\n',
        'Only change to executable source: cap process workers at 8. No tuning to EXP008 scores.\n']})
    nb['cells'].append({'cell_type': 'code', 'metadata': {}, 'execution_count': None, 'outputs': [], 'source': [
        "import hashlib, json\n",
        "assert set(subs['adaptive'].molecule_id) == set(pd.read_csv(os.path.join(COMP, 'sample_submission.csv')).molecule_id)\n",
        "json.dump({'arm': 'public', 'rows': len(subs['adaptive']), 'submission_sha256': hashlib.sha256(open('submission.csv','rb').read()).hexdigest()}, open('exp008_receipt.json','w'), indent=2)\n"]})
    # Keep downloaded third-party source out of Git, recorded by hash and URL.
    folder = PRIVATE / 'notebooks/public'; folder.mkdir(parents=True, exist_ok=True)
    path = folder / 'exp008_public.ipynb'; path.write_text(json.dumps(nb, indent=1) + '\n')
    meta.update(id='menoobedrosian/exp008-public-dynamic-reproduction', title='EXP008 public dynamic reproduction',
                is_private=True, code_file=path.name)
    meta.pop('id_no', None)
    (folder / 'kernel-metadata.json').write_text(json.dumps(meta, indent=2) + '\n')
    (EXP / 'manifests/public.json').write_text(json.dumps({
        'source_url': 'https://www.kaggle.com/code/denpugovkin/casmi-2026-protected-bio-db-tail',
        'source_path': str(source), 'source_sha256': digest(source),
        'source_metadata_sha256': digest(directory / 'kernel-metadata.json'),
        'notebook_path': str(path), 'notebook_sha256': digest(path),
        'kernel': meta['id'], 'changes': ['cap workers at 8', 'add attribution and output receipt'],
        'selection': 'fourth in score-descending public listing; higher-listed source has inaccessible model attachments or unrelated unverified narrative; no numeric notebook score verified',
        'source_behavior': 'dynamic two-ranker adaptive blend; title says bio-db tail but executed code must take precedence; no fixed test prediction lookup',
    }, indent=2) + '\n')


if __name__ == '__main__':
    build_pair()
    build_public()
