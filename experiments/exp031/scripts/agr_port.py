"""EXP031 AGR: the public analog channel and its agreement with the virtual tier (user order of 2026-11-30: use further public finds on the full stack; FRANK only).

Rule source (untrusted, read as text, hash-pinned): kozykappa/casmi26-lb-0-520-v66ag-overlay-ice-gl, pulled 2026-12-03 (the same three cells, byte for byte, are in
mizeroluckygall/casmi26-v66ag-analog-channel, koushikrudra/lb-0-519-casmi-overlay-of-baseline and banany338/casmi26-v66ag-explained-public-inputs-only; their origin
is josepedrosolano/casmi26-v66ag, whose analog files were a private dataset until they were republished inside these notebooks).
  cell 31  five files (analog_core.py, analog_gen.py, frag_rescore.py, analog_fpnet.py, analog_ranker3.txt), packed in the cell with their sha256
  cell 32  the ANALOG CHANNEL: for a test molecule, training spectra (enveda-180 left out) whose precursor differs by one or two of 36 biotransformations and
           that match under a modified cosine (>= .5, >= 4 peaks, the best 8 structures); the edit is applied to the neighbour at every valid site and the
           products are ranked by a LightGBM ranker (19 features; 4 of them from the chain's own fingerprint networks). Mode 'dump': it only writes
           analog_cands.json (200 keys per molecule); no analog enters a list
  cell 34  the AGREEMENT: a tier candidate the channel also proposes gets s += 0.5 * (1 + clip(pred, -3, 3) / 3) (pred >= -1) and the tier's merge is redone
           with the tier's own rule; molecules with a direct library match (cosine >= .80) and molecules whose list is not exactly the tier's merge are skipped
Public evidence (banany338's notebook text, one reading): a fork that silently skipped the two cells read .512, the chain with them .517.

What is ours: the five files as a pinned PRIVATE dataset (the packed cell is 498 KB and our notebook has no room for it), a hash check of each file, the list of
molecules whose list the tier changed (the agreement can touch no other, so the channel runs for those only), a session budget, a receipt
(exp031_agr_receipt.json) and fail-closed handling. Declared edits of the two public cells: EDITS_ANALOG / EDITS_AGREE below. The text goes into the tier cell,
after its receipt (vt_port option 'agr'), so the cell order of the notebook is unchanged.

Licence / provenance flags: no licence is stated for the analog code or the ranker; the ranker's training data is described only by a code comment ("trained on
held-out library molecules"), so its provenance is unverified. The channel reads the competition's train.parquet (no NIST-named source library is in it: checked
2026-12-03, eleven `ingest_lib` values) and the chain's own fingerprint networks.
"""
from __future__ import annotations

import hashlib
import json
from pathlib import Path

D31 = Path("/mnt/weka/mbedrosian/data/enveda-casmi-2026/CASMI_Experiment_031")
SRC = D31 / "public_1203/kozykappa__casmi26-lb-0-520-v66ag-overlay-ice-gl/casmi26-lb-0-520-v66ag-overlay-ice-gl.ipynb"
SRC_SHA = "f7c0e515faacfb752ad1adc488e42614086b25a911372a509b36d4cf83810afe"
SOURCE = "kozykappa/casmi26-lb-0-520-v66ag-overlay-ice-gl"
ORIGIN = "josepedrosolano/casmi26-v66ag"
CELLS = {"files": (31, "96b53fc4ffcaee7aeec6caed2d7f0fdf6bfccc538c5e453dfadba0179968e3f2"), "analog": (32, "c836071d45aabf0e70f9a9fcf813a6713c232badf6f80b8f76c243fb42a9f9e1"),
         "agree": (34, "6eec51a75b76a6831616cb18d3e6f33dc00428b2270b39eb8fcb20c6e25c5c88")}
SLUG = "menoobedrosian/exp031-analog-v66ag"
NAME = SLUG.split("/")[1]
LOCAL = D31 / "agr/dataset"
FILES = {"analog_core.py": (11166, "ea75f345732cf410375297706ce54bf1206b7472360af5e9f42347bf02a52f0c"),
         "analog_fpnet.py": (3771, "113f310d7c9e85258eaab6ae92515de664792decb7b0d730f8d43bdcf5d4b420"),
         "analog_gen.py": (12113, "32b323a033f12aec7dff5c04e05927077efa261d617b3ff066e264b6791385d9"),
         "analog_ranker3.txt": (1057693, "83ee5eab12497add3d8c1e31761c5a2c5d704729331f32d5f171bcaf6ce87ee0"),
         "frag_rescore.py": (12857, "eeacdcf0afb173a8b438054d93c30f061df7c9c69d1ae32db3530b2916f2e6a7")}
# the chain's own files the channel's fingerprint features read (found by the public cell under /kaggle/input; already mounted by every N2 build)
CHAIN_FILES = ("casmi26-v3-models/code/casmi/fpnet.py", "casmi26-v3-models/fpnet_0.pt", "casmi26-v3-models/fpnet_1.pt", "fpnet_fold0.pt", "casmi26-v2-pool/fp_bits.npy")
MARK = "# ===== EXP031 AGR: the public analog channel and its agreement with the tier ====="
SUPPORT_MARK = "\n\n# ===== ENGINE-SUPPORT RULE (own): a final leader no engine ranked first yields to the main engine's leader =====\n"
# budget_s: the channel's own time (the agreement takes seconds); a molecule it does not reach keeps its list. session_limit_s: the notebook's clock (NB_T0)
# after which the channel does not start: the documentation step and the forward re-rank follow it and end by their own clocks (8.45 h for the last runner).
CFG_BASE = {"w": 0.5, "budget_s": 1500.0, "session_limit_s": 25800.0}
OPTIONS = ("w", "budget_s", "scope", "v", "loud", "test_fail", "an2", "parents", "tower", "late", "ranker")
# ranker (12-07): the channel with a ranker of OUR OWN in place of the public ranker file, so that an OWN build can use the step. The model is trained by
# agr_train.py on rows of agr_rows.py (training molecules masked in the channel's library; the recipe is the public file's own header; the public file's four
# fingerprint features stay empty, so our model does not read them; its score is put on the public scale by one straight line). The dataset holds the four
# public code files unchanged and our model under the file name the public cell loads; the pins are read from the trainer's MANIFEST.json.
RANKERS = {"own1": D31 / "agr/own1"}
RANKER_FILE = "analog_ranker3.txt"
RANKER_NOTE = ("# EXP031 own ranker (%(ranker)s): analog_ranker3.txt in the mounted folder is OUR model (agr_train.py; sha256 %(ranker_sha)s), not the public ranker file;\n"
               "# the other four files are the public code, unchanged (same sha256 as the public notebook's cell).\n")
# late (12-06): N2VEA2RDFM2 read .518 with the output size of the chain without this step (551,426 bytes), and its hidden run took longer than its sibling's
# (7.1 to 7.75 h against under 7.0 h): on a slow node the step starts after session_limit_s (7.17 h) and is skipped. With the option the step may start until
# 7.5 h and its channel gets the time left to end_s (7.83 h = the latest end of a 2,400 s build before the change). A start before 7.17 h is unchanged.
LATE = {"session_limit_s": 27000.0, "end_s": 28200.0}
LATE_OLD = "    if (time.time() - NB_T0) > EXP031_AGR['cfg']['session_limit_s']:\n        raise RuntimeError('EXP031 AGR: session clock')\n"
LATE_NEW = (LATE_OLD + "    _AGR_BUDGET_S = min(_AGR_BUDGET_S, float(EXP031_AGR['cfg']['end_s']) - (time.time() - NB_T0))      # EXP031 late: a later start gets the time left to the same end\n"
            "    EXP031_AGR['budget_s_used'] = round(_AGR_BUDGET_S, 1)\n")
