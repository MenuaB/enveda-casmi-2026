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
