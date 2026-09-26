"""Wait for a free batch GPU slot, then push the frozen adapter once."""
import json
import subprocess
import time
from pathlib import Path
from kaggle.api.kaggle_api_extended import KaggleApi

ROOT = Path(__file__).resolve().parents[3]
EXP = ROOT / 'experiments/exp008'
marker = EXP / 'manifests/adapter_pushed.json'
api = KaggleApi(); api.authenticate()
for attempt in range(120):
    if marker.exists():
        break
    states = [json.loads(str(api.kernels_status('menoobedrosian/' + slug)))['status']
              for slug in ['exp008-a-20260926', 'exp008-public-dynamic-reproduction']]
    if any(s in ['COMPLETE', 'ERROR', 'CANCELLED'] for s in states):
        result = subprocess.run([str(ROOT / '.venv/bin/kaggle'), 'kernels', 'push', '-p',
            str(EXP / 'notebooks/adapter'), '--accelerator', 'NvidiaTeslaT4', '-t', '7200'],
            capture_output=True, text=True)
        output = result.stdout + result.stderr
        print(output, flush=True)
        if 'Kernel version 1 successfully pushed' in output:
            marker.write_text(json.dumps({'kernel': 'menoobedrosian/exp008-adapter-20260926', 'version': 1,
                'source_commit': '1887aaa', 'smoke_job': '292075'}, indent=2) + '\n')
            break
        if 'Maximum batch GPU session count' not in output:
            raise RuntimeError('Adapter push failed; inspect output')
    time.sleep(45)
else:
    raise RuntimeError('Adapter queue timebox exhausted without GPU slot')
