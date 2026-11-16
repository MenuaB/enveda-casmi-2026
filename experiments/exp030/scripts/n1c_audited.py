"""EXP030: audited copy of the public N-1c cell (alexchilton/casmi26-lb-0-488-peaks-to-structures-network, pinned 2026-11-15, notebook sha256 9bc6431e...,
cell sha256 b6c76c01...). Read line by line before use: it reads the test spectra and the submission only (no labels, no ids, no network access), builds a molecular
network over the test's own [M+H]+ / [M-H]- spectra (modified cosine >= TAU with >= 6 matched peaks) and re-orders each linked molecule's 25 candidates by
z(-log rank) + LAM * z(neighbour Tanimoto score). On any exception the cell leaves the submission as it was.

Contents
  N1C_CELL_SHA256, N1C_HEADER, N1C_TAIL   the cell's first line and its invocation block, verbatim
  _n1c(...)                                the cell's function, VERBATIM (generated from the pinned text; `verify()` proves it byte for byte)
  spectra / edges / rerank                 a refactor of the same steps so the network is built once and several LAM can be read (measure_network.py,
                                           replay_base.py, the Part C neighbour-score feature); `parity()` proves rerank(...) == _n1c(...) on real inputs
Nothing here is executed from the downloaded directory: this file is our copy.
"""
from __future__ import annotations

N1C_CELL_SHA256 = "b6c76c01f3f7b66cee4074b630259994932ce9f76f8485b732a544739e6b35f4"
N1C_HEADER = "# ===== N-1c (Fable EK-18): test içi moleküler ağ yeniden sıralaması (λ 0.25, τ 0.6); overlay'den önce; hata -> aynen ====="
N1C_TAIL = "\ntry:\n    _n1c()\nexcept Exception:\n    import traceback; traceback.print_exc(); print('[n1c] FAILED -> submission unchanged', flush=True)\n"

