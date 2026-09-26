"""Execute the actual notebook cells with only local I/O substitutions."""
import argparse
import hashlib
import json
import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
PRIVATE = Path('/mnt/weka/mbedrosian/data/enveda-casmi-2026/CASMI_Experiment_008')
sys.path.insert(0, str(ROOT))


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('arm', choices=['a', 'adapter'])
    parser.add_argument('--smoke', action='store_true')
    args = parser.parse_args()
    nb_path = ROOT / f'experiments/exp008/notebooks/{args.arm}/exp008_{args.arm}.ipynb'
    notebook = json.loads(nb_path.read_text())
    output = PRIVATE / 'runs' / (args.arm + ('_smoke' if args.smoke else '_full') + '_' + os.environ.get('SLURM_JOB_ID', 'manual'))
    output.mkdir(parents=True, exist_ok=False)
    os.chdir(output)
    roots = [Path('/mnt/weka/mbedrosian/data/enveda-casmi-2026/CASMI_Experiment_003/kaggle_private_deployment_assets'),
             ROOT / 'data/external/public_analogue/2026-09-17', ROOT / 'data/raw']
    lookup = {}
    for root in roots:
        for path in root.rglob('*'):
            if path.is_file():
                lookup.setdefault(path.name, str(path.resolve()))
    if args.smoke:
        import pyarrow.parquet as pq
        import pandas as pd
        import pyarrow as pa
        df = pq.read_table(lookup['test.parquet']).to_pandas()
        # Seven previously unseen IDs and a non-fixture row count; retain 1/2/3 views.
        pieces = []
        for index, (_, group) in enumerate(list(df.groupby('molecule_id', sort=True))[:7]):
            group = group.head(1 + index % 3).copy()
            group['molecule_id'] = f'exp008-unseen-{index}'
            pieces.append(group)
        df = pd.concat(pieces, ignore_index=True)
        pq.write_table(pa.Table.from_pandas(df), output / 'test.parquet')
        pd.DataFrame({'molecule_id': df.molecule_id.unique(), 'smiles': ''}).to_csv(output / 'sample_submission.csv', index=False)
        lookup['test.parquet'] = str(output / 'test.parquet')
        lookup['sample_submission.csv'] = str(output / 'sample_submission.csv')
    checkpoint = lookup['fp_model_s2.pt']
    assert hashlib.sha256(Path(checkpoint).read_bytes()).hexdigest() == 'd193f7ef1489b3a5605baa03c980722208667c67656adf2481238d0c38365147'
    ns = {'__name__': '__main__'}
    for index, cell in enumerate(notebook['cells']):
        if cell['cell_type'] != 'code' or index == 4:
            continue
        code = ''.join(cell['source'])
        if index == 3:
            code = code[:code.index('def find(name):')] + '\ndef find(name):\n    return ' + repr(lookup) + '[name]\n'
            code += 'TRAIN=find("train.parquet"); TEST=find("test.parquet"); SAMPLE=find("sample_submission.csv")\n'
        elif index == 18:
            old = "paths = sorted(glob.glob('/kaggle/input/**/fp_model_*.pt', recursive=True))"
            assert old in code
            code = code.replace(old, 'paths = [' + repr(checkpoint) + ']')
        print(f'Executing cell {index}', flush=True)
        cell_path = output / f'cell_{index}.py'
        cell_path.write_text(code)
        exec(compile(code, str(cell_path), 'exec'), ns)
    receipt = json.loads((output / 'exp008_receipt.json').read_text())
    receipt.update(notebook_sha256=hashlib.sha256(nb_path.read_bytes()).hexdigest(), smoke=args.smoke,
                   job_id=os.environ.get('SLURM_JOB_ID'))
    (output / 'local_receipt.json').write_text(json.dumps(receipt, indent=2) + '\n')


if __name__ == '__main__':
    main()
