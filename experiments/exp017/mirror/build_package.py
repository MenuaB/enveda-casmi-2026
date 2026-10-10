#!/usr/bin/env python
"""Build the Kaggle-ready, self-contained Mirror scorer package `exp017-mirror-v1/` (CPU only; never touches Kaggle).

  runner / gl_fuse / shim   <- experiments/exp017/mirror/pkg_src/   (gl_fuse.py + shim/ are byte-identical to the champion's)
  src/ms_pred               <- EXP009 sources/ms-pred/src/ms_pred   (byte-identical copy of the same file subset the champion's
                               casmi26-glacier ships; the champion's copy differs from EXP009's only by CRLF line endings)
  ckpt/mirror.pt            <- EXP016 models/mirror/best.ckpt re-saved as {hyper_parameters, state_dict, source}
                               (the raw format ckpt/glacier.pt of the champion uses); the state dict is PROVEN tensor-for-tensor
                               (bitwise) identical to the original by reloading both files in a fresh process.
  MANIFEST.json, dataset-metadata.json, README.md, LICENSE-NOTICE.txt

usage: build_package.py [--out DIR] [--parity-json FILE] [--runtime-json FILE]
"""
import argparse, hashlib, json, os, shutil, subprocess, sys, time
from pathlib import Path

REPO = Path(__file__).resolve().parents[3]
SRC = Path(__file__).resolve().parent / 'pkg_src'
DATA = Path('/mnt/weka/mbedrosian/data/enveda-casmi-2026')
EXP009_SRC = DATA / 'CASMI_Experiment_009/sources/ms-pred/src/ms_pred'
EXP009_LICENSE = DATA / 'CASMI_Experiment_009/sources/ms-pred/LICENSE'
CHAMP = DATA / 'CASMI_Experiment_012/assets/casmi26-glacier'
CKPT = DATA / 'CASMI_Experiment_016/models/mirror/best.ckpt'
CKPT_SHA = '7dbf47c4a1839a8e275b45b4a6fdc24840ecaeed038767b9ed5443344d0090b4'
BASE_SHA = '5a47cecca707d3abd5a49c7dbac99d100aa2a586d5d4f848f1e8e35140d7db11'
DEFAULT_OUT = DATA / 'CASMI_Experiment_017/mirror_pkg/exp017-mirror-v1'
PY = '/mnt/weka/mbedrosian/code/enveda-casmi-2026/CASMI_Experiment_001/.uv-analogue/bin/python'


def sha256(path):
    h = hashlib.sha256()
    with open(path, 'rb') as f:
        for b in iter(lambda: f.read(1 << 20), b''):
            h.update(b)
    return h.hexdigest()


def git(*a):
    return subprocess.run(['git', '-C', str(REPO)] + list(a), stdout=subprocess.PIPE, text=True).stdout.strip()


def convert_ckpt(out_pt):
    import torch
    c = torch.load(CKPT, map_location='cpu', weights_only=True)
    sd = {k: v.detach().cpu().contiguous() for k, v in c['state_dict'].items()}
    hp = {k: v for k, v in dict(c['hyper_parameters']).items()}
    src = (f'EXP016 Mirror = ms-pred GLACIER fine-tuned on both polarities from the MassSpecGym checkpoint sha256 {BASE_SHA}; '
           f'original best.ckpt sha256 {CKPT_SHA} (epoch {c.get("epoch")}, global_step {c.get("global_step")}, '
           f'pytorch-lightning {c.get("pytorch-lightning_version")}); re-saved as raw {{hyper_parameters, state_dict, source}}')
    torch.save({'hyper_parameters': hp, 'state_dict': sd, 'source': src}, out_pt)