# ----------------------------------------------------------------------------------------------- verbatim (BEGIN) -----
def _n1c(work='/kaggle/working', inp='/kaggle/input', LAM=0.25, TAU=0.6):
    import glob, os, shutil, time, numpy as np, pandas as pd
    t0 = time.time(); sp = os.path.join(work, 'submission.csv')
    if not os.path.exists(sp): print('[n1c] no submission.csv'); return
    shutil.copy(sp, os.path.join(work, 'submission_pre_n1c.csv'))
    tp = sorted(glob.glob(inp + '/**/test.parquet', recursive=True), key=lambda p: ('mass-spectra' not in p.lower(), len(p)))
    te = pd.read_parquet(tp[0]); sub = pd.read_csv(sp, dtype=str, keep_default_na=False)
    L = {m: [x for x in s.split(';') if x] for m, s in zip(sub.molecule_id.astype(str), sub.smiles)}
    from rdkit import Chem, DataStructs
    from rdkit.Chem import rdFingerprintGenerator
    gen = rdFingerprintGenerator.GetMorganGenerator(radius=2, fpSize=2048); fpc = {}
    def fp(s):
        if s not in fpc:
            m = Chem.MolFromSmiles(s); fpc[s] = gen.GetFingerprint(m) if m is not None else None
        return fpc[s]
    SP = {}
    for (m, ad), g in te.assign(_m=te.molecule_id.astype(str)).groupby(['_m', 'adduct']):
        if str(ad) not in ('[M+H]+', '[M-H]-') or m not in L: continue
        pr = float(np.median(pd.to_numeric(g.precursor_mz, errors='coerce')))
        mz = np.concatenate([np.asarray(x, float) for x in g.ms2_mzs]); it = np.concatenate([np.asarray(x, float) / max(float(np.max(x)) if len(x) else 1.0, 1e-9) for x in g.ms2_normalized_intensities])
        k = mz < pr - 1.5; mz, it = mz[k], it[k]
        if not len(mz): continue
        kb = np.round(mz, 2); u, inv = np.unique(kb, return_inverse=True); w = np.zeros(len(u)); np.maximum.at(w, inv, it)
        o = np.argsort(-w)[:120]; u, w = u[o], np.sqrt(w[o]); oo = np.argsort(u)
        SP.setdefault(m, {})[str(ad)] = (u[oo], (w / max(np.linalg.norm(w), 1e-12))[oo], pr)
    def mcos(a, b):
        (ma, ia_, pa), (mb, ib, pb) = a, b; sh = pa - pb; cand = []
        for i in range(len(ma)):
            for off in (0.0, sh):
                lo, hi = np.searchsorted(mb, ma[i] - off - 0.0101), np.searchsorted(mb, ma[i] - off + 0.0101, 'right')
                for j in range(lo, hi): cand.append((ia_[i] * ib[j], i, j))
        cand.sort(reverse=True); ui, uj, s, n = set(), set(), 0.0, 0
        for v, i, j in cand:
            if i in ui or j in uj: continue
            ui.add(i); uj.add(j); s += v; n += 1
        return s, n
    K = sorted(SP); E = {}
    for x in range(len(K)):
        for y in range(x + 1, len(K)):
            best = None
            for ad in set(SP[K[x]]) & set(SP[K[y]]):
                s, n = mcos(SP[K[x]][ad], SP[K[y]][ad])
                if n >= 6 and s >= TAU and (best is None or s > best): best = s
            if best is not None: E.setdefault(K[x], []).append((K[y], best)); E.setdefault(K[y], []).append((K[x], best))
    z = lambda v: (v - v.mean()) / (v.std() + 1e-9); nch = nt1 = 0; out = []
    for m, s in zip(sub.molecule_id.astype(str), sub.smiles):
        lst = L[m][:25]; nb_ = E.get(m, [])
        if nb_ and len(lst) > 1:
            base = -np.log(np.arange(1, len(lst) + 1)); N = np.zeros(len(lst))
            for b, w in nb_:
                lb = L.get(b, [])[:5]; p = 1 / np.arange(1, len(lb) + 1); p = p / p.sum() if len(lb) else p
                jf = [(fp(j), pp) for j, pp in zip(lb, p)]
                for i, c in enumerate(lst):
                    fi = fp(c)
                    if fi is None: continue
                    N[i] += w ** 4 * sum(pp * DataStructs.TanimotoSimilarity(fi, fj) for fj, pp in jf if fj is not None)
            o = np.argsort(-(z(base) + LAM * z(N)), kind='stable'); nl = [lst[i] for i in o]
            if nl != lst: nch += 1; nt1 += nl[0] != lst[0]
            out.append(';'.join(nl))
        else: out.append(s)
    sub['smiles'] = out; sub.to_csv(sp, index=False)
    print(f'[n1c] molecules {len(L)}, with spectra {len(K)}, with neighbors {len(E)}, edges {sum(len(v) for v in E.values()) // 2}, changed lists {nch}, top1 changed {nt1}, {time.time() - t0:.0f}s', flush=True)
# ----------------------------------------------------------------------------------------------- verbatim (END) -------


# ----------------------------------------------------------------------------------------------- refactor (ours) -------
# The same arithmetic as _n1c, split into three steps. Every expression is copied from the verbatim block; only the control flow changes.
def spectra(te, mols):
    """SP[molecule][adduct] = (sorted m/z bins, unit-norm sqrt intensities, precursor) for [M+H]+ / [M-H]- spectra of molecules in `mols` (the cell's SP loop)."""
    import numpy as np, pandas as pd
    SP = {}
    for (m, ad), g in te.assign(_m=te.molecule_id.astype(str)).groupby(['_m', 'adduct']):
        if str(ad) not in ('[M+H]+', '[M-H]-') or m not in mols: continue
        pr = float(np.median(pd.to_numeric(g.precursor_mz, errors='coerce')))
        mz = np.concatenate([np.asarray(x, float) for x in g.ms2_mzs]); it = np.concatenate([np.asarray(x, float) / max(float(np.max(x)) if len(x) else 1.0, 1e-9) for x in g.ms2_normalized_intensities])
        k = mz < pr - 1.5; mz, it = mz[k], it[k]
        if not len(mz): continue
        kb = np.round(mz, 2); u, inv = np.unique(kb, return_inverse=True); w = np.zeros(len(u)); np.maximum.at(w, inv, it)
        o = np.argsort(-w)[:120]; u, w = u[o], np.sqrt(w[o]); oo = np.argsort(u)
        SP.setdefault(m, {})[str(ad)] = (u[oo], (w / max(np.linalg.norm(w), 1e-12))[oo], pr)
    return SP


