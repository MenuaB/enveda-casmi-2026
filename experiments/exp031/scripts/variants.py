"""EXP031 - fast hidden readings (user order 2026-11-17: use the five daily submissions on fast, simple ideas; the hidden set judges an idea, no local proxy gate).

One variant = the N1b notebook (EXP030 package n1b, public .492) with declared text edits in named cells and / or the EXP030 reranker stage (build_r1.py) with a
chosen `use`. Mounts, fixture dataset (exp030-fixture-n1b), guard, fast-path switch and arm label are N1b's, byte for byte, so the checks that protect a submission
slot (48-molecule replay, fast-path proof) run on every variant with N1b's inputs.

    variants.py --list
    variants.py --name ov70      -> CASMI_Experiment_031/package/ov70/{kaggle/exp031_ov70.ipynb, kaggle/kernel-metadata.json, package_record.json}

The Mirror variants (mw2, mw4) are the one exception to "cells after the guard only": they carry EXP027's MIRROR-W2 port (EXP024's B1 arm) into N1b's embedded
pipeline, which is A0's byte for byte, so the pipeline cell, the guard (commit-time Mirror smoke) and one verification cell before the guard differ (`mirror_port`).
"""
from __future__ import annotations

import argparse
import ast
import hashlib
import importlib.util
import json
import re
import shutil
import subprocess
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(REPO / "experiments/exp025/scripts"))
sys.path.insert(0, str(REPO / "experiments/exp030/scripts"))
import build_a0 as A      # noqa: E402
import build_r1 as BR     # noqa: E402
import n2_port as N2     # noqa: E402  (EXP031 N2: the public .505 chain's cells on N1b's packaging)
import vt_port as VT     # noqa: E402  (EXP031 N2V: the public .509 chain's last cell, the virtual tier)
import fwd_port as FW    # noqa: E402  (EXP031 FWD: a last forward-model re-rank of the final lists, after the tier)
import doc_port as DC    # noqa: E402  (EXP031 DOC: a documentation re-rank of the final lists, before the forward re-rank or last)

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

# LNET: library analogues. Source C is loaded as in OVG but takes no part in the exact-match promotion; all three libraries vote on the list by analogy.
LNET_SKIP_OLD = "                        cos, n_matched = calc_cosine(q_mz, q_it, ref[2], ref[3])\n"
LNET_SKIP_NEW = "                        if len(ref) > 7: continue   # EXP031 LNET: Source C rows are used for analogues only\n" + LNET_SKIP_OLD
LNET_OLD = "        LIB_TAU = 0.90      # Protect queries already strong in pipeline library\n"
LNET_NEW = LNET_OLD + """
        # ===== EXP031 LNET: library analogues. Every test molecule's spectra (merged per precursor like the network cell's) are compared with every reference
        # spectrum of the same ion mode by modified cosine: a binned sparse product over fragments and neutral losses first (an upper bound of the score),
        # then the exact greedy score for the best LN_TOPM. The known structures of the analogues (score >= LN_TAU, >= LN_MINPK matched peaks) vote on the
        # molecule's list like the network cell's neighbours: order = z(-log rank) + LN_LAM * z(sum score^4 * Tanimoto). Runs before the exact-match
        # promotion; molecules protected by LIB_TAU are left alone. Any error -> the lists stay as they were.
        EXP029_OVERLAY_COUNTS['lnet'] = {'status': 'not run'}
        _ln_keep = sub['smiles'].copy()
        _ln_R = _ln_MT = None
        try:
            from scipy import sparse as _ln_sp
            from rdkit import Chem as _ln_Chem, DataStructs as _ln_DS
            from rdkit.Chem import rdFingerprintGenerator as _ln_rfg
            _ln_t0 = time.monotonic()
            LN_TAU, LN_LAM, LN_MINPK, LN_TOPM, LN_KEEP, LN_BIN, LN_RPK, LN_QPK, LN_BUDGET_S = 0.6, 0.35, 6, 100, 10, 0.02, 40, 120, 1500.0
            LN_NB = int(3000.0 / LN_BIN) + 4
            def _ln_vec(mz, it, prec, k):
                ok = (mz < prec - 1.5) & (it > 0)
                mz, it = mz[ok], it[ok]
                if len(mz) < LN_MINPK: return None
                o = np.argsort(-it, kind='stable')[:k]; mz, w = mz[o], np.sqrt(it[o]); oo = np.argsort(mz, kind='stable')
                return mz[oo], (w / max(float(np.linalg.norm(w)), 1e-12))[oo].astype(np.float32)
            def _ln_bins(x):   # the bins a +-0.0101 window around x can touch, each paired with its peak index once
                a, b, c = np.floor((x - 0.0101) / LN_BIN), np.floor(x / LN_BIN), np.floor((x + 0.0101) / LN_BIN)
                k2, k3 = b != a, c != b
                return np.concatenate([a, b[k2], c[k3]]), np.concatenate([np.arange(len(x)), np.nonzero(k2)[0], np.nonzero(k3)[0]])
            def _ln_mcos(qm, qw, qp, rm, rw, rp):
                sh = qp - rp; pairs = []
                for off in ((0.0,) if abs(sh) < 0.005 else (0.0, sh)):
                    lo = np.searchsorted(rm, qm - off - 0.0101, 'left'); hi = np.searchsorted(rm, qm - off + 0.0101, 'right')
                    for i in np.nonzero(hi > lo)[0]:
                        for j in range(lo[i], hi[i]): pairs.append((float(qw[i]) * float(rw[j]), int(i), j))
                pairs.sort(reverse=True); ui, uj, s, n = set(), set(), 0.0, 0
                for v, i, j in pairs:
                    if i in ui or j in uj: continue
                    ui.add(i); uj.add(j); s += v; n += 1
                return s, n
            # reference vectors and the bin x reference matrix, per ion mode
            _ln_R = {1: [], -1: []}
            for _ln_r in refs:
                if _ln_r[0] not in _ln_R: continue
                _ln_v = _ln_vec(_ln_r[2], _ln_r[3], _ln_r[1], LN_RPK)
                if _ln_v is not None: _ln_R[_ln_r[0]].append((_ln_v[0], _ln_v[1], float(_ln_r[1]), _ln_r[5]))
            _ln_MT = {}
            for _ln_md, _ln_l in _ln_R.items():
                if not _ln_l: continue
                _ln_len = np.array([len(v[0]) for v in _ln_l]); _ln_rows = np.repeat(np.arange(len(_ln_l), dtype=np.int32), _ln_len)
                _ln_mz = np.concatenate([v[0] for v in _ln_l]); _ln_w = np.concatenate([v[1] for v in _ln_l]); _ln_pr = np.repeat(np.array([v[2] for v in _ln_l]), _ln_len)
                _ln_cf = np.clip(np.floor(_ln_mz / LN_BIN), 0, LN_NB - 1).astype(np.int32)
                _ln_cn = (LN_NB + np.clip(np.floor((_ln_pr - _ln_mz) / LN_BIN), 0, LN_NB - 1)).astype(np.int32)
                _ln_MT[_ln_md] = _ln_sp.csr_matrix((np.concatenate([_ln_w, _ln_w]), (np.concatenate([_ln_cf, _ln_cn]), np.concatenate([_ln_rows, _ln_rows]))),
                                                   shape=(2 * LN_NB, len(_ln_l)), dtype=np.float32)
                del _ln_len, _ln_rows, _ln_mz, _ln_w, _ln_pr, _ln_cf, _ln_cn
            _ln_build_s = round(time.monotonic() - _ln_t0, 1)
            # query vectors: one per (molecule, ion mode, precursor), the spectra of that precursor merged
            _ln_lists = {str(m): [x for x in str(s).split(';') if x] for m, s in zip(sub['molecule_id'].astype(str), sub['smiles'].astype(str))}
            _ln_Q = []
            for _ln_mid, _ln_ql in queries.items():
                if len(_ln_lists.get(_ln_mid, [])) < 2 or lib_max.get(_ln_mid, 0.0) >= LIB_TAU: continue
                _ln_g = {}
                for _ln_q in _ln_ql: _ln_g.setdefault((_ln_q['mode'], round(_ln_q['prec'], 2)), []).append(_ln_q)
                for (_ln_md, _ln_p2), _ln_qs in sorted(_ln_g.items()):
                    _ln_qp = float(np.median([q['prec'] for q in _ln_qs]))
                    _ln_mz = np.concatenate([q['mz'] for q in _ln_qs])
                    _ln_it = np.concatenate([q['it'] / max(float(q['it'].max()) if len(q['it']) else 1.0, 1e-9) for q in _ln_qs])
                    _ln_k = _ln_mz < _ln_qp - 1.5; _ln_mz, _ln_it = _ln_mz[_ln_k], _ln_it[_ln_k]
                    if len(_ln_mz) < LN_MINPK: continue
                    _ln_u, _ln_inv = np.unique(np.round(_ln_mz, 2), return_inverse=True); _ln_wm = np.zeros(len(_ln_u)); np.maximum.at(_ln_wm, _ln_inv, _ln_it)
                    _ln_o = np.argsort(-_ln_wm, kind='stable')[:LN_QPK]; _ln_u, _ln_wm = _ln_u[_ln_o], np.sqrt(_ln_wm[_ln_o]); _ln_oo = np.argsort(_ln_u)
                    _ln_Q.append((_ln_mid, _ln_md, _ln_u[_ln_oo], (_ln_wm / max(float(np.linalg.norm(_ln_wm)), 1e-12))[_ln_oo], _ln_qp))
            # search
            _ln_H = {}; _ln_nq = _ln_nexact = 0; _ln_trunc = False
            for _ln_mid, _ln_md, _ln_qm, _ln_qw, _ln_qp in _ln_Q:
                if time.monotonic() - _ln_t0 > LN_BUDGET_S: _ln_trunc = True; break
                if _ln_md not in _ln_MT: continue
                _ln_nq += 1
                _ln_bf, _ln_if = _ln_bins(_ln_qm); _ln_bn, _ln_in = _ln_bins(_ln_qp - _ln_qm)
                _ln_cols = np.concatenate([np.clip(_ln_bf, 0, LN_NB - 1), LN_NB + np.clip(_ln_bn, 0, LN_NB - 1)]).astype(np.int32)
                _ln_qv = _ln_sp.csr_matrix((np.concatenate([_ln_qw[_ln_if], _ln_qw[_ln_in]]).astype(np.float32), (np.zeros(len(_ln_cols), dtype=np.int32), _ln_cols)),
                                           shape=(1, 2 * LN_NB), dtype=np.float32)
                _ln_sc = np.asarray((_ln_qv @ _ln_MT[_ln_md]).todense()).ravel()
                _ln_cand = np.nonzero(_ln_sc >= LN_TAU)[0]
                if len(_ln_cand) > LN_TOPM: _ln_cand = _ln_cand[np.argsort(-_ln_sc[_ln_cand], kind='stable')[:LN_TOPM]]
                for _ln_ri in _ln_cand:
                    _ln_rm, _ln_rw, _ln_rp, _ln_rs = _ln_R[_ln_md][_ln_ri]
                    _ln_s, _ln_n = _ln_mcos(_ln_qm, _ln_qw, _ln_qp, _ln_rm, _ln_rw, _ln_rp); _ln_nexact += 1
                    if _ln_n >= LN_MINPK and _ln_s >= LN_TAU:
                        _ln_d = _ln_H.setdefault(_ln_mid, {})
                        if _ln_s > _ln_d.get(_ln_rs, 0.0): _ln_d[_ln_rs] = _ln_s
            # vote
            _ln_gen = _ln_rfg.GetMorganGenerator(radius=2, fpSize=2048); _ln_fpc = {}
            def _ln_fp(s):
                if s not in _ln_fpc:
                    m = _ln_Chem.MolFromSmiles(s); _ln_fpc[s] = _ln_gen.GetFingerprint(m) if m is not None else None
                return _ln_fpc[s]
            _ln_z = lambda v: (v - v.mean()) / (v.std() + 1e-9)
            _ln_out = []; _ln_with = _ln_ch = _ln_t1 = _ln_same = 0
            for _ln_mid, _ln_s0 in zip(sub['molecule_id'].astype(str), sub['smiles'].astype(str)):
                _ln_lst = _ln_lists.get(_ln_mid, []); _ln_h = _ln_H.get(_ln_mid)
                if not _ln_h or len(_ln_lst) < 2:
                    _ln_out.append(_ln_s0); continue
                _ln_can = {}
                for _ln_smi, _ln_v in _ln_h.items():
                    _ln_m = _ln_Chem.MolFromSmiles(_ln_smi)
                    if _ln_m is None: continue
                    _ln_c = _ln_Chem.MolToSmiles(_ln_m)
                    if _ln_v > _ln_can.get(_ln_c, 0.0): _ln_can[_ln_c] = _ln_v
                _ln_top = sorted(_ln_can.items(), key=lambda kv: (-kv[1], kv[0]))[:LN_KEEP]
                _ln_base = -np.log(np.arange(1, len(_ln_lst) + 1)); _ln_N = np.zeros(len(_ln_lst)); _ln_hit1 = False
                for _ln_c, _ln_v in _ln_top:
                    _ln_fj = _ln_fp(_ln_c)
                    if _ln_fj is None: continue
                    for _ln_i, _ln_x in enumerate(_ln_lst):
                        _ln_fi = _ln_fp(_ln_x)
                        if _ln_fi is None: continue
                        _ln_tn = _ln_DS.TanimotoSimilarity(_ln_fi, _ln_fj); _ln_N[_ln_i] += _ln_v ** 4 * _ln_tn; _ln_hit1 = _ln_hit1 or _ln_tn >= 0.999
                _ln_with += 1; _ln_same += int(_ln_hit1)
                _ln_o = np.argsort(-(_ln_z(_ln_base) + LN_LAM * _ln_z(_ln_N)), kind='stable'); _ln_new = [_ln_lst[i] for i in _ln_o]
                if _ln_new != _ln_lst: _ln_ch += 1; _ln_t1 += int(_ln_new[0] != _ln_lst[0])
                _ln_out.append(';'.join(_ln_new))
            sub['smiles'] = _ln_out
            EXP029_OVERLAY_COUNTS['lnet'] = {'status': 'ran', 'TAU': LN_TAU, 'LAM': LN_LAM, 'references': {str(k): len(v) for k, v in _ln_R.items()}, 'queries': _ln_nq,
                                             'exact_scores': _ln_nexact, 'molecules_with_analogues': _ln_with, 'with_a_listed_structure': _ln_same,
                                             'changed_lists': _ln_ch, 'top1_changed': _ln_t1, 'truncated': _ln_trunc, 'build_seconds': _ln_build_s,
                                             'seconds': round(time.monotonic() - _ln_t0, 1)}
            print(f"[apex-extlib] EXP031 LNET: {EXP029_OVERLAY_COUNTS['lnet']}", flush=True)
        except Exception as _ln_e:
            import traceback as _ln_tb
            sub['smiles'] = _ln_keep
            EXP029_OVERLAY_COUNTS['lnet'] = {'status': 'exception', 'exception': _ln_tb.format_exc()[-1500:]}
            print(f'[apex-extlib] EXP031 LNET FAILED -> lists unchanged: {_ln_e!r}', flush=True)
        _ln_R = _ln_MT = None
"""

LNET10_NEW = LNET_NEW.replace("= 0.6, 0.35, 6, 100, 10, 0.02, 40, 120, 1500.0", "= 0.6, 1.0, 6, 100, 10, 0.02, 40, 120, 1500.0   # EXP031 LNET10: LN_LAM 0.35 -> 1.0")
assert LNET10_NEW != LNET_NEW

OVG90_USE_NEW = OVG_USE_NEW.replace("and _ovg_best[0] >= TAU:", "and _ovg_best[0] >= 0.90:   # EXP031 OVG90: Source C needs cosine .90\n                   ", 1)
assert OVG90_USE_NEW != OVG_USE_NEW

# ---- the Mirror weight on N1b (EXP024 B1 arm; EXP027 MIRROR-W2 read .478 on A0 .477) ----
D = D30.parent
MIRROR_DIR = D / "CASMI_Experiment_020/mirror_pkg/exp020-mirror-v2"
MIRROR_SLUG = "menoobedrosian/exp020-mirror-v2"
MW2_RECORD = D / "CASMI_Experiment_027/package/mw2_final/package_record.json"     # the port that ran on the hidden set inside A0 (submission 57921943)
BLOB = "FROZEN_B64 = '"
GUARD = "visible-fixture quota-saving guard"
SMOKE_ANCHOR = "    print('EXP025 forward smoke ok', _receipt['forward_smoke'])\n"
MIRROR_VERIFY = '''# ---- EXP031 MW (EXP027 Part F on N1b): verify the private Mirror v2 dataset (fail closed); runs on BOTH paths. Every file of the mount is checked (size + sha256)
# against the dataset's own MANIFEST.json, whose hash is pinned here; the source checkpoint is pinned; the Mirror runner's gl_fuse.py must be the pipeline bundle's copy
# (which the integrity layer above verified). The verified root is handed to the pipeline through the environment. ----
EXP027_MIRROR_MANIFEST_SHA256 = "__MANIFEST__"
EXP027_MIRROR_CKPT_SHA256 = "__CKPT__"
EXP027_MIRROR_LAM = __LAM__
MIRROR_ROOT = _exp025_dataset_root('exp020-mirror-v2')
_x31_manifest = MIRROR_ROOT / 'MANIFEST.json'
if hashlib.sha256(_x31_manifest.read_bytes()).hexdigest() != EXP027_MIRROR_MANIFEST_SHA256:
    raise RuntimeError('EXP031 Mirror manifest hash mismatch')
_x31_man = json.loads(_x31_manifest.read_text())
if _x31_man['checkpoint']['original_sha256'] != EXP027_MIRROR_CKPT_SHA256:
    raise RuntimeError('EXP031 Mirror source checkpoint SHA is not the EXP016 best.ckpt')
_x31_skip = ('dataset-metadata.json', 'MANIFEST.json')
_x31_have = {str(p.relative_to(MIRROR_ROOT)) for p in MIRROR_ROOT.rglob('*') if p.is_file() and p.name not in _x31_skip}
_x31_want = {r for r in _x31_man['files'] if r not in _x31_skip}
if _x31_have != _x31_want:
    raise RuntimeError(f'EXP031 Mirror file set differs: extra={sorted(_x31_have - _x31_want)[:5]} missing={sorted(_x31_want - _x31_have)[:5]}')
for _x31_rel in sorted(_x31_want):
    _x31_p = MIRROR_ROOT / _x31_rel
    if _x31_p.stat().st_size != _x31_man['files'][_x31_rel]['bytes'] or hashlib.sha256(_x31_p.read_bytes()).hexdigest() != _x31_man['files'][_x31_rel]['sha256']:
        raise RuntimeError(f'EXP031 Mirror asset differs from its manifest: {_x31_rel}')
for _x31_rel in ('gl_runner.py', 'gl_fuse.py', 'ckpt/mirror.pt'):
    if _x31_rel not in _x31_want:
        raise RuntimeError(f'EXP031 Mirror asset missing: {_x31_rel}')
_x31_fuse = [r['sha256'] for r in EXP025_ASSET_FILES if r['path'].endswith('casmi26-glacier/gl_fuse.py')]
if len(_x31_fuse) != 1 or _x31_fuse[0] != _x31_man['files']['gl_fuse.py']['sha256']:
    raise RuntimeError('EXP031 the Mirror runner gl_fuse.py is not byte-identical to the pipeline bundle copy')
os.environ['EXP027_MIRROR_ROOT'] = str(MIRROR_ROOT)
print('EXP031 Mirror dataset verified:', len(_x31_want), 'files, weight', EXP027_MIRROR_LAM)
'''


# NEG: evidence AGAINST a candidate. Inserted at the same anchor as LNET (inside the overlay function, before its promotion loop), plus a fail-closed check at the
# end of the overlay cell: a silent no-op would read as "no effect" on the board.
NEG_OLD = "        LIB_TAU = 0.90      # Protect queries already strong in pipeline library\n"
NEG_NEW = NEG_OLD + """
        # ===== EXP031 NEG: a candidate whose OWN training spectra do not match the query. For every listed structure the competition training table's spectra
        # of the same structure (InChIKey14), same ion mode and same precursor (the overlay's 10 ppm window) are compared with the molecule's spectra by the
        # overlay's cosine. A candidate that has such spectra and whose best cosine is below NEG_T is moved behind the candidates without that contradiction
        # (order otherwise kept). The isomer reranker above freezes training structures in their slots; this is the missing other half of that rule.
        # Measured on timsTOF training molecules against reference spectra of other laboratories (scripts/neg_evidence_stats.py): the true structure's best
        # cosine is below .3 in 0.6 % of cases and below .5 in 1.1 %; a wrong structure's in 86 % and 97 %. Runs before the exact-match promotion.
        EXP029_OVERLAY_COUNTS['neg'] = {'status': 'not run'}
        _ng_keep = sub['smiles'].copy()
        try:
            import pyarrow.parquet as _ng_pq
            from rdkit import Chem as _ng_Chem, RDLogger as _ng_RDL
            _ng_RDL.DisableLog('rdApp.*')
            _ng_t0 = time.monotonic()
            NEG_T, NEG_MINPK, NEG_BUDGET_S = __NEG_T__, 3, 1500.0
            _ng_kc = {}
            def _ng_key(_ng_x):
                _ng_k = _ng_kc.get(_ng_x)
                if _ng_k is None:
                    try:
                        _ng_mol = _ng_Chem.MolFromSmiles(_ng_x)
                        _ng_k = _ng_Chem.MolToInchiKey(_ng_mol)[:14] if _ng_mol is not None else ''
                    except Exception:
                        _ng_k = ''
                    _ng_kc[_ng_x] = _ng_k
                return _ng_k
            if _ng_key('CCO') != 'LFQSCWFLJHTTHZ': raise RuntimeError('NEG: InChIKey self-test failed')
            _ng_lists = {_ng_a: [_ng_b for _ng_b in _ng_c.split(';') if _ng_b] for _ng_a, _ng_c in zip(sub['molecule_id'].astype(str), sub['smiles'].astype(str))}
            _ng_want = {_ng_k for _ng_l in _ng_lists.values() for _ng_k in map(_ng_key, _ng_l) if _ng_k}
            _ng_pf = _ng_pq.ParquetFile(os.path.join(os.path.dirname(test_paths[0]), 'train.parquet'))
            _ng_R, _ng_rows = {}, 0
            for _ng_g in range(_ng_pf.metadata.num_row_groups):
                _ng_h = _ng_pf.read_row_group(_ng_g, columns=['inchikey14', 'ionization_mode', 'precursor_mz']).to_pandas()
                _ng_i = np.flatnonzero(_ng_h['inchikey14'].isin(_ng_want).values)
                if len(_ng_i):
                    _ng_s = _ng_pf.read_row_group(_ng_g, columns=['ms2_mzs', 'ms2_normalized_intensities']).take(_ng_i).to_pandas()
                    _ng_hk, _ng_hm, _ng_hp = _ng_h['inchikey14'].values[_ng_i], _ng_h['ionization_mode'].values[_ng_i], _ng_h['precursor_mz'].values[_ng_i]
                    for _ng_j in range(len(_ng_i)):
                        _ng_mz = np.asarray(_ng_s['ms2_mzs'].iat[_ng_j], dtype=np.float64); _ng_in = np.asarray(_ng_s['ms2_normalized_intensities'].iat[_ng_j], dtype=np.float64)
                        _ng_ok = (_ng_mz > 0) & (_ng_in > 0); _ng_mz, _ng_in = _ng_mz[_ng_ok], _ng_in[_ng_ok]
                        if len(_ng_mz) < NEG_MINPK: continue
                        _ng_o = np.argsort(_ng_mz)
                        _ng_R.setdefault(str(_ng_hk[_ng_j]), []).append((1 if 'pos' in str(_ng_hm[_ng_j]).lower() else -1, float(_ng_hp[_ng_j]), _ng_mz[_ng_o], _ng_in[_ng_o]))
                        _ng_rows += 1
                    del _ng_s
                del _ng_h
                if time.monotonic() - _ng_t0 > NEG_BUDGET_S: raise RuntimeError('NEG: time budget exceeded while reading the training table')
            if not _ng_rows: raise RuntimeError('NEG: no training spectrum of any listed structure')
            _ng_read_s = round(time.monotonic() - _ng_t0, 1)
            _ng_out, _ng_ch, _ng_t1, _ng_nbad, _ng_nref, _ng_mols, _ng_cmp = [], 0, 0, 0, 0, 0, 0
            for _ng_mid, _ng_s0 in zip(sub['molecule_id'].astype(str), sub['smiles'].astype(str)):
                _ng_l = _ng_lists.get(_ng_mid, [])
                _ng_q = [_ng_x for _ng_x in queries.get(_ng_mid, []) if len(_ng_x['mz']) >= NEG_MINPK]
                if len(_ng_l) < 2 or not _ng_q:
                    _ng_out.append(_ng_s0); continue
                _ng_flag = []
                for _ng_c in _ng_l:
                    _ng_best = None
                    for _ng_md, _ng_p, _ng_rm, _ng_ri in _ng_R.get(_ng_key(_ng_c), ()):
                        for _ng_x in _ng_q:
                            if _ng_md != _ng_x['mode'] or abs(_ng_p - _ng_x['prec']) > _ng_x['prec'] * 10e-6 + 0.002: continue
                            _ng_cos, _ng_n = calc_cosine(_ng_x['mz'], _ng_x['it'], _ng_rm, _ng_ri); _ng_cmp += 1
                            if _ng_best is None or _ng_cos > _ng_best: _ng_best = _ng_cos
                    _ng_nref += int(_ng_best is not None)
                    _ng_flag.append(_ng_best is not None and _ng_best < NEG_T)
                if time.monotonic() - _ng_t0 > NEG_BUDGET_S: raise RuntimeError('NEG: time budget exceeded while comparing spectra')
                _ng_nbad += sum(_ng_flag); _ng_mols += int(any(_ng_flag))
                _ng_new = [_ng_c for _ng_c, _ng_f in zip(_ng_l, _ng_flag) if not _ng_f] + [_ng_c for _ng_c, _ng_f in zip(_ng_l, _ng_flag) if _ng_f]
                if _ng_new != _ng_l: _ng_ch += 1; _ng_t1 += int(_ng_new[0] != _ng_l[0])
                assert sorted(_ng_new) == sorted(_ng_l)
                _ng_out.append(';'.join(_ng_new) if _ng_new != _ng_l else _ng_s0)
            assert len(_ng_out) == len(sub)
            sub['smiles'] = _ng_out
            EXP029_OVERLAY_COUNTS['neg'] = {'status': 'ran', 'T': NEG_T, 'listed_structures': len(_ng_want), 'training_spectra_read': _ng_rows, 'structures_with_training_spectra': len(_ng_R),
                                            'candidates_with_a_reference': _ng_nref, 'contradicted_candidates': _ng_nbad, 'molecules_with_a_contradiction': _ng_mols,
                                            'changed_lists': _ng_ch, 'top1_changed': _ng_t1, 'comparisons': _ng_cmp, 'read_seconds': _ng_read_s, 'seconds': round(time.monotonic() - _ng_t0, 1)}
            print(f"[apex-extlib] EXP031 NEG: {EXP029_OVERLAY_COUNTS['neg']}", flush=True)
        except Exception as _ng_e:
            import traceback as _ng_tb
            sub['smiles'] = _ng_keep
            EXP029_OVERLAY_COUNTS['neg'] = {'status': 'exception', 'exception': _ng_tb.format_exc()[-1500:]}
            print(f'[apex-extlib] EXP031 NEG FAILED -> lists unchanged: {_ng_e!r}', flush=True)
        _ng_R = None
"""
NEG_END_OLD = "        print('[apex-extlib] overlay failed; existing submission preserved.')"
NEG_END_NEW = NEG_END_OLD + """
    if EXP029_OVERLAY_COUNTS.get('neg', {}).get('status') != 'ran':   # EXP031 NEG: fail closed (a silent no-op would read as "no effect" on the board)
        raise RuntimeError(f"EXP031 NEG did not run: {EXP029_OVERLAY_COUNTS.get('neg')}")"""