# scope 'all' (12-03 18:20 UTC, after reading the public cell again): the public notebook runs the channel for EVERY molecule, and its agreement cell acts wherever the
# current list equals the tier's merge. That can include a list the merge left as it was inside the tier's stratum (a tier candidate below the margin can enter
# once it has the bonus). The first form of this port ran the channel only where the tier had changed the list. Measured on the replay (job 417354): the 22 molecules
# the first form skips are all outside the tier's stratum, where the agreement does not act ('outside' 8 of the 8 that have channel candidates), so the two forms
# give the same lists there; they can differ only on an in-stratum molecule whose list the merge does not change. With the option the channel's scope is the
# public notebook's (about twice the channel time); a build without the option keeps its text byte for byte.
SCOPES = ("all",)
ALL_HEAD = '''if _ag_go:
    _AGR_ONLY = {str(m) for m in _ag_c}      # EXP031 scope 'all': the channel runs for every molecule, as in the public notebook
'''
# Probe form (option 'probe': 'top1new'; not a candidate for a pick): the channel runs for EVERY molecule, no agreement follows, and the list becomes the
# channel's best structure that the list after the tier does not hold, alone ('C' for every other molecule). Its score is the share of public molecules whose
# answer is that structure: what any use of the channel's first proposal could win. A failure is loud (a kept list would read as a score).
PROBES = ("top1new",)

# ---- v2 (12-04) ------------------------------------------------------------------------------------------------------------------------------------------------
# The hidden runs of 12-04 (N2VEAWDFM2 59323694, N2VEAP 59324338) came back with exactly their bases' scores AND their bases' output size (551,426 bytes: the
# size Kaggle records for a submission is the hidden run's file; reorder-only builds of one chain share it). So the step did not act in either run. Hidden-run
# logs cannot be read; two things in the step can stop it there and not on the replay:
#   (1) the public cell's own clock: `ANALOG_MAX_HOURS = 6.5`, a silent `return` when the session is older. In the public notebook the cell runs before the tier;
#       here it runs after it, and our chain (with the Mirror) reaches that point about 6.3 to 6.6 hours in;
#   (2) memory: the public cell builds its library from train.parquet through pandas, row group by row group with the full peak lists (replay jobs with the step
#       peaked at 25 to 38 GB against 12 GB without it; a hidden run has about 29 GB).
# v2 removes both: our session clock decides alone (session_limit_s), and the library is read prebuilt, in the pinned module's own prebuilt format
# (`analog_core.library_from_npz`), from a pinned private dataset written by agr_lib.py with the module's own loader (array-for-array equal, checked there).
# It also writes this process's memory into the receipt and cuts the fingerprint subprocess's time-out from one hour to fifteen minutes (as the public notebook
# koushikrudra/lb-0-521-casmi-overlay-gli does). A build without the option keeps its text byte for byte.
LIB_SLUG = "menoobedrosian/exp031-analog-lib"
LIB_NAME = LIB_SLUG.split("/")[1]
LIB_LOCAL = D31 / "agr/lib_dataset"
LIB_FILES = {"analog_lib.npz": (221022272, "7a4116fe65fdfb2e219973e55d76c24590e6d5323cdfeb853644be18f8b510a6"),
             "analog_lib_adducts.parquet": (3220, "f5ee66108a42c0269c2ab86145fddfb6b22232e59f52b98fb7c1751ccdc45b4c"),
             "analog_lib_structs.parquet": (3791059, "90673ecd1fc19530134f26fa21b59bbc5ceb4491224bab056738ecac94faa4a3")}      # name: (bytes, sha256), from agr_lib.py's MANIFEST.json (job 418231)