def _mcos(a, b):
    import numpy as np
    (ma, ia_, pa), (mb, ib, pb) = a, b; sh = pa - pb; cand = []
    for i in range(len(ma)):
        for off in (0.0, sh):
            lo, hi = np.searchsorted(mb, ma[i] - off - 0.0101), np.searchsorted(mb, ma[i] - off + 0.0101, 'right')
            for j in range(lo, hi): cand.append((ia_[i] * ib[j], i, j))
    cand.sort(reverse=True); ui, uj, s, n = set(), set(), 0.0, 0
    for v, i, j in cand:
        if i in ui or j in uj: continue
        ui.add(i); uj.add(j); s += v; n += 1
    return s, n


def edges(SP, TAU=0.6, allowed=None):
    """K (sorted molecules with spectra) and E[m] = [(neighbour, best modified cosine)] in the cell's order. `allowed(x, y)` (ours, default: every pair) can forbid
    a pair; measure_network.py / replay_base.py use it so that a proxy molecule is never linked to its own twin (PLAN 2.3, 3.1). With allowed=None this is the cell."""
    K = sorted(SP); E = {}
    for x in range(len(K)):
        for y in range(x + 1, len(K)):
            if allowed is not None and not allowed(K[x], K[y]): continue
            best = None
            for ad in set(SP[K[x]]) & set(SP[K[y]]):
                s, n = _mcos(SP[K[x]][ad], SP[K[y]][ad])
                if n >= 6 and s >= TAU and (best is None or s > best): best = s
            if best is not None: E.setdefault(K[x], []).append((K[y], best)); E.setdefault(K[y], []).append((K[x], best))
    return K, E


class FP:
    """the cell's fingerprint cache (Morgan r2, 2048 bits)"""
    def __init__(self):
        from rdkit.Chem import rdFingerprintGenerator
        self.gen = rdFingerprintGenerator.GetMorganGenerator(radius=2, fpSize=2048); self.c = {}

    def __call__(self, s):
        from rdkit import Chem
        if s not in self.c:
            m = Chem.MolFromSmiles(s); self.c[s] = self.gen.GetFingerprint(m) if m is not None else None
        return self.c[s]


def neighbour_scores(L, E, fp, m):
    """the cell's N vector for molecule m (zeros when it has no neighbour or <= 1 candidate)"""
    import numpy as np
    from rdkit import DataStructs
    lst = L[m][:25]; nb_ = E.get(m, []); N = np.zeros(len(lst))
    if nb_ and len(lst) > 1:
        for b, w in nb_:
            lb = L.get(b, [])[:5]; p = 1 / np.arange(1, len(lb) + 1); p = p / p.sum() if len(lb) else p
            jf = [(fp(j), pp) for j, pp in zip(lb, p)]
            for i, c in enumerate(lst):
                fi = fp(c)
                if fi is None: continue
                N[i] += w ** 4 * sum(pp * DataStructs.TanimotoSimilarity(fi, fj) for fj, pp in jf if fj is not None)
    return N