def neg_edits(t: float) -> list:
    new = NEG_NEW.replace("__NEG_T__", repr(t))
    assert new != NEG_NEW
    return [(OVL, NEG_OLD, new), (OVL, NEG_END_OLD, NEG_END_NEW)]


# ---- the neural scorer: cell 18 picks the private spectrum-candidate model and averages it with the public 16-epoch one; cell 19 is the layer's receipt ----
SWAP = "def _swap_to_ours(base_bundle):"
NREC = "EXP029_NEURAL_RECEIPT = {"
SC_AVG_OLD = ("            _a['neural_score'] = 0.5 * _z(_a['neural_score'].fillna(0.0)) + 0.5 * _z(_b['neural_score'].fillna(0.0))\n"
              "            _a['neural_cos'] = 0.5 * _a['neural_cos'] + 0.5 * _b['neural_cos'].fillna(0.0)\n"
              "            _a['neural_fp'] = 0.5 * _a['neural_fp'] + 0.5 * _b['neural_fp'].fillna(0.0)\n"
              "            _a['neural_std'] = 0.5 * _a['neural_std'] + 0.5 * _b['neural_std'].fillna(0.0)\n")
SC_AVG_NEW = ("            _x31_wa, _x31_wb = __WA__, __WB__      # EXP031: weight of the public 16-epoch model and of the private model (the source: 0.5, 0.5)\n"
              "            _a['neural_score'] = _x31_wa * _z(_a['neural_score'].fillna(0.0)) + _x31_wb * _z(_b['neural_score'].fillna(0.0))\n"
              "            _a['neural_cos'] = _x31_wa * _a['neural_cos'] + _x31_wb * _b['neural_cos'].fillna(0.0)\n"
              "            _a['neural_fp'] = _x31_wa * _a['neural_fp'] + _x31_wb * _b['neural_fp'].fillna(0.0)\n"
              "            _a['neural_std'] = _x31_wa * _a['neural_std'] + _x31_wb * _b['neural_std'].fillna(0.0)\n"
              "            EXP031_SCORER_WEIGHTS = (_x31_wa, _x31_wb)\n")
SC_REC_OLD = "    print('EXP029 neural receipt', EXP029_NEURAL_RECEIPT, flush=True)\n"
SC_REC_NEW = SC_REC_OLD + ("    if globals().get('EXP031_SCORER_WEIGHTS') != (__WA__, __WB__):   # EXP031: fail closed when the weighted average did not run\n"
                           "        raise RuntimeError(f\"EXP031 scorer weights not applied: {globals().get('EXP031_SCORER_WEIGHTS')}\")\n"
                           "    print('EXP031 scorer weights (public, private)', EXP031_SCORER_WEIGHTS, flush=True)\n")
# a retrained private model (experiments/exp031/scorer): its dataset is mounted beside the v80 one; cell 18 takes exactly that bundle, checks its two hashes and
# builds the model from the bundle's own config (the source reads the public config.json, which fixes width 192 / 3 layers)
SC_PICK_OLD = ("        if not _hits:\n"
               "            print('OURS: private model not found under /kaggle/input, keeping the public bundle')\n"
               "            return base_bundle\n"
               "        _src = _hits[0].parent\n")
SC_PICK_NEW = ("        import hashlib as _x31_hl\n"
               "        _x31_sha = lambda p: _x31_hl.sha256(p.read_bytes()).hexdigest()\n"
               "        # EXP031: our retrained model, found by its content wherever its dataset is mounted (Kaggle stores a one-folder upload flat); v80 stays mounted, unused\n"
               "        _hits = sorted(h for h in _hits if _x31_sha(h) == '__SC_MODEL_SHA__')\n"
               "        if not _hits:\n"
               "            raise RuntimeError('EXP031 scorer: no final_model.pt with the recorded hash under /kaggle/input')\n"
               "        _src = _hits[0].parent\n"
               "        if _x31_sha(_src / 'config_used.json') != '__SC_CONFIG_SHA__':\n"
               "            raise RuntimeError('EXP031 scorer: config_used.json beside the model differs from its record')\n")
SC_CFG_OLD = "        _s.copy2(_P(base_bundle) / 'config.json', _dst / 'config.json')\n"
SC_CFG_NEW = "        _s.copy2(_src / 'config_used.json', _dst / 'config.json')   # EXP031: the retrained model's own architecture (the source copies the public config)\n"
SC_PIN_OLD = "EXP029_NEURAL_RECEIPT['ours_final_model_sha256'] != 'c08d2101154d057890de088be63834eb622468892a3b842512fdc5a65e02ff46'"
SC_PIN_NEW = "EXP029_NEURAL_RECEIPT['ours_final_model_sha256'] != '__SC_MODEL_SHA__'"
SCORER_ROOT = D31 / "scorer"
# a twin of the private model: another checkpoint of the SAME public v80 run, already in the mounted v80 dataset (no new dataset, no training). The refit model
# (final_model.pt: 52 epochs on all identities) gives way to a checkpoint of the 90 % run of the same recipe; architecture, config and the 50/50 average stay.
# Reads whether the chain keeps its score when the scorer is replaced by an equivalent one (11-19: SCB1 and NEUO both lost .02).
V80_TWINS = {"best_validation_model.pt": "f7e2383fe5fc0cc85e7333d308bc7201144574f2eef6b59000570d171e0758a7",    # epoch 52 of the 90 % run, the run's diagnostic .660
             "last_validation_model.pt": "2ff863e7e8d1d17155e4bde38737b1d839299714dc18d5ccd233deb5ba9bca0b"}    # epoch 56 of the 90 % run, .658
SC_TWIN_OLD = "        _s.copy2(_src / 'final_model.pt', _dst / 'final_model.pt')\n"
SC_TWIN_NEW = ("        import hashlib as _x31_hl\n"
               "        _x31_ck = _src / '__TWIN_FILE__'   # EXP031: the same public run's own checkpoint before the refit, in the refit model's place\n"
               "        if _x31_hl.sha256(_x31_ck.read_bytes()).hexdigest() != '__TWIN_SHA__':\n"
               "            raise RuntimeError('EXP031 twin: the checkpoint differs from its record')\n"
               "        _s.copy2(_x31_ck, _dst / 'final_model.pt')\n")


def scorer_twin_edits(filename: str) -> list:
    f = lambda t: t.replace("__TWIN_FILE__", filename).replace("__TWIN_SHA__", V80_TWINS[filename]).replace("__SC_MODEL_SHA__", V80_TWINS[filename])
    return [(SWAP, SC_TWIN_OLD, f(SC_TWIN_NEW)), (NREC, SC_PIN_OLD, f(SC_PIN_NEW))]


def scorer_weight_edits(wa: float, wb: float) -> list:
    f = lambda s: s.replace("__WA__", repr(float(wa))).replace("__WB__", repr(float(wb)))
    return [(SWAP, SC_AVG_OLD, f(SC_AVG_NEW)), (NREC, SC_REC_OLD, f(SC_REC_NEW))]


# NONEU (11-22): what the neural layer is worth in this chain at all. The finalists' neural score becomes minus their pipeline rank, so every later stage that reads
# the neural order (the consensus orders CUSTOM and V2, the final layer's 0.75 / (3 + neural rank)) sees the pipeline's own order: no neural information, every
# weight and constant unchanged. Both scorer passes still run; the outside candidates keep their real scores (they have no pipeline rank).
SC_NONEU_NEW = SC_AVG_OLD + ("            _a['neural_score'] = -_a['baseline_rank'].astype(float)   # EXP031 NONEU: the finalists' neural order = the pipeline's own order\n"
                             "            EXP031_NONEU = int(len(_a))\n")
SC_NONEUREC_NEW = SC_REC_OLD + ("    if not globals().get('EXP031_NONEU'):   # EXP031: fail closed when the neural order was not replaced\n"
                                "        raise RuntimeError('EXP031 NONEU: the neural order was not replaced')\n"
                                "    print('EXP031 NONEU: neural order = pipeline order for', EXP031_NONEU, 'candidates', flush=True)\n")


def scorer_off_edits() -> list:
    return [(SWAP, SC_AVG_OLD, SC_NONEU_NEW), (NREC, SC_REC_OLD, SC_NONEUREC_NEW)]


def scorer_model_edits(run: str) -> list:
    """Edits that put the packaged model of scorer run `run` in the private model's place (read lazily: the package must exist when the variant is built)."""
    rec = json.loads((SCORER_ROOT / "package" / run / "SOURCE.json").read_text())
    f = lambda s: s.replace("__SC_MODEL_SHA__", rec["final_model_sha256"]).replace("__SC_CONFIG_SHA__", rec["config_used_sha256"])
    return [(SWAP, SC_PICK_OLD, f(SC_PICK_NEW)), (SWAP, SC_CFG_OLD, SC_CFG_NEW), (NREC, SC_PIN_OLD, f(SC_PIN_NEW))]


# ---- an average of more than two scorer models (2026-11-20). NEUO (the refit model alone) lost .021 while a twin checkpoint in the refit's place lost .001 / .012:
# the average of two different models is worth far more than the choice between equal ones. Each further model gets its own pass of the notebook's scorer
# (`score_final_lists` with BUNDLE pointing at a bundle built like the source's `ours_bundle`); the result is one weighted z-average over all models. The private
# slot stays the source's refit model (cell 19's pin is unchanged), found by its content because further model datasets may be mounted beside it.
V80_REFIT_SHA = "c08d2101154d057890de088be63834eb622468892a3b842512fdc5a65e02ff46"
PUB16_HOLDOUT = ("best_validation_model.pt", "969d13443fcf168eae1e00e56a8e0ae87dcb16f337cb6dbac959e7cd218f089c")   # the public kit's own 90 % run, epoch 16, diagnostic .484
SC_PINB_NEW = ("        import hashlib as _x31_hl\n"
               "        # EXP031 ensemble: the private slot stays the source's refit model, chosen by its content (further model datasets may be mounted)\n"
               "        _hits = sorted(h for h in _hits if _x31_hl.sha256(h.read_bytes()).hexdigest() == '" + V80_REFIT_SHA + "')\n"
               "        if not _hits:\n"
               "            raise RuntimeError('EXP031 ensemble: the refit model is not under /kaggle/input')\n"
               "        _src = _hits[0].parent\n")
SC_ENS_NEW = ("            # EXP031 ensemble: further scorer models beside the source's two; each gets its own pass, then one weighted z-average over all of them\n"
              "            import hashlib as _x31_hl, shutil as _x31_sh, time as _x31_tm\n"
              "            from pathlib import Path as _x31_P\n"
              "            _x31_wa, _x31_wb = __WA__, __WB__      # the public 16-epoch model and the private refit model (the source: 0.5, 0.5)\n"
              "            _x31_spec = __SPEC__      # label, file name, sha256 of the checkpoint, sha256 of its own config_used.json (None = the public config), weight\n"
              "            _x31_cols = ('neural_cos', 'neural_fp', 'neural_std')\n"
              "            _x31_score = _x31_wa * _z(_a['neural_score'].fillna(0.0)) + _x31_wb * _z(_b['neural_score'].fillna(0.0))\n"
              "            _x31_aux = {}\n"
              "            for _x31_c in _x31_cols:\n"
              "                _x31_aux[_x31_c] = _x31_wa * _a[_x31_c] + _x31_wb * _b[_x31_c].fillna(0.0)\n"
              "            for _x31_k, (_x31_lab, _x31_fn, _x31_ms, _x31_cs, _x31_w) in enumerate(_x31_spec):\n"
              "                _x31_t0 = _x31_tm.time()\n"
              "                _x31_hit = None\n"
              "                for _x31_p in sorted(_x31_P('/kaggle/input').rglob(_x31_fn)):\n"
              "                    if 'kit_staged' not in str(_x31_p) and _x31_hl.sha256(_x31_p.read_bytes()).hexdigest() == _x31_ms:\n"
              "                        _x31_hit = _x31_p\n"
              "                        break\n"
              "                if _x31_hit is None:\n"
              "                    raise RuntimeError(f'EXP031 ensemble: no {_x31_fn} with the recorded hash for {_x31_lab} under /kaggle/input')\n"
              "                _x31_d = _x31_P('/kaggle/working') / f'x31_bundle_{_x31_k}'\n"
              "                _x31_d.mkdir(parents=True, exist_ok=True)\n"
              "                _x31_sh.copy2(_x31_P(PUB_BUNDLE) / 'model.py', _x31_d / 'model.py')\n"
              "                _x31_sh.copy2(_x31_P(PUB_BUNDLE) / 'features.py', _x31_d / 'features.py')\n"
              "                if _x31_cs is None:\n"
              "                    _x31_sh.copy2(_x31_P(PUB_BUNDLE) / 'config.json', _x31_d / 'config.json')\n"
              "                else:\n"
              "                    _x31_cf = _x31_hit.parent / 'config_used.json'\n"
              "                    if _x31_hl.sha256(_x31_cf.read_bytes()).hexdigest() != _x31_cs:\n"
              "                        raise RuntimeError(f'EXP031 ensemble: config_used.json beside {_x31_lab} differs from its record')\n"
              "                    _x31_sh.copy2(_x31_cf, _x31_d / 'config.json')\n"
              "                _x31_sh.copy2(_x31_hit, _x31_d / 'final_model.pt')\n"
              "                BUNDLE = str(_x31_d)\n"
              "                if not score_final_lists():\n"
              "                    raise RuntimeError(f'EXP031 ensemble: the pass of {_x31_lab} failed')\n"
              "                _x31_e = _pd.read_parquet(ROOT / 'neural_candidate_features.parquet').set_index(['molecule_id', 'smiles']).reindex(_a.index)\n"
              "                _x31_score = _x31_score + _x31_w * _z(_x31_e['neural_score'].fillna(0.0))\n"
              "                for _x31_c in _x31_cols:\n"
              "                    _x31_aux[_x31_c] = _x31_aux[_x31_c] + _x31_w * _x31_e[_x31_c].fillna(0.0)\n"
              "                _a['neural_ok'] = _a['neural_ok'].astype(bool) & _x31_e['neural_ok'].fillna(False).astype(bool)\n"
              "                print('EXP031 ensemble pass', _x31_k, _x31_lab, 'weight', _x31_w, 'seconds', round(_x31_tm.time() - _x31_t0, 1), flush=True)\n"
              "            BUNDLE = OURS_BUNDLE\n"
              "            _a['neural_score'] = _x31_score\n"
              "            for _x31_c in _x31_cols:\n"
              "                _a[_x31_c] = _x31_aux[_x31_c]\n"
              "            EXP031_ENSEMBLE = [['public16', _x31_wa], ['refit', _x31_wb]] + [[_x31_r[0], _x31_r[4]] for _x31_r in _x31_spec]\n")
SC_ENSREC_NEW = SC_REC_OLD + ("    if globals().get('EXP031_ENSEMBLE') != __EXPECT__:   # EXP031: fail closed when the wider average did not run as built\n"
                              "        raise RuntimeError(f\"EXP031 ensemble not applied: {globals().get('EXP031_ENSEMBLE')}\")\n"
                              "    print('EXP031 scorer ensemble', EXP031_ENSEMBLE, flush=True)\n")


def ens_member(kind: str, weight: float) -> list:
    """One further model: 'v80best' / 'v80last' (the long public run's checkpoints), 'pub16h' (the public kit's 90 % run), or a packaged run of ours."""
    if kind in ("v80best", "v80last"):
        fn = {"v80best": "best_validation_model.pt", "v80last": "last_validation_model.pt"}[kind]
        return [kind, fn, V80_TWINS[fn], None, float(weight)]
    if kind == "pub16h":
        return [kind, PUB16_HOLDOUT[0], PUB16_HOLDOUT[1], None, float(weight)]
    rec = json.loads((SCORER_ROOT / "package" / kind / "SOURCE.json").read_text())
    return [kind, "final_model.pt", rec["final_model_sha256"], rec["config_used_sha256"], float(weight)]


def scorer_ensemble_edits(wa: float, wb: float, members: list) -> list:
    spec = [ens_member(k, w) for k, w in members]
    total = float(wa) + float(wb) + sum(s[4] for s in spec)
    assert abs(total - 1.0) < 1e-9, total
    expect = [["public16", float(wa)], ["refit", float(wb)]] + [[s[0], s[4]] for s in spec]
    new = SC_ENS_NEW.replace("__WA__", repr(float(wa))).replace("__WB__", repr(float(wb))).replace("__SPEC__", repr([tuple(s) for s in spec]))
    return [(SWAP, SC_PICK_OLD, SC_PINB_NEW), (SWAP, SC_AVG_OLD, new), (NREC, SC_REC_OLD, SC_ENSREC_NEW.replace("__EXPECT__", repr(expect)))]


