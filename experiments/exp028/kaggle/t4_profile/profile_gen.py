# EXP028 A6b follow-up: where do the 27 s per (spectrum, hypothesis) run go on a T4? decoder forward steps fp32 vs fp16, conditioners, SAFE decode, RDKit post-processing.
import ctypes, glob, json, os, sys, tarfile, time
t00 = time.time()
IN = os.environ.get('EXP028_INPUT', '/kaggle/input'); OUT = os.environ.get('EXP028_OUT', '/kaggle/working'); DEV = os.environ.get('EXP028_DEVICE', 'cuda'); os.makedirs(OUT, exist_ok=True)
A = sorted(set(p for p in glob.glob(f'{IN}/**/exp028-gen-assets', recursive=True) if os.path.isdir(p)), key=len)[0]
T = os.environ.get('EXP028_TMP', '/tmp/exp028'); os.makedirs(T, exist_ok=True)
for name in ('code.tar.bin', 'vendor_site.tar.bin', 'hf_hub.tar.bin', 'extra_lib.tar.bin'):
    with tarfile.open(os.path.join(A, name)) as tf: tf.extractall(T)
sys.path[:0] = [f'{T}/vendor_site', f'{T}/code/frigid_src', f'{T}/code/exp028/prep', f'{T}/code/exp028/gen', f'{T}/code']
os.environ.update(HF_HOME=f'{T}/hf_hub', HF_HUB_CACHE=f'{T}/hf_hub', HF_HUB_OFFLINE='1', TOKENIZERS_PARALLELISM='false')
for lib in ('libXau.so.6', 'libXdmcp.so.6', 'libxcb.so.1', 'libX11.so.6', 'libXext.so.6', 'libXrender.so.1'):
    try: ctypes.CDLL(lib, mode=ctypes.RTLD_GLOBAL)
    except OSError:
        try: ctypes.CDLL(f'{T}/extra_lib/{lib}', mode=ctypes.RTLD_GLOBAL)
        except OSError: pass
import numpy as np, pandas as pd, torch
import gen_lib as G
from dlm.utils.utils_chem import safe_to_smiles
res = {'torch': torch.__version__, 'gpu': torch.cuda.get_device_name(0) if torch.cuda.is_available() else None, 'cpus': os.cpu_count()}
gen = G.Generator(f'{A}/weights/mist_msg.pt', f'{A}/weights/dlm_inference.ckpt', f'{A}/weights/ngb_msgtrain.joblib', 0.187, device=DEV, enc_kw=G.RELEASED_ENC_KW)
pt = pd.read_parquet(f'{A}/testdata/proxy_test.parquet'); hy = json.load(open(f'{A}/testdata/proxy_hyp.json'))
mid = [m for m in dict.fromkeys(pt.molecule_id) if hy[m]['hyps']][0]; form = hy[mid]['hyps'][0]['formula']
r = pt[pt.molecule_id == mid].iloc[0]
item = gen.spectrum_item(form, np.asarray(r.ms2_mzs, float), np.asarray(r.ms2_normalized_intensities, float), r.precursor_mz, r.adduct, r.instrument_type)
fp = gen.predict_fp([item])[0]; fpb = (fp >= 0.187).astype(np.float32)
res.update(molecule=mid, formula=form, fp_on_bits=int(fpb.sum()))
S = gen.sampler; M = S.model
def sync():
    if DEV == 'cuda': torch.cuda.synchronize()
def timeit(fn, n=5):
    fn(); sync(); t = time.time()
    for _ in range(n): fn()
    sync(); return (time.time() - t) / n
# one batch of 16 exactly as generate_with_formula_filter builds it
target_lengths = [60] * 16
x = torch.hstack([torch.full((1, 1), M.bos_index), torch.full((1, 1), M.eos_index)])
x = S._insert_mask(x, 16, min_add_len=2, target_lengths=target_lengths).to(M.device)
am = x != S.pad_index
fpt = S._prepare_fingerprint_batch(fpb, 16); fm = torch.ones(16, device=fpt.device)
res['seq_len'] = int(x.shape[1]); res['num_steps'] = int(max(S.mdlm.get_num_steps_confidence(x), 2))
for prec in ('fp32', 'fp16'):
    G.enable_fp16(prec == 'fp16')
    out = {}
    with torch.no_grad():
        out['forward_step_s'] = timeit(lambda: M(x, am, formula=[form] * 16, fingerprint=fpt, fingerprint_mask=fm))
        out['generate_batch_s'] = timeit(lambda: S.unified_conditioned_generation(formula=form, fingerprint=fpb, num_samples=16, softmax_temp=1.0, randomness=10.0, target_lengths=target_lengths, min_add_len=2), n=2)
    out['n_decoded_batch'] = len(S.unified_conditioned_generation(formula=form, fingerprint=fpb, num_samples=16, softmax_temp=1.0, randomness=10.0, target_lengths=target_lengths, min_add_len=2))
    res[prec] = out
G.enable_fp16(False)
# decode + post-processing cost of 16 samples
with torch.no_grad():
    xs = S.unified_conditioned_generation(formula=form, fingerprint=fpb, num_samples=16, softmax_temp=1.0, randomness=10.0, target_lengths=target_lengths, min_add_len=2)
res['n_decoded'] = len(xs)
from rdkit import Chem
t = time.time()
for s in xs:
    m = Chem.MolFromSmiles(s)
    if m is not None:
        Chem.MolToInchiKey(m); G.formula_of(s)
res['rdkit_post_16_s'] = time.time() - t
toks = M.tokenizer.batch_decode(x, skip_special_tokens=True)
t = time.time(); [safe_to_smiles(s, fix=True) for s in toks]; res['safe_decode_16_s'] = time.time() - t
res['total_s'] = time.time() - t00
json.dump(res, open(f'{OUT}/profile.json', 'w'), indent=1); print(json.dumps(res, indent=1))
