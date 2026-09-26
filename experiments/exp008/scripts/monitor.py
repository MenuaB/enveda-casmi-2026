"""Bounded low-output polling; submit frozen valid notebooks and record numeric scores."""
import csv
import hashlib
import json
import time
from datetime import datetime, timezone
from pathlib import Path
from kaggle.api.kaggle_api_extended import KaggleApi

ROOT = Path(__file__).resolve().parents[3]
EXP = ROOT / 'experiments/exp008'
PRIVATE = Path('/mnt/weka/mbedrosian/data/enveda-casmi-2026/CASMI_Experiment_008')
COMP = 'enveda-CASMI26-molecule-id-mass-spectra'
STATE = EXP / 'manifests/live.json'
LEDGER = EXP / 'manifests/events.jsonl'
SLUGS = {'a': 'menoobedrosian/exp008-a-20260926',
         'adapter': 'menoobedrosian/exp008-adapter-20260926',
         'public': 'menoobedrosian/exp008-public-dynamic-reproduction'}


def event(kind, **values):
    row = {'utc': datetime.now(timezone.utc).isoformat(), 'event': kind, **values}
    with LEDGER.open('a') as out:
        out.write(json.dumps(row) + '\n')
    print(json.dumps(row), flush=True)


def save(state):
    temporary = STATE.with_suffix('.tmp')
    temporary.write_text(json.dumps(state, indent=2) + '\n')
    temporary.replace(STATE)


def as_json(value):
    return json.loads(str(value))


def validate(arm, folder):
    path = folder / 'submission.csv'
    receipt = json.loads((folder / 'exp008_receipt.json').read_text())
    digest = hashlib.sha256(path.read_bytes()).hexdigest()
    assert receipt['arm'] == arm and receipt['submission_sha256'] == digest
    with path.open() as inp:
        reader = csv.DictReader(inp)
        assert reader.fieldnames == ['molecule_id', 'smiles']
        rows = list(reader)
    sample = ROOT / 'data/raw/release-34c45718efeb03b9/sample_submission.csv'
    with sample.open() as inp:
        expected = [row['molecule_id'] for row in csv.DictReader(inp)]
    assert [row['molecule_id'] for row in rows] == expected
    assert len(set(expected)) == len(expected) == receipt['rows']
    for row in rows:
        guesses = row['smiles'].split(';')
        assert 1 <= len(guesses) <= 25 and all(guesses)
        if arm != 'public':
            assert len(guesses) == len(set(guesses))
    if arm == 'a':
        assert digest == 'cfa3dfe35783253a33e4c5d958937d5ee639dd02a78f6e5291c58c081414a1fd', 'A changed from verified EXP003 deployment'
    if arm == 'adapter':
        full = list((PRIVATE / 'runs').glob('adapter_full_*/local_receipt.json'))
        if not full:
            return None
        matches = [p for p in full if json.loads(p.read_text())['submission_sha256'] == digest]
        assert matches, 'Adapter local/Kaggle submission mismatch'
    return {'rows': len(rows), 'sha256': digest}


def main():
    api = KaggleApi(); api.authenticate()
    state = json.loads(STATE.read_text()) if STATE.exists() else {}
    started = time.monotonic()
    while time.monotonic() - started < 6 * 3600:
        # Avoid duplicate requests after an ambiguous submit response by reconciling descriptions.
        submissions = [as_json(x) for x in api.competition_submissions(COMP, page_size=20)]
        for arm, slug in SLUGS.items():
            current = state.setdefault(arm, {'slug': slug, 'version': 1})
            if current.get('score') is not None or current.get('terminal_error'):
                continue
            message = f'EXP008 frozen {arm} v1; submission sprint'
            existing = [s for s in submissions if s.get('description') == message]
            if existing:
                sub = existing[0]
                compact = {key: sub.get(key) for key in ['ref', 'status', 'publicScore', 'errorDescription']}
                if compact != current.get('submission'):
                    current['submission'] = compact
                    event('submission_status', arm=arm, **compact)
                score = sub.get('publicScore')
                if score not in (None, ''):
                    current['score'] = float(score)
                    event('score', arm=arm, score=current['score'], submission_id=sub.get('ref'))
                elif sub.get('status') in ('ERROR', 'FAILED', 'CANCELLED') or (sub.get('status') == 'COMPLETE' and sub.get('errorDescription')):
                    current['terminal_error'] = compact
                save(state)
                continue
            # Adapter isn't pushed until its independent dynamic smoke succeeds.
            if arm == 'adapter' and not (EXP / 'manifests/adapter_pushed.json').exists():
                continue
            status = as_json(api.kernels_status(slug))
            if status != current.get('kernel_status'):
                current['kernel_status'] = status
                event('kernel_status', arm=arm, **status)
                save(state)
            if status['status'] in ('ERROR', 'CANCELLED'):
                current['terminal_error'] = status
                event('kernel_failed', arm=arm, **status)
                save(state)
                continue
            if status['status'] != 'COMPLETE':
                continue
            folder = PRIVATE / 'runs' / f'kaggle_{arm}_v1'
            if not (folder / 'exp008_receipt.json').exists():
                api.kernels_output(slug + '/1', str(folder), file_pattern=r'(submission\.csv|exp008_receipt\.json|.*\.log)$')
            checked = validate(arm, folder)
            if checked is None:
                continue
            current['validation'] = checked
            # Save intent first; next iteration reconciles API descriptions before any retry.
            if current.get('submit_requested'):
                continue
            current['submit_requested'] = True
            save(state)
            response = as_json(api.competition_submit_code('submission.csv', message, COMP, slug, 1, quiet=True))
            current['submit_response'] = response
            event('submitted', arm=arm, **response)
            save(state)
        if all(s.get('score') is not None or s.get('terminal_error') for s in state.values()) and len(state) == 3:
            event('monitor_finished')
            return
        time.sleep(45)
    event('monitor_timebox', detail='Inspect saved state; do not call pending submissions complete.')


if __name__ == '__main__':
    main()