def mirror_port(cells: list, lam: float, keep_gl: bool = False) -> dict:
    """EXP027's MIRROR-W2 port applied to N1b's cells in place: the embedded pipeline gets EXP024's Mirror stage cell before the E006 overlay cell and the three overlay
    edits (`experiments/exp027/scripts/build_mw2.py`, unchanged code); the guard gets EXP027's commit-time Mirror smoke; one verification cell is inserted before the guard.
    N1b's embedded pipeline must be A0's (same FROZEN_SHA256), and at weight 2.0 the patched pipeline must be byte-identical to the one EXP027 ran on the hidden set."""
    spec = importlib.util.spec_from_file_location("build_mw2", REPO / "experiments/exp027/scripts/build_mw2.py")
    MW = importlib.util.module_from_spec(spec)
    sys.modules["build_mw2"] = MW
    spec.loader.exec_module(MW)
    old = json.loads(MW2_RECORD.read_text())
    manifest_sha = A.digest(MIRROR_DIR / "MANIFEST.json")
    assert manifest_sha == old["mirror_manifest_sha256"] and MW.MIRROR_CKPT_SHA == old["mirror_ckpt_sha256"], "the local Mirror package is not the one EXP027 shipped"
    man = json.loads((MIRROR_DIR / "MANIFEST.json").read_text())
    skip = ("dataset-metadata.json", "MANIFEST.json")
    have = {str(p.relative_to(MIRROR_DIR)) for p in MIRROR_DIR.rglob("*") if p.is_file() and p.name not in skip}
    assert have == {r for r in man["files"] if r not in skip}, "local Mirror package differs from its manifest"
    # the embedded pipeline
    i_b = find_cell(cells, BLOB)
    text = A.src(cells[i_b])
    pin = re.findall(r"FROZEN_SHA256 = '([0-9a-f]{64})'", text)
    assert pin == [old["blob"]["frozen_sha256_a0"]], "N1b's embedded pipeline is not A0's"
    if keep_gl:
        # EXP024's B2 arm (11-28): on a molecule that has the N1 proxy GLACIER the Mirror is ADDED beside ICEBERG and the proxy GLACIER (weights ICE_LAM, GL_LAM,
        # MIRROR_LAM) instead of taking the GLACIER slot; a molecule without the proxy keeps EXP027's branch. One expression of the patched overlay cell changes.
        _b1 = '[ice, _mir], [scope["ICE_LAM"], _ml], top_n=len(candidates))'
        _b2 = ('([ice, gl, _mir] if (ice and gl) else [ice, _mir]), ([scope["ICE_LAM"], scope["GL_LAM"], _ml] if (ice and gl) else [scope["ICE_LAM"], _ml]), '
               'top_n=len(candidates))')
        _po = MW.L.patch_overlay

        def _po_b2(cell_text):
            out = _po(cell_text)
            assert out.count(_b1) == 1 and 'audit["branch"] = "mirror_b1"' in out
            return out.replace(_b1, _b2).replace('audit["mirror_rows"] = True\n', 'audit["mirror_rows"] = True\n            audit["mirror_keep_gl"] = bool(ice and gl)\n', 1)
        MW.L.patch_overlay = _po_b2
    new_text, blob = MW.patch_frozen_blob(text, lam, {"frozen_sha256_packaged": pin[0]})
    if keep_gl:
        assert blob["frozen_sha256_mw2"] != old["blob"]["frozen_sha256_mw2"]
    elif lam == 2.0:
        assert blob["frozen_sha256_mw2"] == old["blob"]["frozen_sha256_mw2"], "weight 2.0 must reproduce EXP027's patched pipeline byte for byte"
    cells[i_b] = A.code_cell(new_text)
    # the guard: EXP027's commit-time Mirror smoke after the forward smoke
    i_g = find_cell(cells, GUARD)
    assert i_g > i_b
    smoke = MW.smoke_addition()
    g = A.replace_once(A.src(cells[i_g]), SMOKE_ANCHOR, SMOKE_ANCHOR + smoke, "guard smoke anchor")
    ast.parse(g)
    cells[i_g] = A.code_cell(g)
    # the verification cell, before the guard (both paths)
    d1 = A.src(cells[find_cell(cells, "deployment integrity layer (D1)")])
    assert [h for _b, h in re.findall(r"casmi26-glacier/gl_fuse\.py', (\d+), '([0-9a-f]{64})'", d1)] == [man["files"]["gl_fuse.py"]["sha256"]], "gl_fuse.py: bundle copy != Mirror copy"
    assert "def _exp025_dataset_root(name):" in d1
    v = MIRROR_VERIFY.replace("__MANIFEST__", manifest_sha).replace("__CKPT__", MW.MIRROR_CKPT_SHA).replace("__LAM__", repr(lam))
    ast.parse(v)
    cells.insert(i_g, A.code_cell(v))
    return {"lam": lam, "keep_gl": keep_gl, "manifest_sha256": manifest_sha, "ckpt_sha256": MW.MIRROR_CKPT_SHA, "frozen_sha256_base": pin[0], "frozen_sha256": blob["frozen_sha256_mw2"],
            "exp027_mw2_frozen_sha256": old["blob"]["frozen_sha256_mw2"], "blob": blob, "blob_cell_index_in_base": i_b, "guard_cell_index_in_base": i_g,
            "verify_cell_index": i_g, "smoke_addition": smoke, "verify_cell_sha256": hashlib.sha256(v.encode()).hexdigest()}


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
    "lnet": {"note": "library analogues: reference spectra of the three libraries that match a test spectrum by modified cosine (>= .6, >= 6 peaks) vote on the list "
                     "by structure similarity, like the network cell's neighbours (weight .35); exact-match promotions unchanged",
             "extra_datasets": [GNPS_WIDE_SLUG], "replay_input_root": str(D31 / "inputs/ovg_mini"), "gnps_wide_sha": True,
             "edits": [(OVL, OVG_LOAD_OLD, OVG_LOAD_NEW), (OVL, LNET_SKIP_OLD, LNET_SKIP_NEW), (OVL, LNET_OLD, LNET_NEW)]},
    "ovgl": {"note": "stack of OVG and LNET: the wider GNPS table as a third overlay source where the two current libraries give no hit, and library analogues "
                     "voting on the list (weight .35)",
             "extra_datasets": [GNPS_WIDE_SLUG], "replay_input_root": str(D31 / "inputs/ovg_mini"), "gnps_wide_sha": True,
             "edits": [(OVL, OVG_LOAD_OLD, OVG_LOAD_NEW), (OVL, OVG_INIT_OLD, OVG_INIT_NEW), (OVL, OVG_LOOP_OLD, OVG_LOOP_NEW), (OVL, OVG_USE_OLD, OVG_USE_NEW),
                       (OVL, LNET_OLD, LNET_NEW)]},
    "ovg90": {"note": "OVG with a stricter rule for the new library: a Source C structure is promoted only at cosine >= .90 (sources A / B stay at .80)",
              "extra_datasets": [GNPS_WIDE_SLUG], "replay_input_root": str(D31 / "inputs/ovg_mini"), "gnps_wide_sha": True,
              "edits": [(OVL, OVG_LOAD_OLD, OVG_LOAD_NEW), (OVL, OVG_INIT_OLD, OVG_INIT_NEW), (OVL, OVG_LOOP_OLD, OVG_LOOP_NEW), (OVL, OVG_USE_OLD, OVG90_USE_NEW)]},
    "ov85": {"note": "external-library overlay: minimum cosine for a rank-1 promotion 0.80 -> 0.85 (the other direction after OV70 read .484)",
             "edits": [(OVL, "TAU = 0.80          # Minimum cosine similarity for direct Rank-1 hit",
                        "TAU = 0.85          # EXP031 OV85: 0.80 -> 0.85 (minimum cosine similarity for a direct rank-1 hit)")]},
    "lnet10": {"note": "library analogues as in LNET, with the weight of the analogue vote 1.0 instead of .35 (a rank-1 change needs a much smaller lead)",
               "extra_datasets": [GNPS_WIDE_SLUG], "replay_input_root": str(D31 / "inputs/ovg_mini"), "gnps_wide_sha": True,
               "edits": [(OVL, OVG_LOAD_OLD, OVG_LOAD_NEW), (OVL, LNET_SKIP_OLD, LNET_SKIP_NEW), (OVL, LNET_OLD, LNET10_NEW)]},
    "mw2": {"note": "the Mirror (our EXP016 spectrum model) in the pipeline's final joint re-rank for molecules without a real [M+H]+ spectrum, weight 2.0 "
                    "(EXP024's B1 arm; EXP027's port, which read .478 on A0 .477)",
            "edits": [], "mirror_lam": 2.0, "extra_datasets": [MIRROR_SLUG], "replay_input_root": str(D31 / "inputs/mir_mini")},
    "mw4": {"note": "the Mirror in the pipeline's final joint re-rank for molecules without a real [M+H]+ spectrum, weight 4.0 (MW2 with a doubled weight; never read before)",
            "edits": [], "mirror_lam": 4.0, "extra_datasets": [MIRROR_SLUG], "replay_input_root": str(D31 / "inputs/mir_mini")},
    "mw8": {"note": "the Mirror in the pipeline's final joint re-rank for molecules without a real [M+H]+ spectrum, weight 8.0 (third dose after MW2 / MW4; the Mirror "
                    "score decides the order of these molecules almost alone)",
            "edits": [], "mirror_lam": 8.0, "extra_datasets": [MIRROR_SLUG], "replay_input_root": str(D31 / "inputs/mir_mini")},
    "neg3": {"note": "evidence against a candidate: a listed structure whose own training spectra (same ion mode and precursor) all match the query below cosine .3 "
                     "is moved behind the rest of the list; before the library overlay",
             "edits": neg_edits(0.3)},
    "neg5": {"note": "NEG3 with the contradiction threshold at cosine .5 (more candidates demoted)",
             "edits": neg_edits(0.5)},
    "neg7": {"note": "NEG3 with the contradiction threshold at cosine .7 (nearly every training structure that is not a match is demoted; a true structure's "
                     "best cosine is below .7 in 4.4 % of the cross-laboratory cases)",
             "edits": neg_edits(0.7)},
    # the neural scorer line (2026-11-18: the user asked for a model of our own; experiments/exp031/scorer)
    "neuo": {"note": "neural scorer: the long-trained model alone gives the neural score (the source averages it 50/50 with the public 16-epoch model, whose own "
                     "validation score is .48 against .66); no new training",
             "scorer": {"weights": [0.0, 1.0], "run": None}, "edits": scorer_weight_edits(0.0, 1.0)},
    "v80b": {"note": "neural scorer twin: the public long-trained run's own best-validation checkpoint (epoch 52 of its 90 % run, diagnostic .660) in the place of "
                     "its refit model (52 epochs on all identities); same recipe, same size, same average; no new training, no new dataset",
             "scorer": {"weights": [0.5, 0.5], "run": None, "twin": "best_validation_model.pt"}, "edits": scorer_twin_edits("best_validation_model.pt")},
    "v80l": {"note": "neural scorer twin: the public long-trained run's last checkpoint of its 90 % run (epoch 56, diagnostic .658) in the place of its refit model",
             "scorer": {"weights": [0.5, 0.5], "run": None, "twin": "last_validation_model.pt"}, "edits": scorer_twin_edits("last_validation_model.pt")},
}
# one pair of entries per packaged scorer run (scorer/pack.py --run R writes scorer/package/R/SOURCE.json):
#   sc<R>   our model R in the private model's place, averaged 50/50 with the public 16-epoch model as in the source
#   sc<R>o  our model R alone gives the neural score (NEUO's weights)
for _p in sorted((SCORER_ROOT / "package").glob("*/SOURCE.json")):
    _r = _p.parent.name
    _c = json.loads(_p.read_text())["config"]
    if "total_steps" in _c:
        _what = (f"our own training of the spectrum-candidate scorer, run `{_r}` (width {_c['width']}, {_c['layers']} layers, {_c['total_steps']} steps, "
                 "trained by us on train.parquet only)")
    else:   # scorer/kit_refit.py: the public kit's refit stage unchanged, with the public config (epochs x steps_per_epoch)
        _what = (f"the public kit's own refit stage run by us unchanged, run `{_r}` (the public config, {_c['epochs'] * _c['steps_per_epoch']} steps on one H100, "
                 f"seed {_c['seed']}{' = the public seed' if _c['seed'] == 20261023 else ''}; trained by us on train.parquet only)")
    _common = {"extra_datasets": [f"{A.OWNER}/exp031-scorer-{_r}"], "replay_input_root": str(D31 / f"inputs/sc_{_r}_mini")}
    VARIANTS[f"sc{_r}"] = {"note": f"neural scorer: {_what} in the place of the public long-trained model; the 50/50 average with the public 16-epoch model stays",
                           "scorer": {"weights": [0.5, 0.5], "run": _r}, "edits": scorer_model_edits(_r), **_common}
    VARIANTS[f"sc{_r}o"] = {"note": f"neural scorer: {_what} alone gives the neural score (the public 16-epoch model gets weight 0)",
                            "scorer": {"weights": [0.0, 1.0], "run": _r}, "edits": scorer_model_edits(_r) + scorer_weight_edits(0.0, 1.0), **_common}


# the wider scorer averages (11-21), all on the same edit; `ens` input roots = N1b's roots plus the four packaged models of ours
_runs = sorted(p.parent.name for p in (SCORER_ROOT / "package").glob("*/SOURCE.json"))
_ens_ours = {"extra_datasets": [f"{A.OWNER}/exp031-scorer-{r}" for r in _runs], "replay_input_root": str(D31 / "inputs/ens_mini")}
VARIANTS["pubo"] = {"note": "neural scorer: the public 16-epoch model alone gives the neural score (NEUO's mirror image: the long-trained model gets weight 0)",
                    "scorer": {"weights": [1.0, 0.0], "run": None}, "edits": scorer_weight_edits(1.0, 0.0)}
VARIANTS["ent"] = {"note": "neural scorer: the long-trained half of the average becomes the mean of that public run's three checkpoints (refit, best validation, "
                           "last; 1/6 each) instead of the refit alone; the public 16-epoch model keeps .5; no model of ours",
                   "scorer": {"ensemble": [["public16", 0.5], ["refit", 1 / 6], ["v80best", 1 / 6], ["v80last", 1 / 6]]},
                   "edits": scorer_ensemble_edits(0.5, 1 / 6, [("v80best", 1 / 6), ("v80last", 1 / 6)])}
VARIANTS["ent5"] = {"note": "neural scorer: both halves of the average become the mean of their own run's checkpoints (16-epoch run: refit and its 90 % run, .25 each; "
                            "long run: refit, best validation, last, 1/6 each); all five are public models, no model of ours",
                    "scorer": {"ensemble": [["public16", 0.25], ["pub16h", 0.25], ["refit", 1 / 6], ["v80best", 1 / 6], ["v80last", 1 / 6]]},
                    "edits": scorer_ensemble_edits(0.25, 1 / 6, [("pub16h", 0.25), ("v80best", 1 / 6), ("v80last", 1 / 6)])}
if "b1" in _runs:
    VARIANTS["ena"] = {"note": "neural scorer: our large model b1 (13.0 M parameters) joins the source's two models as a third, 1/3 each; nothing is removed",
                       "scorer": {"ensemble": [["public16", 1 / 3], ["refit", 1 / 3], ["b1", 1 / 3]]},
                       "edits": scorer_ensemble_edits(1 / 3, 1 / 3, [("b1", 1 / 3)]), **_ens_ours}
if {"b1", "b1e", "l1c", "l1e"} <= set(_runs):
    VARIANTS["enf"] = {"note": "neural scorer: three families at 1/3 each: the public 16-epoch run (refit, 90 % run), the public long run (refit, best, last) and "
                               "our four trained models (b1, b1e, l1c, l1e); nine models in one average",
                       "scorer": {"ensemble": [["public16", 1 / 6], ["pub16h", 1 / 6], ["refit", 1 / 9], ["v80best", 1 / 9], ["v80last", 1 / 9],
                                               ["b1", 1 / 12], ["b1e", 1 / 12], ["l1c", 1 / 12], ["l1e", 1 / 12]]},
                       "edits": scorer_ensemble_edits(1 / 6, 1 / 9, [("pub16h", 1 / 6), ("v80best", 1 / 9), ("v80last", 1 / 9), ("b1", 1 / 12), ("b1e", 1 / 12),
                                                                    ("l1c", 1 / 12), ("l1e", 1 / 12)]), **_ens_ours}

# 11-22: the layer switched off, the short half widened, and short runs of our own (scorer runs s4 / s8: the public recipe for 4,000 / 8,000 steps; their alone
# readings are the automatic scs4o / scs8o above)
VARIANTS["noneu"] = {"note": "neural scorer switched off: the finalists' neural order is replaced by the pipeline's own order (every weight and constant unchanged), "
                             "which reads what the neural layer is worth in this chain",
                     "scorer": {"off": True}, "edits": scorer_off_edits()}
VARIANTS["pub2r"] = {"note": "neural scorer: the short-trained half of the average becomes the mean of the public 16-epoch run's two models (refit and its 90 % run, "
                             ".25 each); the long-trained refit keeps .5; public models only",
                     "scorer": {"ensemble": [["public16", 0.25], ["refit", 0.5], ["pub16h", 0.25]]},
                     "edits": scorer_ensemble_edits(0.25, 0.5, [("pub16h", 0.25)])}
if "s8" in _runs:
    VARIANTS["s8r"] = {"note": "neural scorer: our own 8,000-step run of the public recipe (s8) in the public 16-epoch model's place, averaged 50/50 with the "
                               "long-trained refit as in the source (a twin of the base's short half)",
                       "scorer": {"ensemble": [["public16", 0.0], ["refit", 0.5], ["s8", 0.5]]},
                       "edits": scorer_ensemble_edits(0.0, 0.5, [("s8", 0.5)]),
                       "extra_datasets": [f"{A.OWNER}/exp031-scorer-s8"], "replay_input_root": str(D31 / "inputs/sc_s8_mini")}

# 11-23: is the public 16-epoch model's value the recipe's or that one draw's? PUBHO = the public run's own 90 % model alone (no training). The reruns of the
# kit's refit stage (scorer/kit_refit.py: k16s = the public seed, k16a..d = new seeds) are read alone through the automatic sck16so / sck16ao; K16E4O / K16E4R
# average the four new seeds (alone, and as the short half beside the long-trained refit). `k16` input roots = N1b's roots plus the four new-seed datasets.
VARIANTS["pubho"] = {"note": "neural scorer: the public 16-epoch run's own 90 % model (best_validation_model.pt: the same recipe, code, hardware and data as the "
                             "public 16-epoch model, the run's first stage, 90 % of the molecules) alone gives the neural score; a twin of PUBO (.487) that needs "
                             "no training; public models only",
                     "scorer": {"ensemble": [["public16", 0.0], ["refit", 0.0], ["pub16h", 1.0]]},
                     "edits": scorer_ensemble_edits(0.0, 0.0, [("pub16h", 1.0)])}
_k16 = [r for r in ("k16a", "k16b", "k16c", "k16d") if r in _runs]
if len(_k16) == 4:
    _k16_roots = {"extra_datasets": [f"{A.OWNER}/exp031-scorer-{r}" for r in _k16], "replay_input_root": str(D31 / "inputs/k16_mini")}
    VARIANTS["k16e4o"] = {"note": "neural scorer: the mean of our four new-seed reruns of the public kit's refit stage (k16a - k16d, .25 each) alone gives the "
                                  "neural score; every scorer weight trained by us",
                          "scorer": {"ensemble": [["public16", 0.0], ["refit", 0.0]] + [[r, 0.25] for r in _k16]},
                          "edits": scorer_ensemble_edits(0.0, 0.0, [(r, 0.25) for r in _k16]), **_k16_roots}
    VARIANTS["k16e4r"] = {"note": "neural scorer: the mean of our four new-seed reruns of the public kit's refit stage (k16a - k16d, .125 each) in the public "
                                  "16-epoch model's place, beside the public long-trained refit (v80, .5) as in the source; the short half of the average is ours, the long half "
                                  "public (the build submitted on 11-23 said 'every scorer weight trained by us': wrong, corrected the same day)",
                          "scorer": {"ensemble": [["public16", 0.0], ["refit", 0.5]] + [[r, 0.125] for r in _k16]},
                          "edits": scorer_ensemble_edits(0.0, 0.5, [(r, 0.125) for r in _k16]), **_k16_roots}

# OWN3 (11-22; the user, 11-21: a tie with the base is valuable when it comes from our own model or from something different from the public notebooks): the three
# own changes that read at par on N1b, in one notebook. OV3 .492, LNET .490, MW4 .489. In the overlay function the analogue vote runs first, then the promotion
# loop with OV3's ranks 2 and 3; the Mirror acts upstream, inside the pipeline. LNET gets NEG's fail-closed end check: in a stack a silent no-op would be misread.
OWN_END_NEW = NEG_END_OLD + """
    if EXP029_OVERLAY_COUNTS.get('lnet', {}).get('status') != 'ran':   # EXP031 OWN3: fail closed (a silent no-op of the analogue vote would be misread)
        raise RuntimeError(f"EXP031 LNET did not run: {EXP029_OVERLAY_COUNTS.get('lnet')}")"""
VARIANTS["own3"] = {"note": "stack of the three own changes that read at par on N1b: the Mirror (our EXP016 spectrum model) in the pipeline's final joint re-rank "
                            "for molecules without a real [M+H]+ spectrum at weight 4.0 (MW4, .489), library analogues voting on the list at weight .35 "
                            "(LNET, .490) and the next two library structures at ranks 2 and 3 (OV3, .492)",
                    "mirror_lam": 4.0, "extra_datasets": [GNPS_WIDE_SLUG, MIRROR_SLUG], "replay_input_root": str(D31 / "inputs/own_mini"), "gnps_wide_sha": True,
                    "edits": VARIANTS["ov3"]["edits"] + VARIANTS["lnet"]["edits"] + [(OVL, NEG_END_OLD, OWN_END_NEW)]}


# 11-24: the own scorer read further. K16E4R (.487 on 11-23) holds par with our four reruns as the short half of the average; its long half is the PUBLIC v80
# model (the chain's private slot, which the public notebook calls "ours"). `kit_refit.py --epochs 52` is v80's recipe run by us (k52a..d, new seeds), so KK4 is the
# first build in which every scorer weight is ours. `_sc_roots(name, runs)`: the mounted datasets and the local roots come from one list (scripts/link_roots.py).
def _sc_roots(name: str, runs: list) -> dict:
    return {"extra_datasets": [f"{A.OWNER}/exp031-scorer-{r}" for r in runs], "replay_input_root": str(D31 / f"inputs/{name}_mini")}


def _ens(wa: float, wb: float, members: list) -> dict:
    return {"scorer": {"ensemble": [["public16", wa], ["refit", wb]] + [[r, w] for r, w in members]}, "edits": scorer_ensemble_edits(wa, wb, members)}


if len(_k16) == 4:
    _own_k16 = _sc_roots("ownk", _k16)
    VARIANTS["ownk"] = {"note": "stack of our two builds that hold par: OWN3 (the Mirror at weight 4.0 + library analogues voting at .35 + library structures at "
                                "ranks 2 and 3; .487) on K16E4R's scorer (our four new-seed reruns as the short half of the neural average beside the public "
                                "long-trained model; .487)",
                        "mirror_lam": 4.0, "gnps_wide_sha": True, "extra_datasets": [GNPS_WIDE_SLUG, MIRROR_SLUG] + _own_k16["extra_datasets"],
                        "replay_input_root": _own_k16["replay_input_root"], "scorer": VARIANTS["k16e4r"]["scorer"],
                        "edits": VARIANTS["own3"]["edits"] + VARIANTS["k16e4r"]["edits"]}
    VARIANTS["pk"] = {"note": "neural scorer: our four new-seed reruns share the short half of the average with the public 16-epoch model (public .25, ours "
                              ".0625 each) beside the public long-trained model (.5): N1b's pair plus our four",
                      **_ens(0.25, 0.5, [(r, 0.0625) for r in _k16]), **_k16_roots}
    if "l1c" in _runs:
        VARIANTS["klc"] = {"note": "neural scorer: our four new-seed reruns (.125 each) beside our own long-trained model l1c (the public architecture, our "
                                   "schedule, 116,000 steps; .5); every scorer weight trained by us, no new training",
                           **_ens(0.0, 0.0, [(r, 0.125) for r in _k16] + [("l1c", 0.5)]), **_sc_roots("klc", _k16 + ["l1c"])}
    _k52 = [r for r in ("k52a", "k52b", "k52c", "k52d") if r in _runs]
    if len(_k52) == 4:
        VARIANTS["kk4"] = {"note": "neural scorer: our four reruns of the public 16-epoch recipe (k16a - k16d) and our four runs of the public long recipe "
                                   "(k52a - k52d: the same function, 52 epochs, new seeds), .125 each; both public models get weight 0: every scorer weight "
                                   "trained by us",
                           **_ens(0.0, 0.0, [(r, 0.125) for r in _k16 + _k52]), **_sc_roots("kk", _k16 + _k52)}
        VARIANTS["kl"] = {"note": "neural scorer: our four runs of the public long recipe (k52a - k52d, .125 each) in the public long-trained model's place, "
                                  "beside the public 16-epoch model (.5): K16E4R's mirror image",
                          **_ens(0.5, 0.0, [(r, 0.125) for r in _k52]), **_sc_roots("kl", _k52)}
    _k16x = [r for r in ("k16e", "k16f", "k16g", "k16h") if r in _runs]
    if len(_k16x) == 4:
        VARIANTS["k16e8r"] = {"note": "neural scorer: eight new-seed reruns of the public 16-epoch recipe (k16a - k16h, .0625 each) in the public 16-epoch "
                                      "model's place, beside the public long-trained model (.5): K16E4R with a wider short half",
                              **_ens(0.0, 0.5, [(r, 0.0625) for r in _k16 + _k16x]), **_sc_roots("k16x", _k16 + _k16x)}
# 11-24 / 11-25: more data for the scorer (the user, 11-23: "train more? download more data? combine datasets?"). Longer and larger models were read on 11-19 / 11-20
# (b1, b1e, l1c: validation .73 - .80 against the public .66, hidden .470 - .477): closed. Not read before: other MOLECULES. `kit_refit.py --cache ext1` is the same
# function, config and seeds on train.parquet plus the spectra of molecules it does not hold, from the libraries the chain already mounts (prep_ext.py; mostly the GNPS
# synthesis library the overlay looks answers up in). x16a - d are k16a - d's twins, x52a - d are k52a - d's. X16E4R is K16E4R (.487) with the twins: one change, control read.
_x16 = [r for r in ("x16a", "x16b", "x16c", "x16d") if r in _runs]
if len(_x16) == 4:
    VARIANTS["x16e4r"] = {"note": "neural scorer: K16E4R with models trained on more molecules: our four reruns of the public 16-epoch recipe on train.parquet plus the "
                                  "reference-library molecules it does not hold (x16a - x16d, .125 each; the same function, config and seeds as k16a - k16d), beside "
                                  "the public long-trained model (.5)",
                          **_ens(0.0, 0.5, [(r, 0.125) for r in _x16]), **_sc_roots("x16", _x16)}
    _x52 = [r for r in ("x52a", "x52b", "x52c", "x52d") if r in _runs]
    if len(_x52) == 4:
        VARIANTS["xx4"] = {"note": "neural scorer: KK4 with models trained on more molecules: four runs of the public 16-epoch recipe and four of the long recipe on "
                                   "train.parquet plus the reference-library molecules it does not hold (x16a - x16d, x52a - x52d, .125 each); both public models get "
                                   "weight 0: every scorer weight trained by us",
                           **_ens(0.0, 0.0, [(r, 0.125) for r in _x16 + _x52]), **_sc_roots("xx", _x16 + _x52)}
# EXP031 N2 (2026-11-23): the public .505 chain on our packaging (n2_port.py), and our own scorer half on it
VARIANTS["n2"] = {"note": "the public .505 chain's cells (D-L1 network stage, wider overlay library, P5 tail, FR 3-25, APRIOR, UNIQ, NPX, E180X), verbatim, on our "
                          "packaging: the port of the refresh chore, read beside the unchanged public notebook (V505)", "n2": True, "edits": []}
if len(_k16) == 4:
    VARIANTS["n2k"] = {"note": "the public .505 chain's cells (N2) with K16E4R's scorer: our four reruns of the public 16-epoch recipe (.125 each) as the short half of "
                               "the neural average beside the public long-trained model (.5); whether the own scorer half holds par on the .505 chain as on N1b",
                       "n2": True, "scorer": VARIANTS["k16e4r"]["scorer"], "edits": VARIANTS["k16e4r"]["edits"],
                       "extra_datasets": VARIANTS["k16e4r"]["extra_datasets"], "replay_input_root": str(D31 / "inputs/n2k_mini")}
# 11-24: N2's overlay library (the pinned copy of the .505 chain's) holds 117 rows of `gnps2:GNPS-NIST14-MATCHES` (GNPS contributions annotated by NIST matching;
# 116 structures, 93 of them in no other row). EXP029's Rule B1 kept such rows; the two newer public chains (.509 / .512 claims) drop them, citing the host. The
# user's rule is "no NIST data", so from 11-25 every N2 build drops them (`"no_nist": True`): the rows never become references, the overlay receipt expects the
# smaller counts and the drop count itself (a missing column or another count fails the receipt). N2X is the plain chain without them: the control of the day.
NIST_ROWS = 117
NIST_OLD = "                for idx, row in meta_df.iterrows():\n"
NIST_NEW = ("                _x31_nist = meta_df['source_library'].astype(str).str.contains('NIST', case=False)   # EXP031: no NIST-named reference rows\n"
            "                EXP029_OVERLAY_COUNTS['nist_named_dropped'] = int(_x31_nist.sum())\n"
            "                meta_df = meta_df[~_x31_nist].copy()\n") + NIST_OLD
D9 = "EXP029 D9: extlib overlay receipt"
_E = N2.EXPECTED_OVERLAY
NO_NIST_EXPECTED = {"source_a": _E["source_a"] - NIST_ROWS, "total": _E["total"] - NIST_ROWS, "nist_named_dropped": NIST_ROWS}
NO_NIST_EDITS = [(OVL, NIST_OLD, NIST_NEW),
                 (D9, f"'expected': {{'source_a': {_E['source_a']}, 'total': {_E['total']}}}}}",
                  f"'expected': {{'source_a': {NO_NIST_EXPECTED['source_a']}, 'total': {NO_NIST_EXPECTED['total']}, 'nist_named_dropped': {NIST_ROWS}}}}}"),
                 (D9, f"EXP029_OVERLAY_COUNTS.get('source_a') != {_E['source_a']} or EXP029_OVERLAY_COUNTS.get('total') != {_E['total']}",
                  f"EXP029_OVERLAY_COUNTS.get('source_a') != {NO_NIST_EXPECTED['source_a']} or EXP029_OVERLAY_COUNTS.get('total') != {NO_NIST_EXPECTED['total']} "
                  f"or EXP029_OVERLAY_COUNTS.get('nist_named_dropped') != {NIST_ROWS}")]
