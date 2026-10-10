#!/usr/bin/env python
"""Collect the runtime-test outputs into experiments/exp017/mirror/results/ and write the runtime summary + T4 projection (CPU only)."""
import json, shutil
from pathlib import Path
REPO = Path(__file__).resolve().parents[3]
RT = Path('/mnt/weka/mbedrosian/data/enveda-casmi-2026/CASMI_Experiment_017/mirror_pkg/runtime')
OUT = Path(__file__).resolve().parent / 'results'
OUT.mkdir(exist_ok=True)
d = json.load(open(RT / 'runtime_default.json')); h = json.load(open(RT / 'runtime_hplus_only.json')); plan = json.load(open(RT / 'plan_stats.json'))
m, mh = d['meta'], h['meta']
kg = plan['champion_glacier_kaggle_T4']; gl = plan['champion_glacier']
kg2 = json.load(open('/mnt/weka/mbedrosian/data/enveda-casmi-2026/CASMI_Experiment_017/kaggle_outputs/c_v1/gl_work/gl_out.json.meta.json'))
ratio_kaggle = kg2['seconds'] / gl['seconds']                       # Kaggle T4 stage seconds / local H100 stage seconds, same GLACIER code path, same candidates
ratio_kaggle2 = 577.93 / gl['seconds']                              # second Kaggle run (a_v1, GL meta in the log: seconds 577.93)
cpu_part = m['t_feat'] + m['t_post'] + (m['seconds'] - m['t_pred'])  # featurisation + collate + post + load/plan/score (CPU-bound)
gpu_part = m['t_gpu']
proj = {
    'empirical_ratio_champion_glacier_kaggle_T4_over_local_H100': [round(ratio_kaggle, 3), round(ratio_kaggle2, 3)],
    'A_empirical_seconds': [round(m['seconds'] * ratio_kaggle), round(m['seconds'] * ratio_kaggle2)],
    'B_conservative_seconds': {'formula': 'cpu_part*1.58 + gpu_part*(4..6)', 'cpu_part_s': round(cpu_part, 1), 'gpu_part_s': round(gpu_part, 1),
                               'range': [round(cpu_part * 1.58 + gpu_part * 4), round(cpu_part * 1.58 + gpu_part * 6)]},
    'C_pessimistic_all_x6_seconds': round(m['seconds'] * 6),
    'budget_s_recommended': 4000,
    'derivation': ('The H100 run is CPU-bound (featurisation 81 % of the prediction time, GPU forward 19 %), so a T4 6x slowdown of the whole run is a '
                   'strict upper bound; the champion GLACIER stage (same architecture/code path, same 48.9k jobs) measured 545.9 s / 577.9 s on the Kaggle '
                   'T4 vs 365.6 s on the local H100 = 1.49-1.58x. Projection A applies that ratio to the Mirror full-set run; B applies the instructed '
                   '4-6x to the GPU part only (CPU part scaled by the measured 1.58x); C scales everything by 6.'),
}
summary = {
    'fixture': 'visible test.parquet (400 molecules, 1213 spectra), candidate lists of final_full_v2/ice_in.json in item order, items via fuse.build_ice_input(covered_only=False)',
    'driver': 'gl_fuse.run_gl(PKG, items, device="cuda", budget_s=3000, site=ice_site)  (RDKit 2025.3.6 site, production defaults: atoms batching, deterministic, bs 32, chunk 3000)',
    'gpu': 'H100 80GB (local)', 'plan': plan,
    'mirror_all_supported_adducts': {'wall_s_run_gl': d['wall_s_run_gl'], 'meta': {k: v for k, v in m.items() if k not in ('log_tail', 'adducts_supported')}},
    'mirror_hplus_only_(champion_glacier_candidate_set)': {'wall_s_run_gl': h['wall_s_run_gl'], 'meta': {k: v for k, v in mh.items() if k not in ('log_tail', 'adducts_supported')}},
    'ratios_vs_champion_glacier_set': {
        'mol_cand_pairs_scored': [m['n_scored'], mh['n_scored'], round(m['n_scored'] / mh['n_scored'], 4)],
        'unique_jobs': [m['n_pred'], mh['n_pred'], round(m['n_pred'] / mh['n_pred'], 4)],
        'covered_spectra': [m['n_spectra_covered'], 959, round(m['n_spectra_covered'] / 959, 4)],
        'runner_seconds': [m['seconds'], mh['seconds'], round(m['seconds'] / mh['seconds'], 3)]},
    't4_projection': proj,
}
json.dump(summary, open(OUT / 'runtime_summary.json', 'w'), indent=1)
for f in ('runtime_default.json', 'runtime_hplus_only.json', 'plan_stats.json'):
    shutil.copyfile(RT / f, OUT / f)
print(json.dumps(proj, indent=1)); print(json.dumps(summary['ratios_vs_champion_glacier_set'], indent=1))