def rerank(order, smiles_by_mol, L, E, LAM, fp, Ncache=None):
    """new submission strings in `order` (the cell's output loop); returns (strings, changed lists, rank-1 changes). Ncache: optional dict m -> N to reuse across LAM."""
    import numpy as np
    z = lambda v: (v - v.mean()) / (v.std() + 1e-9); nch = nt1 = 0; out = []
    for m in order:
        s = smiles_by_mol[m]; lst = L[m][:25]; nb_ = E.get(m, [])
        if nb_ and len(lst) > 1:
            base = -np.log(np.arange(1, len(lst) + 1))
            if Ncache is not None and m in Ncache: N = Ncache[m]
            else:
                N = neighbour_scores(L, E, fp, m)
                if Ncache is not None: Ncache[m] = N
            o = np.argsort(-(z(base) + LAM * z(N)), kind='stable'); nl = [lst[i] for i in o]
            if nl != lst: nch += 1; nt1 += nl[0] != lst[0]
            out.append(';'.join(nl))
        else: out.append(s)
    return out, nch, nt1


# ----------------------------------------------------------------------------------------------- proofs -------------------
def verify(pinned_notebook: str) -> dict:
    """the verbatim block of THIS file equals the pinned cell's function text, and header + block + tail hashes to the pinned cell sha256"""
    import hashlib, json
    from pathlib import Path
    code = [''.join(c['source']) for c in json.loads(Path(pinned_notebook).read_text())['cells'] if c['cell_type'] == 'code']
    cell = next(c for c in code if hashlib.sha256(c.encode()).hexdigest() == N1C_CELL_SHA256)
    me = Path(__file__).read_text()
    text = me.split(' verbatim (BEGIN) -----\n', 1)[1].split('\n# ----------------------------------------------------------------------------------------------- verbatim (END)', 1)[0]
    rebuilt = N1C_HEADER + '\n' + text + N1C_TAIL
    return {"pinned_cell_found": True, "rebuilt_sha256": hashlib.sha256(rebuilt.encode()).hexdigest(), "ok": hashlib.sha256(rebuilt.encode()).hexdigest() == N1C_CELL_SHA256}


def parity(submission_csv: str, test_parquet: str, lams=(0.25, 0.35), TAU=0.6) -> dict:
    """run the verbatim _n1c on a scratch copy and the refactor on the same inputs; the output lists must be identical for every LAM"""
    import os, shutil, tempfile, time
    import pandas as pd
    res = {}
    te = pd.read_parquet(test_parquet)
    sub = pd.read_csv(submission_csv, dtype=str, keep_default_na=False)
    order = list(sub.molecule_id.astype(str)); sm = dict(zip(order, sub.smiles))
    L = {m: [x for x in s.split(';') if x] for m, s in sm.items()}
    t0 = time.time(); SP = spectra(te, L); K, E = edges(SP, TAU); t_net = time.time() - t0
    fp = FP(); Nc = {}
    for LAM in lams:
        with tempfile.TemporaryDirectory() as d:
            work, inp = os.path.join(d, 'w'), os.path.join(d, 'i', 'competitions', 'enveda-CASMI26-molecule-id-mass-spectra')
            os.makedirs(work); os.makedirs(inp)
            shutil.copy(submission_csv, os.path.join(work, 'submission.csv')); os.symlink(os.path.abspath(test_parquet), os.path.join(inp, 'test.parquet'))
            t1 = time.time(); _n1c(work=work, inp=os.path.join(d, 'i'), LAM=LAM, TAU=TAU); t_cell = time.time() - t1
            cell_out = list(pd.read_csv(os.path.join(work, 'submission.csv'), dtype=str, keep_default_na=False).smiles)
        ours, nch, nt1 = rerank(order, sm, L, E, LAM, fp, Nc)
        res[f"LAM{LAM:.2f}"] = {"identical": ours == cell_out, "changed_lists": nch, "top1_changed": nt1, "cell_seconds": round(t_cell, 1)}
    res.update(molecules=len(L), with_spectra=len(K), with_neighbors=len(E), edges=sum(len(v) for v in E.values()) // 2, network_seconds=round(t_net, 1))
    res["ok"] = all(v["identical"] for k, v in res.items() if k.startswith("LAM"))
    return res