VARIANTS["n2x"] = {"note": "N2 (the public .505 chain on our packaging) without the overlay library's 117 NIST-named rows (gnps2:GNPS-NIST14-MATCHES): the base "
                           "of every build from 11-25 on, read against N2 (.505)", "n2": True, "no_nist": True, "edits": []}
# 11-25: the base moved to N2 (.505 on 11-24; N2K .500). The own changes that held par on N1b, on N2's cells: one reading each, and the whole own build.
# LNET's three anchors hold in N2's wider overlay cell. OV3's promotion anchor does not: N2 nests the rank-1 branch one level deeper (below `if best_cos >= TAU:`,
# beside its own rank-2 tier) and rejects a library structure whose exact mass contradicts the molecule (`_ext_mass_ok`); OV3's extra structures pass that check too.
def _indent4(text: str) -> str:
    return "".join(("    " + line if line.strip() else line) for line in text.splitlines(keepends=True))


OV3_PROMO_OLD_N2 = _indent4(OV3_PROMO_OLD)
assert _indent4(OV3_PROMO_NEW).count("if _k3 in _seen3:\n") == 1
OV3_PROMO_NEW_N2 = _indent4(OV3_PROMO_NEW).replace("if _k3 in _seen3:\n", "if _k3 in _seen3 or not _ext_mass_ok(_s3, mid):   # EXP031 N2O: the wider overlay's own exact-mass check\n")
_OV3_N2 = [(OVL, OV3_HELPER_OLD, OV3_HELPER_NEW), (OVL, OV3_INIT_OLD, OV3_INIT_NEW), (OVL, OV3_LOOP_OLD, OV3_LOOP_NEW), (OVL, OV3_PROMO_OLD_N2, OV3_PROMO_NEW_N2)]
_LNET_N2 = VARIANTS["lnet"]["edits"] + [(OVL, NEG_END_OLD, OWN_END_NEW)]      # with OWN3's fail-closed end check
VARIANTS["n2o"] = {"note": "N2X (N2 without the NIST-named library rows) with OV3: after the best library structure takes rank 1, the next two distinct library "
                           "structures (same thresholds, the overlay's own exact-mass check) take ranks 2 and 3; read at par on N1b (.492)",
                   "n2": True, "no_nist": True, "edits": _OV3_N2}
VARIANTS["n2l"] = {"note": "N2X (N2 without the NIST-named library rows) with LNET: reference spectra of the libraries (the chain's two and the wider GNPS table) that "
                           "match a test spectrum by modified cosine (>= .6, >= 6 peaks) vote on the list by structure similarity, weight .35; read at par on N1b (.490)",
                   "n2": True, "no_nist": True, "edits": _LNET_N2, "extra_datasets": [GNPS_WIDE_SLUG], "gnps_wide_sha": True,
                   "replay_input_root": str(D31 / "inputs/n2w_mini")}
VARIANTS["n2m"] = {"note": "N2X (N2 without the NIST-named library rows) with MW4: the Mirror (our EXP016 spectrum model) in the pipeline's final joint re-rank for "
                           "molecules without a real [M+H]+ spectrum, weight 4.0; read at par on N1b (.489)",
                   "n2": True, "no_nist": True, "edits": [], "mirror_lam": 4.0, "extra_datasets": [MIRROR_SLUG], "replay_input_root": str(D31 / "inputs/n2m_mini")}
if len(_k16) == 4:
    VARIANTS["n2own"] = {"note": "the whole own build on N2X (N2 without the NIST-named library rows): the Mirror at weight 4.0 (MW4), library analogues voting at .35 (LNET), library structures at ranks 2 "
                                 "and 3 (OV3), and K16E4R's scorer (our four reruns of the public 16-epoch recipe as the short half of the neural average beside "
                                 "the public long-trained model; N2K .500)",
                         "n2": True, "no_nist": True, "mirror_lam": 4.0, "gnps_wide_sha": True, "scorer": VARIANTS["k16e4r"]["scorer"],
                         "extra_datasets": [GNPS_WIDE_SLUG, MIRROR_SLUG] + VARIANTS["k16e4r"]["extra_datasets"], "replay_input_root": str(D31 / "inputs/n2own_mini"),
                         "edits": _OV3_N2 + _LNET_N2 + VARIANTS["k16e4r"]["edits"]}
# 11-26, after N2M .501 (−.004) and N2L .496 (−.009) on N2X .505: the Mirror at half the weight (dose), and the own stack without the analogue vote.
VARIANTS["n2m2"] = {"note": "N2X (N2 without the NIST-named library rows) with the Mirror (our EXP016 spectrum model) in the pipeline's final joint re-rank for molecules "
                            "without a real [M+H]+ spectrum at weight 2.0: half of N2M's dose (N2M read .501 against N2X .505)",
                    "n2": True, "no_nist": True, "edits": [], "mirror_lam": 2.0, "extra_datasets": [MIRROR_SLUG], "replay_input_root": str(D31 / "inputs/n2m_mini")}
if len(_k16) == 4:
    VARIANTS["n2mk"] = {"note": "the own build on N2X (N2 without the NIST-named library rows) without the analogue vote: the Mirror at weight 4.0 (N2M .501), library "
                                "structures at ranks 2 and 3 (OV3), and K16E4R's scorer (our four reruns of the public 16-epoch recipe as the short half of the neural "
                                "average; N2K .500); N2OWN minus LNET, which read .496 alone",
                        "n2": True, "no_nist": True, "mirror_lam": 4.0, "scorer": VARIANTS["k16e4r"]["scorer"],
                        "extra_datasets": [MIRROR_SLUG] + VARIANTS["k16e4r"]["extra_datasets"], "replay_input_root": str(D31 / "inputs/n2own_mini"),
                        "edits": _OV3_N2 + VARIANTS["k16e4r"]["edits"]}
# 11-26, after N2OWN .484: the two own mechanisms without the own scorer half, and one dumb knob of the overlay's rank-2 tier.
VARIANTS["n2mo"] = {"note": "N2X (N2 without the NIST-named library rows) with our two own mechanisms and the public scorer pair: the Mirror at weight 4.0 (N2M .501) and "
                            "library structures at ranks 2 and 3 (OV3); N2MK without the own scorer half",
                    "n2": True, "no_nist": True, "edits": _OV3_N2, "mirror_lam": 4.0, "extra_datasets": [MIRROR_SLUG], "replay_input_root": str(D31 / "inputs/n2m_mini")}
T2 = "        TIER2_TAU = 0.72    # ours: [TIER2_TAU, TAU) -> rank 2 (rank 1 kept)\n"
VARIANTS["n2t"] = {"note": "N2X (N2 without the NIST-named library rows) with a wider rank-2 tier in the library overlay: a library structure matched at cosine "
                           "[.60, .80) takes rank 2 (the chain: [.72, .80)); rank 1 is kept as before",
                   "n2": True, "no_nist": True,
                   "edits": [(OVL, T2, "        TIER2_TAU = 0.60    # EXP031 N2T: was 0.72; [TIER2_TAU, TAU) -> rank 2 (rank 1 kept)\n")]}
if len(_k16) == 4:
    VARIANTS["n2pk"] = {"note": "N2X (N2 without the NIST-named library rows) with our four reruns of the public 16-epoch recipe added to the scorer at a quarter of "
                                "N2K's dose: they share the short half with the public 16-epoch model (public .25, ours .0625 each) beside the public long-trained "
                                "model (.5); no public model is removed (N2K, ours as the whole short half, read .500)",
                        "n2": True, "no_nist": True, "scorer": VARIANTS["pk"]["scorer"], "edits": VARIANTS["pk"]["edits"],
                        "extra_datasets": VARIANTS["pk"]["extra_datasets"], "replay_input_root": str(D31 / "inputs/n2k_mini")}
# 11-27, after N2M2 .509 (+.004 on N2X; weight 4.0 read .501): the dose on both sides of 2.0, and the own stacks on the Mirror at 2.0.
for _lam, _nm in ((1.0, "n2m1"), (3.0, "n2m3"), (1.5, "n2m15"), (2.5, "n2m25")):
    VARIANTS[_nm] = {"note": f"N2X (N2 without the NIST-named library rows) with the Mirror (our EXP016 spectrum model) in the pipeline's final joint re-rank for molecules "
                             f"without a real [M+H]+ spectrum at weight {_lam}: the dose beside N2M2 (weight 2.0, .509; weight 4.0 read .501; N2X .505)",
                     "n2": True, "no_nist": True, "edits": [], "mirror_lam": _lam, "extra_datasets": [MIRROR_SLUG], "replay_input_root": str(D31 / "inputs/n2m_mini")}
VARIANTS["n2m2o"] = {"note": "N2X (N2 without the NIST-named library rows) with our two own mechanisms: the Mirror at weight 2.0 (N2M2 .509) and library structures at "
                             "ranks 2 and 3 (OV3; N2O .505 = par)",
                     "n2": True, "no_nist": True, "edits": _OV3_N2, "mirror_lam": 2.0, "extra_datasets": [MIRROR_SLUG], "replay_input_root": str(D31 / "inputs/n2m_mini")}
# N2V / N2VM2 (11-29; user order of 11-28: "Only make 2 subs with mounting our chain on the public set"): the public .509 chain's last cell, the virtual
# natural-product tier (vt_port.py), verbatim after E180X, on our base and on our Mirror build. Four public datasets are mounted by slug and pinned by hash in the
# cell's header; with the tier's scorers mounted the pipeline's scorer is held to the pinned v80 copy (VT.SCORER_EDIT, the .509 notebook's own fix in our form).
VARIANTS["n2v"] = {"note": "N2X (N2 without the NIST-named library rows) with the public .509 chain's last cell: the virtual natural-product tier (47.7 M one-step "
                           "derivatives of the candidate pool, public datasets casmi26-vt0 / casmi26-vtlp, CC-BY-NC-SA) merged into the final lists",
                   "n2": True, "no_nist": True, "vtier": True, "edits": [VT.SCORER_EDIT], "extra_datasets": list(VT.DATASETS), "replay_input_root": str(D31 / "inputs/n2v_mini")}
VARIANTS["n2vm2"] = {"note": "N2X (N2 without the NIST-named library rows) with the Mirror at weight 2.0 (N2M2, .509) and the public .509 chain's last cell: the virtual "
                             "natural-product tier (public datasets casmi26-vt0 / casmi26-vtlp, CC-BY-NC-SA) merged into the final lists",
                     "n2": True, "no_nist": True, "vtier": True, "edits": [VT.SCORER_EDIT], "mirror_lam": 2.0, "extra_datasets": [MIRROR_SLUG] + list(VT.DATASETS),
                     "replay_input_root": str(D31 / "inputs/n2vm_mini")}
# N2W* (user order of 11-28, second half: "at the same time work on our own version"): the same cell on OUR build of the library (build_vt_own.py; 47,702,392 rows,
# the public tier's row set, every SMILES equal; private dataset exp031-vt-own-v1) in place of casmi26-vt0, and OUR prior in place of casmi26-vtlp. The public prior
# is a per-row file in the PUBLIC row order: it is never mounted on our library. N2W0 = no prior (W_LP 0); N2W = our prior (vt_own_prior.py); N2WM2 = N2W on the
# Mirror build; N2WAB = the public prior re-indexed onto our rows, for a local replay against N2V only (local_only: the push gate refuses it).
_OWNP = VT.own_pins() if VT.OWN_FILE.is_file() else None
# Weight of our prior: its values are calibrated log-odds on their natural scale and spread about half as wide inside a mass window as the public prior's (median sd
# 1.75 against 3.27 over 298 windows), so at the cell's weight 0.25 it moves the order about half as far. N2W keeps 0.25; N2W5 doubles it (0.5 = the public
# prior's reach); *M2 = the same on the Mirror build.
for _n, _lp, _w, _mir, _what in (("n2w0", None, 0.25, False, "no prior (W_LP 0)"), ("n2w", "own1", 0.25, False, "our own learned prior (version 1) at the cell's weight 0.25"),
                                 ("n2w5", "own1", 0.5, False, "our own learned prior (version 1) at weight 0.5"),
                                 ("n2wm2", "own1", 0.25, True, "our own learned prior (version 1) at the cell's weight 0.25"),
                                 ("n2w5m2", "own1", 0.5, True, "our own learned prior (version 1) at weight 0.5"),
                                 ("n2wab", "e1ab", 0.25, False, "the public prior re-indexed onto our rows (LOCAL replay only)")):
    if _OWNP is None or (_lp is not None and _lp not in _OWNP["priors"]):
        continue          # the library or this prior is not built / pinned yet
    _own = {"lp": _lp} if _w == 0.25 else {"lp": _lp, "w": _w}
    VARIANTS[_n] = {"note": "N2X (N2 without the NIST-named library rows)" + (" with the Mirror at weight 2.0 (N2M2, .509)" if _mir else "") + " and the virtual natural-product "
                            "tier on OUR build of the library (47.7 M one-step derivatives of the candidate pool, build_vt_own.py), " + _what,
                    "n2": True, "no_nist": True, "vtier": _own, "edits": [VT.SCORER_EDIT], **({"mirror_lam": 2.0} if _mir else {}),
                    "extra_datasets": ([MIRROR_SLUG] if _mir else []) + VT.spec(_own)["datasets"], "replay_input_root": str(D31 / f"inputs/vtown_{_n}_mini")}
# N2WS (11-29): N2W with OUR scorers in the tier's re-rank in place of the cell's two public ones, like for like: k52a (our run of the public long recipe on
# train.parquet) for casmi26-scorer-v2-model at 0.125, x52a (the same recipe on train.parquet plus the external reference spectra) for casmi-scorer-x1full at 0.375.
# With it every model and data file the library step adds is ours (the step's code stays the public cell's). N2WSM2 = the same on the Mirror build.
_VT_SC = [["k52a", 0.125], ["x52a", 0.375]]
# 12-02: five of our own scorers in the cell's three places: two seeds of each recipe share the place of one (k52a + k52b at 0.125, x52a + x52b at 0.375) and a
# third seed of the wider recipe (x52c) takes the third scorer's 0.15. k52a - d / x52a - d are four seeds of one recipe each (ledger, 11-22).
_VT_SC5 = [["k52a", 0.0625], ["k52b", 0.0625], ["x52a", 0.1875], ["x52b", 0.1875], ["x52c", 0.15]]
for _n, _mir in (("n2ws", False), ("n2wsm2", True)):
    if _OWNP is None or "own1" not in _OWNP["priors"] or not all((VT.SCORER_PKG / r / "SOURCE.json").is_file() for r, _ in _VT_SC):
        continue
    _own = {"lp": "own1", "neural": _VT_SC}
    VARIANTS[_n] = {"note": "N2X (N2 without the NIST-named library rows)" + (" with the Mirror at weight 2.0 (N2M2, .509)" if _mir else "") + " and the virtual natural-product "
                            "tier on OUR build of the library, our own learned prior (version 1) at weight 0.25 and OUR scorers (k52a, x52a) in the tier's re-rank",
                    "n2": True, "no_nist": True, "vtier": _own, "edits": [VT.SCORER_EDIT], **({"mirror_lam": 2.0} if _mir else {}),
                    "extra_datasets": ([MIRROR_SLUG] if _mir else []) + VT.spec(_own)["datasets"], "replay_input_root": str(D31 / f"inputs/vtown_{_n}_mini")}
# 11-29, for 11-30: the defining measurement of the library line and one merge arm, all on OUR library with OUR prior (public scorers in the tier, as N2W).
#   N2WPA / N2WPB = the cell's own probe mode 'vnew': the list is the tier's top 25 structures that the pipeline's list does not hold, and every molecule outside
#   the stratum counts as 'C'. The reading is the credit the library can add at most in that stratum: PA = the stratum the tier is applied on ('notrestpos'),
#   PB = the other one ('restpos': no library match >= 0.825, ExtLib left the list alone, positive spectra), where the public rule keeps the tier out.
#   N2WK1M2 = N2WM2 with at most one tier structure placed by score in front of pipeline answers (kmax 10 -> 1; the fill from rank 3 stays).
for _n, _rule, _mir, _what in (("n2wpa", {"mode": "vnew"}, False, "PROBE (mode vnew on the tier's own stratum: the tier's structures alone; not a candidate for a pick)"),
                               ("n2wpb", {"mode": "vnew", "strat": "restpos"}, False, "PROBE (mode vnew on the stratum the public rule leaves out; not a candidate for a pick)"),
                               ("n2wk1m2", {"kmax": 1}, True, "merge rule kmax 10 -> 1")):
    if _OWNP is None or "own1" not in _OWNP["priors"]:
        continue
    _own = {"lp": "own1", "rule": _rule}
    VARIANTS[_n] = {"note": "N2X (N2 without the NIST-named library rows)" + (" with the Mirror at weight 2.0 (N2M2, .509)" if _mir else "") + " and the virtual natural-product "
                            "tier on OUR build of the library with our own learned prior (version 1) at weight 0.25; " + _what,
                    "n2": True, "no_nist": True, "vtier": _own, "edits": [VT.SCORER_EDIT], **({"mirror_lam": 2.0} if _mir else {}),
                    "extra_datasets": ([MIRROR_SLUG] if _mir else []) + VT.spec(_own)["datasets"], "replay_input_root": str(D31 / f"inputs/vtown_{_n}_mini")}
# N2WQ* (11-29, after the day's reading N2W .502 / N2WM2 .506 against .509 / .513 with the public prior): OUR prior, version 2 (vt_own_prior.py --version 2: the
# PubChem flag left out, the product's Morgan fingerprint added; version 1 is close to a PubChem flag and nearly flat over the new structures). Same library, same
# cell, public scorers in the tier as in N2W. N2WQ = plain, N2WQM2 = on the Mirror build (the candidate), N2WQ4 / N2WQ4M2 = weight 0.4 (version 2 spreads 0.63 as wide inside a mass window as the public
# prior, median sd 2.21 against 3.48 over 400 windows, so 0.4 gives it the public prior's reach), N2WQSM2 = N2WQM2 with OUR scorers in the tier (every model and data
# file of the library step ours),
# N2WQPA / N2WQPB = the cell's probe mode 'vnew' as N2WPA / N2WPB (the tier's credit alone: the direct comparison of two priors).
for _n, _own, _mir, _what in (("n2wq", {"lp": "own2"}, False, "at the cell's weight 0.25"), ("n2wqm2", {"lp": "own2"}, True, "at the cell's weight 0.25"),
                              ("n2wq4", {"lp": "own2", "w": 0.4}, False, "at weight 0.4"), ("n2wq4m2", {"lp": "own2", "w": 0.4}, True, "at weight 0.4"),
                              ("n2wqsm2", {"lp": "own2", "neural": _VT_SC}, True, "at the cell's weight 0.25, and OUR scorers (k52a, x52a) in the tier's re-rank"),
                              ("n2wqpa", {"lp": "own2", "rule": {"mode": "vnew"}}, False,
                               "at weight 0.25; PROBE (mode vnew on the tier's own stratum: the tier's structures alone; not a candidate for a pick)"),
                              ("n2wqpb", {"lp": "own2", "rule": {"mode": "vnew", "strat": "restpos"}}, False,
                               "at weight 0.25; PROBE (mode vnew on the stratum the public rule leaves out; not a candidate for a pick)")):
    if _OWNP is None or "own2" not in _OWNP["priors"]:
        continue
    VARIANTS[_n] = {"note": "N2X (N2 without the NIST-named library rows)" + (" with the Mirror at weight 2.0 (N2M2, .509)" if _mir else "") + " and the virtual natural-product "
                            "tier on OUR build of the library with our own learned prior, version 2 (no PubChem flag, structure fingerprint), " + _what,
                    "n2": True, "no_nist": True, "vtier": _own, "edits": [VT.SCORER_EDIT], **({"mirror_lam": 2.0} if _mir else {}),
                    "extra_datasets": ([MIRROR_SLUG] if _mir else []) + VT.spec(_own)["datasets"], "replay_input_root": str(D31 / f"inputs/vtown_{_n}_mini")}
# 12-01, after the 11-30 read (N2WQM2 .512 = the public twin's .513 less .001; probe N2WQPA .013 = what the library's own structures can add at most; the merge
# collects .003-.004 of it). The merge rule puts a tier structure above a pipeline answer when its score beats the answer's by a margin (1.5 for rank 1, 1.0 below),
# and the tier score holds weight x prior. Among the top rows of a mass window our prior v2 sits 2.9 log-odds under the public prior (400 windows, local arrays):
# 0.7 in the score at weight 0.25. So with the public margins fewer of our structures pass (48 replay molecules: 1 at rank 1 and 3 at rank 2, public 2 and 5).
#   n2wqc8m2  margins 0.8 / 0.3: the public margins moved by our prior's level
#   n2wqc3m2  margins 0.3 / -0.2: looser by another 0.5 (the dose)
#   n2wqk0m2  kmax 0: no tier structure above the pipeline's first two answers, only the block from rank 3 (what the margin rule adds or costs at all)
#   n2wqp1    probe: the tier's FIRST new structure alone (score / .0077 = the number of public molecules whose answer is the tier's first new structure)
#   n2wqspa   probe: N2WQPA with OUR scorers in the tier's re-rank (the ceiling under our ordering, against .013 under the public scorers')
for _n, _own, _mir, _what in (
        ("n2wqc8m2", {"lp": "own2", "rule": {"c1": 0.8, "c": 0.3}}, True, "at weight 0.25, with the merge margins 1.5 / 1.0 moved to 0.8 / 0.3 (our prior's level)"),
        ("n2wqc3m2", {"lp": "own2", "rule": {"c1": 0.3, "c": -0.2}}, True, "at weight 0.25, with the merge margins 1.5 / 1.0 moved to 0.3 / -0.2"),
        ("n2wqk0m2", {"lp": "own2", "rule": {"kmax": 0}}, True, "at weight 0.25, with no tier structure above the pipeline's first two answers (kmax 0: the block from rank 3 only)"),
        ("n2wqp1", {"lp": "own2", "rule": {"mode": "vnew", "lo": 1, "hi": 1}}, False,
         "at weight 0.25; PROBE (mode vnew, the tier's first new structure alone; not a candidate for a pick)"),
        ("n2wqspa", {"lp": "own2", "neural": _VT_SC, "rule": {"mode": "vnew"}}, False,
         "at weight 0.25, and OUR scorers (k52a, x52a) in the tier's re-rank; PROBE (mode vnew: the tier's structures alone; not a candidate for a pick)")):
    if _OWNP is None or "own2" not in _OWNP["priors"] or not all((VT.SCORER_PKG / r / "SOURCE.json").is_file() for r, _ in _VT_SC):
        continue
    VARIANTS[_n] = {"note": "N2X (N2 without the NIST-named library rows)" + (" with the Mirror at weight 2.0 (N2M2, .509)" if _mir else "") + " and the virtual natural-product "
                            "tier on OUR build of the library with our own learned prior, version 2 (no PubChem flag, structure fingerprint), " + _what,
                    "n2": True, "no_nist": True, "vtier": _own, "edits": [VT.SCORER_EDIT], **({"mirror_lam": 2.0} if _mir else {}),
                    "extra_datasets": ([MIRROR_SLUG] if _mir else []) + VT.spec(_own)["datasets"], "replay_input_root": str(D31 / f"inputs/vtown_{_n}_mini")}