LIB_SPECTRA = 1222450     # the library's number of spectra (MANIFEST.json); the channel's receipt must show the same count
EDITS_ANALOG_V2 = (
    ("ANALOG_MAX_HOURS = 6.5\n", "ANALOG_MAX_HOURS = 99.0      # EXP031 v2: our session clock above decides (this cell runs later in our chain than in the public notebook)\n"),
    ("    lib = ac.library_from_parquet(str(COMP / 'train.parquet'))\n",
     "    lib = ac.library_from_npz(_AGR_LIB_PREFIX)      # EXP031 v2: the same library, prebuilt with this module's own loader (pinned private copy; see agr_lib.py)\n"),
    ("                           capture_output=True, text=True, timeout=3600)\n", "                           capture_output=True, text=True, timeout=900)      # EXP031 v2: fifteen minutes, not an hour\n"),
    # The fingerprint subprocess takes the GPU when there is one. In the public notebook this cell runs before the tier; here the tier's scorers have just used
    # the GPU in this process. If the subprocess leaves no output the public code goes on without the four fingerprint features and says so only in a log no one
    # can read. v2: one more try without the GPU (the device every replay uses), and the outcome goes into the receipt and the loud form.
    ("        except Exception as exc:  # noqa: BLE001 - analogs still rank without the fingerprint features\n"
     "            print('[analog] fpnet logits unavailable:', repr(exc))\n",
     "        except Exception as exc:  # noqa: BLE001 - analogs still rank without the fingerprint features\n"
     "            print('[analog] fpnet logits unavailable:', repr(exc))\n"
     "            try:      # EXP031 v2: once more without the GPU (this process may hold it)\n"
     "                _ag_cvd = os.environ.get('CUDA_VISIBLE_DEVICES')\n"
     "                os.environ['CUDA_VISIBLE_DEVICES'] = ''\n"
     "                try:\n"
     "                    logits, bits = _analog_logits(dst, work)\n"
     "                finally:\n"
     "                    if _ag_cvd is None:\n"
     "                        os.environ.pop('CUDA_VISIBLE_DEVICES', None)\n"
     "                    else:\n"
     "                        os.environ['CUDA_VISIBLE_DEVICES'] = _ag_cvd\n"
     "                globals()['_ag_fp_retry'] = 'second try without the GPU: %d molecules (first: %s)' % (len(logits), repr(exc)[:160])\n"
     "            except Exception as exc2:  # noqa: BLE001\n"
     "                logits, bits = {}, None\n"
     "                globals()['_ag_fp_retry'] = 'second try failed: %s (first: %s)' % (repr(exc2)[:160], repr(exc)[:160])\n"
     "                print('[analog] fpnet logits unavailable without the GPU too:', repr(exc2))\n"),
)
V2_HEAD = '''def _ag_rss():      # EXP031 v2: this process's memory in GB, in /proc's order: [high-water mark, resident now]
    try:
        return [round(int(l.split()[1]) / 1048576.0, 2) for l in open('/proc/self/status') if l.startswith(('VmRSS:', 'VmHWM:'))]
    except Exception:
        return None
if _ag_go:      # EXP031 v2: the prebuilt library, hash-checked
    try:
        _ag_ld = sorted({str(p.parent) for p in Path(INPUT).rglob('analog_lib.npz')})
        assert len(_ag_ld) == 1, 'EXP031 AGR: the prebuilt library was found %%d times' %% len(_ag_ld)
        for _ag_n, (_ag_size, _ag_sha) in sorted(%(lib_files)r.items()):
            _ag_h = _ag_hl.sha256()
            with open(Path(_ag_ld[0]) / _ag_n, 'rb') as _ag_fh:
                while True:
                    _ag_blk = _ag_fh.read(1 << 24)
                    if not _ag_blk:
                        break
                    _ag_h.update(_ag_blk)
            if _ag_h.hexdigest() != _ag_sha:
                raise RuntimeError('EXP031 AGR: hash differs for ' + _ag_n)
        _AGR_LIB_PREFIX = str(Path(_ag_ld[0]) / 'analog_lib')
        import gc as _ag_gc
        _ag_gc.collect()
        try:      # the fingerprint subprocess needs GPU memory this process may hold cached (the tier's scorers ran here)
            import torch as _ag_torch
            if _ag_torch.cuda.is_available():
                _ag_torch.cuda.empty_cache()
        except Exception as _ag_e:
            EXP031_AGR['gpu_cache_note'] = repr(_ag_e)[:200]
        globals().pop('_ag_fp_retry', None)
        EXP031_AGR['rss_gb_before'] = _ag_rss()
    except Exception as _ag_e:
        _ag_go = False
        EXP031_AGR['status'] = 'not applied: the list is kept (' + repr(_ag_e)[:400] + ')'
'''
TEST_FAIL = '''_ag_go = False      # LOCAL TEST BUILD ONLY (never pushed): a forced failure of our checks, to show the loud form end to end on the replay
EXP031_AGR['status'] = 'not applied: forced (local test build)'
'''
V2_TAIL = '''

# ----- ours (v2): memory after the step -----
EXP031_AGR['rss_gb_after'] = _ag_rss()
EXP031_AGR['fingerprint_retry'] = globals().get('_ag_fp_retry')
json.dump(EXP031_AGR, open(Path(ROOT) / 'exp031_agr_receipt.json', 'w'), indent=2, sort_keys=True, default=str)
'''
# The loud form (a diagnostic build, not a candidate for a pick): a step that did not act must not pass for a neutral one. The outcome is written into the lists,
# where the score and the recorded output size show it:
#   acted, some list changed        the lists as they are                                  (the real reading)
#   acted, no list changed          three lists of four kept, 'C' in every fourth          (about 3/4 of the base score)
#   acted without fingerprints      every eighth list kept                                 (about 1/8; the ranker ran without its four fingerprint features)
#   our checks before it failed     every second list kept                                 (about 1/2)
#   the agreement did not finish    every fourth list kept                                 (about 1/4)
#   the channel did not finish      every list 'C'                                         (.000)
# Nothing in it raises.
LOUD_KEEP = {"unchanged": (4, False), "head": (2, True), "agreement": (4, True), "nologits": (8, True), "channel": (1, False)}      # (modulus, keep where index %% modulus == 0; else keep where != 0)
LOUD_TAIL = '''

# ----- ours: LOUD form (diagnostic build): the step's outcome is written into the lists (see agr_port.py) -----
try:
    _ag_au = globals().get('_ag_audit')
    if str(EXP031_AGR.get('status')) == 'applied':
        _ag_code = 'nologits' if not (_ag_au or {}).get('logits') else ('acted' if (EXP031_AGR.get('lists') or {}).get('changed', 0) > 0 else 'unchanged')
    else:
        _ag_code = 'head' if not _ag_go else ('channel' if not isinstance(_ag_au, dict) else 'agreement')
    EXP031_AGR['loud'] = _ag_code
    if _ag_code != 'acted':
        _ag_mod, _ag_eq = %(loud_keep)r[_ag_code]
        _ag_s = pd.read_csv(Path(ROOT) / 'submission.csv', dtype=str, keep_default_na=False)
        _ag_s['smiles'] = [s if ((i %% _ag_mod == 0) == _ag_eq and _ag_mod > 1) else 'C' for i, s in enumerate(_ag_s.smiles)]
        _ag_s.to_csv(Path(ROOT) / 'submission.csv.agr_tmp', index=False)
        os.replace(Path(ROOT) / 'submission.csv.agr_tmp', Path(ROOT) / 'submission.csv')
        EXP031_AGR['loud_kept'] = int((_ag_s.smiles != 'C').sum())
except Exception as _ag_e:
    EXP031_AGR['loud_error'] = repr(_ag_e)[:200]
json.dump(EXP031_AGR, open(Path(ROOT) / 'exp031_agr_receipt.json', 'w'), indent=2, sort_keys=True, default=str)
print('EXP031 AGR receipt', json.dumps(EXP031_AGR, default=str)[:2000], flush=True)
'''
# the probe in v2: a molecule the channel did not reach (budget, error) reads 'C' instead of stopping the probe; the receipt carries the memory
EDITS_PROBE_TAIL_V2 = (
    ("    assert ANALOG_MODE == 'dump' and not AGREE_ON and not _ag_audit.get('budget') and not _ag_audit.get('error'), 'EXP031 AGR probe: the channel did not reach every molecule'\n",
     "    assert ANALOG_MODE == 'dump' and not AGREE_ON      # EXP031 v2: a molecule the channel did not reach (budget, error) reads 'C'\n"),
    ("finally:\n    EXP031_AGR['seconds'] = round(time.time() - _ag_t0, 1)\n",
     "finally:\n    EXP031_AGR['rss_gb_after'] = _ag_rss()\n    EXP031_AGR['fingerprint_retry'] = globals().get('_ag_fp_retry')\n    EXP031_AGR['seconds'] = round(time.time() - _ag_t0, 1)\n"),
)

# Declared edits of the public analog cell (everything else verbatim, up to its ENGINE-SUPPORT section, which the source switches off and we leave out):
EDITS_ANALOG = (
    # the switch follows our checks (pins, tier acted, session clock)
    ("ANALOG_ON = True\n", "ANALOG_ON = bool(globals().get('_ag_go'))      # EXP031: on only when our checks above passed\n"),
    # only the molecules whose list the tier changed: the agreement cell touches no other (in mode 'dump' the channel changes no list)
    ("    test = pd.read_parquet(COMP / 'test.parquet')\n",
     "    sub = sub[sub.molecule_id.astype(str).isin(_AGR_ONLY)]      # EXP031: only the molecules whose list the tier changed\n"
     "    test = pd.read_parquet(COMP / 'test.parquet')\n"),
    # a molecule with a direct library match is skipped by the agreement cell (same threshold): its neighbours are not searched; and the session budget
    ("            dm, _ = ac.direct_match(lib, q)\n            nb = ac.neighbours(lib, q)\n",
     "            dm, _ = ac.direct_match(lib, q)\n"
     "            if dm >= ANALOG_DIRECT_TAU or time.time() - t0 > _AGR_BUDGET_S:      # EXP031: the agreement keeps this molecule's list (direct match; or our budget is used up)\n"
     "                audit['direct' if dm >= ANALOG_DIRECT_TAU else 'budget'] += 1\n"
     "                dumped[mid] = dict(direct=float(max(dm, ANALOG_DIRECT_TAU)), cands={})\n"
     "                new.append(smis)\n"
     "                continue\n"
     "            nb = ac.neighbours(lib, q)\n"),
    # the channel's own counts go into our receipt
    ("        print(f'[analog] dumped candidates for {len(dumped)} molecules in {time.time() - t0:.0f}s')\n",
     "        print(f'[analog] dumped candidates for {len(dumped)} molecules in {time.time() - t0:.0f}s')\n"
     "        globals()['_ag_audit'] = dict(audit, rows=len(rows), seconds=round(time.time() - t0, 1), library_spectra=int(len(lib.prec)), logits=len(logits))\n"),
)
EDITS_AGREE = (
    ("AGREE_ON = True\n", "AGREE_ON = bool(globals().get('_ag_go'))      # EXP031: on only when our checks above passed\n"),
    ("AGREE_W = 0.5\n", "AGREE_W = %(w)r\n"),
    ("    print('[agree]', dict(audit), flush=True)\n", "    print('[agree]', dict(audit), flush=True)\n    globals()['_ag_agree'] = dict(audit)\n"),
)