PROOF = r'''
import hashlib, json, sys, torch
a = torch.load(sys.argv[1], map_location="cpu", weights_only=True)
b = torch.load(sys.argv[2], map_location="cpu", weights_only=True)
sa, sb = a["state_dict"], b["state_dict"]
assert list(sa.keys()) == list(sb.keys()), "key order / set differs"
assert dict(a["hyper_parameters"]) == dict(b["hyper_parameters"]), "hyper_parameters differ"
def digest(sd):
    h = hashlib.sha256()
    for k, v in sd.items():
        t = v.detach().cpu().contiguous()
        h.update(k.encode()); h.update(str(t.dtype).encode()); h.update(str(tuple(t.shape)).encode())
        h.update(t.view(torch.uint8).numpy().tobytes() if t.numel() else b"")
    return h.hexdigest()
n = 0; nelem = 0
for k in sa:
    x, y = sa[k], sb[k]
    assert x.dtype == y.dtype and x.shape == y.shape, k
    assert torch.equal(x, y), k
    assert x.contiguous().view(torch.uint8).numpy().tobytes() == y.contiguous().view(torch.uint8).numpy().tobytes(), k   # bitwise
    n += 1; nelem += x.numel()
da, db = digest(sa), digest(sb)
assert da == db
print(json.dumps({"tensors": n, "elements": nelem, "dtypes": sorted({str(v.dtype) for v in sa.values()}),
                  "state_dict_digest_sha256": da, "bitwise_identical": True, "torch": torch.__version__}))
'''


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--out', default=str(DEFAULT_OUT))
    ap.add_argument('--parity-json', default=None)
    ap.add_argument('--runtime-json', default=None)
    a = ap.parse_args()
    out = Path(a.out)
    assert sha256(CKPT) == CKPT_SHA, 'best.ckpt sha256 mismatch'
    if out.exists():
        shutil.rmtree(out)
    out.mkdir(parents=True)

    # --- code
    for name in ('gl_runner.py', 'gl_fuse.py'):
        shutil.copyfile(SRC / name, out / name)
    shutil.copytree(SRC / 'shim', out / 'shim', ignore=shutil.ignore_patterns('__pycache__'))

    # --- ms_pred subset (same file list as the champion package), byte-identical to EXP009
    champ_manifest = json.load(open(CHAMP / 'MANIFEST.json'))
    ms_files = sorted(k for k in champ_manifest['files'] if k.startswith('src/ms_pred/') and not k.endswith('LICENSE'))
    crlf_only, identical = [], []
    for rel in ms_files:
        rel_in = rel[len('src/ms_pred/'):]
        dst = out / rel
        dst.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(EXP009_SRC / rel_in, dst)
        ch = (CHAMP / rel).read_bytes()
        mine = dst.read_bytes()
        (identical if ch == mine else crlf_only if ch.replace(b'\r\n', b'\n') == mine.replace(b'\r\n', b'\n') else []).append(rel)
        assert ch.replace(b'\r\n', b'\n') == mine.replace(b'\r\n', b'\n'), f'{rel}: differs from champion beyond CRLF'
    shutil.copyfile(EXP009_LICENSE, out / 'src/ms_pred/LICENSE')

    # --- checkpoint
    (out / 'ckpt').mkdir()
    convert_ckpt(out / 'ckpt/mirror.pt')
    r = subprocess.run([PY, '-c', PROOF, str(CKPT), str(out / 'ckpt/mirror.pt')], stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
    if r.returncode != 0:
        raise SystemExit('checkpoint equality proof FAILED:\n' + r.stderr[-2000:])
    proof = json.loads(r.stdout.strip().splitlines()[-1])
    print('checkpoint proof:', proof)

    # --- docs
    (out / 'LICENSE-NOTICE.txt').write_text(LICENSE_NOTICE)
    (out / 'README.md').write_text(README)
    (out / 'dataset-metadata.json').write_text(json.dumps({
        'id': 'menoobedrosian/exp017-mirror-v1',
        'title': 'CASMI EXP017 Mirror scorer v1',
        'subtitle': 'Private bipolar GLACIER (Mirror) isomer re-scorer, drop-in for casmi26-glacier',
        'description': ('Private competition dependency: EXP016 Mirror (ms-pred GLACIER fine-tuned on both polarities from the '
                        'MassSpecGym checkpoint), runner gl_runner.py (same CLI as casmi26-glacier), gl_fuse.py, ms_pred inference '
                        'subset (MIT), pure-torch DGL / torch_scatter shims + real LinSATNet 0.1.3 (MIT). Private use only; see LICENSE-NOTICE.txt.'),
        'isPrivate': True,
        'licenses': [{'name': 'other'}],
    }, indent=2) + '\n')

    # --- manifest
    files = {}
    for p in sorted(out.rglob('*')):
        if p.is_file() and p.name != 'MANIFEST.json':
            files[str(p.relative_to(out))] = {'bytes': p.stat().st_size, 'sha256': sha256(p)}
    exp009_sha = {rel: sha256(EXP009_SRC / rel[len('src/ms_pred/'):]) for rel in ms_files}
    man = {
        'name': 'exp017-mirror-v1',
        'kaggle_id': 'menoobedrosian/exp017-mirror-v1',
        'built': time.strftime('%Y-%m-%dT%H:%M:%S'),
        'model': 'Mirror = ms-pred GLACIER (glacier.JointModel) fine-tuned on positive AND negative mode (EXP016 arm A)',
        'interface': {
            'runner': 'gl_runner.py <pkg> <in.json> <out.json> [--device cuda] [--budget S] [--site DIR] [--wheels DIR] '
                      '[--bs 32] [--batching atoms|fixed] [--chunk-jobs 3000] [--threads N] [--memfrac F] [--nondeterministic] '
                      '[--adducts a,b] [--strict-rdkit] [--ckpt FILE]',
            'driver': 'gl_fuse.run_gl(PKG, items, workdir=, device=, budget_s=, site=, wheels=)  (gl_fuse.py == champion, sha256 '
                      + sha256(out / 'gl_fuse.py') + ')',
            'input_items': '[{mid, cands: [smiles], spectra: [{mz, it, prec, adduct, mode, instrument, ce_ev, ce_orig, ce_units | ce}]}] '
                           '(fuse.build_ice_input(..., covered_only=False))',
            'output': '{mid: {smiles: score | null}}',
            'meta_champion_keys': ['status', 'n_mols', 'n_mols_covered', 'n_mols_scored', 'n_cands', 'n_scored', 'seconds',
                                   'pred_per_s', 'device', 'rdkit', 'max_mem_gb'],
            'meta_added_keys': ['adducts_supported', 'adducts_trained_exp016', 'n_spectra', 'n_spectra_covered',
                                'n_spectra_unsupported', 'unsupported_adducts', 'by_adduct', 'by_polarity', 'instrument_tokens',
                                'n_ce_nan_filled', 'n_ce_clipped', 't_load', 't_pred', 't_feat', 't_gpu', 't_post', 'n_pred',
                                'n_pred_fail', 'n_pred_cache_hits', 'bs_final', 'batching', 'deterministic'],
        },
        'checkpoint': {
            'original_path': str(CKPT), 'original_sha256': CKPT_SHA, 'converted_file': 'ckpt/mirror.pt',
            'converted_sha256': files['ckpt/mirror.pt']['sha256'], 'msg_base_sha256': BASE_SHA,
            'state_dict_proof': proof,
        },
        'ms_pred': {
            'upstream': 'https://github.com/coleygroup/ms-pred', 'commit': '708148c2a8eb0c32120644436fefd2fe90cd2214',
            'source': str(EXP009_SRC), 'files_byte_identical_to_exp009': True,
            'identical_to_champion_casmi26_glacier': identical, 'champion_differs_only_by_crlf': crlf_only,
            'exp009_sha256': exp009_sha,
        },
        'shim': {
            'dgl, torch_scatter': 'byte-identical to the champion casmi26-glacier/shim (pure-torch stand-ins); featurisation verified bit-identical to real DGL 2.1.0 on 234 molecule/adduct feature sets',
            'LinSATNet': 'REAL LinSATNet 0.1.3 (MIT, Wang et al. ICML 2023; pure python + torch) copied from the EXP009 deps (RECORD hashes verified), NOT the champion\'s '
                         'pure-torch stand-in: the stand-in changes the discrete breakpoint selection (14 of 64 CPU predictions differ from the harness, max |dI| 193) whereas real LinSATNet '
                         'reproduces the harness bit-for-bit (0 of 64)',
        },
        'source_commit': {'repo_branch': git('rev-parse', '--abbrev-ref', 'HEAD'), 'repo_head': git('rev-parse', 'HEAD'),
                          'exp016_scored_jobs_commit': '3615d36d8625b8a19710b98c9200f64491fb76af',
                          'harness_tag_v1.2': '82ae6740e51eb3eb4023ce0887440566692b0dc5',
                          'runner_source': 'experiments/exp017/mirror/pkg_src/gl_runner.py'},
        'licence_notes': LICENSE_NOTICE.strip().splitlines(),
        'no_nist_data': True,
        'files': files,
    }
    if a.parity_json and Path(a.parity_json).exists():
        man['parity_test'] = json.load(open(a.parity_json))
    if a.runtime_json and Path(a.runtime_json).exists():
        man['runtime_test'] = json.load(open(a.runtime_json))
    man['adducts'] = adduct_lists(out)
    (out / 'MANIFEST.json').write_text(json.dumps(man, indent=1) + '\n')
    print('built', out, 'files', len(files), 'total MB', round(sum(f['bytes'] for f in files.values()) / 1e6, 1))


def adduct_lists(out):
    """exact adduct lists straight from the packaged ms_pred (CPU import in a clean subprocess)."""
    code = (
        "import sys, json, types\n"
        f"sys.path.insert(0, '{out}')\n"
        "import gl_runner as g\n"
        f"ns = types.SimpleNamespace(pkg='{out}', site='/mnt/weka/mbedrosian/data/enveda-casmi-2026/CASMI_Experiment_014/runs/final_full_v2/ice_site', wheels=None, strict_rdkit=False)\n"
        "g.setup_env(ns, lambda *a: None)\n"
        "import ms_pred.common as c\n"
        "print(json.dumps({'ion2onehot_pos': dict(sorted(c.ion2onehot_pos.items())), 'instrument2onehot_pos': c.instrument2onehot_pos}))\n")
    r = subprocess.run([PY, '-c', code], stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
    if r.returncode != 0:
        return {'error': r.stderr[-800:]}
    d = json.loads(r.stdout.strip().splitlines()[-1])
    trained = ['[M+H]+', '[M+Na]+', '[M+K]+', '[M+NH4]+', '[M-H2O+H]+', '[M]+', '[M-H]-', '[M+Cl]-']
    return {
        'supported_for_scoring (keys of ms_pred.common.ion2onehot_pos)': sorted(d['ion2onehot_pos']),
        'adduct_class_index': d['ion2onehot_pos'],
        'adduct_embedder_rows_in_checkpoint': 14,
        'instrument_tokens': d['instrument2onehot_pos'],
        'trained_in_exp016_fine_tune (supported AND present in the 500k training subset)': trained,
        'supported_but_untrained_in_exp016 (classes 6-9, 12, 13 and aliases: only the MassSpecGym pre-training touched them)':
            ['[M+H-2H2O]+', '[M-H4O2+H]+', '[M+H-H3N]+', '[M+H-NH3]+', '[M-H3N+H]+', '[M-NH3+H]+', '[M+H-CH2O2]+',
             '[M+CHO2]-', '[M-H2O-H]-', '[M-H-H2O]-', '[M-H-CO2]-'],
        'competition_test_adducts_NOT_supported': ['[M+CH2O2-H]-', '[M+C2H4O2-H]-'],
        'note': 'literal string match, as in EXP016 (obs.adduct in set(common.ion2onehot_pos)); [M+CH2O2-H]- (formate) is NOT '
                'mapped to [M+CHO2]- because EXP016 neither trained nor evaluated that mapping',
    }


LICENSE_NOTICE = """Third-party components redistributed in this dataset (unmodified unless stated):

- src/ms_pred/ : subset of ms-pred (https://github.com/coleygroup/ms-pred, commit 708148c2a8eb), MIT License, Copyright (c) 2023
  Samuel Goldman -- full text in src/ms_pred/LICENSE.  Byte-identical to the EXP009 working copy (the champion's casmi26-glacier copy
  differs only by CRLF line endings).  Only the modules needed for GLACIER inference are included.
- ckpt/mirror.pt : derived work: the open MassSpecGym-trained GLACIER weights published by the ms-pred authors (MIT, sha256
  5a47cecca707d3ab...) fine-tuned by us (EXP016) on 500k positive- and negative-mode spectra, ~97 % of them from the host-provided
  CASMI26 train.parquet (ingest libraries enveda-180, riken, pluskal_ms2, gnps, mona, massbank, spectraverse, msdial) plus ~14k
  spectra of MassBank 2026.03 and Enveda-180 (Zenodo) from the EXP015 spectra store; no NIST / METLIN / restricted data or
  weights were used and no data is redistributed in this dataset.
  Re-saved as {hyper_parameters, state_dict, source} only (optimizer / trainer state dropped; tensors bit-identical, fp32).
  Distributed under the same MIT terms as its parent; private use for the CASMI26 competition only.
- shim/dgl, shim/torch_scatter : pure-torch stand-ins for the DGL / torch_scatter functions ms-pred inference uses (unchanged from the
  casmi26-glacier package).  shim/LinSATNet : the real LinSATNet 0.1.3 source (Wang et al., ICML 2023, MIT, Copyright (c) 2023
  Thinklab@SJTU; licence text in shim/LinSATNet/LICENSE), used for GLACIER's breakpoint selection.
- gl_fuse.py : unchanged from the casmi26-glacier package.  gl_runner.py : fork of casmi26-glacier/gl_runner.py with the EXP016
  harness scoring semantics; the spectral-entropy kernels are copied from our own casmi_harness (Li et al. 2021 definition).
- No wheels are shipped: the runner uses the wheels of the casmi26-iceberg dataset through --site / --wheels (rdkit 2025.3.6
  BSD-3-Clause, pytorch_lightning / torchmetrics / lightning_utilities Apache-2.0, einops MIT).
"""

README = """# exp017-mirror-v1 -- Mirror (bipolar fine-tuned GLACIER) isomer re-scorer

Drop-in replacement for `casmi26-glacier` (same `gl_runner.py` CLI, `items` input, `{mid: {smiles: score|null}}` output, meta JSON
keys + per-adduct / per-polarity counts, same `gl_fuse.py`).  Scores = mean entropy similarity (0.02 Da) between the
Mirror-predicted spectrum and each supported query spectrum, with the EXP016 harness semantics (see the docstring of gl_runner.py).

```python
MIRROR_PKG = os.path.dirname(find('exp017-mirror-v1/**/gl_runner.py'))
sys.path.append(MIRROR_PKG)
import gl_fuse
items = ice_fuse.build_ice_input(te, cands, covered_only=False)     # ALL spectra; the runner ignores unsupported adducts
MIRROR = gl_fuse.run_gl(MIRROR_PKG, items, workdir='/kaggle/working/mirror_work', device='cuda', budget_s=4000,
                        site='/kaggle/working/ice_site', wheels=os.path.join(ICE_PKG, 'wheels'))
order = gl_fuse.rerank_multi(smis, keys, scores, formulas, [MIRROR.get(mid, {})], [1.0], top_n=60)
```

Supported adducts (positive AND negative mode): every key of `ms_pred.common.ion2onehot_pos`; the competition's [M+H]+, [M+Na]+,
[M+K]+, [M+NH4]+, [M-H2O+H]+, [M]+, [M-H]-, [M+Cl]- are covered, [M+CH2O2-H]- and [M+C2H4O2-H]- are not (null).
Uploading: push with `--dir-mode zip` (the Kaggle CLI skips sub-directories otherwise) and check that `ckpt/`, `src/`, `shim/` exist.
"""

if __name__ == '__main__':
    main()