# N2*E* (12-01; user order of 11-30: "see if you can use any more public finds to improve our full stack. keep working on each part separatly also"; picks:
# "one of our own full stack and one frankstein of anything good we find"). The public frontier's one measured step past the .509 tier is the same author's
# .512 notebook (ishankarnick/casmi26-lb-0-512-parent-spectrum-evidence): its last cell = the tier with kmax 1, a third re-rank scorer (the pipeline's v80
# bundle at 0.15) and parent-spectrum evidence (vt_port.py, cell 2). On our Mirror build:
#   n2vem2    FRANK track: the .512 cell verbatim on the public library, prior and parent file (N2VM2 .513 is the same build with the .509 cell)
#   n2wqem2   OWN track: the .512 cell on OUR library, OUR prior v2 and OUR parent file (vt_own_pid.py); the cell's scorers (N2WQM2 .512 with the .509 cell)
#   n2wqesm2  OWN track: the same with OUR two scorers in the tier's re-rank and no third one: every model and data file of the step ours (N2WQSM2 .508)
#   n2wqec8m2 OWN track: n2wqem2 with the merge margins at our prior's level (0.8 / 0.3; N2WQC8M2 is the same change on the .509 cell)
for _n, _own, _what in (
        ("n2vem2", {"cell": 2, "public": True}, "the public .512 chain's last cell, verbatim: the virtual natural-product tier with one score insert per molecule (kmax 1), "
         "a third re-rank scorer (the pipeline's v80 copy) and parent-spectrum evidence (public datasets casmi26-vt0 / casmi26-vtlp / casmi26-vtpid, non-commercial)"),
        ("n2wqem2", {"cell": 2, "lp": "own2", "pid": "pid1"}, "the public .512 chain's tier cell (kmax 1, third re-rank scorer, parent-spectrum evidence) on OUR build of the "
         "library with our own learned prior, version 2, and our own parent file"),
        ("n2wqesm2", {"cell": 2, "lp": "own2", "pid": "pid1", "neural": _VT_SC}, "the public .512 chain's tier cell (kmax 1, parent-spectrum evidence) on OUR build of the "
         "library with our own learned prior, version 2, our own parent file and OUR scorers (k52a, x52a) in the tier's re-rank: every model and data file of the step ours"),
        ("n2wqes5m2", {"cell": 2, "lp": "own2", "pid": "pid1", "neural": _VT_SC5}, "the public .512 chain's tier cell (kmax 1, parent-spectrum evidence) on OUR build of the "
         "library with our own learned prior, version 2, our own parent file and FIVE of our own scorers in the tier's re-rank (k52a + k52b in the first scorer's place, "
         "x52a + x52b in the second's, x52c in the third's): every model and data file of the step ours"),
        ("n2wqec8m2", {"cell": 2, "lp": "own2", "pid": "pid1", "rule": {"c1": 0.8, "c": 0.3}}, "the public .512 chain's tier cell (kmax 1, third re-rank scorer, parent-spectrum "
         "evidence) on OUR build of the library with our own learned prior, version 2, and our own parent file, with the merge margins 1.5 / 1.0 moved to 0.8 / 0.3 "
         "(our prior's level: its top rows sit 2.9 log-odds under the public prior's)")):
    if _OWNP is None or "own2" not in _OWNP["priors"] or "pid1" not in _OWNP.get("pids", {}) or not all((VT.SCORER_PKG / r / "SOURCE.json").is_file() for r, _ in _VT_SC + _VT_SC5):
        continue
    if VT.is_public(_own) and VT.CELLS[2]["pins"] is None:
        continue
    VARIANTS[_n] = {"note": "N2X (N2 without the NIST-named library rows) with the Mirror at weight 2.0 (N2M2, .509) and " + _what,
                    "n2": True, "no_nist": True, "vtier": _own, "edits": [VT.SCORER_EDIT], "mirror_lam": 2.0,
                    "extra_datasets": [MIRROR_SLUG] + VT.spec(_own)["datasets"], "replay_input_root": str(D31 / f"inputs/vtown_{_n}_mini")}
# FWD (12-01; user order of 11-30: further public finds on the full stack): a last forward-model re-rank of the final lists, after the tier (fwd_port.py). The rule is
# the last cell of the public notebook adityaraj0612/casmi26-exp355-0511-icegl-only (first in Kaggle's score order on 12-01; no score on its page): inside the first
# 25 ranks every formula group is re-sorted by z(1 / rank) + 0.5 z(ICEBERG) + 0.5 z(GLACIER), slots kept. Our chain has both models in its main stage already (the
# same pinned runners), so nothing new is mounted; what is new is that the tier's candidates and the later stages' moves are judged by them too.
#   n2vefm2    FRANK track: n2vem2 + the re-rank          n2vfm2    the same on the .509 cell's build (n2vm2 .513)
#   n2wqefm2   OWN track: n2wqem2 + the re-rank           n2wqfm2   the same on the .509 cell's build (n2wqm2 .512)
#   n2wqesfm2  OWN track, every tier file ours: n2wqesm2 + the re-rank
for _n, _b in (("n2vefm2", "n2vem2"), ("n2wqefm2", "n2wqem2"), ("n2wqesfm2", "n2wqesm2"), ("n2vfm2", "n2vm2"), ("n2wqfm2", "n2wqm2")):
    if _b not in VARIANTS:
        continue
    VARIANTS[_n] = {**VARIANTS[_b], "note": VARIANTS[_b]["note"] + "; then a last forward-model re-rank of the final lists (ICEBERG + GLACIER at 0.5 / 0.5 inside the "
                    "first 25 ranks, formula groups, slots kept: the rule of the public notebook adityaraj0612/casmi26-exp355-0511-icegl-only, on the chain's own "
                    "pinned runners, with the main stage's scores reused)", "fwd": {}, "replay_input_root": str(D31 / f"inputs/vtown_{_n}_mini")}

# 12-02 (after the 12-01 reading: N2VEM2 .515, N2WQEC8M2 .514 = best own build): the re-rank on the best own build, and one dose point on the FRANK base.
#   n2wqec8fm2  OWN track: n2wqec8m2 + the re-rank
#   n2vef1lm2   FRANK track: n2vem2 + the re-rank with the two models at 1.0 / 1.0 (the public rule's 0.5 / 0.5 doubled) and rank 1 held. Dry run on 48
#               lists (one H100, job 408672): at 1.0 / 1.0 without the hold rank 1 changes on 4 of 29 lists (0 at 0.5 / 0.5); a rank-1 swap pays only
#               when the evidence outweighs how much more often rank 1 is right than rank 2 (several times), so the dose point keeps rank 1.
for _n, _b, _o, _t in (("n2wqec8fm2", "n2wqec8m2", {}, "ICEBERG + GLACIER at 0.5 / 0.5"),
                       ("n2vef1lm2", "n2vem2", {"lams": [1.0, 1.0], "lock_r1": True}, "ICEBERG + GLACIER at 1.0 / 1.0, twice the public rule's weights, rank 1 held")):
    if _b not in VARIANTS:
        continue
    VARIANTS[_n] = {**VARIANTS[_b], "note": VARIANTS[_b]["note"] + f"; then a last forward-model re-rank of the final lists ({_t}, inside the first 25 ranks, "
                    "formula groups, slots kept: the rule of the public notebook adityaraj0612/casmi26-exp355-0511-icegl-only, on the chain's own pinned runners, "
                    "with the main stage's scores reused)", "fwd": dict(_o), "replay_input_root": str(D31 / f"inputs/vtown_{_n}_mini")}

# PSG (12-04; user order of 11-30: public finds on the full stack, and each own part worked on): the parent-spectrum evidence COUNTS IN THE MERGE. The notebook first
# in Kaggle's score order (josepedrosolano/casmi26-v66ag) adds a bonus to a tier candidate that its private analogue channel also proposes (a derivative of a
# mass-shifted spectral neighbour) and redoes the merge with the bonus in the score. Its channel and ranker are not public. The tier cell we already run has the
# same kind of evidence (the query against the parent's library spectra by modified cosine) and a switch for it: 'gate' False (as published) uses the evidence
# for the tier's own order and takes it out again before the merge; 'gate': True leaves it in. No file is added, no model: one entry of the cell's config.
#   n2wqec8gfm2  OWN: n2wqec8fm2 with the evidence in the merge       n2vegfm2  FRANK: n2vefm2 with the evidence in the merge
_PSG = {"w": 1.0, "minm": 4, "gate": True}
for _n, _own, _what in (
        ("n2vegfm2", {"cell": 2, "public": True, "ps": dict(_PSG)}, "the public .512 chain's last cell (kmax 1, third re-rank scorer, parent-spectrum evidence; public "
         "datasets casmi26-vt0 / casmi26-vtlp / casmi26-vtpid, non-commercial) with the evidence left in the tier's score at the merge (the cell's own switch 'gate')"),
        ("n2wqec8gfm2", {"cell": 2, "lp": "own2", "pid": "pid1", "rule": {"c1": 0.8, "c": 0.3}, "ps": dict(_PSG)}, "the public .512 chain's tier cell (kmax 1, third "
         "re-rank scorer, parent-spectrum evidence) on OUR build of the library with our own learned prior, version 2, and our own parent file, merge margins 0.8 / 0.3, "
         "with the evidence left in the tier's score at the merge (the cell's own switch 'gate')")):
    if _OWNP is None or "own2" not in _OWNP["priors"] or "pid1" not in _OWNP.get("pids", {}) or (VT.is_public(_own) and VT.CELLS[2]["pins"] is None):
        continue
    VARIANTS[_n] = {"note": "N2X (N2 without the NIST-named library rows) with the Mirror at weight 2.0 (N2M2, .509) and " + _what + "; then a last forward-model "
                    "re-rank of the final lists (ICEBERG + GLACIER at 0.5 / 0.5 inside the first 25 ranks, formula groups, slots kept: the rule of the public notebook "
                    "adityaraj0612/casmi26-exp355-0511-icegl-only, on the chain's own pinned runners, with the main stage's scores reused)",
                    "n2": True, "no_nist": True, "vtier": _own, "edits": [VT.SCORER_EDIT], "mirror_lam": 2.0, "fwd": {},
                    "extra_datasets": [MIRROR_SLUG] + VT.spec(_own)["datasets"], "replay_input_root": str(D31 / f"inputs/vtown_{_n}_mini")}

# DOC (12-03; user order of 11-30): a documentation re-rank of the final lists (doc_port.py). Rule: cell 33 of the public notebook
# dennis6886/casmi26-parent-spectrum-reranking (the first 25 ranks re-sorted by -log(1 + rank index) + 1.35 x a documentation signal; rank 1 moves only under a
# guard). Two public placements: after the forward re-rank (that notebook; its parent read .514, its page .515) and, with the 'formula_consensus' guard, BEFORE
# the forward re-rank (kozykappa/casmi26-0516-e-overlay-then-ice-gl-isomer-fusion; later public notebooks name it their .516 base). No dataset is added.
# On our 48 replay lists (N2VEM2, 12-02): every list changes; rank 1 on 5 with 'formula_consensus', on 1 with 'corroborated_challenger'.
#   n2vedfm2     FRANK: n2vem2 + DOC ('formula_consensus') + the forward re-rank: the public .516 order
#   n2vedcfm2    FRANK: the same with the stricter rank-1 guard ('corroborated_challenger')
#   n2vefdcm2    FRANK: n2vem2 + the forward re-rank + DOC ('corroborated_challenger') last: the public .515 order
#   n2wqec8dfm2  OWN: n2wqec8m2 + DOC ('formula_consensus') + the forward re-rank       n2wqec8dcfm2  OWN: the same with the stricter guard
_DOC_T = {"formula_consensus": "rank 1 may go to a challenger from ranks 2 to 4", "corroborated_challenger": "rank 1 may go only to a same-formula challenger from "
          "ranks 2 or 3 with PubMed and natural-product evidence"}
for _n, _b, _m, _pos in (("n2vedfm2", "n2vem2", "formula_consensus", "before_fwd"), ("n2vedcfm2", "n2vem2", "corroborated_challenger", "before_fwd"),
                         ("n2vefdcm2", "n2vem2", "corroborated_challenger", "last"), ("n2wqec8dfm2", "n2wqec8m2", "formula_consensus", "before_fwd"),
                         ("n2wqec8dcfm2", "n2wqec8m2", "corroborated_challenger", "before_fwd")):
    if _b not in VARIANTS:
        continue
    _dt = (f"a documentation re-rank of the first 25 ranks (PubMed, LOTUS, PubChem substance counts, formula share, mass error; {_DOC_T[_m]}: cell 33 of the "
           "public notebook dennis6886/casmi26-parent-spectrum-reranking, on the chain's own tables)")
    _ft = ("a forward-model re-rank of the final lists (ICEBERG + GLACIER at 0.5 / 0.5 inside the first 25 ranks, formula groups, slots kept: the rule of the "
           "public notebook adityaraj0612/casmi26-exp355-0511-icegl-only, on the chain's own pinned runners, with the main stage's scores reused)")
    VARIANTS[_n] = {**VARIANTS[_b], "note": VARIANTS[_b]["note"] + "; then " + (f"{_dt}; then {_ft}" if _pos == "before_fwd" else f"{_ft}; then {_dt}"),
                    "fwd": {} if _pos == "before_fwd" else {"session_s": DC.FWD_SESSION_S_BEFORE_DOC}, "doc": {"mode": _m, "pos": _pos},
                    "replay_input_root": str(D31 / f"inputs/vtown_{_n}_mini")}      # a fresh copy of the base build's root (a replay root holds no __pycache__)

# DOC alone (spares for 12-03: the documentation re-rank without the forward re-rank, in case the forward step reads flat or down on 12-02; also the arm that
# isolates the documentation step).   n2vedm2 / n2vedcm2  FRANK: n2vem2 + DOC (the two guards)      n2wqec8dm2  OWN: n2wqec8m2 + DOC ('formula_consensus')
for _n, _b, _m in (("n2vedm2", "n2vem2", "formula_consensus"), ("n2vedcm2", "n2vem2", "corroborated_challenger"), ("n2wqec8dm2", "n2wqec8m2", "formula_consensus")):
    if _b not in VARIANTS:
        continue
    assert "fwd" not in VARIANTS[_b]
    VARIANTS[_n] = {**VARIANTS[_b], "note": VARIANTS[_b]["note"] + "; then a documentation re-rank of the first 25 ranks (PubMed, LOTUS, PubChem substance counts, formula "
                    f"share, mass error; {_DOC_T[_m]}: cell 33 of the public notebook dennis6886/casmi26-parent-spectrum-reranking, on the chain's own tables)",
                    "doc": {"mode": _m, "pos": "last"}, "replay_input_root": str(D31 / f"inputs/vtown_{_n}_mini")}

# FWD with the Mirror (12-02, our own addition to the public rule; fwd_port.py option mirror_lam): the two public forward models leave a molecule without a real
# positive [M+H]+ spectrum as it is; here its first ranks are scored on its native spectra by the Mirror (our EXP016 model, already mounted and verified by
# every Mirror build), which joins the same formula-group re-sort at weight 1.0 (twice GLACIER's, the ratio the main stage reads best at).
#   n2vefxm2     FRANK: n2vem2 + the re-rank with the Mirror            n2wqec8fxm2  OWN: n2wqec8m2 + the same
#   n2vedfxm2    FRANK: n2vedfm2 with the Mirror in the re-rank         n2wqec8dfxm2 OWN: n2wqec8dfm2 with the Mirror in the re-rank
for _n, _b, _doc in (("n2vefxm2", "n2vem2", None), ("n2wqec8fxm2", "n2wqec8m2", None), ("n2vedfxm2", "n2vem2", "formula_consensus"),
                     ("n2wqec8dfxm2", "n2wqec8m2", "formula_consensus")):
    if _b not in VARIANTS:
        continue
    _ft = ("a forward-model re-rank of the final lists (ICEBERG + GLACIER at 0.5 / 0.5 inside the first 25 ranks, formula groups, slots kept: the rule of the "
           "public notebook adityaraj0612/casmi26-exp355-0511-icegl-only, on the chain's own pinned runners, with the main stage's scores reused; our own addition: "
           "the Mirror at 1.0 as a third model for the molecules without a real [M+H]+ spectrum)")
    _dt = ("a documentation re-rank of the first 25 ranks (PubMed, LOTUS, PubChem substance counts, formula share, mass error; " + _DOC_T.get(_doc, "") + ": cell 33 "
           "of the public notebook dennis6886/casmi26-parent-spectrum-reranking, on the chain's own tables)")
    VARIANTS[_n] = {**VARIANTS[_b], "note": VARIANTS[_b]["note"] + "; then " + (f"{_dt}; then {_ft}" if _doc else _ft), "fwd": {"mirror_lam": 1.0},
                    **({"doc": {"mode": _doc, "pos": "before_fwd"}} if _doc else {}), "replay_input_root": str(D31 / f"inputs/vtown_{_n}_mini")}

# FWD with the Mirror on EVERY molecule (12-02, our own; fwd_port.py option mirror_all). The FX builds use the Mirror only where the two public models are blind.
# Our EXP016 report puts the Mirror level with the frozen GLACIER on the host instrument's [M+H]+ isomers (top-1 .724 against .696, overlapping intervals), and it
# is the only forward model trained on that instrument: here it joins the re-sort of every molecule at weight 1.0.
#   n2vefam2     FRANK: n2vem2 + the re-rank with the Mirror on every molecule      n2wqec8fam2  OWN: n2wqec8m2 + the same
for _n, _b in (("n2vefam2", "n2vem2"), ("n2wqec8fam2", "n2wqec8m2")):
    if _b not in VARIANTS:
        continue
    VARIANTS[_n] = {**VARIANTS[_b], "note": VARIANTS[_b]["note"] + "; then a forward-model re-rank of the final lists (ICEBERG + GLACIER at 0.5 / 0.5 inside the first 25 "
                    "ranks, formula groups, slots kept: the rule of the public notebook adityaraj0612/casmi26-exp355-0511-icegl-only, on the chain's own pinned runners, "
                    "with the main stage's scores reused; our own addition: the Mirror at 1.0 as a third model for EVERY molecule)",
                    "fwd": {"mirror_lam": 1.0, "mirror_all": True}, "replay_input_root": str(D31 / f"inputs/vtown_{_n}_mini")}

# DOC + FWD with the Mirror on every molecule (12-03, spares for 12-04: the two steps read apart on 12-03 as N2VEDFM2 and N2VEFAM2; this is their sum).
#   n2vedfam2    FRANK: n2vedfm2 with the Mirror on every molecule in the re-rank        n2wqec8dfam2  OWN: n2wqec8dfm2 with the same
for _n, _b in (("n2vedfam2", "n2vem2"), ("n2wqec8dfam2", "n2wqec8m2")):
    if _b not in VARIANTS:
        continue
    VARIANTS[_n] = {**VARIANTS[_b], "note": VARIANTS[_b]["note"] + "; then a documentation re-rank of the first 25 ranks (PubMed, LOTUS, PubChem substance counts, "
                    "formula share, mass error; " + _DOC_T["formula_consensus"] + ": cell 33 of the public notebook dennis6886/casmi26-parent-spectrum-reranking, on "
                    "the chain's own tables); then a forward-model re-rank of the final lists (ICEBERG + GLACIER at 0.5 / 0.5 inside the first 25 ranks, formula "
                    "groups, slots kept: the rule of the public notebook adityaraj0612/casmi26-exp355-0511-icegl-only, on the chain's own pinned runners, with the "
                    "main stage's scores reused; our own addition: the Mirror at 1.0 as a third model for EVERY molecule)",
                    "fwd": {"mirror_lam": 1.0, "mirror_all": True}, "doc": {"mode": "formula_consensus", "pos": "before_fwd"},
                    "replay_input_root": str(D31 / f"inputs/vtown_{_n}_mini")}

# SINGLE-RANK PROBES of our best build's lists (12-02; fwd_port.py option probe; not candidates for a pick). Why: the credit a list earns at ranks 2-25 is the
# LOWER bound of what a re-order of it could add, and we have no reading of where the answers sit in our own best list (the public tier author's cut lists on the
# .509 notebook: rank 1 only .464, ranks 1-2 .500, all 25 .509, so 7.2 % of the answers at rank 2). Each probe is N2VEFM2 (.517) with its final lists cut:
#   n2vefr2  rank 2 alone (score = the share of molecules whose answer sits at rank 2)        n2vefr3  rank 3 alone
#   n2vefs4  ranks 4-25 moved up to start at rank 1 (with the two above and N2VEFM2's .517: the rank-1 share, and bounds on the number of answers at ranks 4-25)
# The scores are k / N for whole numbers k, so the readings also say what N of the public split can be.
for _n, _pb, _t in (("n2vefr2", {"mode": "rank", "k": 2}, "the structure at rank 2 alone"), ("n2vefr3", {"mode": "rank", "k": 3}, "the structure at rank 3 alone"),
                    ("n2vefs4", {"mode": "from", "k": 4}, "ranks 4-25 moved up to start at rank 1")):
    if "n2vefm2" not in VARIANTS:
        continue
    VARIANTS[_n] = {**VARIANTS["n2vefm2"], "note": VARIANTS["n2vefm2"]["note"] + f"; PROBE (not a candidate for a pick): the final lists cut to {_t}",
                    "fwd": {"probe": dict(_pb)}, "replay_input_root": str(D31 / f"inputs/vtown_{_n}_mini")}

# SITE (12-03, our own; vt_port option 'site', modules site_tier.py / site_transfer.py): the library step's candidates re-ordered by the MEASURED spectra of their
# parents. The cell's parent-spectrum evidence is a modified cosine: it cannot tell two positions of one group apart, and a library row shares its mass with
# hundreds of others. Here a parent's training spectrum is transferred onto each of its rows fragment by fragment (a peak moves only when its fragment holds the
# changed position) and compared with the query; a confident best row is promoted inside the step's record before the merge. Development readings on training
# molecules only (site_dev.py, site_dev2.py; ledger note 12-03): among the position alternatives of one parent top-1 .374 against chance .277 (.87 at a score
# gap of .05); with the truth placed among all same-mass library rows that have a spectral parent, MRR@25 .441 against .330 for the site-blind value.
#   n2wqepa      PROBE: the library's own new structures (mode vnew, every molecule) in the .512 cell's order on OUR library (the twin of the next one)
#   n2wqps       PROBE: the same with the SITE step WITHOUT thresholds, the best row first for every molecule that has a scored row: read against n2wqepa = whether
#                the site evidence orders the library better than the tier's own order on the hidden split (a probe pays nothing for a wrong promotion beyond the
#                rank it takes from the tier's own first row, so the loose form reads the evidence itself; the builds below use thresholds)
#   n2wqec8sfm2  OWN: n2wqec8fm2 (.515) with the SITE step, the promoted row SECOND in the record (the tier's own first row keeps its place): it lands at rank 3-4
#   n2wqec8s2fm2 OWN: the same, the promoted row first with its score just under the merge's rank-1 threshold (it takes rank 2 where the rule allows)
#   n2vesfm2     FRANK: n2vefm2 (.517) with the SITE step on the public library and its public parent file, the promoted row second
#   n2ves2fm2    FRANK: the same in the rank-2 form
# Thresholds (site_dev2.py on 1,178 training cases, site/dev2b): at score >= .5 and gap >= .05 the truth is promoted in 18.7 % of the cases where it is a library row
# with a spectral parent, another row in 11.1 %, and with the truth taken out some row is promoted in 23.4 %; at gap >= .1: 15.0 % / 6.6 % / 16.3 %. So most
# promotions on the hidden set will be wrong rows: the second-place form costs little there, and the rank-2 form (gap .1) is the dose point.
_SITE_T = {"min_score": 0.5, "min_gap": 0.05}
for _n, _b, _vtx, _fw, _t in (
        ("n2wqepa", "n2wqec8m2", {"rule": {"mode": "vnew"}, "k": 200}, None, "PROBE (mode vnew: the tier's own new structures alone, 200 kept per molecule; not a candidate for a pick)"),
        ("n2wqps", "n2wqec8m2", {"rule": {"mode": "vnew"}, "k": 200, "site": {"min_score": 0.0, "min_gap": 0.0, "pos": 0}}, None,
         "PROBE (mode vnew: the tier's own new structures alone, 200 kept per molecule; not a candidate for a pick) with our SITE step without thresholds: the row whose "
         "parent's measured spectrum, transferred onto it site by site, fits the query best is moved to the front of the record of every molecule that has one"),
        ("n2wqec8s2tfm2", "n2wqec8fm2", {"k": 200, "site": {"min_score": 0.0, "min_gap": 0.0, "pos": "rank2"}}, {}, "LOCAL TEST of the merge path, never pushed: our SITE step "
         "inside the tier in its rank-2 form without thresholds"),
        ("n2wqec8sfm2", "n2wqec8fm2", {"k": 200, "site": {**_SITE_T, "pos": 1}}, {}, "our SITE step inside the tier (200 candidates kept; a row whose parent's measured spectrum, "
         "transferred onto it site by site, fits the query best becomes the record's second candidate)"),
        ("n2wqec8s2fm2", "n2wqec8fm2", {"k": 200, "site": {**_SITE_T, "min_gap": 0.1, "pos": "rank2"}}, {}, "our SITE step inside the tier (200 candidates kept; a row whose "
         "parent's measured spectrum, transferred onto it site by site, fits the query best becomes the record's first candidate with its score just under the merge's "
         "rank-1 threshold)"),
        ("n2ves2fm2", "n2vefm2", {"site": {**_SITE_T, "min_gap": 0.1, "pos": "rank2"}}, {}, "our SITE step inside the tier (a row whose parent's measured spectrum, transferred "
         "onto it site by site, fits the query best becomes the record's first candidate with its score just under the merge's rank-1 threshold; the public library's "
         "own parent file)"),
        ("n2vesfm2", "n2vefm2", {"site": {**_SITE_T, "pos": 1}}, {}, "our SITE step inside the tier (a row whose parent's measured spectrum, transferred onto it site by "
         "site, fits the query best becomes the record's second candidate; the public library's own parent file)"),
        # 12-03 08:30 UTC, after the day's readings (N2VEDFM2 .518 = the FRANK base; 8 of 127 public answers at rank 2, so a wrong row put at rank 2 costs about
        # .0001 on the board and a right one that was absent from the list pays .0039: the rank-2 form takes the looser gap, .05):
        #   n2wqp1s        PROBE: the row our SITE step puts first, ALONE (no thresholds; 'C' for every molecule without one): the score is the share of public
        #                  molecules whose answer is that row = the number of right promotions there are to win on the hidden split
        #   n2veds2fm2     FRANK: n2vedfm2 (.518) with the SITE step in its rank-2 form (score >= .5, gap >= .05)
        #   n2wqec8ds2fm2  OWN: n2wqec8dfm2 (documentation re-rank on the best own build) with the same step, 200 candidates kept
        ("n2wqp1s", "n2wqec8m2", {"rule": {"mode": "vnew", "hi": 1}, "k": 200, "site": {"min_score": 0.0, "min_gap": 0.0, "pos": 0, "alone": True}}, None,
         "PROBE (not a candidate for a pick): the one row our SITE step puts first, alone (no thresholds; mode vnew cut to its first structure, 200 candidates kept; "
         "every molecule without a promoted row reads 'C')"),
        ("n2veds2fm2", "n2vedfm2", {"site": {**_SITE_T, "pos": "rank2"}}, {}, "our SITE step inside the tier (a row whose parent's measured spectrum, transferred onto it "
         "site by site, fits the query best becomes the record's first candidate with its score just under the merge's rank-1 threshold; the public library's own "
         "parent file)"),
        ("n2wqec8ds2fm2", "n2wqec8dfm2", {"k": 200, "site": {**_SITE_T, "pos": "rank2"}}, {}, "our SITE step inside the tier (200 candidates kept; a row whose parent's "
         "measured spectrum, transferred onto it site by site, fits the query best becomes the record's first candidate with its score just under the merge's rank-1 "
         "threshold)")):
    if _b not in VARIANTS:
        continue
    _own = {**VARIANTS[_b]["vtier"], **_vtx}
    if "rule" in _vtx and "rule" in VARIANTS[_b]["vtier"]:      # a probe replaces the merge rule's change (the margins have no part in mode vnew)
        _own["rule"] = dict(_vtx["rule"])
    VARIANTS[_n] = {**{k: v for k, v in VARIANTS[_b].items() if k != "fwd"}, "note": VARIANTS[_b]["note"] + "; " + _t, "vtier": _own,
                    "extra_datasets": [MIRROR_SLUG] + VT.spec(_own)["datasets"], **({"fwd": dict(_fw)} if _fw is not None else {}),
                    "replay_input_root": str(D31 / f"inputs/vtown_{_n}_mini")}

