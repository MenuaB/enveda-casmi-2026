"""B2: public-recipe-style spectrum -> multi-fingerprint network (FPNet style), retrained per (regime, fold).

Input: 1-Da fragment bins (50-1250) + 1-Da neutral-loss bins (0-600) of sqrt-intensities + metadata (polarity, adduct one-hot,
collision energy, instrument one-hot, neutral mass). Output: ECFP4(2048) + FCFP4(1024) + MACCS(167) bit logits, BCE.
Candidate score = log-likelihood of the candidate's fingerprint under the mean-over-spectra logits.
"""
from __future__ import annotations
import os, json, time
import numpy as np
from numba import njit
from . import paths
from rdkit import RDLogger; RDLogger.DisableLog("rdApp.*")
from .adducts import LEGACY_TEST_LIKE_V12 as TEST_LIKE  # frozen v1.2 feature layout (the v1.3 TEST_LIKE has other members)

NFRAG, NLOSS, FRAG0 = 1200, 600, 50.0
META_ADDUCTS = TEST_LIKE + ["other"]
INSTR = ["timsTOF", "Orbitrap", "QTOF", "QqQ", "IonTrap", "other"]
NMETA = 1 + len(META_ADDUCTS) + 2 + len(INSTR) + 1
NIN = NFRAG + NLOSS + NMETA
FP_DIM = 2048 + 1024 + 167

@njit(cache=True)
def _bin_one(mz, it, prec, out_idx, out_val):
    n = 0
    for k in range(len(mz)):
        b = int(mz[k] - FRAG0)
        if 0 <= b < NFRAG:
            out_idx[n] = b; out_val[n] = np.sqrt(it[k]); n += 1
        l = int(prec - mz[k])
        if 0 <= l < NLOSS and prec - mz[k] > 0.5:
            out_idx[n] = NFRAG + l; out_val[n] = np.sqrt(it[k]); n += 1
    return n

def bin_spectrum(mz, it, prec):
    tmp_i = np.zeros(2 * len(mz) + 2, dtype=np.int64); tmp_v = np.zeros(2 * len(mz) + 2, dtype=np.float32)
    n = _bin_one(np.asarray(mz, dtype=np.float64), np.asarray(it, dtype=np.float64), float(prec), tmp_i, tmp_v)
    d = {}
    for j in range(n):
        if tmp_v[j] > d.get(tmp_i[j], 0.0): d[tmp_i[j]] = tmp_v[j]
    ks = sorted(d)
    return np.array(ks, dtype=np.int32), np.array([d[k] for k in ks], dtype=np.float16)

def meta_vec(pol, adduct, ce, inst, neutral):
    m = np.zeros(NMETA, dtype=np.float32); c = 0
    m[c] = float(pol > 0); c += 1
    m[c + (META_ADDUCTS.index(adduct) if adduct in TEST_LIKE else len(META_ADDUCTS) - 1)] = 1; c += len(META_ADDUCTS)
    m[c] = 0.0 if np.isnan(ce) else min(ce, 200.0) / 100.0; m[c + 1] = float(np.isnan(ce)); c += 2
    m[c + (INSTR.index(inst) if inst in INSTR else len(INSTR) - 1)] = 1; c += len(INSTR)
    m[c] = (neutral if not np.isnan(neutral) else 400.0) / 1000.0
    return m

def featurize(P, idx, adducts, polarity, ce, inst, neutral):
    """CSR of binned features for packed spectra `idx` + dense meta (float32 [n, NMETA])."""
    indptr = [0]; ind = []; val = []; prec = P.meta["precursor_mz"].to_numpy()
    meta = np.zeros((len(idx), NMETA), dtype=np.float32)
    for r, i in enumerate(idx):
        mz, it = P.peaks(i); k, v = bin_spectrum(mz, it, prec[i])
        ind.append(k); val.append(v); indptr.append(indptr[-1] + len(k))
        meta[r] = meta_vec(polarity[i], adducts[i], ce[i], inst[i], neutral[i])
    return np.array(indptr, dtype=np.int64), np.concatenate(ind), np.concatenate(val), meta

