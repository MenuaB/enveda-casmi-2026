"""EXP030 Part C: the R1 feature table, from files that exist in the hidden run at the stage's position (after the v8 rank-1 rule and N-1c, before the extlib overlay).

Self-contained (numpy, pandas, RDKit): the same text is imported by the training code and embedded in the R1 notebook stage, so the notebook's table equals the training
table by construction (G5 checks it on a stratum sample). Nothing here reads a label, a molecule id as a feature, a SMILES token, a fingerprint or a structure key as a
feature: keys are used only to join the chain's own priors and to de-duplicate.

Inputs (all available to the notebook at the stage): the list handed to the stage (molecule -> SMILES list), neural_candidate_features.parquet (the final candidates'
evidence; neural columns are the public / v80 z-average), outsider_neural_features.parquet (candidates scored just outside the lists), the test spectra table (precursor m/z,
adduct), pool_popularity.csv (the chain's documentation prior: pop, spectral-library flag, natural-product flags), spectral_parallax_audit.csv (the fragment check's
per-molecule margins), and optionally the N-1c neighbour scores (n1c_audited formula, for every row).
"""
from __future__ import annotations

import numpy as np
import pandas as pd

FEATURE_VERSION = "r1f-v1"
ADD = {'[M+H]+': 1.007276, '[M-H]-': -1.007276, '[M+Na]+': 22.989218, '[M+NH4]+': 18.033823, '[M+K]+': 38.963158, '[M+CH2O2-H]-': 44.998201, '[M+Cl]-': 34.969402}
MASS_CENTER, MASS_FREE, MASS_FULL, MASS_W = -1.5, 3.0, 8.0, 0.15        # the chain's v8 constants (F0 cell 20)
CORE = ('[M+H]+', '[M-H]-')
WATER = ('[M-H2O+H]+', '[M-2H2O+H]+', '[M-H2O-H]-')
RANKS = ['baseline_rank', 'main_rank', 'prefusion_rank', 'engine2_rank', 'pubchem_rank', 'source_rank']
ZCOLS = ['neural_score', 'neural_cos', 'neural_fp', 'neural_std', 'ice', 'gl', 'pop', 'nbr']
SOURCES = ['fusion_overflow', 'engine2', 'main_tail', 'pubchem']


def k14(s: str) -> str:
    """official identity (stereo strip, RDKit tautomer canonical, InChIKey[:14]); '' when unparseable"""
    from rdkit import Chem, RDLogger
    from rdkit.Chem.MolStandardize import rdMolStandardize
    RDLogger.DisableLog('rdApp.*')
    global _TAUT
    if '_TAUT' not in globals():
        _TAUT = rdMolStandardize.TautomerEnumerator()
    try:
        m = Chem.MolFromSmiles(str(s))
        if m is None:
            return ''
        m = Chem.MolFromSmiles(Chem.MolToSmiles(m, isomericSmiles=False))
        return Chem.MolToInchiKey(_TAUT.Canonicalize(m))[:14] or ''
    except Exception:
        return ''


def exact_mass(s: str):
    from rdkit import Chem
    from rdkit.Chem import Descriptors
    m = Chem.MolFromSmiles(str(s))
    return float(Descriptors.ExactMolWt(m)) if m is not None else np.nan


def load_priors(pool_popularity_csv) -> tuple[dict, dict, dict]:
    cols = ['inchikey14', 'pop', 'src_spectral_library', 'np_coconut', 'np_lotus', 'src_natural_product']
    p = pd.read_csv(pool_popularity_csv, usecols=cols)
    npf = (p['np_coconut'] | p['np_lotus'] | p['src_natural_product']).astype(int)
    return dict(zip(p.inchikey14, p['pop'])), dict(zip(p.inchikey14, p.src_spectral_library)), dict(zip(p.inchikey14, npf))


def _logrank(v):
    v = pd.to_numeric(v, errors='coerce').to_numpy(dtype=float)
    return np.where(np.isfinite(v) & (v > 0), np.log(np.clip(v, 1, None)), 5.0)