# AGR (12-03; user order of 11-30: further public finds on the full stack; FRANK only): the public analog channel and its agreement with the tier (agr_port.py;
# cells 32 and 34 of kozykappa/casmi26-lb-0-520-v66ag-overlay-ice-gl, origin josepedrosolano/casmi26-v66ag). It is the one step the public .519 / .520 notebooks
# have and N2VEDFM2 (.518) has not: a tier candidate that an independent neighbour search also proposes gets a bonus and the tier's merge is redone. The public
# reading: .512 without the two cells, .517 with them. The text sits at the end of the tier cell, before the documentation and the forward re-rank.
#   n2veadfm2     FRANK: n2vedfm2 (.518) + the agreement step
#   n2veads2fm2   FRANK: the same + our SITE step (rank-2 form, score >= .5, gap >= .05); the agreement skips a molecule whose list SITE changed
for _n, _b in (("n2veadfm2", "n2vedfm2"), ("n2veads2fm2", "n2veds2fm2")):
    if _b not in VARIANTS:
        continue
    _own = {**VARIANTS[_b]["vtier"], "agr": {}}
    VARIANTS[_n] = {**VARIANTS[_b], "note": VARIANTS[_b]["note"] + "; and, right after the tier, the public analog channel with its tier agreement (a tier candidate that "
                    "a mass-shifted spectral-neighbour search also proposes gets a bonus, then the tier's merge is redone: cells 32 and 34 of the public notebook "
                    "kozykappa/casmi26-lb-0-520-v66ag-overlay-ice-gl, origin josepedrosolano/casmi26-v66ag, on a pinned private copy of its five files)",
                    "vtier": _own, "extra_datasets": [MIRROR_SLUG] + VT.spec(_own)["datasets"], "replay_input_root": str(D31 / f"inputs/vtown_{_n}_mini")}

# AGR on every molecule (12-03 18:20 UTC; agr_port option scope 'all'). The public notebook runs the channel for every molecule and its agreement acts wherever the
# list equals the tier's merge; N2VEADFM2 ran the channel only where the tier had changed the list. On the replay the two builds give the same lists (the 22
# molecules N2VEADFM2 skips are outside the tier's stratum, where the agreement does not act); they can differ only on an in-stratum molecule whose list the merge
# left unchanged. This build has the public scope, so nothing of the public step is left out, and takes N2VEADFM2's slot.
#   n2veawdfm2    FRANK: n2vedfm2 (.518) + the agreement step with the public notebook's scope (channel budget 2,400 s, as the probe)
if "n2vedfm2" in VARIANTS:
    _own = {**VARIANTS["n2vedfm2"]["vtier"], "agr": {"scope": "all", "budget_s": 2400.0}}
    VARIANTS["n2veawdfm2"] = {**VARIANTS["n2vedfm2"], "note": VARIANTS["n2vedfm2"]["note"] + "; and, right after the tier, the public analog channel with its tier "
                              "agreement, run for every molecule as in the public notebook (a tier candidate that a mass-shifted spectral-neighbour search also proposes "
                              "gets a bonus, then the tier's merge is redone: cells 32 and 34 of the public notebook kozykappa/casmi26-lb-0-520-v66ag-overlay-ice-gl, "
                              "origin josepedrosolano/casmi26-v66ag, on a pinned private copy of its five files)",
                              "vtier": _own, "extra_datasets": [MIRROR_SLUG] + VT.spec(_own)["datasets"], "replay_input_root": str(D31 / "inputs/vtown_n2veawdfm2_mini")}

# AGR probe (12-03, after an outside note supplied by the user: before any selector is trained, measure what a perfect choice among the channels' proposals could
# gain). On the hidden split that number is a probe's score: N2WQP1S reads it for our SITE step's first row, this build for the analog channel's first proposal.
#   n2veap   PROBE (FRANK tier, no later step): the analog channel's best structure that the list after the tier does not hold, alone; 'C' elsewhere. Each
#            public molecule it reads is worth .0039 for an insertion at rank 2 (a wrong one costs about .0001)
if "n2vem2" in VARIANTS:
    assert "fwd" not in VARIANTS["n2vem2"] and "doc" not in VARIANTS["n2vem2"]
    _own = {**VARIANTS["n2vem2"]["vtier"], "agr": {"probe": "top1new", "budget_s": 2400.0}}
    VARIANTS["n2veap"] = {**VARIANTS["n2vem2"], "note": VARIANTS["n2vem2"]["note"] + "; PROBE (not a candidate for a pick): the public analog channel (cell 32 of "
                          "kozykappa/casmi26-lb-0-520-v66ag-overlay-ice-gl, origin josepedrosolano/casmi26-v66ag) run for every molecule, and the list cut to the "
                          "channel's best structure that it does not hold, alone",
                          "vtier": _own, "extra_datasets": [MIRROR_SLUG] + VT.spec(_own)["datasets"], "replay_input_root": str(D31 / "inputs/vtown_n2veap_mini")}

# AGR v2 (12-04; agr_port option v 2). The hidden runs of 12-04 returned N2VEAWDFM2 = .518 and N2VEAP = .515 with exactly their bases' output size (551,426
# bytes): the step did not act in either run. v2 takes out the two things that can stop it there and not on the replay (the public cell's own 6.5-hour clock;
# its in-notebook library build), and the loud form writes the step's outcome into the lists, so that a step that did not act cannot pass for a neutral one.
#   n2vea2ldfm2   FRANK, DIAGNOSTIC + reading: n2vedfm2 (.518) + the agreement step v2, public scope, LOUD (acted with changes = the real reading; other outcomes
#                 read about 3/4, 1/2, 1/4 of the base score or .000: see agr_port.LOUD_KEEP)
#   n2vea2dfm2    FRANK: the same without the loud form (the candidate for a pick once the step is seen to act)
#   n2vea2p       PROBE v2 (FRANK tier, no later step): the channel's best structure that the list does not hold, alone; 'C' elsewhere; a molecule the channel
#                 does not reach reads 'C' instead of stopping the probe
#   n2vea2tdfm2   LOCAL TEST BUILD, never pushed: n2vea2ldfm2 with a forced failure of our checks, to show the loud form end to end on the replay
_AGR_NOTE = ("; and, right after the tier, the public analog channel with its tier agreement, run for every molecule (cells 32 and 34 of the public notebook "
             "kozykappa/casmi26-lb-0-520-v66ag-overlay-ice-gl, origin josepedrosolano/casmi26-v66ag, on a pinned private copy of its five files), in our second form: "
             "the channel's library is read prebuilt (the pinned module's own loader, a pinned private dataset) and our session clock alone decides whether it starts")
for _n, _b, _o, _t in (("n2vea2ldfm2", "n2vedfm2", {"scope": "all", "v": 2, "loud": True}, "; LOUD diagnostic form: if the step does not act, or acts and changes no list, part of the lists is replaced by 'C' so that the score shows it"),
                       ("n2vea2dfm2", "n2vedfm2", {"scope": "all", "v": 2}, ""),
                       ("n2vea2tdfm2", "n2vedfm2", {"scope": "all", "v": 2, "loud": True, "test_fail": "head"}, "; LOCAL TEST BUILD (never pushed): a forced failure of our checks, loud form")):
    if _b not in VARIANTS:
        continue
    _own = {**VARIANTS[_b]["vtier"], "agr": dict(_o)}
    VARIANTS[_n] = {**VARIANTS[_b], "note": VARIANTS[_b]["note"] + _AGR_NOTE + _t, "vtier": _own, "extra_datasets": [MIRROR_SLUG] + VT.spec(_own)["datasets"],
                    "replay_input_root": str(D31 / f"inputs/vtown_{_n}_mini")}
if "n2vem2" in VARIANTS:
    _own = {**VARIANTS["n2vem2"]["vtier"], "agr": {"probe": "top1new", "v": 2, "budget_s": 2400.0}}
    VARIANTS["n2vea2p"] = {**VARIANTS["n2vem2"], "note": VARIANTS["n2vem2"]["note"] + "; PROBE (not a candidate for a pick): the public analog channel (second form: prebuilt library, "
                           "our session clock alone) run for every molecule, and the list cut to the channel's best structure that it does not hold, alone",
                           "vtier": _own, "extra_datasets": [MIRROR_SLUG] + VT.spec(_own)["datasets"], "replay_input_root": str(D31 / "inputs/vtown_n2vea2p_mini")}

# Variants on the step that acts (12-05, after N2VEA2LDFM2 .522; FRANK only). The plain form is the candidate for a pick; each other build changes one thing.
#   n2vea2dfm2      (defined above) the plain form: N2VEA2LDFM2 without the loud tail
#   n2vea2k32dfm2   the channel keeps 32 parents per molecule instead of 8 (our measurement: parents 9 to 32 reach 4.4 % more masked natural products); budget 2,400 s
#   n2vea2rdfm2     the public agreement cell's tower switch on (as in kozykappa's .522 notebook)
#   n2vea2rk32dfm2  both
#   n2vea2w1dfm2    the agreement's bonus weight 1.0 instead of the public 0.5 (a dose reading of the step that gained)
for _n, _o, _t in (("n2vea2k32dfm2", {"scope": "all", "v": 2, "parents": 32, "budget_s": 2400.0}, "; the channel keeps 32 parents per molecule instead of 8"),
                   ("n2vea2rdfm2", {"scope": "all", "v": 2, "tower": True}, "; the agreement's bonus also goes to the pipeline's own answers the channel proposes (the public cell's tower switch)"),
                   ("n2vea2rk32dfm2", {"scope": "all", "v": 2, "tower": True, "parents": 32, "budget_s": 2400.0}, "; 32 parents per molecule and the public cell's tower switch"),
                   ("n2vea2w1dfm2", {"scope": "all", "v": 2, "w": 1.0}, "; the agreement's bonus weight 1.0 instead of the public 0.5")):
    if "n2vedfm2" not in VARIANTS:
        continue
    _own = {**VARIANTS["n2vedfm2"]["vtier"], "agr": dict(_o)}
    VARIANTS[_n] = {**VARIANTS["n2vedfm2"], "note": VARIANTS["n2vedfm2"]["note"] + _AGR_NOTE + _t, "vtier": _own, "extra_datasets": [MIRROR_SLUG] + VT.spec(_own)["datasets"],
                    "replay_input_root": str(D31 / f"inputs/vtown_{_n}_mini")}

# GLACIER input switch (12-05; fwd_port option gl_na; FRANK only): in the forward re-rank GLACIER also gets the [M+Na]+ spectra, as the public exp355 cell does (the
# switch 'AS355' that separates the public .520 and .521 notebooks). The main stage's GLACIER scores are [M+H]+-only, so GLACIER scores every candidate again.
#   n2vea2dfnm2   FRANK: N2VEA2DFM2 with the switch
if "n2vea2dfm2" in VARIANTS:
    VARIANTS["n2vea2dfnm2"] = {**VARIANTS["n2vea2dfm2"], "note": VARIANTS["n2vea2dfm2"]["note"] + "; in the forward re-rank GLACIER also gets the [M+Na]+ spectra and scores every candidate again "
                               "(the public exp355 cell's input)", "fwd": {**VARIANTS["n2vea2dfm2"]["fwd"], "gl_na": True}, "replay_input_root": str(D31 / "inputs/vtown_n2vea2dfnm2_mini")}

# STRAT (12-06; fwd_port option strat = strat_port.py; user order of 11-30: public finds on the full stack): the rule of the public .524 notebook
# omerfarukmerey/casmi26-lb-0-524-rerank-only-where-it-helps (.521 -> .524 there). The late re-rankers lose in the "weak" group (the tier's 'restpos' stratum: no
# library match >= 0.825, the external library left rank 1 alone, positive spectra only), so a weak molecule gets its list back from before them. The rule mounts
# nothing: it reads the chain's own backups. On the replay 22 of 48 molecules are weak (the tier changed the other 26).
#   n2vea2rk32dfsdm2  FRANK: N2VEA2RK32DFM2 (.523) with the public rule: weak lists from before the documentation step (documentation + forward re-rank undone there)
#   n2vea2rk32dfsfm2  FRANK: the same with the weak lists from before the forward re-rank (only that step undone there): separates the two late steps
#   n2wqec8fsfm2      OWN: N2WQEC8FM2 (.515, the best own build): the forward re-rank outside the weak group only
#   n2wqec8dfsdm2     OWN: N2WQEC8DFM2 (.508): the documentation and forward re-ranks outside the weak group only (the documentation step lost .007 on the whole board)
_ST_T = {"doc": "the lists from before the documentation step, so the documentation and forward re-ranks act outside that group only",
         "fwd": "the lists from before the forward re-rank, so that re-rank acts outside that group only"}
for _n, _b, _snap in (("n2vea2rk32dfsdm2", "n2vea2rk32dfm2", "doc"), ("n2vea2rk32dfsfm2", "n2vea2rk32dfm2", "fwd"), ("n2wqec8fsfm2", "n2wqec8fm2", "fwd"),
                      ("n2wqec8dfsdm2", "n2wqec8dfm2", "doc")):
    if _b not in VARIANTS:
        continue
    assert (_snap == "doc") == (VARIANTS[_b].get("doc") is not None) or _snap == "fwd"
    VARIANTS[_n] = {**VARIANTS[_b], "note": VARIANTS[_b]["note"] + "; last, the weak-group rule of the public .524 notebook omerfarukmerey/casmi26-lb-0-524-rerank-only-where-it-helps: "
                    "a molecule with no library match >= 0.825, rank 1 untouched by the external library and positive spectra only gets " + _ST_T[_snap],
                    "fwd": {**VARIANTS[_b]["fwd"], "strat": True if _snap == "doc" else {"snap": "fwd"}}, "replay_input_root": str(D31 / f"inputs/vtown_{_n}_mini")}

# STRAT combinations (12-06; FRANK only; spares for the fifth slot of 12-07, chosen after the day's readings). Each is N2VEA2RK32DFSDM2 with one more change:
#   n2vea2rk32dfl1sdm2  rank 1 held in the forward re-rank (fwd option lock_r1; the public .526 notebook holds the leader in its fusion next to the weak-group rule)
#   n2vea2rk32dfnsdm2   the GLACIER input switch (fwd option gl_na; its own reading is N2VEA2DFNM2)
#   n2vea2rk32w1dfsdm2  the agreement's bonus weight 1.0 (its own reading is N2VEA2W1DFM2)
if "n2vea2rk32dfsdm2" in VARIANTS:
    _b = VARIANTS["n2vea2rk32dfsdm2"]
    VARIANTS["n2vea2rk32dfl1sdm2"] = {**_b, "note": _b["note"] + "; and rank 1 held in the forward re-rank", "fwd": {**_b["fwd"], "lock_r1": True},
                                      "replay_input_root": str(D31 / "inputs/vtown_n2vea2rk32dfl1sdm2_mini")}
    VARIANTS["n2vea2rk32dfnsdm2"] = {**_b, "note": _b["note"] + "; and in the forward re-rank GLACIER also gets the [M+Na]+ spectra and scores every candidate again (the public "
                                     "exp355 cell's input)", "fwd": {**_b["fwd"], "gl_na": True}, "replay_input_root": str(D31 / "inputs/vtown_n2vea2rk32dfnsdm2_mini")}
    _own = {**_b["vtier"], "agr": {**_b["vtier"]["agr"], "w": 1.0}}
    VARIANTS["n2vea2rk32w1dfsdm2"] = {**_b, "note": _b["note"] + "; and the agreement's bonus weight 1.0 instead of the public 0.5", "vtier": _own,
                                      "extra_datasets": [MIRROR_SLUG] + VT.spec(_own)["datasets"], "replay_input_root": str(D31 / "inputs/vtown_n2vea2rk32w1dfsdm2_mini")}

# STRAT, wider group (12-07; FRANK; ours): N2VEA2RK32DFSDM2 with the group 'weakany' (strat_port): every molecule with no library match and rank 1 untouched by the
# external library gets its list back from before the documentation step, whatever the polarity of its spectra. The public group keeps positive-only molecules
# because that is the tier's stratum; whether the late re-rankers gain or lose on the other no-match molecules has no public reading.
#   n2vea2rk32dfsam2   (and n2vea2trk32dfsam2 with the later start limit, below)
if "n2vea2rk32dfsdm2" in VARIANTS:
    _b = VARIANTS["n2vea2rk32dfsdm2"]
    VARIANTS["n2vea2rk32dfsam2"] = {**_b, "note": _b["note"].replace(" and positive spectra only gets ", " gets (here for every polarity: the positive-only condition is dropped) "),
                                    "fwd": {**_b["fwd"], "strat": {"group": "weakany"}}, "replay_input_root": str(D31 / "inputs/vtown_n2vea2rk32dfsam2_mini")}
    assert VARIANTS["n2vea2rk32dfsam2"]["note"] != _b["note"]

# LATE (12-06; agr_port option late; FRANK only): N2VEA2RDFM2 read .518 with the output size of the chain without the analog step, in a hidden run that took
# longer than its sibling's: on a slow node the step starts after its 7.17 h limit and is skipped. The same builds with the step allowed to start until 7.5 h and
# its channel given the time left to the same end (7.83 h). A start before 7.17 h is unchanged, so the lists are the plain builds' whenever those would have acted.
#   n2vea2trk32dfsdm2  n2vea2trk32dfsfm2  n2vea2trk32dfl1sdm2  n2vea2trk32dfnsdm2  n2vea2trk32w1dfsdm2   = the builds named without the 't', with the option
for _n in ("n2vea2rk32dfsdm2", "n2vea2rk32dfsfm2", "n2vea2rk32dfl1sdm2", "n2vea2rk32dfnsdm2", "n2vea2rk32w1dfsdm2", "n2vea2rk32dfsam2"):
    if _n not in VARIANTS:
        continue
    _b, _m = VARIANTS[_n], _n.replace("n2vea2rk32", "n2vea2trk32")
    _own = {**_b["vtier"], "agr": {**_b["vtier"]["agr"], "late": True}}
    assert VT.spec(_own)["datasets"] == VT.spec(_b["vtier"])["datasets"]
    VARIANTS[_m] = {**_b, "note": _b["note"] + "; the analog step may start until hour 7.5 of the session (7.17 before) with the same latest end", "vtier": _own,
                    "replay_input_root": str(D31 / f"inputs/vtown_{_m}_mini")}

# NOMIR (12-07; user order "ok do the no-mirror twin tonight"): there is no matched reading of a final build without our Mirror (its +.004 was read on N2X -> N2M2
# and N2V -> N2VM2, before the late steps existed). The combined builds without it: no Mirror edit (mirror_lam), the Mirror dataset is not mounted; everything else
# is the base's. Names = the base's without 'm2'.
#   n2vea2trk32df     twin of N2VEA2RK32DFM2 (.523, 551,324 bytes), with the later start limit (the lists are the plain build's whenever that one acts)
#   n2vea2trk32dfsd   twin of N2VEA2TRK32DFSDM2 (the weak-group rule; reading of 12-07)
#   n2wqec8f          OWN: twin of N2WQEC8FM2 (.515, the best own build; 551,277 bytes)
_NM_OLD, _NM_NEW = " with the Mirror at weight 2.0 (N2M2, .509) and the public ", " WITHOUT our Mirror (matched twin of %s) and with the public "
for _n, _b, _late in (("n2vea2trk32df", "n2vea2rk32dfm2", True), ("n2vea2trk32dfsd", "n2vea2trk32dfsdm2", False), ("n2wqec8f", "n2wqec8fm2", None)):
    if _b not in VARIANTS:
        continue
    _v = VARIANTS[_b]
    assert _v.get("mirror_lam") == 2.0 and _v["note"].count(_NM_OLD) == 1 and "mirror_lam" not in (_v.get("fwd") or {})
    if _late is None:                                      # an own build without the analog step: nothing but the Mirror changes
        assert "agr" not in _v["vtier"]
        _own = dict(_v["vtier"])
    else:
        _own = {**_v["vtier"], "agr": {**_v["vtier"]["agr"], **({"late": True} if _late else {})}}
        assert _own["agr"].get("late") is True
    assert VT.spec(_own)["datasets"] == VT.spec(_v["vtier"])["datasets"]
    VARIANTS[_n] = {**{_k: _x for _k, _x in _v.items() if _k not in ("mirror_lam", "mirror_keep_gl")},
                    "note": _v["note"].replace(_NM_OLD, _NM_NEW % _b.upper()) + ("; the analog step may start until hour 7.5 of the session (7.17 before) with the same latest end" if _late else ""),
                    "vtier": _own, "extra_datasets": [_d for _d in _v["extra_datasets"] if _d != MIRROR_SLUG], "replay_input_root": str(D31 / f"inputs/vtown_{_n}_mini")}
    assert MIRROR_SLUG not in VARIANTS[_n]["extra_datasets"] and len(VARIANTS[_n]["extra_datasets"]) == len(_v["extra_datasets"]) - 1

# AGR-OWN (12-07; ours): the analog channel and its tier agreement with a ranker of OUR OWN (agr_port option ranker; rows agr_rows.py, model agr_train.py), so that
# the OWN track can carry the step: the mounted folder holds the four public code files and our model, never the public ranker file. Defined once the trainer's
# manifest exists.
#   n2wqec8a2otk32fm2      OWN: N2WQEC8FM2 (.515, the best own build) + the step for every molecule, 32 parents, the later start limit, the public bonus weight 0.5
#   n2wqec8a2otk32w25fm2   OWN: the same with the bonus weight 0.25
#   n2wqec8a2otk32fsfm2    OWN: the first with the weak-group rule (lists from before the forward re-rank)
#   n2vea2otk32dfm2        FRANK: N2VEA2K32DFM2 (.523) with our ranker in place of the public file and the later start limit (reads our ranker against the public one)
import agr_port as _AGO     # noqa: E402
_AGO_NAME = "own1"
if (_AGO.RANKERS[_AGO_NAME] / "MANIFEST.json").is_file():
    _AGO_OPT = {"scope": "all", "v": 2, "parents": 32, "budget_s": 2400.0, "late": True, "ranker": _AGO_NAME}
    _AGO_M = json.loads((_AGO.RANKERS[_AGO_NAME] / "MANIFEST.json").read_text())
    _AGO_NOTE = ("; and, right after the tier, the analog channel with its tier agreement for every molecule (the code of cells 32 and 34 of the public notebook "
                 "kozykappa/casmi26-lb-0-520-v66ag-overlay-ice-gl, origin josepedrosolano/casmi26-v66ag; library prebuilt, 32 parents per molecule, start until hour 7.5 of the session) "
                 "with OUR OWN ranker %s in place of the public ranker file (LightGBM lambdarank on %d queries of training molecules masked in the channel's library; the public "
                 "file is not mounted)" % (_AGO_NAME, _AGO_M["final_queries"]))
    for _n, _b, _w, _st in (("n2wqec8a2otk32fm2", "n2wqec8fm2", None, None), ("n2wqec8a2otk32w25fm2", "n2wqec8fm2", 0.25, None), ("n2wqec8a2otk32fsfm2", "n2wqec8fm2", None, {"snap": "fwd"}),
                            ("n2vea2otk32dfm2", "n2vedfm2", None, None)):
        if _b not in VARIANTS:
            continue
        _own = {**VARIANTS[_b]["vtier"], "agr": {**_AGO_OPT, **({"w": _w} if _w else {})}}
        VARIANTS[_n] = {**VARIANTS[_b], "note": VARIANTS[_b]["note"] + _AGO_NOTE + ("; bonus weight %r instead of 0.5" % _w if _w else "")
                        + ("; last, the weak-group rule of the public .524 notebook (lists from before the forward re-rank in the weak group)" if _st else ""),
                        "vtier": _own, "extra_datasets": [MIRROR_SLUG] + VT.spec(_own)["datasets"], "replay_input_root": str(D31 / f"inputs/vtown_{_n}_mini"),
                        **({"fwd": {**VARIANTS[_b]["fwd"], "strat": _st}} if _st else {})}