def fingerprints(smiles):
    """uint8 bit vector [FP_DIM] (ECFP4 2048 | FCFP4 1024 | MACCS 167) or None."""
    from rdkit import Chem, DataStructs
    from rdkit.Chem import AllChem, MACCSkeys
    m = Chem.MolFromSmiles(smiles)
    if m is None: return None
    out = np.zeros(FP_DIM, dtype=np.uint8)
    for off, fp in ((0, AllChem.GetMorganFingerprintAsBitVect(m, 2, 2048)), (2048, AllChem.GetMorganFingerprintAsBitVect(m, 2, 1024, useFeatures=True)), (3072, MACCSkeys.GenMACCSKeys(m))):
        arr = np.zeros((fp.GetNumBits(),), dtype=np.uint8); DataStructs.ConvertToNumpyArray(fp, arr); out[off:off + len(arr)] = arr[:FP_DIM - off] if off == 3072 else arr
    return out

def make_net(hidden=2048, layers=3, drop=0.2):
    import torch.nn as nn
    mods = []; d = NIN
    for _ in range(layers): mods += [nn.Linear(d, hidden), nn.LayerNorm(hidden), nn.GELU(), nn.Dropout(drop)]; d = hidden
    mods.append(nn.Linear(d, FP_DIM))
    return nn.Sequential(*mods)

def to_dense(indptr, ind, val, meta, rows, device):
    """Dense float32 batch on `device` from CSR rows + meta."""
    import torch
    rows = np.asarray(rows)
    lens = indptr[rows + 1] - indptr[rows]
    r = np.repeat(np.arange(len(rows)), lens)
    pos = np.concatenate([np.arange(indptr[i], indptr[i + 1]) for i in rows]) if len(rows) else np.array([], dtype=np.int64)
    X = torch.zeros(len(rows), NIN, device=device)
    X[torch.from_numpy(r).to(device), torch.from_numpy(ind[pos].astype(np.int64)).to(device)] = torch.from_numpy(val[pos].astype(np.float32)).to(device)
    X[:, NFRAG + NLOSS:] = torch.from_numpy(meta[rows]).to(device)
    return X

def _fp_packed(smi):
    v = fingerprints(smi)
    return np.packbits(v if v is not None else np.zeros(FP_DIM, dtype=np.uint8))

class B2Fingerprint:
    """Ranker. Loads the model trained for (regime, fold); C1 and C3-del use the C2 model of the same fold."""
    name = "B2_fp"
    def __init__(self, model_dir=None, device="cuda"):
        self.dir = model_dir or os.path.join(paths.HARNESS, "b2"); self.device = device; self.fpcache = {}; self.net = None
    def fit(self, view):
        import torch
        reg = "C3-time" if view.regime == "C3-time" else "C2"
        f = "none" if view.fold is None else view.fold
        ck = torch.load(os.path.join(self.dir, f"{reg}_{f}.pt"), map_location=self.device)
        self.net = make_net().to(self.device); self.net.load_state_dict(ck["state"]); self.net.eval(); self.view = view
    def _fps(self, keys, smiles):
        """Packed-bit fingerprint cache; missing ones are computed in a process pool."""
        miss = [i for i, k in enumerate(keys) if k not in self.fpcache]
        if miss:
            if len(miss) > 200:
                from multiprocessing import Pool
                if getattr(self, "_pool", None) is None: self._pool = Pool(int(os.environ.get("SLURM_CPUS_PER_TASK", 4)))
                res = self._pool.map(_fp_packed, [smiles[i] for i in miss], chunksize=100)
            else:
                res = [_fp_packed(smiles[i]) for i in miss]
            for i, r in zip(miss, res): self.fpcache[keys[i]] = r
        return np.unpackbits(np.stack([self.fpcache[k] for k in keys]), axis=1)[:, :FP_DIM].astype(np.float32)
    def encode(self, q):
        import torch
        rows = []
        for j in range(q.n):
            k, v = bin_spectrum(q.mz[j], q.inten[j], q.precursor_mz[j])
            x = np.zeros(NIN, dtype=np.float32); x[k] = v.astype(np.float32)
            x[NFRAG + NLOSS:] = meta_vec(q.polarity[j], q.adduct[j], q.ce_ev[j], q.instrument[j], q.neutral_mass[j]); rows.append(x)
        with torch.no_grad():
            z = self.net(torch.from_numpy(np.stack(rows)).to(self.device)).float().mean(0)
        return z.cpu().numpy()
    def loglik(self, q, c):
        z = self.encode(q); sm = c.U.df["smiles"].to_numpy()[c.idx]
        F = self._fps(list(c.keys), list(sm))
        lp = -np.logaddexp(0, -z); ln = -np.logaddexp(0, z)
        return F @ lp + (1 - F) @ ln
    def rank(self, q, c):
        from .baselines import tiebreak
        return np.argsort(-(self.loglik(q, c) + tiebreak(c.keys)), kind="stable")