EDITS_ANALOG_PROBE = (
    ("                dumped[mid] = dict(direct=float(dm), cands={k: float(p) for k, p in zip(top.ik14, top.pred)})\n",
     "                dumped[mid] = dict(direct=float(dm), cands={k: float(p) for k, p in zip(top.ik14, top.pred)})\n"
     "                dumped[mid]['top'] = [[str(k), str(s), float(p)] for k, s, p in zip(top.ik14[:25], top.smiles[:25], top.pred[:25])]      # EXP031 probe: the first candidates' structures\n"),
)
EDITS_AGREE_PROBE = (
    ("AGREE_ON = True\n", "AGREE_ON = False      # EXP031 probe: no agreement; the probe below replaces the list\n"),
)
PROBE_HEAD = '''if _ag_go:
    _AGR_ONLY = {str(m) for m in _ag_c}      # EXP031 probe: the channel runs for every molecule
'''
PROBE_TAIL = '''

# ----- ours: PROBE 'top1new' (not a candidate for a pick): the channel's best structure that the list does not hold, alone; 'C' for every other molecule -----
EXP031_AGR['probe'] = 'top1new'
try:
    assert _ag_go, EXP031_AGR['status']
    _ag_audit = globals().get('_ag_audit')      # set by the channel's cell when it finishes
    assert isinstance(_ag_audit, dict), 'EXP031 AGR: the channel did not finish'
    assert ANALOG_MODE == 'dump' and not AGREE_ON and not _ag_audit.get('budget') and not _ag_audit.get('error'), 'EXP031 AGR probe: the channel did not reach every molecule'
    _ag_a = json.load(open(Path(ROOT) / 'analog_cands.json', encoding='utf-8'))
    import analog_core as _ag_ac      # the pinned module, from the folder the public function put on the path
    _ag_new, _ag_kept = [], {}
    for _ag_m, _ag_l in _ag_c.items():
        _ag_v, _ag_pick = _ag_a.get(str(_ag_m)), None
        if _ag_v and _ag_v.get('top') and _ag_v['direct'] < ANALOG_DIRECT_TAU:
            _ag_have = {_ag_ac.ik14(s) for s in _ag_l.split(';')[:25] if s}
            _ag_pick = next(((i, t) for i, t in enumerate(_ag_v['top']) if t[0] not in _ag_have), None)
        if _ag_pick is not None:
            assert _ag_pick[1][1] and ';' not in _ag_pick[1][1]
            _ag_kept[str(_ag_m)] = {'key': _ag_pick[1][0], 'pred': round(float(_ag_pick[1][2]), 4), 'place': _ag_pick[0] + 1}
            _ag_new.append(_ag_pick[1][1])
        else:
            _ag_new.append('C')
    pd.DataFrame({'molecule_id': list(_ag_c), 'smiles': list(_ag_c.values())}).to_csv(Path(ROOT) / 'submission_before_agr_probe.csv', index=False)
    pd.DataFrame({'molecule_id': list(_ag_c), 'smiles': _ag_new}).to_csv(Path(ROOT) / 'submission.csv.agr_tmp', index=False)
    os.replace(Path(ROOT) / 'submission.csv.agr_tmp', Path(ROOT) / 'submission.csv')
    EXP031_AGR.update({'channel': _ag_audit, 'channel_molecules': len(_ag_a), 'with_candidates': sum(1 for v in _ag_a.values() if v['cands']),
                       'direct': sum(1 for v in _ag_a.values() if v['direct'] >= ANALOG_DIRECT_TAU), 'kept': _ag_kept, 'status': 'applied'})
finally:
    EXP031_AGR['seconds'] = round(time.time() - _ag_t0, 1)
    json.dump(EXP031_AGR, open(Path(ROOT) / 'exp031_agr_receipt.json', 'w'), indent=2, sort_keys=True, default=str)
    print('EXP031 AGR receipt', json.dumps(EXP031_AGR, default=str)[:2000], flush=True)
'''

HEAD = '''

# ===== EXP031 AGR: the public analog channel and its agreement with the tier =====
# Cells %(i_analog)d and %(i_agree)d of the public notebook %(source)s (notebook sha256 %(nb)s; cell sha256
# %(c_analog)s and %(c_agree)s; origin %(origin)s), verbatim except the edits marked 'EXP031'; the channel's five
# files are a pinned private copy of the ones packed in that notebook's cell %(i_files)d (same sha256). Ours: the checks before, the receipt after. Any error keeps the list.
_ag_t0 = time.time()
EXP031_AGR = {'status': 'not run', 'cfg': %(cfg)r, 'rule_source': %(source)r, 'analog_cell_sha256': %(c_analog)r, 'agree_cell_sha256': %(c_agree)r}
_ag_go = False
try:
    import hashlib as _ag_hl
    _ag_dirs = sorted({str(p.parent) for p in Path(INPUT).rglob('analog_ranker3.txt')})
    assert len(_ag_dirs) == 1, 'EXP031 AGR: the analog files were found %%d times' %% len(_ag_dirs)
    _v66ag_input = Path(_ag_dirs[0])
    assert sorted(p.name for p in _v66ag_input.iterdir() if p.is_file()) == sorted(%(files)r), 'EXP031 AGR: unexpected file set'
    for _ag_n, (_ag_size, _ag_sha) in sorted(%(files)r.items()):
        if _ag_hl.sha256((_v66ag_input / _ag_n).read_bytes()).hexdigest() != _ag_sha:
            raise RuntimeError('EXP031 AGR: hash differs for ' + _ag_n)
    assert (Path(ROOT) / 'submission_before_vt.csv').is_file() and (Path(ROOT) / 'vt_lists.json').is_file(), 'EXP031 AGR: the tier did not act'
    _ag_b = dict(pd.read_csv(Path(ROOT) / 'submission_before_vt.csv', dtype=str, keep_default_na=False).values)
    _ag_c = dict(pd.read_csv(Path(ROOT) / 'submission.csv', dtype=str, keep_default_na=False).values)
    assert list(_ag_b) == list(_ag_c) and len(_ag_c) > 0
    _AGR_ONLY = {str(m) for m in _ag_c if _ag_b[m] != _ag_c[m]}
    _AGR_BUDGET_S = float(EXP031_AGR['cfg']['budget_s'])
    EXP031_AGR.update({'molecules': len(_ag_c), 'tier_changed': len(_AGR_ONLY), 'session_h_at_start': round((time.time() - NB_T0) / 3600, 2)})
    if (time.time() - NB_T0) > EXP031_AGR['cfg']['session_limit_s']:
        raise RuntimeError('EXP031 AGR: session clock')
    for _ag_f in ('analog_cands.json', 'submission_before_agree.csv'):      # nothing of an earlier pass may be read as this one's
        if (Path(ROOT) / _ag_f).exists():
            os.remove(Path(ROOT) / _ag_f)
    globals().pop('_ag_audit', None); globals().pop('_ag_agree', None)
    _ag_go = True
except Exception as _ag_e:
    EXP031_AGR['status'] = 'not applied: the list is kept (' + repr(_ag_e)[:400] + ')'

# ----- public cell %(i_analog)d (the channel; mode 'dump') -----
'''