def build_table(lists: dict, nf: pd.DataFrame, of: pd.DataFrame | None, test: pd.DataFrame, priors: tuple, frag: pd.DataFrame | None = None,
                nbr: dict | None = None, keycache: dict | None = None, masscache: dict | None = None) -> pd.DataFrame:
    """One row per (molecule, candidate): the stage list's candidates (position 1..25) and the outside candidates whose key is not in that list.
    nbr: molecule -> {smiles: neighbour score} (N-1c formula) or None when the network stage is not in the base."""
    keycache = {} if keycache is None else keycache
    masscache = {} if masscache is None else masscache
    pop_map, spec_map, np_map = priors

    def key(s, mk=None):
        if isinstance(mk, str) and len(mk) == 14:
            return mk
        if s not in keycache:
            keycache[s] = k14(s)
        return keycache[s]

    t = test.assign(_m=test.molecule_id.astype(str))
    t['nm'] = pd.to_numeric(t.precursor_mz, errors='coerce') - t.adduct.map(ADD)
    nm = t[np.isfinite(t.nm) & (t.nm > 50)].groupby('_m').nm.median().to_dict()
    prec = t.groupby('_m').precursor_mz.median().to_dict()
    ads = t.groupby('_m').adduct.agg(lambda a: set(map(str, a))).to_dict()
    nspec = t.groupby('_m').size().to_dict()
    nf = nf.assign(_m=nf.molecule_id.astype(str))
    libmax = nf.groupby('_m').library_max.first().to_dict()
    nf_by = {m: g.drop_duplicates('smiles').set_index('smiles') for m, g in nf.groupby('_m', sort=False)}
    of_by = {}
    if of is not None and len(of):
        of = of.assign(_m=of.molecule_id.astype(str))
        of_by = {m: g.drop_duplicates('smiles').set_index('smiles') for m, g in of.groupby('_m', sort=False)}
    fr = {}
    if frag is not None and len(frag):
        fr = {str(r.molecule_id): (float(r.top1_frag_margin), float(r.top1_neural_margin), float(r.local_swaps)) for r in frag.itertuples(index=False)}
    rows = []
    for m in sorted(lists):
        lst = [s for s in lists[m] if s][:25]
        seen = set()
        cands = []
        for i, s in enumerate(lst):
            ev = nf_by.get(m)
            r = ev.loc[s] if ev is not None and s in ev.index else None
            if r is None and of_by.get(m) is not None and s in of_by[m].index:      # an outsider filled into the list by the final layer
                r = of_by[m].loc[s]
            kk = key(s, None if r is None else r.get('metric_key'))
            seen.add(kk)
            cands.append((s, i + 1, 1, r, kk))
        og = of_by.get(m)
        if og is not None:
            og = og.sort_values(['source_rank', 'baseline_rank'], kind='stable') if 'source_rank' in og else og
            for s, r in og.iterrows():
                kk = key(s, r.get('metric_key'))
                if not kk or kk in seen:
                    continue
                seen.add(kk)
                cands.append((s, np.nan, 0, r, kk))
        a = ads.get(m, set())
        grp = 'core' if a & set(CORE) else ('waterloss_only' if a and a <= set(WATER) else 'other')
        fm = fr.get(m, (np.nan, np.nan, np.nan))
        nb = (nbr or {}).get(m, {})
        for j, (s, pos, inside, r, kk) in enumerate(cands):
            g = (lambda c: (r.get(c) if r is not None else np.nan))
            if s not in masscache:
                masscache[s] = exact_mass(s)
            em = masscache[s]
            n0 = nm.get(m)
            ppm = (em - n0) / n0 * 1e6 if (n0 and np.isfinite(em)) else np.nan
            d = abs(ppm - MASS_CENTER) if np.isfinite(ppm) else np.nan
            pen = (-MASS_W * min(1.0, (d - MASS_FREE) / (MASS_FULL - MASS_FREE)) if d > MASS_FREE else 0.0) if np.isfinite(d) else 0.0
            src = str(g('source')) if (r is not None and 'source' in r.index) else ''
            rows.append({'molecule_id': m, 'smiles': s, 'key14': kk, 'order': j, 'pos': pos, 'inside': inside,
                         'log_pos': np.log(pos) if inside else np.log(26.0),
                         'neural_score': g('neural_score'), 'neural_cos': g('neural_cos'), 'neural_fp': g('neural_fp'), 'neural_std': g('neural_std'),
                         'neural_ok': float(bool(g('neural_ok'))) if r is not None else np.nan,
                         'ice': g('ice'), 'gl': g('gl'), 'proxy_gl': float(bool(g('proxy_gl'))) if (r is not None and 'proxy_gl' in r.index) else np.nan,
                         'baseline_rank': g('baseline_rank'), 'main_rank': g('main_rank'), 'prefusion_rank': g('prefusion_rank'), 'engine2_rank': g('engine2_rank'),
                         'pubchem_rank': g('pubchem_rank'), 'source_rank': g('source_rank'),
                         **{f'src_{x}': float(src == x) for x in SOURCES},
                         'ppm': ppm, 'dppm': d, 'mass_pen': pen,
                         'pop': float(pop_map.get(kk, 0.0)), 'spec_lib': float(spec_map.get(kk, 0.0)), 'np_flag': float(np_map.get(kk, 0.0)),
                         'nbr': float(nb.get(s, 0.0)) if nbr is not None else np.nan,
                         'library_max': float(libmax.get(m, np.nan)), 'precursor_mz': float(prec.get(m, np.nan)), 'n_spectra_mol': float(nspec.get(m, np.nan)),
                         'grp_core': float(grp == 'core'), 'grp_waterloss': float(grp == 'waterloss_only'), 'grp_other': float(grp == 'other'),
                         'frag_margin': fm[0], 'frag_neural_margin': fm[1], 'frag_swaps': fm[2], 'n_cand': float(len(cands))})
    T = pd.DataFrame(rows)
    if not len(T):
        return T
    for c in RANKS:
        T[f'log_{c}'] = _logrank(T[c])
    for c in ['neural_score', 'neural_cos', 'neural_fp', 'neural_std', 'ice', 'gl', 'baseline_rank', 'main_rank', 'prefusion_rank', 'engine2_rank', 'pubchem_rank', 'source_rank', 'ppm', 'dppm', 'nbr']:
        T[c] = pd.to_numeric(T[c], errors='coerce').astype(float)
    g = T.groupby('molecule_id', sort=False)
    for c in ZCOLS:
        v = T[c]
        mu, sd = g[c].transform('mean'), g[c].transform(lambda x: x.std(ddof=0))
        T[f'z_{c}'] = ((v - mu) / (sd + 1e-9)).where(v.notna())
    T['nrank_neural'] = g['neural_score'].rank(ascending=False, method='first')
    T['log_nrank_neural'] = np.log(T['nrank_neural'].fillna(99.0))
    T['lib_lt_70'] = (T.library_max.fillna(0) < .7).astype(float)
    T['lib_lt_90'] = (T.library_max.fillna(0) < .9).astype(float)
    return T


FEATURES = ['inside', 'log_pos', 'neural_score', 'neural_cos', 'neural_fp', 'neural_std', 'neural_ok', 'ice', 'gl', 'proxy_gl',
            'log_baseline_rank', 'log_main_rank', 'log_prefusion_rank', 'log_engine2_rank', 'log_pubchem_rank', 'log_source_rank',
            'src_fusion_overflow', 'src_engine2', 'src_main_tail', 'src_pubchem', 'ppm', 'dppm', 'mass_pen', 'pop', 'spec_lib', 'np_flag',
            'library_max', 'lib_lt_70', 'lib_lt_90', 'precursor_mz', 'n_spectra_mol', 'grp_core', 'grp_waterloss', 'grp_other',
            'frag_margin', 'frag_neural_margin', 'frag_swaps', 'n_cand',
            'z_neural_score', 'z_neural_cos', 'z_neural_fp', 'z_neural_std', 'z_ice', 'z_gl', 'z_pop', 'log_nrank_neural']
NBR_FEATURES = ['nbr', 'z_nbr']