def val_structures(view):
    """The 2% structure-disjoint validation split used when training B2 for this view (must mirror train_b2.py)."""
    ds = view.ds; rows = np.where(view.train_spectra_mask() & ds.s_query_ok)[0]
    us = np.unique(ds.s_struct[rows]); rng = np.random.default_rng(0)
    return np.array(sorted(rng.choice(us, size=max(1, len(us) // 50), replace=False)))

def prior_features(c):
    from .baselines import prior_score
    pm, pa, sd = c.feature("pmid"), c.feature("patent"), c.feature("sid")
    cid = c.feature("first_cid").astype(float); cid = np.where(np.isnan(cid), 2e8, cid)
    return np.stack([np.log1p(pm), np.log1p(pa), np.log1p(sd), c.feature("in_coconut_2026").astype(float), -np.log10(cid)], axis=1)

class B3Fusion(B2Fingerprint):
    """B2 log-likelihood + prior features; weights fit by listwise softmax regression on the B2 validation structures
    (held out of B2 training, so their B2 scores are not overfit). Truth + 300 random in-window decoys per calibration query."""
    name = "B3_fp_plus_prior"
    def __init__(self, *a, n_cal=1500, n_decoys=300, **k):
        super().__init__(*a, **k); self.n_cal, self.n_decoys = n_cal, n_decoys; self.w = None; self._cache = {}
    def fit(self, view):
        import torch
        super().fit(view)
        ck = (view.regime, view.fold)
        if ck in self._cache: self.w = self._cache[ck]; return
        wf = os.path.join(self.dir, f"B3w_{'C3-time' if view.regime == 'C3-time' else 'C2'}_{'none' if view.fold is None else view.fold}.json")
        if os.path.exists(wf):
            self.w = np.array(json.load(open(wf))["w"], dtype=np.float32); self._cache[ck] = self.w; return
        from .harness import Harness
        from .types import Candidates
        H = Harness(view.ds); ds = view.ds; S = ds.S; rng = np.random.default_rng(1)
        vs = val_structures(view); vs = vs[S["np_like"].to_numpy()[vs] & (S["n_query_spectra"].to_numpy()[vs] > 0) & S["mass"].between(157, 1159).to_numpy()[vs]]
        vs = rng.permutation(vs)[: self.n_cal]
        X, T = [], []
        for s in vs:
            q, _ = H.make_query(int(s), 3, rng, view)
            if q.n == 0: continue
            c = H.candidates(q, view); truth = S["key"].to_numpy()[s]
            pos = np.where(c.keys == truth)[0]
            if len(pos) == 0 or len(c) < 2: continue
            pick = np.unique(np.concatenate([pos, rng.choice(len(c), size=min(self.n_decoys, len(c)), replace=False)]))
            c2 = Candidates(idx=c.idx[pick], keys=c.keys[pick], U=c.U)
            ll = self.loglik(q, c2); f = prior_features(c2)
            X.append(np.concatenate([ll[:, None], f], axis=1).astype(np.float32)); T.append(int(np.where(c2.keys == truth)[0][0]))
        w = torch.zeros(1 + 5, requires_grad=True); w.data[0] = 1.0
        Xs = [torch.from_numpy(x) for x in X]; opt = torch.optim.LBFGS([w], lr=0.5, max_iter=100)
        def closure():
            opt.zero_grad(); loss = sum(torch.nn.functional.cross_entropy((x @ w)[None], torch.tensor([t])) for x, t in zip(Xs, T)) / len(Xs) + 1e-3 * (w ** 2).sum()
            loss.backward(); return loss
        opt.step(closure); self.w = w.detach().numpy(); self._cache[ck] = self.w
        self.cal_info = dict(n=len(X), w=self.w.tolist())
        json.dump(self.cal_info, open(wf, "w"))
    def rank(self, q, c):
        from .baselines import tiebreak
        x = np.concatenate([self.loglik(q, c)[:, None], prior_features(c)], axis=1)
        return np.argsort(-(x @ self.w + tiebreak(c.keys)), kind="stable")