MID = '''

# ----- public cell %(i_agree)d (the agreement) -----
'''

TAIL = '''

# ----- ours: the receipt -----
try:
    if _ag_go:
        assert ANALOG_MODE == 'dump' and ANALOG_DIRECT_TAU == AGREE_DIRECT_TAU and not AGREE_TOWER and not AGREE_VARIANTS
        _ag_audit, _ag_agree = globals().get('_ag_audit'), globals().get('_ag_agree')      # set by the two cells above when they finish
        assert isinstance(_ag_audit, dict), 'EXP031 AGR: the channel did not finish'
        assert isinstance(_ag_agree, dict) and (Path(ROOT) / 'submission_before_agree.csv').is_file(), 'EXP031 AGR: the agreement did not finish'
        _ag_a = json.load(open(Path(ROOT) / 'analog_cands.json', encoding='utf-8'))
        _ag_x = pd.read_csv(Path(ROOT) / 'submission_before_agree.csv', dtype=str, keep_default_na=False)
        _ag_y = pd.read_csv(Path(ROOT) / 'submission.csv', dtype=str, keep_default_na=False)
        assert list(_ag_y.columns) == ['molecule_id', 'smiles'] and list(_ag_x.molecule_id) == list(_ag_y.molecule_id) == list(_ag_c)
        assert list(_ag_x.smiles) == list(_ag_c.values()), 'EXP031 AGR: the list changed between the tier and the agreement'
        _ag_n = {'changed': 0, 'rank1': 0, 'rank2': 0}
        for _ag_m, _ag_p, _ag_q in zip(_ag_x.molecule_id, _ag_x.smiles, _ag_y.smiles):
            _ag_lp, _ag_lq = _ag_p.split(';'), _ag_q.split(';')
            assert 1 <= len(_ag_lq) <= 25 and all(_ag_lq) and (_ag_lp == _ag_lq or str(_ag_m) in _AGR_ONLY), 'EXP031 AGR: an unexpected list'
            _ag_n['changed'] += int(_ag_lp != _ag_lq); _ag_n['rank1'] += int(_ag_lp[0] != _ag_lq[0]); _ag_n['rank2'] += int(_ag_lp[:2] != _ag_lq[:2])
        assert _ag_n['changed'] == _ag_agree.get('changed', 0)
        EXP031_AGR.update({'channel': _ag_audit, 'channel_molecules': len(_ag_a), 'with_candidates': sum(1 for v in _ag_a.values() if v['cands']),
                           'agreement': _ag_agree, 'lists': _ag_n, 'status': 'applied'})
except Exception as _ag_e:
    try:        # the agreement writes the list in one step; if anything failed after it, the list from before it goes back
        _ag_bk = Path(ROOT) / 'submission_before_agree.csv'
        if _ag_bk.is_file() and _ag_bk.read_bytes() != (Path(ROOT) / 'submission.csv').read_bytes():
            os.replace(_ag_bk, Path(ROOT) / 'submission.csv')
    except Exception as _ag_e2:
        EXP031_AGR['restore_error'] = repr(_ag_e2)[:200]
    EXP031_AGR['status'] = 'not applied: the list is kept (' + repr(_ag_e)[:400] + ')'
EXP031_AGR['seconds'] = round(time.time() - _ag_t0, 1)
json.dump(EXP031_AGR, open(Path(ROOT) / 'exp031_agr_receipt.json', 'w'), indent=2, sort_keys=True, default=str)
print('EXP031 AGR receipt', json.dumps(EXP031_AGR, default=str)[:2000], flush=True)
'''


# ---- variants of the step that acts (12-05, after N2VEA2LDFM2 .522) ---------------------------------------------------------------------------------------
# parents: the channel keeps the 8 best parent structures of a molecule (`analog_core.TOP_NEIGHBOURS`). Measured on 250 host-instrument natural products with the
#   structure masked (agr_parent_ceiling.py): parents 9 to 32 generate the structure for 11 more (4.4 %), and the public ranker then puts it first for 111
#   against 97. With the option the cut is 32 (three times the candidates per molecule, so the budget is the caller's to raise).
# tower: the public agreement cell's own switch `AGREE_TOWER` (off in the .517 / .520 / .521 notebooks, on in kozykappa's .522): the bonus also goes to the
#   pipeline's own answers the channel proposes, which makes them harder for a tier candidate to displace.
EDITS_ANALOG_PARENTS = (
    ("    import analog_core as ac\n    import lightgbm as lgb\n",
     "    import analog_core as ac\n    import lightgbm as lgb\n    ac.TOP_NEIGHBOURS = %(parents)d      # EXP031: parents kept per molecule (the public value is 8)\n"),
)
EDITS_AGREE_TOWER = (
    ("AGREE_TOWER = False             # also give the bonus to the pipeline's own answers (tower) the analog channel proposes\n",
     "AGREE_TOWER = True              # EXP031 option tower (the public cell's own switch): also give the bonus to the pipeline's own answers (tower) the analog channel proposes\n"),
)
EDITS_TAIL_TOWER = (
    ("        assert ANALOG_MODE == 'dump' and ANALOG_DIRECT_TAU == AGREE_DIRECT_TAU and not AGREE_TOWER and not AGREE_VARIANTS\n",
     "        assert ANALOG_MODE == 'dump' and ANALOG_DIRECT_TAU == AGREE_DIRECT_TAU and AGREE_TOWER and not AGREE_VARIANTS\n"),
)