# DAY 23 (12-09; the last readings before the freeze; one option changed per build, no new code). After day 22 the candidates are N2VEA2RK32DFM2 (.523, combined) and
# N2WQEC8FM2 (.515, own); the Mirror reads +.004 / +.005 on both (the twins of 12-08).
#   n2vea2trk32dfm2      FRANK: N2VEA2RK32DFM2 with the later start limit: the candidate for a pick in the exact form it would be selected in (no reading of its own yet;
#                        its weak-group twins read .523 twice with the limit)
#   n2vea2trk32w35dfm2   FRANK: the same with the agreement's bonus weight 0.35 (dose so far: no step .518, 0.5 .522 / .523, 1.0 .516)
#   n2vea2trk32w65dfm2   FRANK: the same with the bonus weight 0.65
#   n2wq3ec8fm2          OWN: N2WQEC8FM2 with our prior version 3 in place of version 2 (version 2 trained to early stopping: out-of-fold AUC .9764 vs .9739; built
#                        11-30, private dataset exp031-vt-own-lp3, never read on the board)
#   n2wqec3fm2           OWN: N2WQEC8FM2 with the merge margins 0.3 / -0.2 (0.8 / 0.3 there; 1.5 / 1.0 -> 0.8 / 0.3 read +.001 on 12-01)
_LATE_T = "; the analog step may start until hour 7.5 of the session (7.17 before) with the same latest end"
if "n2vea2rk32dfm2" in VARIANTS:
    _b = VARIANTS["n2vea2rk32dfm2"]
    for _n, _w in (("n2vea2trk32dfm2", None), ("n2vea2trk32w35dfm2", 0.35), ("n2vea2trk32w65dfm2", 0.65)):
        _own = {**_b["vtier"], "agr": {**_b["vtier"]["agr"], "late": True, **({"w": _w} if _w else {})}}
        assert VT.spec(_own)["datasets"] == VT.spec(_b["vtier"])["datasets"] and "w" not in _b["vtier"]["agr"]
        VARIANTS[_n] = {**_b, "note": _b["note"] + _LATE_T + ("; the agreement's bonus weight %r instead of the public 0.5" % _w if _w else ""), "vtier": _own,
                        "replay_input_root": str(D31 / f"inputs/vtown_{_n}_mini")}
#   n2vea2trk32fm2       FRANK: N2VEA2TRK32DFM2 without the public documentation re-rank, its matched twin (as the no-Mirror twins of 12-08). The step read +.001 on
#                        the combined chain before the analog step (N2VEFM2 .517 -> N2VEDFM2 .518) and -.007 on the own chain (N2WQEC8FM2 .515 -> N2WQEC8DFM2 .508); it
#                        has no reading on the final combined build. Equal or above .523 = the step can leave the candidate; below = it stays
if "n2vefm2" in VARIANTS and "n2vea2trk32dfm2" in VARIANTS:
    _b, _f = VARIANTS["n2vefm2"], VARIANTS["n2vea2trk32dfm2"]
    _own = {**_b["vtier"], "agr": dict(_f["vtier"]["agr"])}
    VARIANTS["n2vea2trk32fm2"] = {**_b, "note": _b["note"] + _AGR_NOTE + "; 32 parents per molecule and the public cell's tower switch" + _LATE_T
                                  + "; no documentation re-rank (the twin of N2VEA2TRK32DFM2 without that step)",
                                  "vtier": _own, "extra_datasets": [MIRROR_SLUG] + VT.spec(_own)["datasets"], "replay_input_root": str(D31 / "inputs/vtown_n2vea2trk32fm2_mini")}
    _x = ("note", "replay_input_root", "doc")
    assert "doc" not in _b and _f["doc"] == {"mode": "formula_consensus", "pos": "before_fwd"}
    assert {k: v for k, v in VARIANTS["n2vea2trk32fm2"].items() if k not in _x} == {k: v for k, v in _f.items() if k not in _x}, "the twin differs from its base in more than the documentation step"
if "n2wqec8fm2" in VARIANTS and _OWNP is not None and "own3" in _OWNP["priors"]:
    _b = VARIANTS["n2wqec8fm2"]
    _T_LP, _T_C = "our own learned prior, version 2, and our own parent file", "moved to 0.8 / 0.3 (our prior's level: its top rows sit 2.9 log-odds under the public prior's)"
    assert _b["note"].count(_T_LP) == 1 and _b["note"].count(_T_C) == 1 and _b["vtier"] == {"cell": 2, "lp": "own2", "pid": "pid1", "rule": {"c1": 0.8, "c": 0.3}}
    for _n, _own, _old, _new in (
            ("n2wq3ec8fm2", {**_b["vtier"], "lp": "own3"}, _T_LP, "our own learned prior, version 3 (version 2 trained to early stopping; its first reading), and our own parent file"),
            ("n2wqec3fm2", {**_b["vtier"], "rule": {"c1": 0.3, "c": -0.2}}, _T_C, "moved to 0.3 / -0.2 (half a log-odds past the 0.8 / 0.3 of the best own build)")):
        VARIANTS[_n] = {**_b, "note": _b["note"].replace(_old, _new), "vtier": _own, "extra_datasets": [MIRROR_SLUG] + VT.spec(_own)["datasets"],
                        "replay_input_root": str(D31 / f"inputs/vtown_{_n}_mini")}
        assert VARIANTS[_n]["note"] != _b["note"] and len(VARIANTS[_n]["extra_datasets"]) == len(_b["extra_datasets"])

# DAY 24 (12-10; the LAST test night before the freeze; one option changed per build, no new code). After day 23 the combined candidate is N2VEA2TRK32FM2 (.523: the
# documentation re-rank left it, its twin with the step reads the same .523) and the own candidate is N2WQEC8FM2 (.515).
#   n2vea2trk32m2     FRANK: the combined candidate without the forward re-rank, its matched twin (as the no-Mirror and no-documentation twins). The step read +.002 at its
#                     start (N2VEM2 .515 -> N2VEFM2 .517); no reading on the final build. Equal or above .523 = the step can leave the candidate; below = it stays
#   n2vea2otk32fm2    FRANK: the combined candidate with OUR ranker own1 in place of the public ranker file (no tower switch: that switch belongs to the public file's
#                     cell). Second matched reading of the two rankers (with the documentation step: .521 against .523)
#   n2wqec8fm2z       OWN: the own candidate N2WQEC8FM2 built again from the final code, same options (its kernel of 12-02 is older than the submit gate's 72 h): the
#                     second reading of the own candidate, in the form it would be selected in
#   n2wqec8m2z        OWN: the same without the forward re-rank (N2WQEC8M2, .514 on 12-01), from the final code: with n2wqec8fm2z a matched pair of the same night
_Z_T = "; built again from the final code with the same options (the form for a pick; second reading)"
if all(k in VARIANTS for k in ("n2vem2", "n2vefm2", "n2vea2trk32fm2", "n2vea2otk32dfm2", "n2wqec8fm2", "n2wqec8m2")):
    _b, _f = VARIANTS["n2vem2"], VARIANTS["n2vea2trk32fm2"]
    _own = {**_b["vtier"], "agr": dict(_f["vtier"]["agr"])}
    VARIANTS["n2vea2trk32m2"] = {**_b, "note": _b["note"] + _AGR_NOTE + "; 32 parents per molecule and the public cell's tower switch" + _LATE_T
                                 + "; no documentation re-rank and no forward re-rank (the twin of N2VEA2TRK32FM2 without the forward step)",
                                 "vtier": _own, "extra_datasets": [MIRROR_SLUG] + VT.spec(_own)["datasets"], "replay_input_root": str(D31 / "inputs/vtown_n2vea2trk32m2_mini")}
    _x = ("note", "replay_input_root", "fwd")
    assert "fwd" not in _b and "doc" not in _b and _f["fwd"] == {} and "doc" not in _f
    assert {k: v for k, v in VARIANTS["n2vea2trk32m2"].items() if k not in _x} == {k: v for k, v in _f.items() if k not in _x}, "the twin differs from its base in more than the forward step"
    _b, _o = VARIANTS["n2vefm2"], VARIANTS["n2vea2otk32dfm2"]
    _own = {**_b["vtier"], "agr": dict(_o["vtier"]["agr"])}
    assert _own["agr"] == _AGO_OPT and "doc" not in _b and _b["fwd"] == {}
    VARIANTS["n2vea2otk32fm2"] = {**_b, "note": _b["note"] + _AGO_NOTE + "; no documentation re-rank (N2VEA2OTK32DFM2 without that step; the combined candidate with our ranker)",
                                  "vtier": _own, "extra_datasets": [MIRROR_SLUG] + VT.spec(_own)["datasets"], "replay_input_root": str(D31 / "inputs/vtown_n2vea2otk32fm2_mini")}
    _x = ("note", "replay_input_root", "doc")
    assert {k: v for k, v in VARIANTS["n2vea2otk32fm2"].items() if k not in _x} == {k: v for k, v in _o.items() if k not in _x}, "the build differs from N2VEA2OTK32DFM2 in more than the documentation step"
    for _n, _bn in (("n2wqec8fm2z", "n2wqec8fm2"), ("n2wqec8m2z", "n2wqec8m2")):
        VARIANTS[_n] = {**VARIANTS[_bn], "note": VARIANTS[_bn]["note"] + _Z_T, "replay_input_root": str(D31 / f"inputs/vtown_{_n}_mini")}

# DAY 26 (12-11, the day's three open slots; the user reopened testing after the freeze: "dont wanna try another submission set for today?"). One new part, ours:
# the tier's prior on the combined build becomes a blend of the public prior with OUR prior version 2 (vt_blend_prior.py: ours is rank-matched to the public
# prior's value distribution, so the cell's prior weight and merge margins keep their scale; option lpb of vt_port; the public library stays). Two learned
# priors that correlate at .88 and read .002 apart on the board: their mean can order the tier better than either. One change per build:
#   n2vea2trk32bm2      the combined candidate N2VEA2TRK32M2 (.523) with the blend, weight of ours 0.5
#   n2vea2trk32b25m2    the same with weight 0.25
#   n2vea2otk32bfm2     N2VEA2OTK32FM2 (.521: our ranker own1 in the analog step) with the blend at 0.5: the combined build with the most of our own models
if VT.BLEND_FILE.is_file() and all(k in VARIANTS for k in ("n2vea2trk32m2", "n2vea2otk32fm2")):
    _BL_T = ("; the tier's prior is a blend of the public prior with our own prior version 2 (ours rank-matched to the public prior's value distribution; "
             "weight of ours %s; vt_blend_prior.py, a pinned private dataset that holds the public prior: FRANK only)")
    for _n, _bn, _k, _w in (("n2vea2trk32bm2", "n2vea2trk32m2", "b50", "0.5"), ("n2vea2trk32b25m2", "n2vea2trk32m2", "b25", "0.25"), ("n2vea2otk32bfm2", "n2vea2otk32fm2", "b50", "0.5")):
        _b = VARIANTS[_bn]; _own = {**_b["vtier"], "lpb": _k}
        VARIANTS[_n] = {**_b, "note": _b["note"] + _BL_T % _w, "vtier": _own, "extra_datasets": [MIRROR_SLUG] + VT.spec(_own)["datasets"],
                        "replay_input_root": str(D31 / f"inputs/vtown_{_n}_mini")}
        _x = ("note", "replay_input_root", "vtier", "extra_datasets")
        assert {k: v for k, v in VARIANTS[_n].items() if k not in _x} == {k: v for k, v in _b.items() if k not in _x} and {k: v for k, v in _own.items() if k != "lpb"} == _b["vtier"]
        assert len(VARIANTS[_n]["extra_datasets"]) == len(_b["extra_datasets"]) + 1

# DAY 27 (12-12; the blended prior read a tie on 12-11: .523 / .523 against .523): a second ensemble of a public part with ours, the tier's re-rank scorers
# (vt_port option 'nens': the cell's two public scorers at half weight each, our own twins k52a / x52a at the other halves; the runner z-scores each scorer, the
# total weight of the neural part is unchanged; the re-rank of 48 molecules takes 6 s on a CPU with three scorers, so the run time does not move).
#   n2vea2trk32hm2    FRANK: the combined candidate N2VEA2TRK32M2 (.523) with the scorer ensemble
#   n2vea2trk32bhm2   FRANK: N2VEA2TRK32BM2 (.523, the blended prior at half ours) with the scorer ensemble: both ensembles together
#   n2wqec8hfm2       OWN: the own candidate N2WQEC8FM2Z (.515) with the scorer ensemble (the own build keeps the public scorers; ours are added)
#   n2vea2trk32bfm2   FRANK: N2VEA2TRK32FM2 (.523, the fallback: with the forward re-rank) with the blended prior at half ours
if all(k in VARIANTS for k in ("n2vea2trk32m2", "n2vea2trk32bm2", "n2wqec8fm2z", "n2vea2trk32fm2")) and all((VT.SCORER_PKG / _r / "SOURCE.json").is_file() for _r in VT.NENS_RUNS):
    _NE_T = ("; the tier's re-rank scorers are an ensemble: the cell's two public scorers at half weight each and our own twins (k52a, x52a: the same kit, our own "
             "training runs) at the other halves, the pipeline's v80 copy as in the cell (vt_port option nens)")
    for _n, _bn, _add, _t, _k in (("n2vea2trk32hm2", "n2vea2trk32m2", {"nens": "half"}, _NE_T, 2), ("n2vea2trk32bhm2", "n2vea2trk32bm2", {"nens": "half"}, _NE_T, 2),
                                  ("n2wqec8hfm2", "n2wqec8fm2z", {"nens": "half"}, _NE_T, 2), ("n2vea2trk32bfm2", "n2vea2trk32fm2", {"lpb": "b50"}, _BL_T % "0.5", 1)):
        _b = VARIANTS[_bn]; _own = {**_b["vtier"], **_add}
        assert not (set(_add) & set(_b["vtier"])) and _b["extra_datasets"] == [MIRROR_SLUG] + VT.spec(_b["vtier"])["datasets"], _n
        VARIANTS[_n] = {**_b, "note": _b["note"] + _t, "vtier": _own, "extra_datasets": [MIRROR_SLUG] + VT.spec(_own)["datasets"],
                        "replay_input_root": str(D31 / f"inputs/vtown_{_n}_mini")}
        _x = ("note", "replay_input_root", "vtier", "extra_datasets")
        assert {k: v for k, v in VARIANTS[_n].items() if k not in _x} == {k: v for k, v in _b.items() if k not in _x}
        assert len(VARIANTS[_n]["extra_datasets"]) == len(_b["extra_datasets"]) + _k and set(_b["extra_datasets"]) < set(VARIANTS[_n]["extra_datasets"])

# DAY 28 (12-13; the scorer ensemble read -.001 / -.002 / -.002 on 12-12 and is closed). One option changed per build, existing code (agr_port allows 64 parents
# from 12-12: the channel takes about 1 s per molecule at 8 and at 32 parents, so its 2,400 s budget is not near):
#   n2vea2trk64m2        FRANK: the combined candidate N2VEA2TRK32M2 (.523) with 64 parents per molecule in the analog channel (the public 8 -> 12 and our 8 -> 32
#                        each read +.001: the one setting with the same direction twice)
#   n2vea2trk32w65m2     FRANK: the same candidate with the agreement's bonus weight 0.65 (dose so far: 0.35 .519, 0.5 .523, 1.0 .516; 0.65 was defined on 12-09 and never read)
#   n2vea2trk32b1m2      FRANK: the same candidate with the tier's prior fully ours (our prior version 2 in the public prior's value distribution and row order: the
#                        blend at weight 1.0, vt_blend_prior.py set 2; the dose 0 / 0.25 / 0.5 read .523 flat)
#   n2wqec8a2otk64fm2    OWN: N2WQEC8A2OTK32FM2 (.515: the own candidate + the analog step with our ranker) with 64 parents
if all(k in VARIANTS for k in ("n2vea2trk32m2", "n2wqec8a2otk32fm2")):
    for _n, _bn, _agr, _t in (("n2vea2trk64m2", "n2vea2trk32m2", {"parents": 64}, "; 64 parents per molecule in the analog channel instead of 32"),
                              ("n2vea2trk32w65m2", "n2vea2trk32m2", {"w": 0.65}, "; the agreement's bonus weight 0.65 instead of the public 0.5"),
                              ("n2wqec8a2otk64fm2", "n2wqec8a2otk32fm2", {"parents": 64}, "; 64 parents per molecule in the analog channel instead of 32")):
        _b = VARIANTS[_bn]; _own = {**_b["vtier"], "agr": {**_b["vtier"]["agr"], **_agr}}
        assert VT.spec(_own)["datasets"] == VT.spec(_b["vtier"])["datasets"] and _b["vtier"]["agr"].get("parents") == 32 and "w" not in _b["vtier"]["agr"]
        VARIANTS[_n] = {**_b, "note": _b["note"] + _t, "vtier": _own, "replay_input_root": str(D31 / f"inputs/vtown_{_n}_mini")}
        _x = ("note", "replay_input_root", "vtier")
        assert {k: v for k, v in VARIANTS[_n].items() if k not in _x} == {k: v for k, v in _b.items() if k not in _x}
        assert {k: v for k, v in _own.items() if k != "agr"} == {k: v for k, v in _b["vtier"].items() if k != "agr"}
    if VT.BLEND_FILE.is_file() and "b100" in json.loads(VT.BLEND_FILE.read_text())["blends"]:
        _b = VARIANTS["n2vea2trk32m2"]; _own = {**_b["vtier"], "lpb": "b100"}; _n = "n2vea2trk32b1m2"
        VARIANTS[_n] = {**_b, "note": _b["note"] + ("; the tier's prior is our own prior version 2 alone, rank-matched to the public prior's value distribution and stored in the "
                                                    "public row order (the blend at weight 1.0; vt_blend_prior.py set 2, a pinned private dataset that holds the public prior's values: FRANK only)"),
                        "vtier": _own, "extra_datasets": [MIRROR_SLUG] + VT.spec(_own)["datasets"], "replay_input_root": str(D31 / f"inputs/vtown_{_n}_mini")}
        _x = ("note", "replay_input_root", "vtier", "extra_datasets")
        assert {k: v for k, v in VARIANTS[_n].items() if k not in _x} == {k: v for k, v in _b.items() if k not in _x} and {k: v for k, v in _own.items() if k != "lpb"} == _b["vtier"]
        assert len(VARIANTS[_n]["extra_datasets"]) == len(_b["extra_datasets"]) + 1

# DAY 29 (12-13 fifth slot and 12-14, the last readings; N2WQEC8A2OTK64FM2 read .519 on 12-13: +.004 on the own track with 64 parents, a tie on the combined build).
# One option changed per build, existing code (agr_port allows 128 parents from 12-13).
#   n2wqec8a2otk128fm2   OWN: N2WQEC8A2OTK64FM2 (.519) with 128 parents per molecule (the parent dose on the own track: 32 .515, 64 .519)
#   n2vea2otk64fm2       FRANK: N2VEA2OTK32FM2 (.521: the combined build with our ranker own1) with 64 parents
if all(k in VARIANTS for k in ("n2wqec8a2otk64fm2", "n2vea2otk32fm2")):
    for _n, _bn, _p0, _p1 in (("n2wqec8a2otk128fm2", "n2wqec8a2otk64fm2", 64, 128), ("n2vea2otk64fm2", "n2vea2otk32fm2", 32, 64)):
        _b = VARIANTS[_bn]; _own = {**_b["vtier"], "agr": {**_b["vtier"]["agr"], "parents": _p1}}
        assert VT.spec(_own)["datasets"] == VT.spec(_b["vtier"])["datasets"] and _b["vtier"]["agr"].get("parents") == _p0 and _b["vtier"]["agr"].get("ranker") == "own1"
        VARIANTS[_n] = {**_b, "note": _b["note"] + "; %d parents per molecule in the analog channel instead of %d" % (_p1, _p0), "vtier": _own,
                        "replay_input_root": str(D31 / f"inputs/vtown_{_n}_mini")}
        _x = ("note", "replay_input_root", "vtier")
        assert {k: v for k, v in VARIANTS[_n].items() if k not in _x} == {k: v for k, v in _b.items() if k not in _x}
        assert {k: v for k, v in _own.items() if k != "agr"} == {k: v for k, v in _b["vtier"].items() if k != "agr"}
    #   n2wqec8a2otk64m2       OWN: N2WQEC8A2OTK64FM2 (.519) without the forward re-rank (on the own track that step read +.001: .514 -> .515)
    #   n2wqec8a2otk64w75fm2   OWN: N2WQEC8A2OTK64FM2 with the agreement's bonus weight 0.75 (0.5 there; on the own track 0.25 = 0.5 = .515 with 32 parents)
    _b = VARIANTS["n2wqec8a2otk64fm2"]; assert _b.get("fwd") == {} and "w" not in _b["vtier"]["agr"]
    _n = "n2wqec8a2otk64m2"
    VARIANTS[_n] = {**{k: v for k, v in _b.items() if k != "fwd"}, "note": _b["note"] + "; no forward re-rank (the twin of N2WQEC8A2OTK64FM2 without that step)",
                    "replay_input_root": str(D31 / f"inputs/vtown_{_n}_mini")}
    assert {k: v for k, v in VARIANTS[_n].items() if k not in ("note", "replay_input_root")} == {k: v for k, v in _b.items() if k not in ("note", "replay_input_root", "fwd")}
    _n = "n2wqec8a2otk64w75fm2"; _own = {**_b["vtier"], "agr": {**_b["vtier"]["agr"], "w": 0.75}}
    assert VT.spec(_own)["datasets"] == VT.spec(_b["vtier"])["datasets"]
    VARIANTS[_n] = {**_b, "note": _b["note"] + "; the agreement's bonus weight 0.75 instead of 0.5", "vtier": _own, "replay_input_root": str(D31 / f"inputs/vtown_{_n}_mini")}
    assert {k: v for k, v in VARIANTS[_n].items() if k not in ("note", "replay_input_root", "vtier")} == {k: v for k, v in _b.items() if k not in ("note", "replay_input_root", "vtier")}
    #   n2wqec8a2otk64w35fm2   OWN: the same with the bonus weight 0.35 (the other side of 0.5; N2WQEC8A2OTK128FM2 read .519 on 12-13, so the parent dose is flat from 64)
    #   n2wq3ec8a2otk64fm2     OWN: N2WQEC8A2OTK64FM2 with our prior version 3 in place of version 2 (version 3 read .514 against .515 on the build without the analog step)
    _n = "n2wqec8a2otk64w35fm2"; _own = {**_b["vtier"], "agr": {**_b["vtier"]["agr"], "w": 0.35}}
    VARIANTS[_n] = {**_b, "note": _b["note"] + "; the agreement's bonus weight 0.35 instead of 0.5", "vtier": _own, "replay_input_root": str(D31 / f"inputs/vtown_{_n}_mini")}
    assert {k: v for k, v in VARIANTS[_n].items() if k not in ("note", "replay_input_root", "vtier")} == {k: v for k, v in _b.items() if k not in ("note", "replay_input_root", "vtier")}
    if _OWNP is not None and "own3" in _OWNP["priors"]:
        _n = "n2wq3ec8a2otk64fm2"; _own = {**_b["vtier"], "lp": "own3"}; _old = "our own learned prior, version 2, and our own parent file"
        assert _b["note"].count(_old) == 1 and _b["vtier"]["lp"] == "own2"
        VARIANTS[_n] = {**_b, "note": _b["note"].replace(_old, "our own learned prior, version 3 (version 2 trained to early stopping), and our own parent file"), "vtier": _own,
                        "extra_datasets": [MIRROR_SLUG] + VT.spec(_own)["datasets"], "replay_input_root": str(D31 / f"inputs/vtown_{_n}_mini")}
        _x = ("note", "replay_input_root", "vtier", "extra_datasets")
        assert {k: v for k, v in VARIANTS[_n].items() if k not in _x} == {k: v for k, v in _b.items() if k not in _x} and len(VARIANTS[_n]["extra_datasets"]) == len(_b["extra_datasets"])
        assert set(VARIANTS[_n]["extra_datasets"]) ^ set(_b["extra_datasets"]) == {"menoobedrosian/exp031-vt-own-lp2", "menoobedrosian/exp031-vt-own-lp3"}

