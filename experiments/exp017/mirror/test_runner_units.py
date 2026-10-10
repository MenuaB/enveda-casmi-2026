#!/usr/bin/env python
"""CPU unit checks of the Mirror runner's harness-semantics helpers (no torch / rdkit / GPU needed).
usage: python test_runner_units.py [PKG_DIR]    (default: the built package; also run with the Python 3.13 interpreter)"""
import math, sys
from pathlib import Path
import numpy as np

PKG = Path(sys.argv[1]) if len(sys.argv) > 1 else Path('/mnt/weka/mbedrosian/data/enveda-casmi-2026/CASMI_Experiment_017/mirror_pkg/exp017-mirror-v1')
sys.path.insert(0, str(PKG))
import gl_runner as g

# --- CE handling: mean(|ce_ev|), NaN -> 30, clip 0..200, `ce` fallback, ce_orig / ce_units ignored
assert g.spectrum_ce({'ce_ev': [20.0, 40.0, 60.0]}) == (40.0, False, False)
assert g.spectrum_ce({'ce_ev': [-35.0]}) == (35.0, False, False)
assert g.spectrum_ce({'ce_ev': None}) == (30.0, True, False)
assert g.spectrum_ce({'ce_ev': []}) == (30.0, True, False)
assert g.spectrum_ce({'ce_ev': [float('nan')]}) == (30.0, True, False)
assert g.spectrum_ce({}) == (30.0, True, False)
assert g.spectrum_ce({'ce_ev': None, 'ce': 25.5}) == (25.5, False, False)
assert g.spectrum_ce({'ce_ev': [250.0]}) == (200.0, False, True)
assert g.spectrum_ce({'ce_ev': [20.0], 'ce_units': 'NCE', 'ce_orig': '35'}) == (20.0, False, False)     # no NCE parsing
assert g.spectrum_ce({'ce_ev': 12.5}) == (12.5, False, False)

# --- instrument: raw string -> harness class -> INST_MAP; class names accepted as is
for raw, tok in [('timsTOF', 'QTOF'), ('QTOF', 'QTOF'), ('Orbitrap', 'Orbitrap'), ('IonTrap', 'IT-FT'), ('IT-FT', 'IT-FT'), ('QqQ', 'Unknown'),
                 ('other', 'Unknown'), (None, 'Unknown'), (float('nan'), 'Unknown'), ('Q Exactive HF', 'Orbitrap'), ('LC-ESI-QTOF', 'QTOF'),
                 ('Thermo Orbitrap Fusion', 'Orbitrap'), ('LC-ESI-ITFT', 'Orbitrap'), ('Agilent 6530 Q-TOF', 'QTOF'), ('Bruker maXis', 'QTOF'),
                 ('triple quadrupole', 'Unknown'), ('LTQ trap', 'IT-FT'), ('something', 'Unknown')]:
    assert g.instr_token({'instrument': raw}) == tok, (raw, g.instr_token({'instrument': raw}), tok)
assert g.instr_token({}) == 'Unknown'

# --- adduct normalisation / polarity
assert g.normalise_adduct('[M+FA-H]-') == '[M+CH2O2-H]-' and g.normalise_adduct('[M+H]+') == '[M+H]+'
assert g.adduct_polarity('[M+H]+') == 'positive' and g.adduct_polarity('[M-H]-') == 'negative'
assert g.adduct_polarity(None, 'negative') == 'negative' and g.adduct_polarity(None, 1) == 'positive'

# --- peak cleaning: idempotent, harness rules
rng = np.random.default_rng(0)
mz = np.sort(rng.uniform(50, 400, 300)); it = rng.exponential(1.0, 300) ** 3
m1, i1 = g.harness_peaks(mz, it)
assert len(m1) <= 128 and abs(float(i1.max()) - 1.0) == 0.0 and (i1 >= 0.005).all() and np.all(np.diff(m1) >= 0) and i1.dtype == np.float32
m2, i2 = g.harness_peaks(m1, i1)
assert np.array_equal(m1, m2) and np.array_equal(i1, i2)                 # idempotent (obs rows of the harness pass through unchanged)
m3, i3 = g.harness_peaks(mz[::-1], it[::-1])                              # unsorted input is sorted first
assert np.array_equal(m1, m3) and np.array_equal(i1, i3)
assert len(g.harness_peaks([], [])[0]) == 0

# --- prepare_spectrum: supported / unsupported / empty
sup = {'[M+H]+', '[M-H]-', '[M+Na]+'}
k, p = g.prepare_spectrum({'mz': [100.0, 150.0], 'it': [1.0, 0.5], 'adduct': '[M-H]-', 'instrument': 'Orbitrap', 'ce_ev': None}, sup, None)
assert k == 'ok' and p['pol'] == 'negative' and p['token'] == 'Orbitrap' and p['ce'] == 30.0 and p['ce_filled'] and abs(p['q'][1].sum() - 1) < 1e-12
assert g.prepare_spectrum({'mz': [1.0], 'it': [1.0], 'adduct': '[M+CH2O2-H]-'}, sup, None)[0] == 'unsupported'
assert g.prepare_spectrum({'mz': [1.0], 'it': [1.0], 'adduct': '[M+Na]+'}, sup, {'[M+H]+'})[0] == 'unsupported'      # --adducts filter
assert g.prepare_spectrum({'mz': [], 'it': [], 'adduct': '[M+H]+'}, sup, None)[0] == 'empty'

# --- entropy_sim / prep: identical to casmi_harness.entropy semantics
a = g.prep([100.0, 150.0, 200.0], [1.0, 0.5, 0.1]); b = g.prep([100.01, 200.0], [1.0, 1.0])
s = g.entropy_sim(a, b)
assert 0.0 < s < 1.0 and g.entropy_sim(a, a) > 0.999999 and g.entropy_sim(a, g.prep([], [])) == 0.0
assert g.entropy_sim(a, g.prep([100.0, 150.0, 200.0], [1.0, 0.5, 0.1]), 0.02) == g.entropy_sim(a, a)

# --- batch sizing (champion rule)
assert g.batch_size_for(10, 32, 32 * 1600) == 32 and g.batch_size_for(100, 32, 32 * 1600) == 5 and g.batch_size_for(1000, 32, 32 * 1600) == 1
print('runner unit checks OK;', sys.version.split()[0], 'numba:', g.HAVE_NUMBA)