# ---- AN2 (12-04): the public analog rank-2 insert --------------------------------------------------------------------------------------------------------------
# Cell 36 of koushikrudra/lb-0-521-casmi-overlay-gli ("N34-A"; the .520 notebook + this cell reads .521): the channel's best structure goes to rank 2 for the
# molecules without a direct library match whose ranker score is at least -.5, the upper half of those by score; rank 1 is never replaced; at most one structure
# per list. In the public notebook it sits after the overlay and before the forward re-rank; here its text goes at the end of the documentation cell (doc_port
# option an2), which is the same place. The tier cell's channel writes the first five candidates' structures for it (vtier option agr.an2, v2 only), as the
# public notebook's own edit of the channel cell does. The public cell's last lines (it acts only in the scoring rerun; a commit is a dry run) are replaced by
# our call, which always acts: the replay is its real behaviour. On our 48 replay molecules one molecule passes the score floor, so at the public thresholds
# the rule inserts nothing there; a local test build with the thresholds opened shows the path.
AN2_SRC = D31 / "public_1203b/koushikrudra__lb-0-521-casmi-overlay-gli/lb-0-521-casmi-overlay-gli.ipynb"
AN2_SRC_SHA = "35996eb7b49110b3516f6f1819933074bd963af0ca3c30ae1210c7552f86c4cf"
AN2_CELL = (36, "673aa0640b05b4f875a549841bc6281340082ac791cb256036adc7974c96caee")
AN2_SOURCE = "koushikrudra/lb-0-521-casmi-overlay-gli"
AN2_MARK = "# ===== EXP031 AN2: the public analog rank-2 insert ====="
AN2_CFG = {"direct_tau": 0.80, "min_pred": -0.5, "top_share": 0.5, "slot": 2}      # the public cell's constants
EDITS_ANALOG_AN2 = (
    ("                dumped[mid] = dict(direct=float(dm), cands={k: float(p) for k, p in zip(top.ik14, top.pred)})\n",
     "                dumped[mid] = dict(direct=float(dm), cands={k: float(p) for k, p in zip(top.ik14, top.pred)})\n"
     "                dumped[mid]['smiles'] = {str(k): str(s) for k, s in zip(top.ik14[:5], top.smiles[:5])}      # EXP031 AN2: the first candidates' structures (the public N34-A edit of this cell)\n"),
)
EDITS_AN2 = (
    ("AN2_ON = True\n", "AN2_ON = bool(globals().get('_an2_go'))      # EXP031: on only when our checks above passed\n"),
    ("AN2_MIN_PRED = -0.5       # ranker-score floor for the top analog\n", "AN2_MIN_PRED = %(min_pred)r       # ranker-score floor for the top analog\n"),
    ("AN2_TOP_SHARE = 0.5       # at most this share of the eligible molecules, highest ranker score first\n",
     "AN2_TOP_SHARE = %(top_share)r       # at most this share of the eligible molecules, highest ranker score first\n"),
    ("        print('[an2] applied:', json.dumps(audit), flush=True)\n", "        print('[an2] applied:', json.dumps(audit), flush=True)\n        globals()['_an2_audit'] = dict(audit)      # EXP031: for our receipt\n"),
)
AN2_CUT = "\n\nif AN2_ON:\n"
AN2_HEAD = '''

# ===== EXP031 AN2: the public analog rank-2 insert =====
# Cell %(i)d of the public notebook %(source)s (notebook sha256 %(nb)s; cell sha256
# %(cell)s), verbatim except the edits marked 'EXP031' and its last lines (the public call acts only in the scoring rerun; ours
# always acts). It reads the candidates the analog channel wrote in the tier cell and places the channel's best structure at rank 2 of the more confident share of
# the molecules without a direct library match; rank 1 is never replaced. Ours: the checks before, the receipt after. Any error keeps the list.
_an2_t0 = time.time()
EXP031_AN2 = {'status': 'not run', 'cfg': %(cfg)r, 'rule_source': %(source)r, 'rule_cell_sha256': %(cell)r}
_an2_go = False
try:
    _an2_agr = globals().get('EXP031_AGR') or {}
    assert str(_an2_agr.get('status')) == 'applied' and not _an2_agr.get('probe') and not _an2_agr.get('loud'), 'EXP031 AN2: the analog channel did not act (' + str(_an2_agr.get('status'))[:200] + ')'
    assert (Path(ROOT) / 'analog_cands.json').is_file() and (Path(ROOT) / 'analog_src' / 'analog_core.py').is_file(), 'EXP031 AN2: the channel left no candidates'
    if (Path(ROOT) / 'submission_pre_an2.csv').exists():      # nothing of an earlier pass may be read as this one's
        os.remove(Path(ROOT) / 'submission_pre_an2.csv')
    globals().pop('_an2_audit', None)
    _an2_raw = (Path(ROOT) / 'submission.csv').read_bytes()
    _an2_before = pd.read_csv(Path(ROOT) / 'submission.csv', dtype=str, keep_default_na=False)
    assert list(_an2_before.columns) == ['molecule_id', 'smiles'] and len(_an2_before) > 0
    EXP031_AN2['session_h_at_start'] = round((time.time() - NB_T0) / 3600, 2)
    _an2_go = True
except Exception as _an2_e:
    EXP031_AN2['status'] = 'not applied: the list is kept (' + repr(_an2_e)[:400] + ')'

# ----- public cell %(i)d (the insert) -----
'''
AN2_TAIL = '''

# ----- ours: the call and the receipt -----
try:
    if _an2_go:
        assert (AN2_DIRECT_TAU, AN2_MIN_PRED, AN2_TOP_SHARE, AN2_SLOT) == (%(direct_tau)r, %(min_pred)r, %(top_share)r, %(slot)r)
        _an2(work=str(ROOT), live=True)
        _an2_audit = globals().get('_an2_audit')      # set by the public function when it has written the list
        assert isinstance(_an2_audit, dict), 'EXP031 AN2: the insert did not finish'
        _an2_after = pd.read_csv(Path(ROOT) / 'submission.csv', dtype=str, keep_default_na=False)
        assert list(_an2_after.columns) == ['molecule_id', 'smiles'] and list(_an2_after.molecule_id) == list(_an2_before.molecule_id)
        _an2_n = {'changed': 0, 'inserted': 0, 'moved': 0}
        for _an2_p, _an2_q in zip(_an2_before.smiles, _an2_after.smiles):
            if _an2_p != _an2_q:
                _an2_lp, _an2_lq = _an2_p.split(';'), _an2_q.split(';')
                assert 2 <= len(_an2_lq) <= 25 and all(_an2_lq) and len(set(_an2_lq)) == len(_an2_lq) and _an2_lq[0] == _an2_lp[0], 'EXP031 AN2: an unexpected list'
                assert [s for s in _an2_lq if s != _an2_lq[1]] == [s for s in _an2_lp if s != _an2_lq[1]][:len(_an2_lq) - 1], 'EXP031 AN2: more than one structure moved'
                _an2_n['changed'] += 1
                _an2_n['moved' if _an2_lq[1] in _an2_lp else 'inserted'] += 1
        assert _an2_n['changed'] == _an2_audit.get('changed'), 'EXP031 AN2: the audit and the lists differ'
        EXP031_AN2.update({'audit': _an2_audit, 'lists': _an2_n, 'molecules': len(_an2_before), 'status': 'applied'})
except Exception as _an2_e:
    try:        # the list from before the insert goes back, byte for byte
        if _an2_go and (Path(ROOT) / 'submission.csv').read_bytes() != _an2_raw:
            open(Path(ROOT) / 'submission.csv.an2_back', 'wb').write(_an2_raw)
            os.replace(Path(ROOT) / 'submission.csv.an2_back', Path(ROOT) / 'submission.csv')
    except Exception as _an2_e2:
        EXP031_AN2['restore_error'] = repr(_an2_e2)[:200]
    EXP031_AN2['status'] = 'not applied: the list is kept (' + repr(_an2_e)[:400] + ')'
EXP031_AN2['seconds'] = round(time.time() - _an2_t0, 1)
json.dump(EXP031_AN2, open(Path(ROOT) / 'exp031_an2_receipt.json', 'w'), indent=2, sort_keys=True, default=str)
print('EXP031 AN2 receipt', json.dumps(EXP031_AN2, default=str)[:2000], flush=True)
'''