# AN2 (12-04; FRANK only): the public analog rank-2 insert (cell 36 of koushikrudra/lb-0-521-casmi-overlay-gli; the .520 notebook + this cell reads .521) on
# the agreement step v2. The insert's text sits at the end of the documentation cell (after the overlay, before the forward re-rank, as in the public notebook).
#   n2vea2ndfm2    FRANK: n2vedfm2 (.518) + the agreement step v2 + the rank-2 insert at the public thresholds
#   n2vea2ntdfm2   LOCAL TEST BUILD, never pushed: the same with the insert's score floor and share opened, to show the insert's path on the replay
for _n, _an in (("n2vea2ndfm2", True), ("n2vea2ntdfm2", {"min_pred": -9.0, "top_share": 1.0})):
    if "n2vedfm2" not in VARIANTS:
        continue
    _own = {**VARIANTS["n2vedfm2"]["vtier"], "agr": {"scope": "all", "v": 2, "an2": True}}
    VARIANTS[_n] = {**VARIANTS["n2vedfm2"], "note": VARIANTS["n2vedfm2"]["note"] + _AGR_NOTE + "; and, after the documentation step, the public analog rank-2 insert (cell 36 of the public "
                    "notebook koushikrudra/lb-0-521-casmi-overlay-gli: the channel's best structure at rank 2 for the more confident share of the molecules without a direct "
                    "library match)" + ("" if _an is True else "; LOCAL TEST BUILD (never pushed): the insert's thresholds opened"),
                    "vtier": _own, "doc": {**VARIANTS["n2vedfm2"]["doc"], "an2": _an}, "extra_datasets": [MIRROR_SLUG] + VT.spec(_own)["datasets"],
                    "replay_input_root": str(D31 / f"inputs/vtown_{_n}_mini")}

# T2 (12-03): the tier fills TWO ranks (3 and 4) with its new structures instead of eight (3 to 10): merge rule 'fill': [3, 2]. Source of the idea: the public
# notebook dennis6886/casmi26-parent-spectrum-reranking (`vt_tail_restore` with cutoff 4: the final first four stay, then the list from before the tier; its
# author's held-out figure: MRR@25 .4125 -> .4183 on 413 molecules, interval +.0037 to +.0080; no public reading). Here it is the tier's own rule line, so the
# documentation and forward re-ranks still follow. Our readings so far say the same thing from the other side: the library's whole credit in its own order is
# .013 on its stratum (N2WQPA), most of it at its first ranks, while eight inserted rows push every later answer of the pipeline down by eight.
#   n2wqec8t2dfm2  OWN: n2wqec8dfm2 (documentation re-rank on the best own build) with 'fill': [3, 2]; reads against n2wqec8dfm2
#   n2vet2dfm2     FRANK: n2vedfm2 (.518) with the same rule line
for _n, _b in (("n2wqec8t2dfm2", "n2wqec8dfm2"), ("n2vet2dfm2", "n2vedfm2")):
    if _b not in VARIANTS:
        continue
    _own = {**VARIANTS[_b]["vtier"], "rule": {**(VARIANTS[_b]["vtier"].get("rule") or {}), "fill": [3, 2]}}
    VARIANTS[_n] = {**VARIANTS[_b], "note": VARIANTS[_b]["note"] + "; the tier fills two ranks (3 and 4) with its new structures instead of eight (merge rule 'fill': [3, 2])",
                    "vtier": _own, "extra_datasets": [MIRROR_SLUG] + VT.spec(_own)["datasets"], "replay_input_root": str(D31 / f"inputs/vtown_{_n}_mini")}

# CONDITIONAL single-rank probes (12-02): the same cut, only on the molecules whose first two structures are ONE-SITE VARIANTS of each other (one group at a
# different place: fwd_port's test on the maximum common substructure), 'C' elsewhere. Read together they give, on the hidden split, the share of molecules where
# such a pair has the answer first (n2vefr1s) and second (n2vefr2s): the prize and the risk of a step that decides between two such leaders (site evidence from
# an analogue's shifted fragments). A first form on "the first two share a formula" (n2vefr1i / n2vefr2i, packaged, never pushed) restricts almost nothing.
for _n, _k in (("n2vefr1s", 1), ("n2vefr2s", 2)):
    if "n2vefm2" not in VARIANTS:
        continue
    VARIANTS[_n] = {**VARIANTS["n2vefm2"], "note": VARIANTS["n2vefm2"]["note"] + f"; PROBE (not a candidate for a pick): the final lists cut to the structure at rank {_k} alone, "
                    "only on the molecules whose first two structures are one-site variants of each other ('C' elsewhere)",
                    "fwd": {"probe": {"mode": "rank", "k": _k, "cond": "site12"}}, "replay_input_root": str(D31 / f"inputs/vtown_{_n}_mini")}

# 12-02 (the user's order of 12-02: a step of our own that the public notebooks do not have). N2WQPD = the DEEP PROBE of the library step. Why: on the stratum
# without a spectral anchor (positive spectra, no library match >= 0.825) the library's own first 25 new structures read .000 (N2WQPB, 11-30), although one-step
# products cover about a quarter of recently catalogued natural products (24 % of 8,419; docs/COMMUNITY_INSIGHTS.md, 2026-12-02): there the limit is the order
# inside the library (a row shares its mass with a median of 966 rows), which the step takes from the fingerprint model and the prior alone. The probe keeps
# N2WQPB's lists (our library, our prior v2) on the Mirror base, lets the step record its first 200 candidates, and re-sorts each list's first 150 new structures
# with the forward models (ICEBERG, GLACIER, and our Mirror where the two are blind) before the list is cut to 25 (fwd_port, deep form). Reads against .000.
_PD = {"lp": "own2", "rule": {"mode": "vnew", "strat": "restpos"}, "k": 200}
if _OWNP is not None and "own2" in _OWNP["priors"]:
    VARIANTS["n2wqpd"] = {"note": "N2X (N2 without the NIST-named library rows) with the Mirror at weight 2.0 (N2M2, .509) and the virtual natural-product tier on OUR build "
                                  "of the library with our own learned prior, version 2, at weight 0.25; PROBE (mode vnew on the stratum without a spectral anchor: the "
                                  "tier's structures alone; not a candidate for a pick), DEEP: the first 150 new structures of each list re-sorted by the forward models "
                                  "(ICEBERG 2.0, GLACIER 2.0, the Mirror 2.0 where the two are blind; base z(-ln rank)), then cut to 25",
                          "n2": True, "no_nist": True, "vtier": _PD, "edits": [VT.SCORER_EDIT], "mirror_lam": 2.0, "fwd": {"deep": 150, "lams": [2.0, 2.0], "mirror_lam": 2.0},
                          "extra_datasets": [MIRROR_SLUG] + VT.spec(_PD)["datasets"], "replay_input_root": str(D31 / "inputs/vtown_n2wqpd_mini")}

# N2M4B (11-28): N2M2B's added-term branch at weight 4.0. Beside ICEBERG (1.0) AND the proxy GLACIER (1.0) the Mirror at 2.0 has half the share it has in N2M2
# (where it stands beside ICEBERG alone); weight 4.0 gives it N2M2's share.
VARIANTS["n2m4b"] = {"note": "N2X (N2 without the NIST-named library rows) with the Mirror at weight 4.0 added beside ICEBERG and the proxy GLACIER in the final joint re-rank "
                             "(EXP024's B2 arm; the Mirror's share of the re-rank as in N2M2, .509): for molecules without a real [M+H]+ spectrum only",
                     "n2": True, "no_nist": True, "edits": [], "mirror_lam": 4.0, "mirror_keep_gl": True, "extra_datasets": [MIRROR_SLUG],
                     "replay_input_root": str(D31 / "inputs/n2m_mini")}
# N2M2K3 (11-28): N2M2 with the overlay's minimum matched peaks 4 -> 3 (OVK3: built on 11-17, never sent): a looser library promotion on the Mirror build.
VARIANTS["n2m2k3"] = {"note": "N2X (N2 without the NIST-named library rows) with the Mirror at weight 2.0 (N2M2, .509) and the library overlay's minimum matched peaks "
                              "for a promotion 4 -> 3 (OVK3)",
                      "n2": True, "no_nist": True, "edits": VARIANTS["ovk3"]["edits"], "mirror_lam": 2.0, "extra_datasets": [MIRROR_SLUG],
                      "replay_input_root": str(D31 / "inputs/n2m_mini")}
# N2M2B (11-28): the Mirror at weight 2.0 ADDED beside ICEBERG and the N1 proxy GLACIER (EXP024's B2 arm; B2 read +.004 on B0 at weight 1.0) instead of taking the GLACIER slot.
VARIANTS["n2m2b"] = {"note": "N2X (N2 without the NIST-named library rows) with the Mirror at weight 2.0 added beside ICEBERG and the proxy GLACIER in the final joint re-rank "
                             "(EXP024's B2 arm) instead of taking the GLACIER slot (N2M2, .509): for molecules without a real [M+H]+ spectrum only",
                     "n2": True, "no_nist": True, "edits": [], "mirror_lam": 2.0, "mirror_keep_gl": True, "extra_datasets": [MIRROR_SLUG],
                     "replay_input_root": str(D31 / "inputs/n2m_mini")}
if len(_k16) == 4:
    VARIANTS["n2m2p"] = {"note": "the own build on N2X (N2 without the NIST-named library rows) around the Mirror at weight 2.0 (N2M2 .509): plus library structures at ranks "
                                 "2 and 3 (OV3, par) and our four reruns of the public 16-epoch recipe in the scorer at .0625 each beside both public models (N2PK .500)",
                         "n2": True, "no_nist": True, "mirror_lam": 2.0, "scorer": VARIANTS["pk"]["scorer"],
                         "extra_datasets": [MIRROR_SLUG] + VARIANTS["pk"]["extra_datasets"], "replay_input_root": str(D31 / "inputs/n2own_mini"),
                         "edits": _OV3_N2 + VARIANTS["pk"]["edits"]}
# N2A: the one evidence-backed public knob that N2 does not have. alexchilton's 70-arm page (read 11-24) reports `_AP_KEEP1` True -> False (the adduct-pattern
# prior may change rank 1) at +.004 on goodpjw2008's .501 base and +.001 on the .498 base; kozykappa's .505 chain (ours) reached .505 by another route and keeps
# True. One line in an added cell of the .505 notebook: the record declares it (`n2_added_edits`) and gate.py compares the cell with exactly that edit applied.
APR = "_AP_KEEP1 = True        # True: rank 1 never changes (ranks 2-25 re-ordered only)"
VARIANTS["n2a"] = {"note": "N2X (N2 without the NIST-named library rows) with the adduct-pattern prior (APRIOR) allowed to change rank 1: `_AP_KEEP1` True -> False, "
                           "one line of the .505 chain's own cell (a public page read +.004 / +.001 for it on two neighbouring bases)",
                   "n2": True, "no_nist": True,
                   "edits": [(APR, APR, "_AP_KEEP1 = False       # EXP031 N2A: was True (rank 1 never changes); False: the prior may change rank 1")]}
if "k16s" in _runs:
    VARIANTS["k16sr"] = {"note": "neural scorer: our same-seed rerun of the public 16-epoch model (k16s, a near copy: agreement .904) in that model's place, "
                                 "beside the public long-trained model (.5 / .5): N1b's pair with the near copy",
                         **_ens(0.0, 0.5, [("k16s", 0.5)]), **_sc_roots("sc_k16s", ["k16s"])}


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
    n2 = N2.port(cells) if v.get("n2") else None      # first, so that a variant's edits anchor on N2's cells
    edited = []
    added_edits = []      # edits that land in a cell N2 added (the .505 notebook's own cells): kept in full, gate.py applies them to the pinned source
    extra = {}
    if v.get("gnps_wide_sha"):
        src = json.loads((GNPS_WIDE / "SOURCE.json").read_text())
        assert A.digest(GNPS_WIDE / "exp031_gnps_wide.parquet") == src["file_sha256"]
        extra["gnps_wide"] = {k: src[k] for k in ("file_sha256", "rows_kept", "structures", "source_sha256")}
    assert not v.get("no_nist") or n2, "the NIST-named rows are N2's library's"
    for marker, old_s, new_s in (NO_NIST_EDITS if v.get("no_nist") else []) + v["edits"]:
        if "gnps_wide" in extra:
            new_s = new_s.replace("__GNPS_WIDE_SHA256__", extra["gnps_wide"]["file_sha256"])
        assert "__GNPS_WIDE_SHA256__" not in new_s
        i = find_cell(cells, marker)
        t = A.replace_once(A.src(cells[i]), old_s, new_s, f"{name} edit in cell {i}")
        assert t.startswith(f"if not {FLAG}:\n"), "an edited cell must stay under the fast-path switch"
        cells[i] = A.code_cell(t)
        edited.append({"cell": i, "old_sha256": hashlib.sha256(old_s.encode()).hexdigest()[:16], "new": new_s if len(new_s) < 400 else new_s[:400] + " ..."})
        if n2 and i in n2["inserted_cells"]:
            added_edits.append({"added_key": N2.ADDED[n2["inserted_cells"].index(i)], "old": old_s, "new": new_s})
    mir = mirror_port(cells, float(v["mirror_lam"]), keep_gl=bool(v.get("mirror_keep_gl"))) if v.get("mirror_lam") is not None else None
    if n2 and mir:      # the Mirror's verification cell sits before the guard, so every N2 index moves by one
        assert mir["verify_cell_index"] < min(n2["inserted_cells"])
        n2["inserted_cells"] = [i + 1 for i in n2["inserted_cells"]]
        n2["replaced_cells"] = {k: i + (i >= mir["verify_cell_index"]) for k, i in n2["replaced_cells"].items()}
    vt = None
    if v.get("vtier"):      # the .509 chain's last cell: after E180X (the last list-changing stage, as in its source), right before N2's stage receipt (D11)
        own = v["vtier"] if isinstance(v["vtier"], dict) else None      # None: the public library and prior; {'lp': KEY}: OUR library (vt_own_pins.json) and prior KEY
        sp = VT.spec(own)
        assert n2 and VT.local_pins_ok(own), "the tier needs N2's cells and the pinned local copies of its datasets"
        assert [d for d in v["extra_datasets"] if d != MIRROR_SLUG] == sp["datasets"], "the variant must mount exactly the tier's datasets"
        j = n2["inserted_cells"][-1]
        assert "EXP031 N2 (D11)" in A.src(cells[j]) and "E180X" in A.src(cells[j - 1]) and v["edits"].count(VT.SCORER_EDIT) == 1
        vt_text = VT.cell_text(A.wrap_cell, own)
        assert vt_text.startswith(f"if not {FLAG}:\n") and "exp025_cell" not in vt_text.split("\n", 2)[1], "the tier cell must sit under the fast-path switch as plain code"
        cells.insert(j, A.code_cell(vt_text))
        n2["inserted_cells"] = n2["inserted_cells"][:-1] + [j + 1]
        n2["replaced_cells"] = {k: i + (i >= j) for k, i in n2["replaced_cells"].items()}
        vc = VT.CELLS[VT.cell_of(own)]      # which public cell: 1 = the .509 notebook's, 2 = the .512 notebook's (own['cell'])
        vt = {"cell_index": j, "cell_sha256": hashlib.sha256(vt_text.encode()).hexdigest(), "source": vc["source"], "source_notebook_sha256": vc["src_sha"],
              "source_cell_sha256": vc["cell_sha"], "datasets": list(sp["datasets"]), "pins": len(sp["pins"]),
              "licence_flag": ("casmi26-vt0 and casmi26-vtlp: CC-BY-NC-SA-4.0" if VT.cell_of(own) == 1 else VT.LICENCE2_FLAG) if VT.is_public(own)
              else "own library (a derivative of the pool: non-commercial through the train structures)"}
        if own is not None:
            vt.update({"own": own, "library": sp["library"], "prior": sp["prior"], "config_edit": list(sp["edit"] or ()) + list(sp.get("edit2") or ()) + list(sp.get("edit3") or ()) + list(sp.get("edit6") or ()) + list(sp.get("edit7") or ()), "local_only": sp["local_only"],
                       **({"scorers": sp["scorers"]} if sp.get("scorers") else {}), **({"rule_change": own["rule"]} if own.get("rule") else {}),
                       **({"parent": sp["parent"]} if sp.get("parent") else {})})
        if sp.get("site"):                          # our SITE step inside the tier cell (vt_port.site_edit): its config and the embedded modules' hashes
            vt["site"] = sp["site"]
        if sp.get("agr"):                           # the public analog channel + agreement after the tier's receipt, in the tier cell (agr_port.py)
            import agr_port as AG
            assert AG.local_pins_ok(Path(v["replay_input_root"]), own["agr"]), "the agreement step needs the pinned analog files (local copy and replay root) and the chain's fingerprint networks"
            assert not sp["agr"].get("lib") or AG.lib_pins_ok(Path(v["replay_input_root"])), "AGR v2 needs the prebuilt library (local copy and replay root)"
            vt["agr"] = sp["agr"]
            vt["licence_flag"] += ("; analog channel code (origin " + AG.ORIGIN + "): no licence stated; the ranker is our own (" + sp["agr"]["ranker"] + ", trained on the competition's training molecules)"
                                   if sp["agr"].get("ranker") else "; analog channel files and ranker (origin " + AG.ORIGIN + "): no licence stated, the ranker's training data unverified")
    fwd = None
    if v.get("fwd") is not None:      # the forward-model re-rank of the final lists: right after the tier, before N2's stage receipt (D11)
        assert vt and FW.local_pins_ok(Path(v["replay_input_root"])), "the forward re-rank goes after the virtual tier and needs the pinned runner files"
        j = n2["inserted_cells"][-1]
        assert j == vt["cell_index"] + 1 and "EXP031 N2 (D11)" in A.src(cells[j]) and VT.MARK in A.src(cells[j - 1])
        fw_text = FW.cell_text(A.wrap_cell, v["fwd"])
        assert fw_text.startswith(f"if not {FLAG}:\n") and "exp025_cell" not in fw_text.split("\n", 2)[1], "the cell must sit under the fast-path switch as plain code"
        cells.insert(j, A.code_cell(fw_text))
        n2["inserted_cells"] = n2["inserted_cells"][:-1] + [j + 1]
        n2["replaced_cells"] = {k: i + (i >= j) for k, i in n2["replaced_cells"].items()}
        fwd = {"cell_index": j, "cell_sha256": hashlib.sha256(fw_text.encode()).hexdigest(), "options": dict(v["fwd"]), "cfg": FW.cfg_of(v["fwd"]),
               "rule_source": FW.SOURCE, "rule_notebook_sha256": FW.SRC_SHA, "rule_cell_sha256": FW.CELL_SHA, "pins": dict(FW.PINS),
               "licence": "ICEBERG and GLACIER: ms-pred, MIT; the ms-pred authors' MassSpecGym-trained weights (no NIST data); already in the chain's main stage"}
    doc = None
    if v.get("doc") is not None:      # the documentation re-rank of the final lists (doc_port.py): before the forward re-rank or last; always before N2's stage receipt
        assert vt and DC.local_pins_ok(Path(v["replay_input_root"])), "the documentation re-rank goes after the virtual tier and needs the chain's pinned chem.py and data files"
        d_opts = dict(v["doc"])
        pos = d_opts.pop("pos")
        assert bool(d_opts.get("an2")) == bool(((vt or {}).get("agr") or {}).get("cfg", {}).get("an2")), "the rank-2 insert needs the channel's structures (vtier agr.an2) and the insert's cell text (doc an2), both or neither"
        assert not d_opts.get("an2") or pos == "before_fwd", "the rank-2 insert sits before the forward re-rank"
        assert pos in ("before_fwd", "last") and (fwd or pos == "last")
        if pos == "last" and fwd:     # the step needs up to half an hour on the hidden set: the forward re-rank before it ends by hour 8
            assert fwd["cfg"]["session_s"] <= DC.FWD_SESSION_S_BEFORE_DOC, "a forward re-rank followed by the documentation step needs the lowered session clock"
        j = fwd["cell_index"] if pos == "before_fwd" else n2["inserted_cells"][-1]
        assert "EXP031 N2 (D11)" in A.src(cells[n2["inserted_cells"][-1]])
        dc_text = DC.cell_text(A.wrap_cell, d_opts)
        assert dc_text.startswith(f"if not {FLAG}:\n") and "exp025_cell" not in dc_text.split("\n", 2)[1], "the cell must sit under the fast-path switch as plain code"
        cells.insert(j, A.code_cell(dc_text))
        if pos == "before_fwd":
            fwd["cell_index"] += 1
        n2["inserted_cells"] = n2["inserted_cells"][:-1] + [n2["inserted_cells"][-1] + 1]
        n2["replaced_cells"] = {k: i + (i >= j) for k, i in n2["replaced_cells"].items()}
        doc = {"cell_index": j, "pos": pos, "cell_sha256": hashlib.sha256(dc_text.encode()).hexdigest(), "options": d_opts, "cfg": DC.cfg_of(d_opts),
               "rule_source": DC.SOURCE, "rule_notebook_sha256": DC.SRC_SHA, "rule_cell_sha256": DC.CELL_SHA, "pins": dict(DC.PINS),
               "licence": "no dataset added: the rule reads the pool table of casmi26-v2-pool and the casmi26-pubchem-popularity-prior tables, both inputs of the chain's main stage"}
    assert cells[0]["cell_type"] == "markdown"
    if n2:
        cells[0] = A.md_cell(f"# EXP031 {name.upper()}: the public .505 chain on our packaging\n\n"
                             f"{v['note']}. The added and replaced cells are `{N2.SOURCE}`'s (notebook sha256 `{N2.SRC_SHA}`), verbatim; the packaging is N1b's (EXP030, "
                             f"notebook sha256 `{rec0['notebook_sha256']}`) with the two new libraries as pinned private copies. A fast hidden reading (EXP031); credits "
                             "are in the cells below, unchanged, and in the added cells' own headers.\n\n---\n")
    else:
        cells[0] = A.md_cell(f"# EXP031 {name.upper()}: N1b (EXP030: the public network chain on our packaging, public .492) with one change\n\n"
                             f"Change: {v['note']}. Base notebook sha256 `{rec0['notebook_sha256']}`; every other cell is the base's. A fast hidden reading "
                             "(EXP031); credits are in the cells below, unchanged.\n\n---\n")
    if n2:      # last, after every edit that reads the plain cell: Kaggle refuses a notebook source of 1 MB or more (N2 with the plain cell: 1.16 MB)
        n2["replaced_cells"]["sources"] = N2.compact_sources(cells)      # with a Mirror variant: the cell as mirror_port patched it (gate.py has a branch for the pair)
        assert not mir or (n2["replaced_cells"]["sources"] == mir["blob_cell_index_in_base"] < mir["verify_cell_index"]
                           and N2.frozen_of(A.src(cells[n2["replaced_cells"]["sources"]]))[1].count(mir["frozen_sha256"]) == 1)
    nb["cells"] = cells
    assert N2.kaggle_source_bytes(nb) < N2.KAGGLE_SOURCE_LIMIT - 20_000, f"notebook source {N2.kaggle_source_bytes(nb)} bytes: Kaggle's limit is 1 MB"
    p = out / "kaggle" / f"exp031_{name}.ipynb"
    p.write_text(json.dumps(nb, indent=1) + "\n")
    meta = json.loads((BASE / "kaggle/kernel-metadata.json").read_text())
    meta.update({"id": f"{A.OWNER}/exp031-{name}", "title": f"EXP031 {name.upper()}", "code_file": p.name})
    meta["dataset_sources"] = ([d for d in meta["dataset_sources"] if not (n2 and d in N2.DROP_DATASETS)] + (N2.ADD_DATASETS if n2 else [])
                               + list(v.get("extra_datasets", [])))
    (out / "kaggle/kernel-metadata.json").write_text(json.dumps(meta, indent=2) + "\n")
    # declared difference against the base: the header, the edited cells, and (R1) one inserted cell + the receipt cell
    inserted = ([r1["cell_index"]] if r1 else []) + ([mir["verify_cell_index"]] if mir else []) + (n2["inserted_cells"] if n2 else []) + ([vt["cell_index"]] if vt else []) + ([fwd["cell_index"]] if fwd else []) + ([doc["cell_index"]] if doc else [])
    rest = [c for i, c in enumerate(cells) if i not in inserted]
    assert len(rest) == len(base_cells)
    differing = [i for i, (a, b) in enumerate(zip(rest, base_cells)) if a != b]
    commit = subprocess.run(["git", "-C", str(REPO), "rev-parse", "--short", "HEAD"], capture_output=True, text=True).stdout.strip()
    rec = dict(rec0)
    rec.update({"experiment": "EXP031", "name": name, "note": v["note"], "base": "n1b", "base_notebook": str(base_nb), "base_notebook_sha256": rec0["notebook_sha256"],
                "notebook": str(p), "notebook_sha256": A.digest(p), "kernel": meta["id"], "kernel_metadata_sha256": A.digest(out / "kaggle/kernel-metadata.json"),
                "cells": len(cells), "edits": edited, "r1": r1, "mirror": mir, "inserted_cells": inserted, "cells_differing_from_base_after_removing_inserted": differing,
                "code_commit": commit, "dataset_sources": meta["dataset_sources"], "extra_datasets": list(v.get("extra_datasets", [])), "extra": extra,
                "scorer": v.get("scorer"), "n2": n2, "n2_added_edits": added_edits, "vtier": vt, "fwd": fwd, "doc": doc, "local_only": bool(vt and vt.get("local_only")),
                "replay_input_root": v.get("replay_input_root", str(D31 / "inputs/n2_mini") if n2 else str(D30 / "inputs/n1b_mini"))})
    if n2:
        rec.update({"expected_assets": n2["expected_assets"], "expected_asset_bytes": n2["expected_asset_bytes"],
                    "overlay_expected": NO_NIST_EXPECTED if v.get("no_nist") else n2["overlay_expected"], "no_nist": bool(v.get("no_nist"))})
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