def an2_cfg(opt=True) -> dict:
    # The insert's thresholds: the public cell's, unless a local test build opens the score floor and the share.
    cfg = dict(AN2_CFG)
    if opt is not True:
        assert isinstance(opt, dict) and set(opt) <= {"min_pred", "top_share"}, f"unknown AN2 options: {opt!r}"
        cfg.update({k: float(v) for k, v in opt.items()})
    assert -20.0 <= cfg["min_pred"] <= 5.0 and 0.0 < cfg["top_share"] <= 1.0
    return cfg


def an2_source() -> str:
    # The public insert cell, hash-checked. Read as data.
    raw = AN2_SRC.read_bytes()
    if hashlib.sha256(raw).hexdigest() != AN2_SRC_SHA:
        raise RuntimeError("pinned rank-2-insert notebook hash changed")
    text = "".join(json.loads(raw)["cells"][AN2_CELL[0]]["source"])
    if hashlib.sha256(text.encode()).hexdigest() != AN2_CELL[1]:
        raise RuntimeError("pinned rank-2-insert cell hash changed")
    return text


def an2_text(opt=True) -> str:
    # Our checks, the public insert cell with the declared edits and without its own call, our call and receipt: plain code for the end of the documentation cell.
    cfg = an2_cfg(opt)
    src = an2_source()
    assert src.count(AN2_CUT) == 1 and "_an2(live=bool(globals().get('IS_RERUN')))" in src[src.index(AN2_CUT):]
    body = _edited(src[:src.index(AN2_CUT)].rstrip() + "\n", EDITS_AN2, cfg)
    assert "AN2_DIRECT_TAU = 0.80 " in body and "AN2_SLOT = 2 " in body and "def _an2(work='/kaggle/working', live=True):" in body
    for bad in ("socket", "urllib", "requests", "os.system", "eval(", "__import__", "pickle", "subprocess"):
        assert bad not in body, f"unexpected token in the pinned cell: {bad}"
    fmt = {"i": AN2_CELL[0], "source": AN2_SOURCE, "nb": AN2_SRC_SHA, "cell": AN2_CELL[1], "cfg": cfg, **cfg}
    return AN2_HEAD % fmt + body + AN2_TAIL % fmt


def source_cells() -> dict:
    """The three public cells, hash-checked. Read as data."""
    raw = SRC.read_bytes()
    if hashlib.sha256(raw).hexdigest() != SRC_SHA:
        raise RuntimeError("pinned analog-channel notebook hash changed")
    cells = json.loads(raw)["cells"]
    out = {}
    for k, (i, sha) in CELLS.items():
        text = "".join(cells[i]["source"])
        if hashlib.sha256(text.encode()).hexdigest() != sha:
            raise RuntimeError(f"pinned analog-channel cell hash changed: {k}")
        out[k] = text
    return out


def _edited(text: str, edits, fmt=None) -> str:
    for old, new in edits:
        assert text.count(old) == 1, f"edit anchor not found exactly once: {old[:60]!r}"
        text = text.replace(old, new % fmt if fmt and "%(" in new else new)
    return text


def ranker_of(opts=None):
    """None (the public ranker file) or the name of our own ranker."""
    rk = dict(opts or {}).get("ranker")
    assert rk is None or rk in RANKERS, f"unknown ranker: {rk!r}"
    return rk


def _own_manifest(rk: str) -> dict:
    m = json.loads((RANKERS[rk] / "MANIFEST.json").read_text())
    assert m["dataset"] == "menoobedrosian/exp031-analog-" + rk and sorted(m["files"]) == sorted(FILES)
    assert all(tuple(m["files"][n]) == tuple(FILES[n]) for n in FILES if n != RANKER_FILE), "the code files of an own-ranker dataset are the pinned public ones"
    assert m["files"][RANKER_FILE][1] != FILES[RANKER_FILE][1] and m["public_ranker_file_not_in_this_dataset_sha256"] == FILES[RANKER_FILE][1]
    assert all(v == 0 for k, v in m["split_counts"].items() if k.startswith("fp_")) and m["scale_check_max_abs_error"] < 1e-6
    return m


def files_of(opts=None) -> dict:
    """The five pinned files of the build: the public set, or the same code files with our own ranker."""
    rk = ranker_of(opts)
    return dict(FILES) if rk is None else {n: tuple(v) for n, v in _own_manifest(rk)["files"].items()}


def slug_of(opts=None) -> str:
    rk = ranker_of(opts)
    return SLUG if rk is None else "menoobedrosian/exp031-analog-" + rk


def local_of(opts=None) -> Path:
    rk = ranker_of(opts)
    return LOCAL if rk is None else RANKERS[rk] / "dataset"


def cfg_of(opts=None) -> dict:
    """The step's configuration: CFG_BASE with the variant's options (OPTIONS only)."""
    opts = dict(opts or {})
    opts.pop("probe", None)                                    # the probe form: see probe_of
    assert set(opts) <= set(OPTIONS), f"unknown AGR options: {sorted(set(opts) - set(OPTIONS))}"
    cfg = {k: opts.get(k, v) for k, v in CFG_BASE.items()}
    assert 0.0 < float(cfg["w"]) <= 2.0 and 120.0 <= float(cfg["budget_s"]) <= 2400.0
    if "scope" in opts:                                        # the key exists only in a build that asks for it (the plain form's record is unchanged)
        assert opts["scope"] in SCOPES, f"unknown AGR scope: {opts['scope']!r}"
        cfg["scope"] = opts["scope"]
    if "v" in opts:                                            # v2: prebuilt library, our clock alone, memory in the receipt
        assert opts["v"] == 2 and LIB_FILES, "AGR v2 needs the prebuilt library's pins (agr_lib.py)"
        cfg["v"] = 2
    if "loud" in opts:                                         # the loud form (diagnostic build)
        assert opts["loud"] is True and cfg.get("v") == 2
        cfg["loud"] = True
    if "an2" in opts:                                          # the channel also writes its first candidates' structures, for the rank-2 insert (doc_port option an2)
        assert opts["an2"] is True and cfg.get("v") == 2 and cfg.get("scope") == "all" and "loud" not in cfg
        cfg["an2"] = True
    if "parents" in opts:                                      # the channel's parent cut
        assert opts["parents"] in (32, 64, 128) and cfg.get("v") == 2      # 128 from 12-13 (own track: 32 .515, 64 .519); 64 from 12-12 (the dose: the public 8 -> 12 and our 8 -> 32 each read +.001; the channel takes about 1 s per molecule at 8 and at 32)
        cfg["parents"] = int(opts["parents"])
    if "tower" in opts:                                        # the public agreement cell's tower switch
        assert opts["tower"] is True and cfg.get("v") == 2
        cfg["tower"] = True
    if "late" in opts:                                         # a later start limit with the same end (LATE); the keys exist only in a build that asks
        assert opts["late"] is True and cfg.get("v") == 2 and CFG_BASE["session_limit_s"] + 2400.0 == LATE["end_s"]
        cfg["session_limit_s"] = LATE["session_limit_s"]
        cfg["end_s"] = LATE["end_s"]
    if "ranker" in opts:                                       # our own ranker in place of the public file (the receipt names it)
        assert ranker_of(opts) and cfg.get("v") == 2 and not any(k in cfg for k in ("an2", "tower", "loud"))
        cfg["ranker"] = opts["ranker"]
    if "test_fail" in opts:                                    # a forced failure, for a local test build only
        assert opts["test_fail"] == "head" and cfg.get("loud")
        cfg["test_fail"] = "head"
    return cfg


def probe_of(opts=None):
    """None (a candidate build) or the name of the probe form."""
    pb = dict(opts or {}).get("probe")
    assert pb is None or pb in PROBES, f"unknown AGR probe form: {pb!r}"
    return pb


def body_text(opts=None) -> str:
    """Our checks, the two public cells with the declared edits, our receipt: plain code for the end of the tier cell."""
    cfg, probe = cfg_of(opts), probe_of(opts)
    src = source_cells()
    # the files cell is the public notebook's own packing of the five files: the same names and hashes as our pinned copy
    assert all(src["files"].count("'%s': ('%s'," % (n, h)) == 1 for n, (_s, h) in FILES.items()) and src["files"].count("': ('") == len(FILES)
    analog = src["analog"]
    assert analog.count(SUPPORT_MARK) == 1 and "SUPPORT_ON = False" in analog[analog.index(SUPPORT_MARK):]
    v2 = cfg.get("v") == 2
    analog = _edited(analog[:analog.index(SUPPORT_MARK)].rstrip() + "\n", EDITS_ANALOG + (EDITS_ANALOG_PROBE if probe else ()) + (EDITS_ANALOG_V2 if v2 else ()) + (EDITS_ANALOG_AN2 if cfg.get("an2") else ()))
    if cfg.get("parents"):
        analog = _edited(analog, EDITS_ANALOG_PARENTS, {"parents": int(cfg["parents"])})
    assert "AGREE_TOWER = False" in src["agree"]
    agree = _edited(src["agree"].rstrip() + "\n", ((EDITS_AGREE_PROBE + EDITS_AGREE[1:]) if probe else EDITS_AGREE) + (EDITS_AGREE_TOWER if cfg.get("tower") else ()), {"w": float(cfg["w"])})
    # what our call relies on is really in the pinned text
    assert "ANALOG_MODE = 'dump'" in analog and "ANALOG_DIRECT_TAU = 0.80" in analog and "AGREE_DIRECT_TAU = 0.80" in agree and ("AGREE_TOWER = True " if cfg.get("tower") else "AGREE_TOWER = False") in agree
    assert "json.dump(dumped, open(os.path.join(work, 'analog_cands.json'), 'w', encoding='utf-8'))" in analog and "AGREE_VARIANTS = ()" in agree
    assert "sub.to_csv(os.path.join(work, 'submission_before_agree.csv'), index=False)" in agree and "if ';'.join(vt_core.merge(L, d, VT_RULE)) != cur:" in agree
    for bad in ("socket", "urllib", "requests", "os.system", "eval(", "__import__", "pickle"):
        assert bad not in analog and bad not in agree, f"unexpected token in a pinned cell: {bad}"
    # one process call: the chain's fingerprint networks on the test spectra (analog_fpnet.py of the pinned files)
    assert analog.count("subprocess.") == 1 and "subprocess.run([sys.executable, os.path.join(dst, 'analog_fpnet.py')" in analog and "Popen" not in analog and "subprocess" not in agree
    fmt = {"i_files": CELLS["files"][0], "i_analog": CELLS["analog"][0], "i_agree": CELLS["agree"][0], "source": SOURCE, "origin": ORIGIN, "nb": SRC_SHA,
           "c_analog": CELLS["analog"][1], "c_agree": CELLS["agree"][1], "cfg": cfg, "files": {k: tuple(v) for k, v in sorted(files_of(opts).items())},
           "lib_files": {k: tuple(v) for k, v in sorted(LIB_FILES.items())}, "loud_keep": LOUD_KEEP}
    head = HEAD % fmt
    if cfg.get("ranker"):                                      # two comment lines after the first line: which ranker the mounted folder holds
        assert head.count(MARK + "\n") == 1 and not probe
        _i = head.index(MARK + "\n") + len(MARK) + 1
        head = head[:_i] + RANKER_NOTE % {"ranker": cfg["ranker"], "ranker_sha": files_of(opts)[RANKER_FILE][1]} + head[_i:]
    if "end_s" in cfg:                                         # option late: two lines after our session-clock check
        assert head.count(LATE_OLD) == 1 and "_AGR_BUDGET_S = float(EXP031_AGR['cfg']['budget_s'])" in head[:head.index(LATE_OLD)] and not probe
        head = head.replace(LATE_OLD, LATE_NEW)
    if probe:
        assert "scope" not in cfg and "loud" not in cfg and "an2" not in cfg and "tower" not in cfg, "the probe form has its own scope (every molecule) and its own outcome"
        return head + PROBE_HEAD + (V2_HEAD % fmt if v2 else "") + analog + MID % fmt + agree + (_edited(PROBE_TAIL, EDITS_PROBE_TAIL_V2) if v2 else PROBE_TAIL)
    return (head + (ALL_HEAD if cfg.get("scope") == "all" else "") + (V2_HEAD % fmt if v2 else "") + (TEST_FAIL if cfg.get("test_fail") else "") + analog + MID % fmt + agree
            + (_edited(TAIL, EDITS_TAIL_TOWER) if cfg.get("tower") else TAIL)
            + (V2_TAIL if v2 else "") + (LOUD_TAIL % fmt if cfg.get("loud") else ""))


def lib_pins_ok(root: Path) -> bool:
    """v2: the local copy of the prebuilt library is the pinned three files, and the replay root holds them once."""
    if not LIB_FILES:
        return False
    for n, (size, sha) in LIB_FILES.items():
        p = LIB_LOCAL / n
        if not p.is_file() or p.stat().st_size != size:
            return False
    hits = sorted(Path(root).rglob("analog_lib.npz"))
    if len(hits) != 1:
        return False
    for n, (size, sha) in LIB_FILES.items():
        p = hits[0].parent / n
        if not p.is_file() or p.stat().st_size != size:
            return False
        h = hashlib.sha256()
        with open(p, "rb") as f:
            for blk in iter(lambda: f.read(1 << 24), b""):
                h.update(blk)
        if h.hexdigest() != sha:
            return False
    return True


def record_extra(opts=None) -> dict:
    """What a v2 build adds to the package record."""
    if cfg_of(opts).get("v") != 2:
        return {}
    return {"lib": {"dataset": LIB_SLUG, "files": {k: list(v) for k, v in sorted(LIB_FILES.items())}}}


def local_pins_ok(root: Path, opts=None) -> bool:
    """The local copy of the dataset is the pinned five files, and the replay root holds them once (plus the chain's files the channel reads)."""
    FILES, LOCAL = files_of(opts), local_of(opts)          # the build's own set (the public files, or the code files with our ranker)
    for n, (size, sha) in FILES.items():
        p = LOCAL / n
        if not p.is_file() or p.stat().st_size != size or hashlib.sha256(p.read_bytes()).hexdigest() != sha:
            return False
    root = Path(root)
    hits = sorted(root.rglob("analog_ranker3.txt"))
    if len(hits) != 1 or sorted(p.name for p in hits[0].parent.iterdir() if p.is_file()) != sorted(FILES):
        return False
    if any(hashlib.sha256((hits[0].parent / n).read_bytes()).hexdigest() != sha for n, (_s, sha) in FILES.items()):
        return False
    return all(len(sorted(root.rglob(rel))) == 1 for rel in CHAIN_FILES)
